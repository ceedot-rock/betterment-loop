# Security notes — betterment-loop

Product: **betterment-loop** (local CLI harness + playbook). Honesty stamp 2026-12-01 (betterment ×33).

## Threats and mitigations

1. **Command injection via config** — `.betterment.json` holds `test_cmd` / `bench_cmd` / `gate_cmds` as argv lists run with `subprocess`.  
   *Mitigation:* treat config as operator-controlled. Never load untrusted JSON from a stranger's clone without reading it. Prefer argv lists over shell strings (this harness never uses `shell=True`).

2. **Secret leakage in journals / reports** — test or gate stdout can contain tokens.  
   *Mitigation:* journal stores only short `test_tail` / gate `tail` lines. Do not commit `.betterment/` (init appends it to `.gitignore`). Review `LOOP_REPORT.md` before sharing.

3. **Supply-chain / PATH confusion** — missing `git` or bench tools used to raise opaque errors.  
   *Mitigation:* `git` missing → clear exit; missing commands → exit 127; timeouts → exit 124. Pin tool versions in the *target* project's own gates.

4. **Prove theater** — claiming a green loop without measurement.  
   *Mitigation:* `baseline` / `pass` / `report` / `seal` leave receipts. `status` lists unhealthy labels. Tests under `tests/` exercise the harness.

## Auth path

**Local CLI only.** No HTTP server, no Bearer, no network auth surface. Push / Fly / Stripe / paid rails stay owner-gated (see PLAYBOOK.md).

## License

Commercial seat required for current-tree production use — SKU
`betterment-loop` ($25/mo). See `LICENSE` / `PRICING.md`.

## Owner

Support / seats: corey@slidphilabs.com / Slid Phi Labs board.
