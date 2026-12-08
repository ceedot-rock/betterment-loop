# Changelog

## Unreleased

- Added `DESIGN.md`: shared-kernel vNext design covering all 20 loop
  families, safety architecture, schemas, orchestration, migration, and
  implementation acceptance tests. Design only; no harness behavior change.
- Added `PRODUCTIZATION.md`: proposed free internal owner license and paid
  BetterLoop Core, Security, Reliability, Agents, Governance, and All
  bundles. Licensing direction settled: strictly commercial and closed,
  with no open-source/open-core tier for current or future code. Proposal
  only for bundle pricing; current pricing and license unchanged.

## 0.3.1 — 2026-12-03

Meta betterment ×3 on the harness repo itself.

- Dogfood `.betterment.json` (pytest + `scripts/smoke_pricing.py`)
- Seal footer includes harness `__version__`
- Pricing/version consistency smoke + test
- Journal: `BETTERMENT-36.md` (33 + 3)

## 0.3.0 — 2026-12-01

Commercial license flip.

- Governing license: Slid Phi Labs Commercial License (`LICENSE`)
- Seat: SKU `betterment-loop` **$25/mo** · `betterment-loop-year` **$250/yr**
- `LICENSE.COMMERCIAL`, `PRICING.md`, `LICENSE.MIT-HISTORICAL` (0.1.0 / pre-flip 0.2.0 only)
- NOTICE / README / pyproject updated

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
