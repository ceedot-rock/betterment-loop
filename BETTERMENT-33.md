# Betterment loop ×33 (meta: harness on itself)

Started: 2026-12-01  
Scope: `C:/Users/ptasz/betterment-loop`  
Prior: public toolkit v0.1.0 (2026-11-30)  
Gates: **no git push, no Fly, no Stripe, no HN** without owner go

## Loop shape

0. Audit (Pass 0)  
1..33. One concrete fix each  
Seal: this file + harness `seal` shape

## Pass 0 — Audit (complete)

- Tests baseline: **3 passed** (`pytest -q`)
- Present: `LICENSE`, `examples/`, `templates/`, `PLAYBOOK.md`, `README.md`, `WORKUP-2026-11-30.md`
- Missing: `SECURITY.md`, `NOTICE`, package `.gitignore`, `CHANGELOG.md`
- Harness gaps: non-atomic journal; no config validation; no `timeout_sec`; no `higher_is_better`; no `status` / `seal`; no dirty-tree warn; opaque missing-cmd / missing-git; bench exit ignored; version 0.1.0
- Memory topic stale vs sealed surfaces (CuNi×7, lab×10, ARN×14) and vs this package path
- Dirty `__pycache__` in worktree

## Backlog (33 passes)

### Harness (1–16)

01. [DONE] [P0] `__version__ = "0.2.0"` + `--version`
02. [DONE] [P0] Atomic `save_journal` (tempfile + `Path.replace`)
03. [DONE] [P0] Config validation: required `test_cmd`, typed lists
04. [DONE] [P0] Clear errors on bad/missing JSON config + corrupt journal
05. [DONE] [P1] `timeout_sec` honored in `run()`
06. [DONE] [P1] Missing command → exit 127 + message
07. [DONE] [P1] Timeout → exit 124 + `[timeout]` marker
08. [DONE] [P1] `git` missing → clear `SystemExit`
09. [DONE] [P1] `higher_is_better` + `ratio()` helper
10. [DONE] [P1] Track `bench_exit`; baseline/pass require healthy bench
11. [DONE] [P1] Gate `tail` in journal; print gate FAIL lines on pass
12. [DONE] [P1] `status` command (journal summary + unhealthy labels)
13. [DONE] [P1] `seal` command → `BETTERMENT-N.md`
14. [DONE] [P1] `pass --allow-dirty`; default dirty-tree WARN
15. [DONE] [P1] `init` seeds `higher_is_better` + `timeout_sec`
16. [DONE] [P1] `init` appends `.betterment/` / `LOOP_REPORT.md` to target `.gitignore`

### Docs / packaging (17–27)

17. [DONE] [P1] `pyproject.toml` → 0.2.0, keywords, classifiers, homepage URL
18. [DONE] [P1] `README.md` — commands table, seal/status, higher_is_better, doc surfaces
19. [DONE] [P1] `PLAYBOOK.md` — doc-first-class rule, seal/status, owner gates, updated kickoff
20. [DONE] [P1] `SECURITY.md` — local CLI honesty; no HTTP auth theater
21. [DONE] [P1] `NOTICE` — MIT + lab working-copy attribution
22. [DONE] [P1] `CHANGELOG.md` — 0.2.0 / 0.1.0
23. [DONE] [P1] Package `.gitignore` (caches, `.betterment/`, reports)
24. [DONE] [P2] `templates/bench_template.py` — higher_is_better note
25. [DONE] [P2] `examples/document-surface.md` — doc-loop shape
26. [DONE] [P2] Memory topic `betterment-loop.md` refreshed
27. [DONE] [P2] This seal file + WORKUP pointer note

### Tests / verify (28–33)

28. [DONE] [P1] E2E covers `status` + `seal`
29. [DONE] [P1] `higher_is_better` oriented ratios in report
30. [DONE] [P1] Config / corrupt-journal / version unit tests
31. [DONE] [P1] Command-not-found + timeout path tests
32. [DONE] [P1] Atomic journal leftover check + init gitignore seeds
33. [DONE] [P0] `pytest -q` green; seal this file

## Journal

- 2026-12-01 Pass 0 audit complete (3 tests green; packaging honesty gaps listed)
- 2026-12-01 Passes 1–33 applied locally to `C:\Users\ptasz\betterment-loop`
- 2026-12-01 **VERIFY:** `python -m pytest -q` → **13 passed** in 6.52s
- 2026-12-01 **SEALED** — no push, no Fly, no Stripe, no HN

## Still open (later)

- Owner may commit + push to `ceedot-rock/betterment-loop` when ready
- Optional: CI workflow for self-tests
- Optional: `pyproject` optional-deps for pytest pin
