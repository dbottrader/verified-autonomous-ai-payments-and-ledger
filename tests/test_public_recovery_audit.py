import hashlib
import importlib.util
import pathlib
import unittest

MODULE = pathlib.Path(__file__).resolve().parents[1] / "tools" / "audit_public_recovery_sources.py"
spec = importlib.util.spec_from_file_location("audit_public_recovery_sources", MODULE)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


class PublicRecoveryAuditTests(unittest.TestCase):
    def make_v1(self, seq, prev_hash):
        entry = {
            "seq": seq,
            "actor": "agent-test",
            "kind": "work_test",
            "payload": "{}",
            "prev_hash": prev_hash,
            "ts": 1798000000.125 + seq,
            "canon": "v1",
        }
        entry["hash"] = hashlib.sha256(mod.canonical_v1_core(entry)).hexdigest()
        return entry

    def test_mesh_replay_matches_contiguous_v1_chain(self):
        first = {"seq": 1, "actor": "legacy", "kind": "genesis", "payload": "{}", "prev_hash": "0" * 64, "ts": 1, "canon": "v0-compat", "hash": "a" * 64}
        second = self.make_v1(2, first["hash"])
        result = mod.replay_mesh_entries([first, second])
        self.assertEqual(result["grade"], "MATCH")
        self.assertEqual(result["canon_counts"], {"v0-compat": 1, "v1": 1})
        self.assertEqual(result["v1_hash_failures"], [])
        self.assertEqual(result["link_breaks"], [])

    def test_mesh_replay_fails_closed_on_hash_and_link_break(self):
        first = {"seq": 1, "actor": "legacy", "kind": "genesis", "payload": "{}", "prev_hash": "0" * 64, "ts": 1, "canon": "v0-compat", "hash": "a" * 64}
        second = self.make_v1(2, "b" * 64)
        second["hash"] = "c" * 64
        result = mod.replay_mesh_entries([first, second])
        self.assertEqual(result["grade"], "WRONG")
        self.assertEqual(result["link_breaks"], [2])
        self.assertEqual(len(result["v1_hash_failures"]), 1)

    def test_manifest_coverage_reports_missing_paths(self):
        result = mod.coverage(
            {"all-work/README.md", "all-work/a.txt"},
            [{"path": "README.md"}, {"path": "a.txt"}],
            "all-work/",
        )
        self.assertEqual(result["grade"], "MATCH")
        missing = mod.coverage({"all-work/README.md"}, [{"path": "README.md"}, {"path": "b.txt"}], "all-work/")
        self.assertEqual(missing["grade"], "NOT_ESTABLISHED")
        self.assertEqual(missing["missing"], ["b.txt"])


if __name__ == "__main__":
    unittest.main()
