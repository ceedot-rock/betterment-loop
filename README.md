# betterment-loop

Improve any codebase in small, measured, reversible passes — with an
agent doing the typing and receipts for every claim.

The loop in one line: **baseline → (profile → one change → tests +
gates + benchmark → commit or revert) × N → head-to-head report.**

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
```

## What's in the box

| file | purpose |
|---|---|
| `betterment_loop.py` | stdlib-only harness: init / baseline / pass / report |
| `PLAYBOOK.md` | the discipline: ground rules, loop steps, agent kickoff prompt |
| `templates/bench_template.py` | copy-paste micro-benchmark skeleton (`name value` lines) |
| `examples/python-semver.md` | worked case study: 20 passes on python-semver |
| `tests/` | harness self-tests (`python -m pytest` or `unittest`) |

## Bench contract

Your benchmark command prints one metric per line, lower is better:

```text
parse 1.145
compare 0.255
```

The harness parses those lines into the journal
(`.betterment/journal.json` in the target repo) and renders baseline-
vs-final ratios in `LOOP_REPORT.md`. Absolute numbers drift with
machine load; ratios from a same-session head-to-head are the evidence.

## Principles

- One pass, one commit, one-sentence title.
- The existing test suite is the contract; add tests, never bend them.
- Gates (lint/types) are judged as *deltas vs the untouched base*,
  with the project's pinned tool versions.
- A measured regression is reverted and recorded — dead ends are data.
- Nothing is pushed or published until the repo owner says so.

MIT licensed. Case study code keeps its upstream licenses.
