#!/usr/bin/env python3
"""Read-only cross-repository audit of the public ASIN-HHC recovery corpus and Agent Mesh.

This intentionally excludes private repositories and does not query or mutate Drive.
It verifies only public GitHub mirrors and preserves missing-source grades.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import urllib.error
import urllib.request
from collections import Counter
from pathlib import Path
from typing import Any
from urllib.parse import quote

UA = "verified-autonomous-ai-payments-and-ledger/1.0"
REPOS = {
    "recovered": "recovered-data-repository (private; excluded)",
    "skills": "dbottrader/asin-hhc-skills",
    "mesh": "dbottrader/ASIN-HHC-Agent-Mesh",
}


def fetch_bytes(url: str) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(request, timeout=60) as response:
        return response.read()


def fetch_json(url: str) -> Any:
    return json.loads(fetch_bytes(url).decode("utf-8"))


def fetch_repo_file(repo: str, path: str, raw_root: Path | None = None) -> bytes:
    url = f"https://raw.githubusercontent.com/{repo}/main/{quote(path, safe='/')}"
    raw = fetch_bytes(url)
    if raw_root:
        target = raw_root / repo / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(raw)
    return raw


def fetch_repo_tree(repo: str, raw_root: Path) -> tuple[dict[str, Any], set[str]]:
    url = f"https://api.github.com/repos/{repo}/git/trees/main?recursive=1"
    tree = fetch_json(url)
    if tree.get("truncated"):
        raise RuntimeError(f"GitHub tree truncated for {repo}; refusing partial inventory")
    target = raw_root / repo / "tree.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(tree, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return tree, {item["path"] for item in tree.get("tree", [])}


def canonical_v1_core(entry: dict[str, Any]) -> bytes:
    core = {
        "actor": entry["actor"],
        "kind": entry["kind"],
        "payload": entry["payload"],
        "prev_hash": entry["prev_hash"],
        "ts": entry["ts"],
    }
    return json.dumps(core, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("utf-8")


def replay_mesh_entries(entries: list[dict[str, Any]]) -> dict[str, Any]:
    previous = "0" * 64
    link_breaks: list[int] = []
    hash_failures: list[dict[str, Any]] = []
    sequence_gaps: list[dict[str, int]] = []
    canon_counts: Counter[str] = Counter()
    unknown: list[dict[str, Any]] = []
    for expected_seq, entry in enumerate(entries, 1):
        seq = int(entry.get("seq", -1))
        if seq != expected_seq:
            sequence_gaps.append({"expected": expected_seq, "observed": seq})
        if entry.get("prev_hash") != previous:
            link_breaks.append(seq)
        canon = entry.get("canon")
        if canon not in ("v0-compat", "v1"):
            unknown.append({"seq": seq, "canon": canon})
        else:
            canon_counts[canon] += 1
        if canon == "v1":
            actual = hashlib.sha256(canonical_v1_core(entry)).hexdigest()
            if actual != entry.get("hash"):
                hash_failures.append({"seq": seq, "expected": entry.get("hash"), "observed": actual})
        previous = str(entry.get("hash", ""))
    return {
        "entry_count": len(entries),
        "first_seq": entries[0].get("seq") if entries else None,
        "last_seq": entries[-1].get("seq") if entries else None,
        "tip_hash": entries[-1].get("hash") if entries else None,
        "canon_counts": dict(canon_counts),
        "link_breaks": link_breaks,
        "sequence_gaps": sequence_gaps,
        "v1_hash_failures": hash_failures,
        "unknown_canon": unknown,
        "grade": "MATCH" if not (link_breaks or sequence_gaps or hash_failures or unknown) else "WRONG",
    }


def coverage(paths: set[str], entries: list[dict[str, Any]], prefix: str,
             field: str = "path") -> dict[str, Any]:
    expected = [str(item[field]) for item in entries if item.get(field)]
    present = [p for p in expected if prefix + p in paths]
    missing = [p for p in expected if prefix + p not in paths]
    return {
        "entries_with_paths": len(expected),
        "present": len(present),
        "missing": missing[:25],
        "grade": "MATCH" if not missing and len(expected) == len(entries) else "NOT_ESTABLISHED",
    }


def audit_recovery(repo: str, paths: set[str], raw_root: Path) -> dict[str, Any]:
    def load(path: str) -> Any:
        raw = fetch_repo_file(repo, path, raw_root)
        return json.loads(raw.decode("utf-8"))

    root_manifest = load("MANIFEST.json")
    all_work = load("all-work/MANIFEST.json")
    drive_binary = load("drive-binary/MANIFEST.json")
    chatgpt_held = load("chatgpt/HELD-MANIFEST.json")
    gemini_canvas = load("gemini-canvas/MANIFEST.json")
    gemini_safe = load("gemini-safe-redacted-2026-12-15/MANIFEST.json")
    deep_research = load("deep-research/MANIFEST.json")

    root_files = root_manifest.get("files", [])
    all_work_files = all_work.get("files", [])
    binary_files = drive_binary.get("files", [])
    held_files = chatgpt_held.get("files", [])
    canvas_files = gemini_canvas.get("files", [])
    safe_files = gemini_safe if isinstance(gemini_safe, list) else gemini_safe.get("files", [])
    deep_files = deep_research if isinstance(deep_research, list) else deep_research.get("files", [])

    published_binary = [x for x in binary_files if x.get("disposition") == "publishable-redacted"]
    published_safe = [x for x in safe_files if x.get("disposition") == "published-clean-text"]
    canvas_classes = Counter(x.get("class", "UNCLASSIFIED") for x in canvas_files)
    safe_dispositions = Counter(x.get("disposition", "container-record-with-nested-dispositions") for x in safe_files)

    result = {
        "repository_tree_entries": len(paths),
        "root_manifest": coverage(paths, root_files, ""),
        "root_manifest_scope_note": "The 39-entry root manifest is a selected package manifest, not a whole-repository inventory.",
        "all_work": {
            **coverage(paths, all_work_files, "all-work/"),
            "bytes_total_entries": all_work.get("bytes_total_entries"),
            "declared_counts": all_work.get("counts"),
        },
        "drive_binary": {
            "entries": len(binary_files),
            "dispositions": dict(Counter(x.get("disposition", "UNCLASSIFIED") for x in binary_files)),
            "published_redacted_present": sum(1 for x in published_binary if x.get("published_path") and "drive-binary/" + x["published_path"] in paths),
            "published_redacted_missing": [x.get("published_path") for x in published_binary if not x.get("published_path") or "drive-binary/" + x["published_path"] not in paths][:25],
            "grade": "MATCH" if all(x.get("published_path") and "drive-binary/" + x["published_path"] in paths for x in published_binary) else "NOT_ESTABLISHED",
        },
        "chatgpt_held": {
            "manifest_entries": len(held_files),
            "present_in_public_repo": sum(1 for x in held_files if x.get("path") in paths or "chatgpt/" + str(x.get("path", "")) in paths),
            "grade": "MATCH_AS_HELD_MANIFEST_ONLY" if not any(x.get("path") in paths or "chatgpt/" + str(x.get("path", "")) in paths for x in held_files) else "REVIEW",
        },
        "gemini_canvas": {
            "entries": len(canvas_files),
            "bodies_present": sum(1 for x in canvas_files if "gemini-canvas/bodies/" + x.get("file", "") in paths),
            "classes": dict(canvas_classes),
            "directive": gemini_canvas.get("directive"),
            "grade": "MATCH" if all("gemini-canvas/bodies/" + x.get("file", "") in paths for x in canvas_files) else "NOT_ESTABLISHED",
        },
        "gemini_safe_redacted": {
            "entries": len(safe_files),
            "dispositions": dict(safe_dispositions),
            "published_clean_text_present": sum(
                1 for x in published_safe
                if "gemini-safe-redacted-2026-12-15/drive-files-text-clean/" + str(x.get("sha256", ""))[:12] + "-" + str(x.get("name", "")) in paths
            ),
            "published_clean_text_count": len(published_safe),
            "note": "The 18 top-level ZIP container records have no outer disposition; their nested member records carry dispositions.",
        },
        "deep_research": coverage(paths, deep_files, "deep-research/", "file"),
    }

    drive_manifest = fetch_repo_file(repo, "drive-zips-2026-12-18/MANIFEST.md", raw_root).decode("utf-8")
    drive_supplement = fetch_repo_file(repo, "drive-zips-2026-12-18/MANIFEST-SUPPLEMENT-2026-12-19.md", raw_root).decode("utf-8")
    reconstruction = fetch_repo_file(repo, "cp8-recovery-2026-12-18/temporal-delta-rebuilt/RECONSTRUCTION.md", raw_root).decode("utf-8")
    seal = fetch_repo_file(repo, "cp8-recovery-2026-12-18/seal-reconstruction/SEAL-RECONSTRUCTION.md", raw_root).decode("utf-8")
    vai = fetch_repo_file(repo, "vai-lane-2026-12-19/VAI-PRIORITY-TIMELINE-2026-12-19.md", raw_root).decode("utf-8")
    inventory = fetch_repo_file(repo, "methods/workflow-product-inventory-2026-12-22/WORKFLOW-PRODUCT-INVENTORY-2026-12-22-PUBLICATION.md", raw_root).decode("utf-8")
    ace_errata = fetch_repo_file(repo, "ace-build-files-2026-12-19/ERRATA-ACE-BUILD-FILES-2026-12-19.md", raw_root).decode("utf-8")

    result["drive_zip_hunt"] = {
        "zip_count": 368 if "368 ZIPs exist in Drive" in drive_manifest else None,
        "unique_contents": 194 if "194 unique contents" in drive_manifest else None,
        "named_content_listed": 68 if "68 named/local ZIPs were content-listed" in drive_manifest else None,
        "small_takeout_parts_listed": 8 if "8 small Takeout parts" in drive_manifest else None,
        "large_takeout_parts_not_content_listed": 168 if "168 parts over 100 MB" in drive_manifest else None,
        "large_takeout_bytes": "694.2 GB" if "694.2 GB" in drive_manifest else None,
        "pocketpal_gguf_not_found": "NOT FOUND" if "PocketPal reconstruction GGUF" in drive_manifest and "NOT found" in drive_manifest else "NOT_ESTABLISHED",
        "sentinel_original_zip_not_in_drive": "NOT IN DRIVE" if "The original ZIP: NOT IN DRIVE" in drive_supplement else "NOT_ESTABLISHED",
        "sentinel_container_not_located": "NOT LOCATED VIA CONNECTOR" if "container NOT LOCATED VIA CONNECTOR" in drive_supplement else "NOT_ESTABLISHED",
        "sentinel_derived_zip_reported_not_recomputed": "NOT RECOMPUTED" if "NOT RECOMPUTED here" in drive_supplement else "NOT_ESTABLISHED",
        "e0_architecture_package": "ARCHITECTURAL DEFINITION; trained_weights_present=false" if "trained_weights_present: false" in drive_manifest else "NOT_ESTABLISHED",
    }
    result["historical_reconstruction"] = {
        "cycle006_grade": "MISMATCH" if "Verdict: NOT A MATCH" in reconstruction else "NOT_ESTABLISHED",
        "seal_copies": 75 if "75 embedded copies" in seal else None,
        "seal_variants": 2 if "exactly 2 distinct byte-exact variants" in seal else None,
        "seal_byte_forms_tested": 21 if "21 seal byte-forms tested" in seal else None,
        "seal_hash_matches": 0 if "zero match the claimed value" in seal else None,
        "seal_grade": "CONTENT_ATTESTED_BYTES_NOT_REPRODUCED" if "content attested, bytes not reproduced" in seal else "NOT_ESTABLISHED",
    }
    result["chronology"] = {
        "vai_first_public_artifact": "2026-09-22" if "2026-09-22T19:48:50Z" in vai else None,
        "asin_hhc_first_public_artifact": "2026-10-15" if "2026-10-15T06:37:29Z" in vai else None,
        "2025_public_priority": "NOT_ESTABLISHED" if "2025 public priority" in vai else "NOT_ESTABLISHED",
        "copying_or_transmission": "NOT_ESTABLISHED",
    }
    result["workflow_inventory"] = {
        "date": "2026-12-22",
        "agent_count_snapshot": 93 if "93 agents at last count" in inventory else None,
        "agent_count_scope": "Dec 21–22 snapshot only; not a current live count.",
        "unreceipted_within_inventory": "none" if "**UNRECEIPTED items: none.**" in inventory else "NOT_ESTABLISHED",
    }
    result["ace_build_errata"] = {
        "source_errata_verification_status": "NOT_RUN" if "SHA-256 digests / byte counts: NOT_RUN" in ace_errata else "OTHER",
        "precedence_additive_no_overwrite": "MATCH" if "Additive / no-overwrite" in ace_errata else "NOT_ESTABLISHED",
        "fix_in_place_conflict_superseded": "MATCH" if "Supersedes \"fix in place\"" in ace_errata else "NOT_ESTABLISHED",
    }
    return result


def audit_skills(repo: str, paths: set[str], raw_root: Path, bundle_prefix: str | None = None) -> dict[str, Any]:
    skill_paths = sorted(p for p in paths if p.endswith("SKILL.md") and (bundle_prefix is None or p.startswith(bundle_prefix)))
    frontmatter = []
    contents: dict[str, str] = {}
    for path in skill_paths:
        raw = fetch_repo_file(repo, path, raw_root)
        text = raw.decode("utf-8", errors="replace")
        frontmatter.append(text.startswith("---\n"))
        contents[path] = text
    return {
        "skill_files": len(skill_paths),
        "frontmatter_count": sum(frontmatter),
        "missing_frontmatter": [p for p, ok in zip(skill_paths, frontmatter) if not ok],
        "grade": "MATCH" if all(frontmatter) else "WRONG",
        "contents": contents,
    }


def audit_mesh(mesh_repo: str, mesh_paths: set[str], skills_repo: str, skills_paths: set[str], raw_root: Path) -> dict[str, Any]:
    ledger = json.loads(fetch_repo_file(mesh_repo, "mesh-state/ledger.json", raw_root).decode("utf-8"))
    entries = ledger.get("entries", [])
    replay = replay_mesh_entries(entries)
    snapshot = json.loads(fetch_repo_file(mesh_repo, "artifacts/ledger-snapshot.json", raw_root).decode("utf-8"))
    snap_entries = snapshot.get("entries", [])
    prefix_match = entries[:len(snap_entries)] == snap_entries
    audit = json.loads(fetch_repo_file(mesh_repo, "artifacts/audit-results.json", raw_root).decode("utf-8"))
    reference = json.loads(fetch_repo_file(skills_repo, "asinhhc-verify/reference/verification_report.work_387c0accf004.json", raw_root).decode("utf-8"))
    verifier = fetch_repo_file(skills_repo, "asinhhc-verify/verify_replay.py", raw_root).decode("utf-8")
    api_doc = fetch_repo_file(mesh_repo, "AGENT-API.md", raw_root).decode("utf-8")
    skill_doc = fetch_repo_file(skills_repo, "asinhhc-verify/SKILL.md", raw_root).decode("utf-8")
    ref_height = reference.get("height") or reference.get("height_after") or reference.get("last_seq")
    ref_tip = reference.get("head_hash") or reference.get("tip_hash")
    ref_prefix_match = bool(ref_height and int(ref_height) <= len(entries) and ref_tip == entries[int(ref_height) - 1].get("hash"))
    exit_guard_gap = "return 0 if canon_seg_ok else 1" in verifier and "link_breaks" not in verifier.split("return 0 if canon_seg_ok else 1")[0][-400:]
    server_crosscheck_ignored = "server_ledger_verify" in verifier and "return 0 if canon_seg_ok else 1" in verifier
    live_base_url_documented = bool(re.search(r"https://[A-Za-z0-9.-]+/ledger", api_doc + "\n" + skill_doc))
    return {
        "ledger_replay": replay,
        "snapshot": {
            "entries": len(snap_entries),
            "tip_seq": snap_entries[-1].get("seq") if snap_entries else None,
            "tip_hash": snap_entries[-1].get("hash") if snap_entries else None,
            "exact_prefix_of_current_ledger": prefix_match,
            "grade": "MATCH_AS_HISTORICAL_PREFIX" if prefix_match else "WRONG",
        },
        "audit_results": {
            "height_after": audit.get("height_after"),
            "verify_files": audit.get("verify_files"),
            "v1_ok": audit.get("v1_ok"),
            "pre_v1": audit.get("pre_v1"),
            "link_ok": audit.get("link_ok"),
            "tip_hash": audit.get("tip_hash"),
            "matches_snapshot_tip": audit.get("tip_hash") == (snap_entries[-1].get("hash") if snap_entries else None),
        },
        "skills_reference_report": {
            "height": ref_height,
            "v1_total": reference.get("v1_total"),
            "v0_compat": reference.get("v0_compat"),
            "tip_matches_current_prefix": ref_prefix_match,
            "grade": "MATCH_AS_HISTORICAL_PREFIX" if ref_prefix_match else "STALE_OR_NOT_ESTABLISHED",
        },
        "verify_replay_script": {
            "exit_guard_ignores_link_breaks_or_server_crosscheck": exit_guard_gap or server_crosscheck_ignored,
            "public_live_base_url_documented": live_base_url_documented,
            "grade": "NEEDS_REPAIR" if exit_guard_gap or not live_base_url_documented else "MATCH",
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--outdir", default="build/live-evidence/recovery-audit")
    args = parser.parse_args()
    outdir = Path(args.outdir)
    raw_root = outdir / "raw"
    outdir.mkdir(parents=True, exist_ok=True)

    trees: dict[str, set[str]] = {}
    for key, repo in REPOS.items():
        _, trees[key] = fetch_repo_tree(repo, raw_root)

    recovered = audit_recovery(REPOS["recovered"], trees["recovered"], raw_root)
    mesh = audit_mesh(REPOS["mesh"], trees["mesh"], REPOS["skills"], trees["skills"], raw_root)
    skills = audit_skills(REPOS["skills"], trees["skills"], raw_root)
    skills.pop("contents", None)
    ace_skills = audit_skills(REPOS["recovered"], trees["recovered"], raw_root, "ace-build-files-2026-12-19/")

    # Remove file bodies from the JSON report after the checks have been computed.
    ace_contents = ace_skills.pop("contents", {})
    workflow_skill = next((v for k, v in ace_contents.items() if "all-tools-workflow" in k), "")
    verify_skill = next((v for k, v in ace_contents.items() if "verify_public_claims" in k), "")
    ask_skill = next((v for k, v in ace_contents.items() if "check_before_asking" in k), "")
    draft_skill = next((v for k, v in ace_contents.items() if "show_draft_before_sending" in k), "")
    ace_skills["known_source_conflicts"] = {
        "step_10_after_step_13": bool(re.search(r"13\..*\n\s*10\.", workflow_skill, re.S)),
        "fix_in_place_conflicts_with_additive_policy": "fix in place" in verify_skill.lower(),
        "retry_wording_conflict": "one failed retry" in ask_skill.lower() and "failed twice" in ask_skill.lower(),
        "duplicate_arrive_as_phrase": draft_skill.lower().count("it must arrive as") > 1,
    }

    result = {
        "schema": "asin-hhc-cross-repo-audit/1",
        "repos_audited": REPOS,
        "private_or_unavailable_repos_excluded": ["private committee repository"],
        "recovered_data": recovered,
        "agent_mesh": mesh,
        "asin_hhc_skills": skills,
        "ace_build_skills": ace_skills,
        "limitations": [
            "No live Google Drive connector or local 6 TB drive is available to this CI job; this audits public GitHub mirrors and dated Drive manifests only.",
            "The Drive manifest says 168 Takeout parts totalling 694.2 GB were not content-listed; this is a named evidence gap, not proof those parts contain a particular missing artifact.",
            "The Sentinel original ZIP and Google Doc source container were not located by the dated Drive connector pass; the derived subset ZIP remains reported, not byte-reverified here.",
            "The private/unavailable private committee repository repository was intentionally excluded; anomaly evidence named only there remains unverified from accessible public bytes.",
        ],
    }
    outdir.mkdir(parents=True, exist_ok=True)
    (outdir / "cross-repo-audit.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    lines = [
        "# Cross-repository public evidence audit",
        "",
        f"- Recovered-data tree entries: {recovered['repository_tree_entries']}",
        f"- Root manifest: {recovered['root_manifest']['present']}/{recovered['root_manifest']['entries_with_paths']} present",
        f"- all-work: {recovered['all_work']['present']}/{recovered['all_work']['entries_with_paths']} present",
        f"- Drive binary: {recovered['drive_binary']['published_redacted_present']}/100 published-redacted files present; 276 held",
        f"- ChatGPT held manifest: {recovered['chatgpt_held']['manifest_entries']} manifest-only entries",
        f"- Gemini Canvas: {recovered['gemini_canvas']['bodies_present']}/93 bodies present",
        f"- Agent Mesh ledger: {mesh['ledger_replay']['entry_count']} entries; {mesh['ledger_replay']['canon_counts'].get('v0-compat', 0)} legacy; {mesh['ledger_replay']['canon_counts'].get('v1', 0)} v1; {len(mesh['ledger_replay']['link_breaks'])} link breaks; {len(mesh['ledger_replay']['v1_hash_failures'])} v1 hash failures",
        f"- Agent Mesh 123-row snapshot exact prefix: {mesh['snapshot']['exact_prefix_of_current_ledger']}",
        f"- asin-hhc-skills: {skills['frontmatter_count']}/{skills['skill_files']} SKILL.md files have frontmatter",
        f"- Ace build bundle: {ace_skills['frontmatter_count']}/{ace_skills['skill_files']} SKILL.md files have frontmatter",
        f"- verify_replay.py repair needed: {mesh['verify_replay_script']['grade']}",
        "",
        "Raw source files and tree snapshots are retained in the sibling raw/ directory.",
    ]
    (outdir / "cross-repo-audit.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({
        "agent_mesh": mesh["ledger_replay"],
        "recovered_data_tree_entries": recovered["repository_tree_entries"],
        "all_work": recovered["all_work"],
        "drive_binary": recovered["drive_binary"],
        "skills": {"asin_hhc": skills["skill_files"], "ace_frontmatter": f"{ace_skills['frontmatter_count']}/{ace_skills['skill_files']}"},
        "verify_replay": mesh["verify_replay_script"],
        "outdir": str(outdir),
    }, sort_keys=True))
    return 0 if mesh["ledger_replay"]["grade"] == "MATCH" and prefix_match_safe(mesh) else 1


def prefix_match_safe(mesh: dict[str, Any]) -> bool:
    return bool(mesh["snapshot"]["exact_prefix_of_current_ledger"] and mesh["audit_results"]["matches_snapshot_tip"])


if __name__ == "__main__":
    raise SystemExit(main())
