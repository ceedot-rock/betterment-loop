# The betterment loop — playbook

A repeatable way to improve an existing codebase in small, measured,
reversible steps. It is written for a coding agent (any vendor) with a
human reviewing the result, but a human can run it unaided too. The
[`betterment_loop.py`](betterment_loop.py) harness handles baselines,
per-pass gates, the journal, and the final report; this playbook is
the discipline around it.

## Ground rules

1. **One pass, one commit.** Each pass changes one hot path or one
   contract. If it cannot be described in one sentence, split it.
2. **Measure or revert.** Every pass ends with: full test suite,
   project gates (lint/types with the *project's pinned* tool versions),
   and the benchmark — recorded via `betterment_loop.py pass "<title>"`.
   A pass that regresses the metric it targeted, or breaks a gate, is
   fixed in place once, then reverted if still red. Honest dead ends
   stay visible in history; they are information, not shame.
3. **Baseline first, head-to-head last.** Record the unmodified code
   (`baseline`) before pass 1. At the end, re-run the same benchmark in
   a clean worktree of the base ref. Ratios are the stable currency;
   absolute numbers move with machine load.
4. **The test suite is the contract.** Existing tests describe what
   callers rely on (error types, message text, error *precedence*,
   subclass hooks, boundary sizes). When a new optimization disagrees
   with a test, the optimization is wrong until proven otherwise.
   Never edit a test to fit your change. *Add* tests for every new
   branch you introduce; keep coverage where you found it.
5. **Gate deltas, not gate absolutes.** Lint/type tools age. Compare
   findings against the untouched base ref with the same tool version;
   your job is *no new findings*, not fixing the project's backlog.
6. **Fast paths must prove their preconditions.** Skip validation only
   when the inputs are provably inside the validated envelope (types,
   ranges, lengths). Everything else falls through to the original,
   exact code path. Subclasses with custom hooks (`__init__`, `parse`,
   `__setattr__`…) must keep working — detect overrides and defer.
7. **Probe before you polish.** Before optimizing, write throwaway
   probes (outside the repo) for edge behavior the suite may miss:
   pickle/copy, identity vs equality, boundary sizes, weird operand
   types. Real bugs found this way outrank micro-optimizations.
8. **Stop at the agreed boundary.** Local branch + report by default.
   Pushing, forking, or opening PRs happens only when the owner says so.

## The loop

### 0. Choose and scope (owner decision)

Pick a codebase that is small enough to hold in your head, has fast
tests, and has observable hot paths. Agree explicitly: how many
passes, what "better" means (speed? import time? correctness? all
three, weighted), and where results land. Write these three answers
down before cloning anything.

### 1. Set up

```console
python betterment_loop.py init <git-url-or-path>
# edit .betterment.json: real test_cmd / bench_cmd / gate_cmds
python betterment_loop.py baseline --repo <dir>
```

Read the code you intend to touch *and* its tests before profiling.
Inventory the project's own verification: Makefile/tox/CI config,
pinned linter and type-checker versions, coverage settings.

### 2. Write the benchmark first

One small script, best-of-N repeats, printing `name value` lines
(lower is better). Cover each public hot path once. Keep it in the
repo root (force-add if `.gitignore` swallows it) — future passes
are meaningless without the same ruler. Template:
[`templates/bench_template.py`](templates/bench_template.py).

### 3. Profile, pick one target

`cProfile` (or your stack's equivalent) on a representative workload.
Optimize only what the profile indicts. Typical winning moves, in
rough order of safety:

- hoist per-call work that depends only on decoration/class-definition
  time (messages, type tuples, dispatch tables, regex compiles);
- skip re-validation of internally-produced, already-valid values
  (internal constructors), with a guarded fallback to full validation;
- avoid allocations on comparison paths (tuples, dicts, key lists) —
  compare lazily until the first difference;
- cache pure results on immutable objects (`hash`, `str`), and say
  out loud what that assumes;
- replace regex with plain string ops *only after measuring* — a C
  regex usually beats a Python char loop;
- defer heavy imports (`argparse`, CLIs) behind lazy attributes.

### 4. Make the pass

Smallest edit that could move the target metric, plus regression tests
proving the public contract is unchanged (values, exceptions, error
ordering, subclass behavior, boundary values). Then:

```console
python betterment_loop.py pass "cache comparator type tuples" --repo <dir>
git add <touched files by name> && git commit -m "pass N/M: <title>"
```

Commit only if the harness says `keep`. If it says REVIEW, fix the
cause (never the test) or revert the pass and record why in your
notes for the report.

### 5. Every few passes, change altitude

- Run an edge-case probe batch (rule 7) and spend a pass on any real
  bug it finds — correctness beats speed.
- Spend a pass on tests/invariants (total ordering, hash↔equality,
  roundtrips) to protect later passes.
- Spend a pass on developer-facing debt the loop exposed (import
  time, copy/pickle protocol completeness, batch APIs) — but keep
  new public API out of an upstream-bound branch unless separately
  agreed.

### 6. Close out

```console
git worktree add ../<repo>-base <base_ref>   # pristine upstream
# run the same bench in both worktrees
python betterment_loop.py report --repo <dir>
```

Write the final report next to the generated one: per-pass summary,
head-to-head table, compatibility notes and risks, the dead ends with
their measurements, and exact reproduction commands. If proposing
upstream: trim to library changes + tests + changelog entry (drop
bench scripts, reports, and loop branding), keep logical commits,
and expect to be asked to split further.

## Kickoff prompt (for an agent)

Paste this into any coding agent, filling the brackets:

> Run a betterment loop on [repo URL/path] for [N] passes, following
> PLAYBOOK.md in this repo exactly: baseline first, one measured pass
> per commit, project-pinned gates compared against the untouched
> base, revert measured regressions, journal every pass with
> `betterment_loop.py pass`, and finish with a head-to-head report.
> "Better" means, in order: [correctness / speed / import time / …].
> Stop at a local branch + report; do not push until I say so.

## Case study

[`examples/python-semver.md`](examples/python-semver.md) walks through
a real 20-pass run (python-semver): 3–8× hot-path speedups, one pickle
bug fixed, two measured dead ends reverted, now upstream as
[python-semver/python-semver#528](https://github.com/python-semver/python-semver/pull/528).
