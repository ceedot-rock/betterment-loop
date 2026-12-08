# betterment-loop

Improve any codebase **or document** in small, measured, reversible
passes — with an agent doing the typing and receipts for every claim.

The loop in one line: **baseline → (profile → one change → tests +
gates + benchmark → commit or revert) × N → report → seal.**

## Quickstart

```console
git clone https://github.com/ceedot-rock/betterment-loop
cd betterment-loop
python betterment_loop.py init https://github.com/<owner>/<repo>.git
# edit <repo>/.betterment.json  (test_cmd, bench_cmd, gate_cmds)
python betterment_loop.py baseline --repo <repo>
```

Then hand your coding agent the kickoff prompt at the end of
[PLAYBOOK.md](PLAYBOOK.md), or run the passes yourself:

```console
# ...make one focused change + its regression tests...
python betterment_loop.py pass "hoist dispatch table" --repo <repo>
git -C <repo> add <files> && git -C <repo> commit -m "pass 1/N: hoist dispatch table"
# ...repeat...
python betterment_loop.py report --repo <repo>
python betterment_loop.py status --repo <repo>
python betterment_loop.py seal -n N --repo <repo> --notes "summary"
```

## Commands

| command | purpose |
|---|---|
| `init` | clone/open repo, create loop branch, seed `.betterment.json` |
| `baseline` | measure tests + gates + bench; journal as `baseline` |
| `pass "<title>"` | measure one completed pass; warn if tree dirty |
| `report` | write `LOOP_REPORT.md` (oriented ratios) |
| `status` | journal summary + unhealthy labels |
| `seal` | write `BETTERMENT-N.md` from the journal |

## What's in the box

| file | purpose |
|---|---|
| `betterment_loop.py` | stdlib-only harness (v0.2.0) |
| `PLAYBOOK.md` | discipline: ground rules, loop steps, agent kickoff |
| `DESIGN.md` | vNext design: shared kernel, all 20 loop families, migration |
| `PRODUCTIZATION.md` | proposed internal owner license and paid loop bundles |
| `templates/bench_template.py` | micro-benchmark skeleton (`name value` lines) |
| `examples/` | worked case studies |
| `SECURITY.md` / `NOTICE` / `CHANGELOG.md` | honesty + attribution |
| `tests/` | harness self-tests (`python -m pytest`) |

## Bench contract

Your benchmark command prints one metric per line. **Lower is better**
unless the metric name is listed in `.betterment.json` →
`higher_is_better`:

```text
parse 1.145
compare 0.255
throughput 1200
```

```json
{ "higher_is_better": ["throughput"] }
```

The harness journals metrics in `.betterment/journal.json` and renders
baseline-vs-final ratios in `LOOP_REPORT.md`. Absolute numbers drift
with machine load; same-session ratios are the evidence.

Optional `timeout_sec` aborts hung test/gate/bench commands (exit 124).

## Principles

- One pass, one commit, one-sentence title.
- The existing test suite is the contract; add tests, never bend them.
- Gates (lint/types) are judged as *deltas vs the untouched base*,
  with the project's pinned tool versions.
- A measured regression is reverted and recorded — dead ends are data.
- Documents can be the full work surface (audit → fix → `BETTERMENT-N.md`).
- Nothing is pushed or published until the repo owner says so.

## License and pricing

**Commercial seat:** SKU `betterment-loop` — **$25/month** · SKU `betterment-loop-year` — **$250/year**.
See [PRICING.md](PRICING.md), [LICENSE](LICENSE), and
[LICENSE.COMMERCIAL](LICENSE.COMMERCIAL). Contact: corey@slidphilabs.com.

Historical MIT applies only to published 0.1.0 / pre-flip 0.2.0 commits
([LICENSE.MIT-HISTORICAL](LICENSE.MIT-HISTORICAL)). Case-study code
(python-semver and peers) keeps its upstream licenses.
