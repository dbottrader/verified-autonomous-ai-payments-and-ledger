"""Public, synthetic escrow lifecycle reference model.

This module models policy/state transitions only. It never connects to a chain,
wallet, payment provider, production service, or ASIN-HHC private mechanism.
All amounts are integer evaluation units; the bundled adapter is in-memory.
"""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Protocol


_DIGEST_RE = re.compile(r"^[0-9a-f]{64}$")


def _canonical(value: Any) -> bytes:
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")


def _sha256(value: Any) -> str:
    return hashlib.sha256(_canonical(value)).hexdigest()


class EscrowError(ValueError):
    """Invalid lifecycle transition or evidence."""


class State(str, Enum):
    CREATED = "CREATED"
    FUNDED = "FUNDED"
    SUBMITTED = "SUBMITTED"
    REPLAYED = "REPLAYED"
    DISPUTED = "DISPUTED"
    RELEASED = "RELEASED"
    REFUNDED = "REFUNDED"


class Decision(str, Enum):
    RELEASE = "RELEASE"
    REFUND = "REFUND"
    DISPUTE = "DISPUTE"


class EscrowPort(Protocol):
    """Low-level adapter contract; implementations must not be exposed directly.

    The lifecycle engine is the policy gate. Adapter methods are internal
    effects invoked only after the engine validates the required evidence.
    """

    def _fund(self, job_id: str, amount_units: int, asset: str) -> dict[str, Any]: ...
    def _release(self, job_id: str, recipient: str, amount_units: int, asset: str) -> dict[str, Any]: ...
    def _refund(self, job_id: str, recipient: str, amount_units: int, asset: str) -> dict[str, Any]: ...


class SimulatedEscrowPort:
    """In-memory test adapter. No network calls and no real value movement."""

    def __init__(self) -> None:
        self._locked: dict[str, tuple[int, str]] = {}
        self._closed: set[str] = set()

    def _fund(self, job_id: str, amount_units: int, asset: str) -> dict[str, Any]:
        if job_id in self._locked or job_id in self._closed:
            raise EscrowError("adapter_job_already_funded_or_closed")
        self._locked[job_id] = (amount_units, asset)
        return {"adapter": "simulated-memory", "operation": "fund", "job_id": job_id,
                "amount_units": amount_units, "asset": asset}

    def _release(self, job_id: str, recipient: str, amount_units: int, asset: str) -> dict[str, Any]:
        if job_id in self._closed or self._locked.get(job_id) != (amount_units, asset):
            raise EscrowError("adapter_funds_not_available")
        del self._locked[job_id]
        self._closed.add(job_id)
        return {"adapter": "simulated-memory", "operation": "release", "job_id": job_id,
                "recipient": recipient, "amount_units": amount_units, "asset": asset}

    def _refund(self, job_id: str, recipient: str, amount_units: int, asset: str) -> dict[str, Any]:
        if job_id in self._closed or self._locked.get(job_id) != (amount_units, asset):
            raise EscrowError("adapter_funds_not_available")
        del self._locked[job_id]
        self._closed.add(job_id)
        return {"adapter": "simulated-memory", "operation": "refund", "job_id": job_id,
                "recipient": recipient, "amount_units": amount_units, "asset": asset}


@dataclass
class Job:
    job_id: str
    poster: str
    worker: str
    amount_units: int
    asset: str
    state: State = State.CREATED
    artifact_sha256: str | None = None
    replay_actor: str | None = None
    replay_verdict: str | None = None
    replay_digest: str | None = None
    reviewer: str | None = None
    review_decision: str | None = None
    final_recipient: str | None = None


class EscrowReferenceEngine:
    """Fail-closed reference state machine with a hash-chained audit trail."""

    def __init__(self, port: EscrowPort | None = None) -> None:
        self.__port: EscrowPort = port if port is not None else SimulatedEscrowPort()
        self.__jobs: dict[str, Job] = {}
        self.__events: list[dict[str, Any]] = []

    def _event(self, job: Job, name: str, actor: str, data: dict[str, Any]) -> None:
        previous = self.__events[-1]["hash"] if self.__events else "0" * 64
        body = {
            "seq": len(self.__events) + 1,
            "job_id": job.job_id,
            "event": name,
            "actor": actor,
            "occurred_at": datetime.now(timezone.utc).isoformat(),
            "data": data,
            "prev_hash": previous,
        }
        self.__events.append({**body, "hash": _sha256(body)})

    def _job(self, job_id: str) -> Job:
        try:
            return self.__jobs[job_id]
        except KeyError as exc:
            raise EscrowError("unknown_job") from exc

    @staticmethod
    def _actor(value: str) -> str:
        if not isinstance(value, str) or not value.strip():
            raise EscrowError("actor_required")
        return value.strip()

    def create_job(self, job_id: str, poster: str, worker: str,
                   amount_units: int, asset: str = "HHC") -> dict[str, Any]:
        if not isinstance(job_id, str) or not job_id.strip():
            raise EscrowError("job_id_invalid_or_duplicate")
        job_id = job_id.strip()
        if job_id in self.__jobs:
            raise EscrowError("job_id_invalid_or_duplicate")
        poster, worker = self._actor(poster), self._actor(worker)
        if poster == worker:
            raise EscrowError("poster_and_worker_must_differ")
        if not isinstance(amount_units, int) or isinstance(amount_units, bool) or amount_units <= 0:
            raise EscrowError("amount_units_must_be_positive_integer")
        if not isinstance(asset, str) or not asset.strip():
            raise EscrowError("asset_required")
        job = Job(job_id.strip(), poster, worker, amount_units, asset.strip())
        self.__jobs[job.job_id] = job
        self._event(job, "JOB_CREATED", poster, {
            "poster": poster, "worker": worker, "amount_units": amount_units, "asset": asset.strip()
        })
        return self.job(job.job_id)

    def fund(self, job_id: str, actor: str) -> dict[str, Any]:
        job, actor = self._job(job_id), self._actor(actor)
        if actor != job.poster or job.state is not State.CREATED:
            raise EscrowError("funding_not_authorized_or_wrong_state")
        receipt = self.__port._fund(job.job_id, job.amount_units, job.asset)
        job.state = State.FUNDED
        self._event(job, "FUNDS_LOCKED", actor, {"adapter_receipt": receipt})
        return self.job(job_id)

    def submit_work(self, job_id: str, actor: str, artifact_sha256: str) -> dict[str, Any]:
        job, actor = self._job(job_id), self._actor(actor)
        if actor != job.worker or job.state is not State.FUNDED:
            raise EscrowError("submission_not_authorized_or_wrong_state")
        if not isinstance(artifact_sha256, str) or not _DIGEST_RE.fullmatch(artifact_sha256):
            raise EscrowError("artifact_sha256_invalid")
        job.artifact_sha256 = artifact_sha256
        job.state = State.SUBMITTED
        self._event(job, "WORK_SUBMITTED", actor, {"artifact_sha256": artifact_sha256})
        return self.job(job_id)

    def record_replay(self, job_id: str, actor: str, verdict: str,
                      replay_digest: str) -> dict[str, Any]:
        job, actor = self._job(job_id), self._actor(actor)
        if job.state is not State.SUBMITTED:
            raise EscrowError("replay_wrong_state")
        if actor in (job.poster, job.worker):
            raise EscrowError("replay_must_be_independent_of_poster_and_worker")
        if verdict not in ("MATCH", "REFUSAL"):
            raise EscrowError("replay_verdict_invalid")
        if not isinstance(replay_digest, str) or not _DIGEST_RE.fullmatch(replay_digest):
            raise EscrowError("replay_digest_invalid")
        job.replay_actor, job.replay_verdict, job.replay_digest = actor, verdict, replay_digest
        job.state = State.REPLAYED
        self._event(job, "INDEPENDENT_REPLAY_RECORDED", actor, {
            "verdict": verdict, "replay_digest": replay_digest,
            "artifact_sha256": job.artifact_sha256,
        })
        return self.job(job_id)

    def manual_review(self, job_id: str, reviewer: str,
                      decision: Decision | str) -> dict[str, Any]:
        job, reviewer = self._job(job_id), self._actor(reviewer)
        if job.state is not State.REPLAYED:
            raise EscrowError("manual_review_requires_recorded_replay")
        if reviewer in (job.poster, job.worker, job.replay_actor):
            raise EscrowError("reviewer_must_be_independent_of_all_participants")
        try:
            decision = Decision(decision)
        except ValueError as exc:
            raise EscrowError("review_decision_invalid") from exc
        if decision is Decision.RELEASE and job.replay_verdict != "MATCH":
            raise EscrowError("release_requires_replay_match")
        if decision is Decision.REFUND and job.replay_verdict != "REFUSAL":
            raise EscrowError("refund_requires_replay_refusal")

        if decision is Decision.DISPUTE:
            job.reviewer, job.review_decision = reviewer, decision.value
            job.state = State.DISPUTED
            self._event(job, "MANUAL_REVIEW_DISPUTED", reviewer, {
                "replay_verdict": job.replay_verdict, "replay_digest": job.replay_digest,
            })
        elif decision is Decision.RELEASE:
            receipt = self.__port._release(job.job_id, job.worker, job.amount_units, job.asset)
            job.reviewer, job.review_decision = reviewer, decision.value
            job.state, job.final_recipient = State.RELEASED, job.worker
            self._event(job, "MANUAL_REVIEW_RELEASED", reviewer, {
                "replay_verdict": job.replay_verdict, "replay_digest": job.replay_digest,
                "adapter_receipt": receipt,
            })
        else:
            receipt = self.__port._refund(job.job_id, job.poster, job.amount_units, job.asset)
            job.reviewer, job.review_decision = reviewer, decision.value
            job.state, job.final_recipient = State.REFUNDED, job.poster
            self._event(job, "MANUAL_REVIEW_REFUNDED", reviewer, {
                "replay_verdict": job.replay_verdict, "replay_digest": job.replay_digest,
                "adapter_receipt": receipt,
            })
        return self.job(job_id)

    def resolve_dispute(self, job_id: str, resolver: str,
                        decision: Decision | str) -> dict[str, Any]:
        job, resolver = self._job(job_id), self._actor(resolver)
        if job.state is not State.DISPUTED:
            raise EscrowError("job_not_disputed")
        if resolver in (job.poster, job.worker, job.replay_actor, job.reviewer):
            raise EscrowError("dispute_resolver_must_be_new_independent_reviewer")
        if decision not in (Decision.RELEASE, Decision.REFUND, "RELEASE", "REFUND"):
            raise EscrowError("dispute_resolution_must_release_or_refund")
        decision = Decision(decision)
        if decision is Decision.RELEASE:
            receipt = self.__port._release(job.job_id, job.worker, job.amount_units, job.asset)
            job.state, job.final_recipient = State.RELEASED, job.worker
        else:
            receipt = self.__port._refund(job.job_id, job.poster, job.amount_units, job.asset)
            job.state, job.final_recipient = State.REFUNDED, job.poster
        self._event(job, "DISPUTE_RESOLVED", resolver, {
            "decision": decision.value, "adapter_receipt": receipt,
        })
        return self.job(job_id)

    def job(self, job_id: str) -> dict[str, Any]:
        job = self._job(job_id)
        return {
            "job_id": job.job_id, "poster": job.poster, "worker": job.worker,
            "amount_units": job.amount_units, "asset": job.asset, "state": job.state.value,
            "artifact_sha256": job.artifact_sha256, "replay_actor": job.replay_actor,
            "replay_verdict": job.replay_verdict, "replay_digest": job.replay_digest,
            "reviewer": job.reviewer, "review_decision": job.review_decision,
            "final_recipient": job.final_recipient,
        }

    def audit_trail(self) -> list[dict[str, Any]]:
        return json.loads(json.dumps(self.__events))

    @staticmethod
    def verify_audit_trail(events: Any) -> bool:
        if not isinstance(events, list):
            return False
        previous = "0" * 64
        for index, event in enumerate(events, start=1):
            if not isinstance(event, dict) or "hash" not in event:
                return False
            body = {key: value for key, value in event.items() if key != "hash"}
            if body.get("seq") != index or body.get("prev_hash") != previous:
                return False
            try:
                computed = _sha256(body)
            except (TypeError, ValueError, UnicodeEncodeError):
                return False
            if event["hash"] != computed:
                return False
            previous = event["hash"]
        return True
