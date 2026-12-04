"""Synthetic gate/film tests. No project, renderer, or network is executed."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from eligibility import EvidenceError, classify, result
from verify_frictional import check


def sha(data):
    return hashlib.sha256(data).hexdigest()


class FrictionalFilmTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.project = self.base / "project"
        self.project.mkdir()
        self.code = "result = len(['red', 'blue'])"
        (self.project / "count.py").write_text(self.code + "\n")
        self.reel = self.base / "reel"
        (self.reel / "media").mkdir(parents=True)
        (self.reel / "evidence").mkdir()
        self.review = self.base / "review"
        (self.review / "runtime" / "run").mkdir(parents=True)
        self.phases = {"setup": "not_run", "run": "passed", "test": "failed", "serve": "not_run"}
        self.revision = "a" * 40
        self.transcript = b'{"phase":"run","n":1,"line":"2"}\n{"phase":"test","n":1,"line":"Assertion failed"}\n'
        self.mode = "student"

    def make_report(self):
        return {"schema_version": 2, "mode": self.mode, "target": {"revision": self.revision},
                "run": {"image": "python:3.12", "outcomes": self.phases},
                "next_steps": [{"change": "Check the empty input."}]}

    def make_receipt(self):
        return {"runner": "frictional", "receipt_version": 1, "isolated": True, "environment": "posix-container",
                "runtime": {"name": "docker"}, "finished_at": "2026-12-04T01:00:00Z", "revision": "a" * 40,
                "image": "python:3.12", "planned": {"setup": 0}, "overall": self.phases,
                "transcript": {"sha256": sha(self.transcript)}, "commands": [
                    {"phase": "run", "index": 1, "exit_code": 0 if self.phases["run"] == "passed" else 1},
                    {"phase": "test", "index": 1, "exit_code": 0 if self.phases["test"] == "passed" else 1}]}

    def write_review(self):
        (self.review / "runtime/report.json").write_text(json.dumps(self.make_report()))
        (self.review / "runtime/run/receipt.json").write_text(json.dumps(self.make_receipt()))
        (self.review / "runtime/run/transcript.jsonl").write_bytes(self.transcript)

    def write_reel(self, omit_failure=False, fake_positive=False):
        d = self.reel
        audit = {}
        for name, ext, data in (
            ("report", "json", json.dumps(self.make_report()).encode()),
            ("receipt", "json", json.dumps(self.make_receipt()).encode()),
            ("transcript", "jsonl", self.transcript),
        ):
            p = f"evidence/{name}.{ext}"
            (d / p).write_bytes(data)
            audit[name] = p
            audit[name + "_sha256"] = sha(data)
        beats = [{"beat_id": "code", "shot": {"remotion": {"props": {"code": self.code}}}}]
        caps = []
        for b, phase, state in [("demo", "run", "passed"), ("observed-failure", "test", "failed")]:
            if omit_failure and state == "failed":
                continue
            media = f"media/{b}.mp4"
            # Deliberately a fixture byte string: the gate validates binding, not playback.
            (d / media).write_bytes(b.encode())
            beats.append({"beat_id": b, "narration_text": b, "shot": {"evidence_media": media}})
            method = "test-output" if phase == "test" else "transcript-replay"
            if fake_positive and state == "passed":
                phase, state, method = "report", "reference", "report-page"
            caps.append({"id": b, "path": media, "sha256": sha(b.encode()), "phase": phase,
                         "outcome": state, "method": method, "beats": [b]})
        beats.append({"beat_id": "verdict"})
        ev = {"schema_version": 2, "teaching_contract": "code-then-result-v1", "audit": audit,
              "captures": caps, "excerpts": [{"beat_id": "code", "path": "count.py", "start_line": 1, "end_line": 1,
                                             "sha256": sha((self.code + "\n").encode()), "text": self.code}],
              "code_result_pairs": [{"code_beat": "code", "result_beat": "demo", "observation": "Printed a count of two.",
                                     "media": {"path": "media/demo.mp4", "sha256": sha(b"demo")}}],
              "verdict": {"beat_id": "verdict", "working": ["run"], "failed": ["test"], "not_run": ["serve"]}}
        (d / "beat_sheet.json").write_text(json.dumps({"beats": beats}))
        (d / "film-evidence.json").write_text(json.dumps(ev))

    def test_mixed_receipt_with_no_setup_command_is_eligible(self):
        self.write_review()
        self.assertEqual(classify(self.review)["failed"], ["test"])

    def test_no_runtime(self):
        self.assertEqual(result(self.review)["status"], "not-eligible")

    def test_corrupt_transcript(self):
        self.write_review()
        (self.review / "runtime/run/transcript.jsonl").write_text("changed")
        self.assertIn("does not match", result(self.review)["reason"])

    def test_instructor_report_is_not_filmable(self):
        self.mode = "instructor"
        self.write_review()
        self.assertIn("student-mode", result(self.review)["reason"])

    def test_different_revision_is_not_filmable(self):
        self.revision = "b" * 40
        self.write_review()
        self.assertIn("revisions", result(self.review)["reason"])

    def test_failed_setup(self):
        self.phases["setup"] = "failed"
        self.write_review()
        self.assertIn("Setup blocked", result(self.review)["reason"])

    def test_all_workload_paths_fail(self):
        self.phases["run"] = "failed"
        self.write_review()
        self.assertIn("No successful", result(self.review)["reason"])

    def test_test_only_is_not_a_live_app_claim(self):
        self.phases.update(run="not_run", test="passed")
        self.write_review()
        self.assertEqual(classify(self.review)["passed"], ["test"])

    def test_mixed_film_passes(self):
        self.write_reel()
        self.assertTrue(check(self.reel, self.project)["project_checked"])

    def test_report_is_not_runtime_capture(self):
        self.write_reel(fake_positive=True)
        with self.assertRaisesRegex(EvidenceError, "No positive runtime capture"):
            check(self.reel, self.project)

    def test_cannot_hide_only_failed_phase(self):
        self.write_reel(omit_failure=True)
        with self.assertRaisesRegex(EvidenceError, "mixed run must show"):
            check(self.reel, self.project)

    def test_source_bytes_must_match(self):
        self.write_reel()
        (self.project / "count.py").write_text("different\n")
        with self.assertRaisesRegex(EvidenceError, "sha256 does not match"):
            check(self.reel, self.project)


if __name__ == "__main__":
    unittest.main()
