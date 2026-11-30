# Case study: 20 passes on python-semver

Target: [python-semver/python-semver](https://github.com/python-semver/python-semver)
— chosen for small size, pure Python, fast tests (574 in ~2 s,
100% branch coverage), and obvious hot paths (parse/compare).
Scope agreed up front: two rounds of 10 measured passes, local fork
only, "better" = speed first, correctness wherever found.

## Outcome

Head-to-head (same benchmark, upstream master vs loop result):
overall ~3.3× after round 1, ~5.1× after round 2 on the extended
bench. Highlights: construction 6.6×, `hash`/`str` ~8×,
`bump_patch` 8.1×, `is_valid` 5.8×, parse/compare/sort 2.4–3.4×.
Final state: 661 tests passed, 100% coverage kept, mypy/ruff at or
below upstream baseline counts with project-pinned tool versions.

Trimmed (bench, report, and a new batch API removed) and proposed
upstream as
[#528](https://github.com/python-semver/python-semver/pull/528).

## Moves that paid

- **Fast-path construction with provable bounds** — plain `int`/`str`
  inputs skip a `10**255` bound computation, a dict build, and three
  `str()` renderings; everything else runs the original validation.
  The suite immediately caught an error-*precedence* bug (huge
  negative ints must report the length error, not "negative") —
  ground rule 4 in action.
- **Lazy, slot-direct comparison** — no tuple builds; prerelease keys
  computed only until the first differing identifier.
- **Caching what immutability makes pure** — `__hash__`/`__str__` in
  lazy slots; `NAMES` had to be decoupled from `__slots__` first.
- **Internal validated construction** (`_from_parts`) for
  `bump_*`/`parse`, with fallback to full `__init__` for subclasses
  overriding it and for near-255-char boundary cases.
- **Hoisting** — deprecation message text, comparator type tuples,
  `match` operator table, CLI dispatch table.
- **Removing per-call regex** in `next_version` with suffix
  arithmetic, verified greater-than on a full token×prerelease grid.
- **Lazy CLI aliases (PEP 562)** — `import semver` no longer loads
  `argparse` (verified via `sys.modules` in a subprocess test).

## The bug (found by probing, pass 8)

`Version` could not be pickled with protocols 0–1: a `__slots__`
class without `__getstate__`. A throwaway probe (pickle/copy,
slicing, reflected equality…) found it in one run. The fix emits the
legacy protocol-≥2 state shape minus caches, so old pickles load
unchanged; tests cover every protocol and odd subclasses
(`__dict__`, extra slots, single-string `__slots__`).

## Dead ends (measured, reverted, recorded)

- **Hand-written split parser** to replace the parse regex:
  `parse_full` 3.1 → 6.9 µs. The C regex wins; removed same pass.
- **Hard immutability** via `__setattr__` freeze: correct, but every
  internal slot write goes through Python — construction got ~2.7×
  slower even when bypassed with `object.__setattr__`. Reverted
  before commit; upstream's property-only immutability stands.

## What the numbers taught

Best-of-N micro-benchmarks still drift ~2× with machine load across
sessions; never compare absolutes across days. The session-final
head-to-head (same script, pristine base worktree vs loop branch,
back to back) is the only figure worth publishing.
