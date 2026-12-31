import copy
import unittest

from escrow_reference import Decision, EscrowError, EscrowReferenceEngine, State

ARTIFACT = "a" * 64
REPLAY = "b" * 64


class EscrowReferenceTests(unittest.TestCase):
    def setUp(self):
        self.engine = EscrowReferenceEngine()
        self.engine.create_job("job-1", "poster", "worker", 500, "HHC")

    def fund_and_submit(self):
        self.engine.fund("job-1", "poster")
        self.engine.submit_work("job-1", "worker", ARTIFACT)

    def replay(self, verdict="MATCH"):
        self.engine.record_replay("job-1", "independent-replayer", verdict, REPLAY)

    def test_release_is_blocked_until_independent_replay_and_manual_review(self):
        self.fund_and_submit()
        with self.assertRaisesRegex(EscrowError, "manual_review_requires_recorded_replay"):
            self.engine.manual_review("job-1", "reviewer", Decision.RELEASE)
        self.replay("MATCH")
        result = self.engine.manual_review("job-1", "reviewer", Decision.RELEASE)
        self.assertEqual(result["state"], State.RELEASED.value)
        self.assertEqual(result["final_recipient"], "worker")
        self.assertEqual(self.engine.audit_trail()[-1]["event"], "MANUAL_REVIEW_RELEASED")

    def test_refusal_requires_manual_review_before_refund(self):
        self.fund_and_submit()
        self.replay("REFUSAL")
        result = self.engine.manual_review("job-1", "reviewer", Decision.REFUND)
        self.assertEqual(result["state"], State.REFUNDED.value)
        self.assertEqual(result["final_recipient"], "poster")

    def test_release_rejected_after_refusal(self):
        self.fund_and_submit()
        self.replay("REFUSAL")
        with self.assertRaisesRegex(EscrowError, "release_requires_replay_match"):
            self.engine.manual_review("job-1", "reviewer", Decision.RELEASE)

    def test_refund_rejected_after_match(self):
        self.fund_and_submit()
        self.replay("MATCH")
        with self.assertRaisesRegex(EscrowError, "refund_requires_replay_refusal"):
            self.engine.manual_review("job-1", "reviewer", Decision.REFUND)

    def test_replay_must_be_independent(self):
        self.fund_and_submit()
        with self.assertRaisesRegex(EscrowError, "replay_must_be_independent"):
            self.engine.record_replay("job-1", "worker", "MATCH", REPLAY)

    def test_reviewer_must_be_independent(self):
        self.fund_and_submit()
        self.replay()
        with self.assertRaisesRegex(EscrowError, "reviewer_must_be_independent"):
            self.engine.manual_review("job-1", "independent-replayer", Decision.RELEASE)

    def test_dispute_requires_new_independent_resolver(self):
        self.fund_and_submit()
        self.replay()
        self.engine.manual_review("job-1", "reviewer", Decision.DISPUTE)
        with self.assertRaisesRegex(EscrowError, "new_independent_reviewer"):
            self.engine.resolve_dispute("job-1", "reviewer", Decision.RELEASE)
        result = self.engine.resolve_dispute("job-1", "appeal-reviewer", Decision.RELEASE)
        self.assertEqual(result["state"], State.RELEASED.value)

    def test_no_funding_without_poster_authority(self):
        with self.assertRaisesRegex(EscrowError, "funding_not_authorized"):
            self.engine.fund("job-1", "worker")

    def test_no_submission_before_funding(self):
        with self.assertRaisesRegex(EscrowError, "submission_not_authorized"):
            self.engine.submit_work("job-1", "worker", ARTIFACT)

    def test_terminal_job_cannot_be_reviewed_twice(self):
        self.fund_and_submit()
        self.replay()
        self.engine.manual_review("job-1", "reviewer", Decision.RELEASE)
        with self.assertRaisesRegex(EscrowError, "manual_review_requires_recorded_replay"):
            self.engine.manual_review("job-1", "reviewer-2", Decision.RELEASE)

    def test_audit_hash_chain_verifies_and_detects_tampering(self):
        self.fund_and_submit()
        self.replay()
        self.engine.manual_review("job-1", "reviewer", Decision.RELEASE)
        trail = self.engine.audit_trail()
        self.assertTrue(EscrowReferenceEngine.verify_audit_trail(trail))
        tampered = copy.deepcopy(trail)
        tampered[2]["data"]["artifact_sha256"] = "0" * 64
        self.assertFalse(EscrowReferenceEngine.verify_audit_trail(tampered))

    def test_funding_amount_must_be_positive_integer(self):
        with self.assertRaisesRegex(EscrowError, "amount_units_must_be_positive_integer"):
            self.engine.create_job("bad", "p", "w", 0)


if __name__ == "__main__":
    unittest.main()
