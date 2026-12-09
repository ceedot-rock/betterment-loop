"""Harness self-tests: init/baseline/pass/report/status/seal on a scratch repo."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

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

    def _configure(self, **extra) -> None:
        py = sys.executable
        rc = bl.main(["init", str(self.repo)])
        self.assertEqual(rc, 0)
        cfg_path = self.repo / ".betterment.json"
        cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
        cfg["bench_cmd"] = [py, "bench.py"]
        cfg["test_cmd"] = [py, "-c", "print('ok')"]
        cfg.update(extra)
        cfg_path.write_text(json.dumps(cfg), encoding="utf-8")

    def test_full_loop(self) -> None:
        self._configure()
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

        self.assertEqual(bl.main(["status", "--repo", str(self.repo)]), 0)
        self.assertEqual(
            bl.main(["seal", "-n", "1", "--repo", str(self.repo), "--notes", "ok"]), 0
        )
        seal = (self.repo / "BETTERMENT-1.md").read_text(encoding="utf-8")
        self.assertIn("halve metric", seal)
        self.assertIn("ok", seal)

    def test_failing_gate_marks_pass_unhealthy(self) -> None:
        py = sys.executable
        bl.main(["init", str(self.repo)])
        cfg_path = self.repo / ".betterment.json"
        cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
        cfg["test_cmd"] = [py, "-c", "pass"]
        cfg["bench_cmd"] = None
        cfg_path.write_text(json.dumps(cfg), encoding="utf-8")
        self.assertEqual(bl.main(["baseline", "--repo", str(self.repo)]), 0)
        cfg["test_cmd"] = [py, "-c", "raise SystemExit(3)"]
        cfg_path.write_text(json.dumps(cfg), encoding="utf-8")
        self.assertEqual(
            bl.main(["pass", "broken", "--repo", str(self.repo), "--allow-dirty"]), 1
        )
        entries = bl.load_journal(self.repo)
        self.assertFalse(entries[-1]["counted"])

    def test_init_seeds_gitignore_and_new_keys(self) -> None:
        self._configure()
        cfg = json.loads((self.repo / ".betterment.json").read_text(encoding="utf-8"))
        self.assertIn("higher_is_better", cfg)
        self.assertIn("timeout_sec", cfg)
        gi = (self.repo / ".gitignore").read_text(encoding="utf-8")
        self.assertIn(".betterment/", gi)

    def test_higher_is_better_ratio_in_report(self) -> None:
        py = sys.executable
        self._configure(higher_is_better=["score"])
        (self.repo / "bench.py").write_text(
            "print('score 10')\nprint('latency 4.0')\n", encoding="utf-8"
        )
        _git(self.repo, "add", "-A")
        _git(self.repo, "commit", "-qm", "bench dual metrics")
        self.assertEqual(bl.main(["baseline", "--repo", str(self.repo)]), 0)
        (self.repo / "bench.py").write_text(
            "print('score 20')\nprint('latency 2.0')\n", encoding="utf-8"
        )
        _git(self.repo, "add", "-A")
        _git(self.repo, "commit", "-qm", "improve both")
        self.assertEqual(
            bl.main(["pass", "improve", "--repo", str(self.repo), "--allow-dirty"]), 0
        )
        self.assertEqual(bl.main(["report", "--repo", str(self.repo)]), 0)
        report = (self.repo / "LOOP_REPORT.md").read_text(encoding="utf-8")
        self.assertIn("2.00x", report)
        self.assertIn("higher better", report)
        self.assertIn("lower better", report)


class ParseBench(unittest.TestCase):
    def test_parse_bench_lines(self) -> None:
        out = "== run ==\nparse 1.250\nnope hello\nsort 52.468 us/op\n"
        self.assertEqual(bl.parse_bench(out), {"parse": 1.25, "sort": 52.468})


class RatioAndConfig(unittest.TestCase):
    def test_ratio_directions(self) -> None:
        self.assertEqual(bl.ratio(4.0, 2.0, False), "2.00x")
        self.assertEqual(bl.ratio(10.0, 20.0, True), "2.00x")
        self.assertEqual(bl.ratio(0.0, 1.0, False), "-")

    def test_load_config_requires_test_cmd(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            repo = Path(td)
            (repo / ".betterment.json").write_text("{}", encoding="utf-8")
            with self.assertRaises(SystemExit) as ctx:
                bl.load_config(repo)
            self.assertIn("missing required key", str(ctx.exception))

    def test_load_config_rejects_bad_json(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            repo = Path(td)
            (repo / ".betterment.json").write_text("{nope", encoding="utf-8")
            with self.assertRaises(SystemExit) as ctx:
                bl.load_config(repo)
            self.assertIn("invalid", str(ctx.exception))

    def test_corrupt_journal(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            repo = Path(td)
            jdir = repo / ".betterment"
            jdir.mkdir()
            (jdir / "journal.json").write_text("{bad", encoding="utf-8")
            with self.assertRaises(SystemExit) as ctx:
                bl.load_journal(repo)
            self.assertIn("corrupt journal", str(ctx.exception))

    def test_run_command_not_found(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            code, out = bl.run(["__betterment_missing_cmd_xyz__"], Path(td))
            self.assertEqual(code, 127)
            self.assertIn("command not found", out)


class MetaDogfood(unittest.TestCase):
    def test_package_self_config_exists(self) -> None:
        cfg = json.loads((ROOT / ".betterment.json").read_text(encoding="utf-8"))
        self.assertEqual(cfg.get("name"), "betterment-loop")
        self.assertIn("test_cmd", cfg)
        self.assertTrue(cfg.get("bench_cmd"))

    def test_smoke_pricing_ok(self) -> None:
        code, out = bl.run(
            [sys.executable, str(ROOT / "scripts" / "smoke_pricing.py")], ROOT
        )
        self.assertEqual(code, 0, out)
        self.assertIn("pricing_ok 1", out)

    def test_seal_includes_harness_version(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            repo = Path(td)
            jdir = repo / ".betterment"
            jdir.mkdir()
            (jdir / "journal.json").write_text(
                json.dumps(
                    [
                        {
                            "label": "baseline",
                            "sha": "abc",
                            "tests_pass": True,
                            "time": "t",
                        }
                    ]
                ),
                encoding="utf-8",
            )
            with self.assertRaises(SystemExit):
                bl.main(["seal", "-n", "3", "--repo", str(repo), "--notes", "meta"])
            self.assertEqual(
                bl.main(["seal", "-n", "0", "--repo", str(repo), "--notes", "meta"]),
                0,
            )
            text = (repo / "BETTERMENT-0.md").read_text(encoding="utf-8")
            self.assertIn(f"betterment-loop `{bl.__version__}`", text)
            self.assertIn("meta", text)

    def test_version_constant(self) -> None:
        self.assertEqual(bl.__version__, "0.3.1")

    def test_atomic_save_journal(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            repo = Path(td)
            bl.save_journal(repo, [{"label": "baseline", "tests_pass": True}])
            path = repo / ".betterment" / "journal.json"
            data = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(data[0]["label"], "baseline")
            leftovers = list((repo / ".betterment").glob(".journal.*.tmp"))
            self.assertEqual(leftovers, [])


class TimeoutPath(unittest.TestCase):
    def test_timeout_retains_partial_byte_output(self) -> None:
        cmd = [sys.executable, "-c", "pass"]
        error = subprocess.TimeoutExpired(cmd, 1, output=b"partial", stderr=b" detail")
        with mock.patch("betterment_loop.subprocess.run", side_effect=error):
            self.assertEqual(bl.run(cmd, ROOT, timeout=1), (124, "partial detail\n[timeout]"))

    def test_timeout_returns_124(self) -> None:
        py = sys.executable
        with tempfile.TemporaryDirectory() as td:
            with mock.patch("betterment_loop.subprocess.run") as run:
                run.side_effect = subprocess.TimeoutExpired(cmd="x", timeout=0.01)
                code, out = bl.run([py, "-c", "pass"], Path(td), timeout=0.01)
            self.assertEqual(code, 124)
            self.assertIn("[timeout]", out)


if __name__ == "__main__":
    unittest.main()
