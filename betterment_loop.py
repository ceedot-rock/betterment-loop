#!/usr/bin/env python3
"""betterment-loop harness: measurable, reversible improvement loops.

Stdlib only. The harness owns the boring, checkable parts of the loop
(baseline, per-pass gates, journal, report, base-vs-head comparison).
An agent (or human) following PLAYBOOK.md owns the changes themselves.

Config (``.betterment.json`` in the target repo)::

    {
      "test_cmd": ["python", "-m", "pytest", "-q"],
      "bench_cmd": ["python", "bench.py"],
      "gate_cmds": [["python", "-m", "ruff", "check"]],
      "base_ref": "a1b2c3d"
    }

Bench contract: the bench command prints ``name value`` lines (one
metric per line, lower is better by default; see PLAYBOOK.md).
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

CONFIG = ".betterment.json"
JOURNAL = ".betterment/journal.json"


def run(cmd: list[str], cwd: Path) -> tuple[int, str]:
    proc = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    return proc.returncode, (proc.stdout or "") + (proc.stderr or "")


def git(args: list[str], cwd: Path, check: bool = True) -> str:
    proc = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True)
    if check and proc.returncode != 0:
        raise SystemExit(f"git {' '.join(args)} failed:\n{proc.stderr.strip()}")
    return proc.stdout.strip()


def load_config(repo: Path) -> dict:
    path = repo / CONFIG
    if not path.exists():
        raise SystemExit(f"no {CONFIG} in {repo} - run `init` first")
    return json.loads(path.read_text(encoding="utf-8"))


def load_journal(repo: Path) -> list[dict]:
    path = repo / JOURNAL
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else []


def save_journal(repo: Path, entries: list[dict]) -> None:
    path = repo / JOURNAL
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(entries, indent=2) + "\n", encoding="utf-8")


def parse_bench(output: str) -> dict[str, float]:
    metrics: dict[str, float] = {}
    for line in output.splitlines():
        parts = line.split()
        if len(parts) >= 2:
            try:
                metrics[parts[0]] = float(parts[1].rstrip(","))
            except ValueError:
                continue
    return metrics


def measure(repo: Path, config: dict, label: str) -> dict:
    """Run tests, gates and bench; return one journal entry."""
    test_code, test_out = run(config["test_cmd"], repo)
    gates = []
    for gate_cmd in config.get("gate_cmds", []):
        code, _ = run(gate_cmd, repo)
        gates.append({"cmd": gate_cmd, "exit": code})
    bench_metrics: dict[str, float] = {}
    if config.get("bench_cmd"):
        _, bench_out = run(config["bench_cmd"], repo)
        bench_metrics = parse_bench(bench_out)
    return {
        "label": label,
        "time": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "sha": git(["rev-parse", "--short", "HEAD"], repo, check=False),
        "tests_pass": test_code == 0,
        "test_tail": test_out.strip().splitlines()[-1:] ,
        "gates": gates,
        "bench": bench_metrics,
    }


def cmd_init(args: argparse.Namespace) -> int:
    target = Path(args.directory).resolve() if args.directory else None
    if args.source.endswith(".git") or args.source.startswith(("http", "git@")):
        target = target or Path.cwd() / Path(args.source).stem
        if not target.exists():
            print(git(["clone", args.source, str(target)], Path.cwd()))
    else:
        target = target or Path(args.source).resolve()
        if not target.exists():
            raise SystemExit(f"source path does not exist: {target}")
    base = git(["rev-parse", "HEAD"], target)
    branch = args.branch
    exists = git(["branch", "--list", branch], target)
    git(["switch", branch] if exists else ["switch", "-c", branch], target)
    config_path = target / CONFIG
    if not config_path.exists():
        config = {
            "test_cmd": ["python", "-m", "pytest", "-q"],
            "bench_cmd": None,
            "gate_cmds": [],
            "base_ref": base,
            "branch": branch,
        }
        config_path.write_text(json.dumps(config, indent=2) + "\n", encoding="utf-8")
    print(f"ready: {target} on {branch} (base {base[:9]})")
    print("next: edit .betterment.json (test/bench/gate commands), then `baseline`")
    return 0


def _repo_arg(args: argparse.Namespace) -> Path:
    return Path(args.repo).resolve()


def cmd_baseline(args: argparse.Namespace) -> int:
    repo = _repo_arg(args)
    entry = measure(repo, load_config(repo), "baseline")
    entries = [e for e in load_journal(repo) if e["label"] != "baseline"]
    entries.insert(0, entry)
    save_journal(repo, entries)
    print(f"baseline @ {entry['sha']}: tests_pass={entry['tests_pass']} "
          f"bench={entry['bench']}")
    return 0 if entry["tests_pass"] else 1


def cmd_pass(args: argparse.Namespace) -> int:
    repo = _repo_arg(args)
    entry = measure(repo, load_config(repo), args.title)
    entries = load_journal(repo)
    entries.append(entry)
    save_journal(repo, entries)
    base = next((e for e in entries if e["label"] == "baseline"), None)
    print(f"pass '{args.title}' @ {entry['sha']}: tests_pass={entry['tests_pass']}")
    if base and base.get("bench") and entry.get("bench"):
        for name, now in entry["bench"].items():
            if name in base["bench"] and now:
                print(f"  {name}: {base['bench'][name]} -> {now} "
                      f"({base['bench'][name] / now:.2f}x)")
    ok = entry["tests_pass"] and all(g["exit"] == 0 for g in entry["gates"])
    print("VERDICT:", "keep" if ok else "REVIEW - failing gate, revert or fix")
    return 0 if ok else 1


def cmd_report(args: argparse.Namespace) -> int:
    repo = _repo_arg(args)
    entries = load_journal(repo)
    if not entries:
        raise SystemExit("journal is empty - run `baseline` first")
    base, last = entries[0], entries[-1]
    lines = [
        "# Betterment loop report",
        "",
        f"Base: `{base['sha']}` ({base['time']}) · "
        f"Head: `{last['sha']}` ({last['time']}) · "
        f"Passes recorded: {len(entries) - 1}",
        "",
        "| metric | baseline | final | ratio (lower is better) |",
        "|---|---|---|---|",
    ]
    for name, now in sorted(last.get("bench", {}).items()):
        before = base.get("bench", {}).get(name)
        ratio = f"{before / now:.2f}x" if before and now else "-"
        lines.append(f"| {name} | {before} | {now} | {ratio} |")
    lines += ["", "## Pass log", ""]
    for e in entries:
        mark = "ok" if e["tests_pass"] else "FAILED"
        lines.append(f"- `{e['sha']}` {e['label']} — tests: {mark}")
    out = repo / "LOOP_REPORT.md"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"wrote {out}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="betterment-loop", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("init", help="clone/open a repo and start a loop branch")
    p.add_argument("source", help="git URL or existing local path")
    p.add_argument("--dir", dest="directory")
    p.add_argument("--branch", default="betterment-loop")
    p.set_defaults(func=cmd_init)

    for name, func, helptext in (
        ("baseline", cmd_baseline, "record baseline tests + bench"),
        ("report", cmd_report, "render LOOP_REPORT.md from the journal"),
    ):
        p = sub.add_parser(name, help=helptext)
        p.add_argument("--repo", default=".")
        p.set_defaults(func=func)

    p = sub.add_parser("pass", help="measure and journal one completed pass")
    p.add_argument("title")
    p.add_argument("--repo", default=".")
    p.set_defaults(func=cmd_pass)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
