"""Harness self-tests: init/baseline/pass/report on a scratch repo."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import betterment_loop as bl  # noqa: E402


def _git(cwd: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True)


class HarnessEndToEnd(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self.tmp.name) / "sample"
        self.repo.mkdir()
        _git(self.repo, "init", "-q", "-b", "main")
        _git(self.repo, "config", "user.name", "test")
        _git(self.repo, "config", "user.email", "test@example.invalid")
        (self.repo / "bench.py").write_text("print('metric 4.0')\n", encoding="utf-8")
        (self.repo / "app.py").write_text("x = 1\n", encoding="utf-8")
        _git(self.repo, "add", "-A")
        _git(self.repo, "commit", "-qm", "initial")

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_full_loop(self) -> None:
        py = sys.executable
        rc = bl.main(["init", str(self.repo)])
        cfg_path = self.repo / ".betterment.json"
        cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
        cfg["bench_cmd"] = [py, "bench.py"]
        cfg["test_cmd"] = [py, "-c", "print('ok')"]
        cfg_path.write_text(json.dumps(cfg), encoding="utf-8")
        self.assertEqual(rc, 0)

        self.assertEqual(bl.main(["baseline", "--repo", str(self.repo)]), 0)

        (self.repo / "bench.py").write_text("print('metric 2.0')\n", encoding="utf-8")
        (self.repo / "app.py").write_text("x = 2\n", encoding="utf-8")
        _git(self.repo, "add", "-A")
        _git(self.repo, "commit", "-qm", "pass 1: halve metric")
        self.assertEqual(
            bl.main(["pass", "halve metric", "--repo", str(self.repo)]), 0
        )

        self.assertEqual(bl.main(["report", "--repo", str(self.repo)]), 0)
        report = (self.repo / "LOOP_REPORT.md").read_text(encoding="utf-8")
        self.assertIn("2.00x", report)
        journal = json.loads(
            (self.repo / ".betterment/journal.json").read_text(encoding="utf-8")
        )
        self.assertEqual([e["label"] for e in journal], ["baseline", "halve metric"])

    def test_failing_gate_marks_pass_unhealthy(self) -> None:
        py = sys.executable
        bl.main(["init", str(self.repo)])
        cfg_path = self.repo / ".betterment.json"
        cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
        cfg["test_cmd"] = [py, "-c", "raise SystemExit(3)"]
        cfg["bench_cmd"] = None
        cfg_path.write_text(json.dumps(cfg), encoding="utf-8")
        self.assertEqual(bl.main(["pass", "broken", "--repo", str(self.repo)]), 1)


class ParseBench(unittest.TestCase):
    def test_parse_bench_lines(self) -> None:
        out = "== run ==\nparse 1.250\nnope hello\nsort 52.468 us/op\n"
        self.assertEqual(bl.parse_bench(out), {"parse": 1.25, "sort": 52.468})


if __name__ == "__main__":
    unittest.main()
