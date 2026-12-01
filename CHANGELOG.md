# Changelog

## 0.2.0 — 2026-12-01

Meta betterment ×33 on the harness itself.

- Atomic journal writes (tempfile + replace)
- Config validation (`test_cmd` required; typed `bench_cmd` / `gate_cmds` / `higher_is_better`)
- `timeout_sec`, missing-command exit 127, timeout exit 124, clear `git` missing error
- `higher_is_better` metric list + oriented ratios in pass/report
- Track `bench_exit`; baseline/pass require healthy bench when configured
- Gate failure tails in the journal; gate FAIL lines on pass
- New commands: `status`, `seal` (writes `BETTERMENT-N.md`)
- `pass --allow-dirty` (default warns on dirty tree)
- `init` seeds `higher_is_better` / `timeout_sec` and appends `.gitignore` loop artifacts
- Package `.gitignore`, `SECURITY.md`, `NOTICE`, this changelog
- Expanded self-tests; version bump

## 0.1.0 — 2026-11-30

Initial public toolkit: `init` / `baseline` / `pass` / `report`, playbook, bench template, python-semver case study.
