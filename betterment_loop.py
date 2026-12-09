#!/usr/bin/env python3
"""betterment-loop harness: measurable, reversible improvement loops.

Stdlib only. The harness owns the boring, checkable parts of the loop
(baseline, per-pass gates, journal, report, seal, status).
An agent (or human) following PLAYBOOK.md owns the changes themselves.

Config (``.betterment.json`` in the target repo)::

    {
      "test_cmd": ["python", "-m", "pytest", "-q"],
      "bench_cmd": ["python", "bench.py"],
      "gate_cmds": [["python", "-m", "ruff", "check"]],
      "base_ref": "a1b2c3d",
      "higher_is_better": [],
      "timeout_sec": null
    }

Bench contract: the bench command prints ``name value`` lines (one
metric per line). Lower is better unless the metric name is listed in
``higher_is_better``. See PLAYBOOK.md.
"""
from __future__ import annotations

import argparse
import contextlib
import hashlib
import json
import locale
import os
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

__version__ = "0.3.1"

CONFIG = ".betterment.json"
JOURNAL = ".betterment/journal.json"
REQUIRED_CONFIG_KEYS = ("test_cmd",)


def run(cmd: list[str], cwd: Path, timeout: float | None = None) -> tuple[int, str]:
    try:
        proc = subprocess.run(
            cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout
        )
    except FileNotFoundError as e:
        return 127, f"command not found: {e.filename or cmd[0]}"
    except subprocess.TimeoutExpired as e:
        parts = (
            part.decode(locale.getpreferredencoding(False), errors="replace")
            if isinstance(part, bytes) else part
            for part in (e.stdout, e.stderr) if part
        )
        return 124, "".join(parts) + "\n[timeout]"
    return proc.returncode, (proc.stdout or "") + (proc.stderr or "")


def git(args: list[str], cwd: Path, check: bool = True) -> str:
    try:
        proc = subprocess.run(
            ["git", *args], cwd=cwd, capture_output=True, text=True
        )
    except FileNotFoundError:
        raise SystemExit("git not found on PATH") from None
    if check and proc.returncode != 0:
        raise SystemExit(f"git {' '.join(args)} failed:\n{proc.stderr.strip()}")
    return proc.stdout.strip()


def load_config(repo: Path) -> dict:
    path = repo / CONFIG
    if not path.exists():
        raise SystemExit(f"no {CONFIG} in {repo} - run `init` first")
    try:
        cfg = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        raise SystemExit(f"invalid {CONFIG}: {e}") from e
    if not isinstance(cfg, dict):
        raise SystemExit(f"{CONFIG} must be a JSON object")
    for key in REQUIRED_CONFIG_KEYS:
        if key not in cfg:
            raise SystemExit(f"{CONFIG} missing required key: {key}")
    if not isinstance(cfg["test_cmd"], list) or not cfg["test_cmd"]:
        raise SystemExit("test_cmd must be a non-empty argv list")
    if cfg.get("bench_cmd") is not None and (
        not isinstance(cfg["bench_cmd"], list) or not cfg["bench_cmd"]
    ):
        raise SystemExit("bench_cmd must be null or a non-empty argv list")
    if not isinstance(cfg.get("gate_cmds", []), list):
        raise SystemExit("gate_cmds must be a list of argv lists")
    if not isinstance(cfg.get("higher_is_better", []), list):
        raise SystemExit("higher_is_better must be a list of metric names")
    return cfg


def load_journal(repo: Path) -> list[dict]:
    path = repo / JOURNAL
    if not path.exists():
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        raise SystemExit(f"corrupt journal {path}: {e}") from e
    if not isinstance(data, list):
        raise SystemExit(f"journal must be a JSON array: {path}")
    return data


_REDACT_RE = re.compile(
    r"(?i)(bearer\s+|token[\"'=:\s]*|api[_-]?key[\"'=:\s]*|secret[\"'=:\s]*|password[\"'=:\s]*)[A-Za-z0-9._\-]{6,}|"
    r"\b(?:ghp|gho|sk|xai)-[A-Za-z0-9._\-]{8,}\b"
)


def _redact(text: str) -> str:
    return _REDACT_RE.sub(lambda m: (m.group(1) or "") + "[REDACTED]", text)


def _accepted(entries: list[dict]) -> list[dict]:
    out, seen = [], set()
    for e in entries:
        if e.get("label") == "baseline" or e.get("counted") is False:
            continue
        if not e.get("tests_pass") or not _gates_ok(e) or not _bench_ok(e):
            continue
        sha = e.get("sha")
        if not sha or sha in seen:
            continue
        seen.add(sha); out.append(e)
    return out


@contextlib.contextmanager
def _journal_lock(repo: Path):
    path = repo / JOURNAL
    path.parent.mkdir(exist_ok=True)
    lock = path.with_suffix(".lock")
    fd = None
    deadline = time.time() + 10
    while fd is None:
        try:
            fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError:
            if time.time() > deadline:
                raise SystemExit(f"journal locked: {lock}")
            time.sleep(0.05)
    try:
        yield
    finally:
        os.close(fd); lock.unlink(missing_ok=True)


def save_journal(repo: Path, entries: list[dict]) -> None:
    path = repo / JOURNAL
    path.parent.mkdir(exist_ok=True)
    prev = ""
    for i, e in enumerate(entries):
        e["seq"] = i; e["prev_hash"] = prev
        canonical = json.dumps({k: v for k, v in e.items() if k != "entry_hash"},
                               sort_keys=True, separators=(",", ":"))
        e["entry_hash"] = hashlib.sha256(canonical.encode()).hexdigest()
        prev = e["entry_hash"]
    payload = json.dumps(entries, indent=2) + "\n"
    # Atomic replace so a crashed pass does not truncate the journal.
    fd, tmp_name = tempfile.mkstemp(
        dir=str(path.parent), prefix=".journal.", suffix=".tmp"
    )
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(payload)
        Path(tmp_name).replace(path)
    except Exception:
        try:
            Path(tmp_name).unlink(missing_ok=True)
        except OSError:
            pass
        raise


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


def ratio(before: float, now: float, higher_is_better: bool) -> str:
    if not before or not now:
        return "-"
    if higher_is_better:
        return f"{now / before:.2f}x"
    return f"{before / now:.2f}x"


def measure(repo: Path, config: dict, label: str) -> dict:
    """Run tests, gates and bench; return one journal entry."""
    timeout = config.get("timeout_sec")
    test_code, test_out = run(config["test_cmd"], repo, timeout=timeout)
    gates = []
    for gate_cmd in config.get("gate_cmds", []):
        code, gout = run(gate_cmd, repo, timeout=timeout)
        gates.append({
            "cmd": gate_cmd,
            "exit": code,
            "tail": [_redact(x) for x in gout.strip().splitlines()[-1:]] if gout.strip() else [],
        })
    bench_metrics: dict[str, float] = {}
    bench_exit = None
    if config.get("bench_cmd"):
        bench_exit, bench_out = run(config["bench_cmd"], repo, timeout=timeout)
        bench_metrics = parse_bench(bench_out)
    lines = [_redact(x) for x in test_out.strip().splitlines()]
    return {
        "label": _redact(label),
        "time": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "sha": git(["rev-parse", "--short", "HEAD"], repo, check=False),
        "tests_pass": test_code == 0,
        "test_exit": test_code,
        "test_tail": lines[-1:] if lines else [],
        "gates": gates,
        "bench": bench_metrics,
        "bench_exit": bench_exit,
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
            "higher_is_better": [],
            "timeout_sec": None,
        }
        config_path.write_text(json.dumps(config, indent=2) + "\n", encoding="utf-8")
    gi = target / ".gitignore"
    ignore_lines = [".betterment/", "LOOP_REPORT.md", "__pycache__/", "*.pyc"]
    existing = gi.read_text(encoding="utf-8") if gi.exists() else ""
    add = [ln for ln in ignore_lines if ln not in existing.splitlines()]
    if add:
        with gi.open("a", encoding="utf-8") as f:
            if existing and not existing.endswith("\n"):
                f.write("\n")
            f.write("\n".join(add) + "\n")
    print(f"ready: {target} on {branch} (base {base[:9]})")
    print("next: edit .betterment.json (test/bench/gate commands), then `baseline`")
    return 0


def _repo_arg(args: argparse.Namespace) -> Path:
    return Path(args.repo).resolve()


def _gates_ok(entry: dict) -> bool:
    return all(g.get("exit", 1) == 0 for g in entry.get("gates", []))


def _bench_ok(entry: dict) -> bool:
    be = entry.get("bench_exit")
    return be is None or be == 0


def cmd_baseline(args: argparse.Namespace) -> int:
    repo = _repo_arg(args)
    existing = load_journal(repo)
    if any(e.get("label") != "baseline" for e in existing):
        raise SystemExit("journal already has passes; refusing to re-baseline")
    entry = measure(repo, load_config(repo), "baseline")
    with _journal_lock(repo):
        save_journal(repo, [entry])
    print(
        f"baseline @ {entry['sha']}: tests_pass={entry['tests_pass']} "
        f"bench={entry['bench']} bench_exit={entry.get('bench_exit')}"
    )
    ok = entry["tests_pass"] and _gates_ok(entry) and _bench_ok(entry)
    return 0 if ok else 1


def cmd_pass(args: argparse.Namespace) -> int:
    repo = _repo_arg(args)
    cfg = load_config(repo)
    prior = load_journal(repo)
    if not any(e.get("label") == "baseline" for e in prior):
        raise SystemExit("no baseline in journal - run `baseline` first")
    dirty = git(["status", "--porcelain"], repo, check=False).strip()
    if dirty and not args.allow_dirty:
        raise SystemExit("working tree dirty; commit the pass change first or pass --allow-dirty (attempts never count)")
    head = git(["rev-parse", "--short", "HEAD"], repo, check=False)
    accepted = _accepted(prior)
    if head and accepted and accepted[-1].get("sha") == head and not args.allow_dirty:
        raise SystemExit("HEAD unchanged since last accepted pass; refusing duplicate pass")
    entry = measure(repo, cfg, args.title)
    healthy = entry["tests_pass"] and _gates_ok(entry) and _bench_ok(entry)
    entry["counted"] = bool(healthy and not dirty)
    with _journal_lock(repo):
        entries = load_journal(repo); entries.append(entry); save_journal(repo, entries)
    base = next((e for e in entries if e["label"] == "baseline"), None)
    print(f"pass '{args.title}' @ {entry['sha']}: tests_pass={entry['tests_pass']}")
    hib = set(cfg.get("higher_is_better") or [])
    if base and base.get("bench") and entry.get("bench"):
        for name, now in entry["bench"].items():
            if name in base["bench"] and now:
                print(
                    f"  {name}: {base['bench'][name]} -> {now} "
                    f"({ratio(base['bench'][name], now, name in hib)})"
                )
    for g in entry["gates"]:
        if g["exit"] != 0:
            print(f"  gate FAIL exit={g['exit']} cmd={g['cmd']}")
    if entry.get("bench_exit") not in (None, 0):
        print(f"  bench FAIL exit={entry['bench_exit']}")
    ok = entry["tests_pass"] and _gates_ok(entry) and _bench_ok(entry)
    print("VERDICT:", "keep" if ok else "REVIEW - failing gate, revert or fix")
    return 0 if ok else 1


def cmd_report(args: argparse.Namespace) -> int:
    repo = _repo_arg(args)
    cfg = load_config(repo) if (repo / CONFIG).exists() else {}
    hib = set(cfg.get("higher_is_better") or [])
    entries = load_journal(repo)
    if not entries:
        raise SystemExit("journal is empty - run `baseline` first")
    base = next((e for e in entries if e.get("label") == "baseline"), None)
    if base is None:
        raise SystemExit("journal has no baseline entry")
    last = entries[-1]
    lines = [
        "# Betterment loop report",
        "",
        f"Base: `{base['sha']}` ({base['time']}) · "
        f"Head: `{last['sha']}` ({last['time']}) · "
        f"Accepted passes: {len(_accepted(entries))} (attempts excluded)",
        "",
        "| metric | baseline | final | ratio |",
        "|---|---|---|---|",
    ]
    for name, now in sorted(last.get("bench", {}).items()):
        before = base.get("bench", {}).get(name)
        direction = "higher better" if name in hib else "lower better"
        r = ratio(before, now, name in hib) if before is not None else "-"
        lines.append(f"| {name} ({direction}) | {before} | {now} | {r} |")
    lines += ["", "## Pass log", ""]
    for e in entries:
        mark = "ok" if e.get("tests_pass") else "FAILED"
        gate_bad = [g for g in e.get("gates", []) if g.get("exit")]
        extra = ""
        if gate_bad:
            extra += f"; gates_fail={len(gate_bad)}"
        if e.get("bench_exit") not in (None, 0):
            extra += f"; bench_exit={e.get('bench_exit')}"
        lines.append(f"- `{e['sha']}` {e['label']} — tests: {mark}{extra}")
    out = repo / "LOOP_REPORT.md"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"wrote {out}")
    return 0


def cmd_status(args: argparse.Namespace) -> int:
    repo = _repo_arg(args)
    entries = load_journal(repo)
    print(f"repo: {repo}")
    print(f"config: {(repo / CONFIG).exists()}")
    print(f"journal_entries: {len(entries)}")
    if not entries:
        return 0
    base = next((e for e in entries if e["label"] == "baseline"), entries[0])
    last = entries[-1]
    print(f"baseline: {base.get('sha')} tests_pass={base.get('tests_pass')}")
    print(
        f"latest: {last.get('label')} @ {last.get('sha')} "
        f"tests_pass={last.get('tests_pass')}"
    )
    fails = [
        e["label"]
        for e in entries
        if not e.get("tests_pass") or not _gates_ok(e) or not _bench_ok(e)
    ]
    print(f"unhealthy_labels: {fails or 'none'}")
    return 0


def cmd_seal(args: argparse.Namespace) -> int:
    """Write BETTERMENT-N.md from the journal (document seal)."""
    repo = _repo_arg(args)
    entries = load_journal(repo)
    if not any(e.get("label") == "baseline" for e in entries):
        raise SystemExit("journal has no baseline entry - refusing to seal")
    accepted = _accepted(entries)
    cfg = load_config(repo) if (repo / CONFIG).exists() else {}
    offset = int(cfg.get("seal_offset") or 0)
    expected = len(accepted) + offset
    if args.n is not None and args.n != expected:
        raise SystemExit(f"seal number {args.n} != accepted passes {len(accepted)} + offset {offset}")
    n = expected
    path = repo / f"BETTERMENT-{n}.md"
    if path.exists():
        raise SystemExit(f"seal already exists: {path}")
    lines = [
        f"# Betterment loop ×{n}",
        "",
        f"Sealed: {time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}",
        f"Harness: betterment-loop `{__version__}`",
        f"Repo: `{repo}`",
        "Gates: no push / Fly / Stripe / paid rails unless the owner said so.",
        "",
        "## Journal",
        "",
    ]
    for i, e in enumerate(entries):
        mark = "ok" if e.get("tests_pass") else "FAILED"
        lines.append(
            f"{i}. `{e.get('sha')}` **{e.get('label')}** — tests {mark} "
            f"— {e.get('time')}"
        )
    lines += ["", "## Notes", "", args.notes or "(none)", ""]
    path.write_text("\n".join(lines), encoding="utf-8")
    print(f"wrote {path}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="betterment-loop",
        description=__doc__,
    )
    parser.add_argument(
        "--version", action="version", version=f"betterment-loop {__version__}"
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("init", help="clone/open a repo and start a loop branch")
    p.add_argument("source", help="git URL or existing local path")
    p.add_argument("--dir", dest="directory")
    p.add_argument("--branch", default="betterment-loop")
    p.set_defaults(func=cmd_init)

    for name, func, helptext in (
        ("baseline", cmd_baseline, "record baseline tests + bench"),
        ("report", cmd_report, "render LOOP_REPORT.md from the journal"),
        ("status", cmd_status, "print journal summary"),
    ):
        p = sub.add_parser(name, help=helptext)
        p.add_argument("--repo", default=".")
        p.set_defaults(func=func)

    p = sub.add_parser("pass", help="measure and journal one completed pass")
    p.add_argument("title")
    p.add_argument("--repo", default=".")
    p.add_argument(
        "--allow-dirty",
        action="store_true",
        help="measure even if git status is dirty",
    )
    p.set_defaults(func=cmd_pass)

    p = sub.add_parser("seal", help="write BETTERMENT-N.md from the journal")
    p.add_argument("--repo", default=".")
    p.add_argument("-n", type=int, default=None, help="N in BETTERMENT-N.md")
    p.add_argument("--notes", default="")
    p.set_defaults(func=cmd_seal)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
