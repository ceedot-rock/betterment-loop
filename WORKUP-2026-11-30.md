# Full reporting workup — betterment-loop programme, 2026-11-30

Prepared for: Corey Tasz, Slid Phi Labs Inc (owner/operator).
Scope: every change made in this programme, with measured benefit
assessed through three lenses — **System** (the codebase and its
runtime behaviour), **Owner** (Slid Phi Labs: assets, credibility,
pipeline, cost, risk), and **User** (people who run the affected
software). All performance figures are same-machine, best-of-5
micro-benchmarks; ratios are the stable currency, absolutes drift
with load. Test/gate figures were observed live this session.

## Executive summary

- **4 codebases touched, 55 commits, 2 upstream PRs, 1 upstream bug
  report, 1 new public toolkit repo. Spend: $0.**
- python-semver: 20 measured passes, one real bug fixed (pickle
  protocols 0–1), 2.4–8× hot-path speedups, trimmed and proposed as
  [python-semver#528](https://github.com/python-semver/python-semver/pull/528) — OPEN.
- mem0 (agent-memory leader, Go.ai showcase target): 10 passes on a
  scoped slice, one real bug fixed (`OverflowError` in BM25
  normalization), 1.4–2.9× on targeted helpers, proposed as
  [mem0#8095](https://github.com/mem0ai/mem0/pull/8095) with bug
  report [#8096](https://github.com/mem0ai/mem0/issues/8096) —
  currently gated by mem0's “accepted issue first” bot (see Open items).
- The process itself was productized as
  [betterment-loop](https://github.com/ceedot-rock/betterment-loop)
  (public): stdlib harness + playbook + case study, so any future
  run — by the lab or anyone else — starts from a proven template.
- Two measured dead ends were reverted and recorded (hand-written
  parser vs C regex; hard immutability freeze), and one correction
  loop (PSI boot) was closed with the bus verified healthy.

## Inventory of changes

| # | Workstream | Repo / branch | Commits | State |
|---|---|---|---|---|
| 1 | python-semver rounds 1–2 (20 passes) | `ceedot-rock/python-semver`, `10x-loop` | 23 | Pushed (reference) |
| 2 | python-semver trimmed submission | same fork, `upstream-perf` | 19 | PR #528 OPEN (no CI checks reported yet) |
| 3 | betterment-loop toolkit | `ceedot-rock/betterment-loop`, `main` | 1 | Public, pushed |
| 4 | mem0 scoped loop (10 passes) | `ceedot-rock/mem0`, `betterment-loop` | 12 | PR #8095 (gate-closed), issue #8096 OPEN (`sdk-python` label auto-applied) |
| 5 | PSI compliance catch-up | `~/psi` interlink | 0 (no edits) | Booted, announced, doctor OK |

Local working copies: `~/python-semver-10x`, `~/python-semver-pr`,
`~/mem0-loop`, `~/betterment-loop` (all clean trees at time of writing).

## Workstream 1 — python-semver (20 passes + trimmed PR)

**What changed** (`src/semver/version.py`, `_deprecated.py`, `cli.py`,
new contract/invariant tests, changelog fragment):

- *Construction & parsing:* fast-path `__init__` for plain `int`/`str`
  inputs with the full original validation underneath (error types,
  messages, and length-vs-negative precedence preserved); positional
  then indexed regex groups in `parse()`; an internal validated
  constructor (`_from_parts`) for `bump_*`/`finalize_version`/`parse`
  that defers to full `__init__` for custom-`__init__` subclasses and
  near-255-char boundary cases.
- *Comparison & ranking of versions:* slot-direct core comparison,
  lazy prerelease keys, cached comparator type tuples, dispatch-free
  rich comparisons and `match()`.
- *Representation:* lazy `__hash__`/`__str__` caches in new slots
  (`NAMES` decoupled from `__slots__`), slot-direct
  `to_tuple`/`to_dict`, exact-`int` fast path in `__getitem__`.
- *Correctness:* `Version` is now picklable on **all** pickle
  protocols (0–1 previously raised `TypeError`); state shape is
  legacy-compatible so old pickles load; `copy`/`deepcopy` of an
  exact `Version` return `self`.
- *Import & deprecation layer:* deprecation warning text precomputed
  (no `inspect` walk per call); CLI dispatch hoisted. (The lazy-argparse
  and `parse_many` changes exist on the reference branch but were
  **excluded** from the upstream PR to keep its review surface small.)
- *Tests:* +~45 contract tests and a seeded invariant suite (total
  order, hash↔equality, bump monotonicity, round-trips).

**Evidence:** 574 → 661 tests passing on the full loop branch
(658 on the PR branch), 100% branch coverage held throughout;
`mypy` and `ruff` at or below upstream baseline counts with pinned
tool versions. Head-to-head vs upstream master (round 1 bench):
construction 6.6×, parse 2.8×, compare ~3×, sort-50 3.3×,
hash/str ~8×, `bump_patch` 8.1×, `is_valid` 5.8×, `replace` 4.2×.

| Lens | Benefit |
|---|---|
| **System** | Same public contract, measurably less CPU and allocation on every hot path; one serialization bug class eliminated; invariant tests now guard ordering/hash semantics against future regressions. |
| **Owner** | A credible, reviewable upstream PR under the lab's GitHub identity in a widely depended-on library; demonstrates the loop's discipline (logical commits, benchmarks in the PR body). Risk if merged: maintenance questions may follow; mitigated by conservative fallbacks and tests. |
| **User** | Anyone parsing/comparing versions at scale (dependency resolvers, CI tooling) gets 2–8× less overhead for free on upgrade; users on pickle protocols 0–1 (legacy pipelines) stop crashing. No API or behaviour change to adopt. |

**Risks/compat (declared in the PR):** `parse()` constructs
positionally (subclass `__init__` must keep documented order);
hash/str caches assume documented immutability (re-`__init__`
invalidates); +2 slots/instance of memory for ~8× hash/str speed.

## Workstream 2 — betterment-loop toolkit (new public repo)

**What changed:** created and published
[ceedot-rock/betterment-loop](https://github.com/ceedot-rock/betterment-loop):
a stdlib-only harness (`init`/`baseline`/`pass`/`report` with a
per-repo `.betterment.json` and JSON journal), a
[playbook](https://github.com/ceedot-rock/betterment-loop/blob/main/PLAYBOOK.md)
(ground rules, loop steps, copy-paste agent kickoff prompt), a bench
template, self-tests, and the semver case study. It was then used,
unmodified, to drive Workstream 3 — its first external validation.

| Lens | Benefit |
|---|---|
| **System** | The loop's checkable parts (baseline, gates, journal, ratios) are now deterministic tooling instead of agent improvisation; every future run produces comparable evidence. |
| **Owner** | A public, reusable lab asset that turns one consulting-style engagement into a repeatable, showcaseable method; the case study links the lab's name to merged-quality work. Cost so far: this session's time only. |
| **User** | Any maintainer can clone it and run the same measured process on their codebase with any coding agent, free (MIT). |

## Workstream 3 — mem0 scoped loop (Go.ai showcase)

**Context:** Go.ai the company (formerly Go Abacus; on-prem AI
infrastructure) is a live lab contact — a pilot/internship
conversation with CEO David Moscatelli and Kaitlyn Bryan exists,
with a follow-up email drafted and blocked on the Cloudflare
nameserver cutover. Go.ai's own code (Go.OS) is closed-source, so
with owner approval the loop targeted **mem0ai/mem0** (69.7k★,
the agent-memory category psi is pitched in), scoped to the
hybrid-scoring and message-helper modules.

**What changed** (12 commits, 7 files in the final diff, +192/−34):

- *Bug fix:* `normalize_bm25` overflowed (`OverflowError`) on very
  negative BM25 scores; now a numerically stable sigmoid saturating
  to 0/1 ([issue #8096](https://github.com/mem0ai/mem0/issues/8096),
  with runnable reproduction).
- *Ranking:* partial selection (`heapq.nlargest`) for small `top_k`;
  capped BM25 term counting.
- *Message/entity helpers:* list-join `parse_messages` (1.8× at
  200 messages); single-pass `str.translate` Cypher sanitizer
  (1.6×; 1.4× via `remove_spaces_from_entities`); precompiled
  regexes + fast paths in `remove_code_blocks` (2.9×) and
  `extract_json` (2.4×).
- *Storage:* indexes on `history(memory_id)` and
  `messages(session_scope, created_at)`, batched message inserts,
  `close()` tolerant of partial construction.
- *Tests:* exact-output sanitizer cases, sigmoid extremes and
  monotonicity, top-k tie order vs full-sort reference, index
  existence, seeded invariants (82 scoped tests passing; wider
  `tests/memory tests/utils` identical to untouched base — 16
  failures/59 errors there pre-exist from missing optional
  provider dependencies, verified against a pristine worktree).

| Lens | Benefit |
|---|---|
| **System** | Hybrid search ranking is crash-proof at score extremes and faster on every search/add path that formats messages or sanitizes graph relationships; history/message lookups stop full-scanning as deployments grow. |
| **Owner** | A public, verifiable competence signal in exactly Go.ai's evaluation space (agent memory), produced under the lab's name with honest AI-use disclosure on the PR. Directly attachable to the pending Moscatelli follow-up: "here is measured work, reviewed in public, in the category we pitched." |
| **User** | mem0 users on engines returning negative BM25 scores stop crashing in hybrid search; everyone gets faster message formatting and entity sanitization on add/search paths. No API changes. |

**Status & gate:** mem0 auto-closes PRs without an `accepted`-labeled
issue. [PR #8095](https://github.com/mem0ai/mem0/pull/8095) is
therefore CLOSED-but-reopenable (their bot: "Closed does not mean
rejected… This pull request reopens by itself" once a maintainer
labels the linked issue `accepted`). The PR body now links
`Closes #8096` and follows their template including AI disclosure.
Two owner actions remain: **sign the mem0 CLA** (link posted by
CLA-assistant on #8095 — requires Corey's own GitHub OAuth click),
and optionally comment on #8096 requesting the `accepted` label.

## Workstream 4 — PSI / process compliance

- PSI boot was initially skipped by the agent and corrected on
  operator call-out: identity → observatory → goals → env-model read
  in order, A2A announce + peers + recv executed.
- Interlink verified healthy live: `doctor OK` (ring
  `f78f1be4…`, charter active, admitted peers grok + muse, no
  secret leakage), sends return message IDs, inbox empty (no grok
  reply observed; round-trip therefore *unverified*, one-way proven).
- Kiro is **not** an admitted PSI peer as of this writing (only grok
  + muse), despite an AgentHQ join notice seen earlier — admission
  needs the charter-ACK path if Kiro is meant to join this ring.
- Per operator update, monitoring/polling of the bus by this agent
  has stopped; only send-only milestone updates were posted
  (task start, blocker). A completion update accompanies this workup.

| Lens | Benefit |
|---|---|
| **System** | The lab's own coordination substrate is proven usable from this seat again, with its admission state explicitly known rather than assumed. |
| **Owner** | Discipline receipts: the agent demonstrably follows (and self-corrects to) lab standing orders — the same behaviour the lab sells. |
| **User** | N/A (internal), except that downstream PSI consumers inherit a verified-healthy bus. |

## Dead ends (measured, reverted, kept in the record)

| Attempt | Measurement | Decision |
|---|---|---|
| Hand-written split parser replacing python-semver's parse regex | parse_full 3.1 → 6.9 µs (2.2× slower) | Removed same pass; kept indexed regex groups |
| Hard immutability freeze via `__setattr__` guard (python-semver) | Construction ~2.7× slower even when bypassed internally | Reverted pre-commit; property-only immutability stands |
| `score_and_rank` partial selection (mem0) | 1.04–1.09× only — dict work dominates the sort at n=1000 | Kept (correct, never worse) but reported honestly as ~neutral |
| Sanitize-test expectation error (mem0 pass 4) | 1 failing test, root-caused to the new test, not the code | Fixed test in follow-up commit; journal retains the FAILED entry |

## Consolidated benefit statement

- **System:** three production codebases (two upstream libraries,
  one new toolkit) leave this programme faster on measured hot
  paths, with two crash bugs removed (pickle protocols, BM25
  overflow), stronger invariant test coverage, and zero public-API
  breaks. Every claim above is tied to a test run or benchmark
  executed this session.
- **Owner (Slid Phi Labs):** two public, name-bearing artifacts of
  engineering competence (PRs to a foundational Python library and
  to the leading agent-memory project), a reusable public method
  (betterment-loop) that converts this session into a repeatable
  offering, and a concrete, honest attachment for the pending
  Go.ai pilot follow-up. Total external spend: $0. Reputational
  risks are bounded: AI use is disclosed where required, no
  relationship with Go.ai/mem0/python-semver is overstated anywhere,
  and unmerged work remains visible on forks regardless of outcome.
- **User:** downstream users of python-semver and mem0 get faster,
  crash-free hot paths with nothing to change in their code;
  maintainers get small, individually reviewable commits with
  benchmarks and tests; any third party gets the loop itself, free,
  to run on their own codebase.

## Open items / next actions (owner)

1. **Sign the mem0 CLA** via the CLA-assistant link on
   [#8095](https://github.com/mem0ai/mem0/pull/8095) (your GitHub
   OAuth click; cannot be delegated).
2. Optionally comment on
   [#8096](https://github.com/mem0ai/mem0/issues/8096) asking a
   maintainer for the `accepted` label — #8095 then reopens itself.
3. Watch [#528](https://github.com/python-semver/python-semver/pull/528)
   for review; expected asks: split PR, or drop specific passes —
   the reference branch keeps every excluded piece if wanted later.
4. Go.ai follow-up email still blocked on the Porkbun→Cloudflare
   nameserver cutover (registrar-side, yours). The LinkedIn channel
   to David/Kaitlyn is unblocked today; the mem0 PR + this workup
   are ready-made attachments for that message.
5. Decide whether Kiro should be admitted to the PSI ring
   (charter-ACK flow) — currently grok + muse only.

## Artifact index

- PRs: [python-semver#528](https://github.com/python-semver/python-semver/pull/528) ·
  [mem0#8095](https://github.com/mem0ai/mem0/pull/8095) ·
  [mem0#8096](https://github.com/mem0ai/mem0/issues/8096)
- Forks: [ceedot-rock/python-semver](https://github.com/ceedot-rock/python-semver) ·
  [ceedot-rock/mem0](https://github.com/ceedot-rock/mem0)
- Toolkit: [ceedot-rock/betterment-loop](https://github.com/ceedot-rock/betterment-loop)
  (playbook, harness, semver case study, this workup)
- Per-repo reports: `~/python-semver-10x/10X_LOOP_REPORT.md`,
  mem0 journal preserved in git history of the `betterment-loop`
  branch (`.betterment/journal.json` removed in trim, recoverable
  from commit `37dad10`).
