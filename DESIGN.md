# Loop system design — one kernel, every loop

Status: design for implementation
Date: 2026-12-08
Audience: loop operators, coding agents, contributors, and customers
running the system inside their own environments
Scope: betterment, hardening, existing Slid Phi Labs loop variants, and
the missing loop families needed to operate software and AI-agent systems
safely. The design is customer-independent: an installation operates on
its owner's repositories, services, and data without requiring Slid Phi
Labs infrastructure, accounts, products, or telemetry.
Companion: [`PRODUCTIZATION.md`](PRODUCTIZATION.md) defines the free
internal lab license and paid BetterLoop bundles, including
`better_loop_all` and `better_loop_security`.

## 1. Decision summary

Build **one loop kernel** and express every loop type as a versioned
**lens**. A lens supplies candidate generators, checks, metrics, safety
rules, verdict policy, and seal sections. The kernel supplies everything
that must behave identically across all loops:

- loop and pass identity;
- workspace and branch isolation;
- locking and concurrency control;
- candidate/backlog lifecycle;
- command execution and sandboxing;
- measurement and statistics;
- evidence capture, hashing, redaction, and retention;
- journal integrity;
- verdicts, reverts, reports, and seals;
- scheduling, CI, and multi-repository orchestration;
- analytics across completed loops.

The existing `betterment_loop.py` and `hardening_loop.py` remain as
compatibility entry points during migration. New work should not add a
third or fourth copied harness.

### Design goals

1. **Evidence before claims.** A pass is accepted only when its measured
   effect and safety gates satisfy a deterministic policy.
2. **Small reversible changes.** One pass tests one hypothesis or closes
   one boundary and can be reverted without rewriting history.
3. **Fail closed.** Dirty state, missing evidence, ambiguous metrics,
   expired approval, or a failed safety gate blocks acceptance.
4. **Agent-safe by construction.** Agents receive bounded workspaces,
   explicit write scopes, bounded commands, and no ambient authority.
5. **Human-legible seals.** A non-author can reconstruct what changed,
   why it was kept, what was rejected, and what remains risky.
6. **Local-first.** The standard library Python CLI remains usable
   without a server; hosted orchestration is an adapter, not a rewrite.
7. **Composable loops.** Loops exchange findings through typed handoffs
   instead of silently duplicating or contradicting one another.
8. **Customer-owned and vendor-independent.** The default deployment runs
   wholly inside the operator's environment, works offline after install,
   keeps code/evidence/telemetry under that operator's control, and does
   not depend on Slid Phi Labs services or adjacent Slid Phi products.

### Non-goals

- Replacing Git, CI, issue trackers, observability, or deployment tools.
- Automatically approving production, financial, legal, or public actions.
- Treating benchmark movement alone as proof of product value.
- Giving an implementing agent access to independent holdout oracles.
- Building a general autonomous agent platform inside the loop harness.

## 2. Problems in the current harnesses

The Dec 7 lab-wide loops exposed these concrete limits:

| Problem | Evidence | Design response |
|---|---|---|
| Two cloned engines | Betterment and hardening have near-identical runner/journal code | Shared kernel, lens packs |
| Stale loop metadata on re-init | Existing `.betterment.json` is preserved after switching branches | Namespaced loop state and explicit rebase operation |
| Dirty measurement | `pass` warns, then labels the result with clean `HEAD` SHA | Refuse by default; optional adopted patch identity |
| One-line evidence tails | Journal keeps only last output lines | Content-addressed raw artifacts plus summaries |
| Benchmark verdict is exit-code only | A metric can regress and still receive `keep` | Metric-specific regression thresholds |
| One timing-sensitive failure can poison a pass | Rest x47 first recorded `tests_pass=False`, then passed on re-measure | Attempt records and flake classification |
| Local gitignored journal | Other machines and reviewers cannot audit the run | Signed exportable journal and committed seal package |
| No lock | Atomic replacement prevents truncation but not lost updates | Lease lock and compare-and-swap journal head |
| Single-repo model | Lab loops span many repositories and live services | Workspace manifest and cross-repo pass graph |
| No first-class backlog | Pass titles exist only at measurement time | Finding, candidate, claim, block, and rejection lifecycle |
| No automatic final comparison | Playbook requires clean base-vs-head measurement | Sealing creates clean worktrees and repeats baseline/final |
| Hardening is mostly naming | Same generic checks as betterment; no exploit or coverage model | Security generators, attack reproducers, boundary coverage |
| Production commands inherit ambient authority | Configured commands run as the caller | Trust classes, environment allowlists, sandbox, network policy |

## 3. Concepts

### 3.1 Loop definition (lens)

A lens is immutable, versioned configuration and code that defines:

- the question the loop answers;
- eligible targets and candidate generators;
- Pass 0 inventory procedure;
- checks and their safety classification;
- primary metrics, guardrail metrics, and directions;
- pass unit and invariants;
- evidence requirements;
- verdict and seal policy;
- cadence and triggers;
- default mutation authority;
- escalation and handoff rules.

Lens code may generate or score candidates. It may not bypass kernel
workspace, execution, evidence, or approval controls.

### 3.2 Loop run

A run binds one lens version to a workspace snapshot, an owner, a safety
profile, and budgets for time, compute, money, tokens, and external calls.
Runs have stable IDs and can pause, resume, or be abandoned without losing
their history.

### 3.3 Finding and candidate

A **finding** is an observed fact with evidence and a stable fingerprint.
A **candidate** is a proposed intervention derived from one or more
findings. This separation prevents an audit from silently becoming a
mutation queue and lets different loops claim the same finding.

### 3.4 Pass

A pass is one bounded intervention plus the measurements needed to keep,
reject, revert, or block it. The pass owns a patch or an explicitly
recorded operational action. Verification-only work is represented as a
finding or check, not inflated into a fix pass.

### 3.5 Check and measurement attempt

A check is a deterministic command, probe, attack reproducer, benchmark,
or human attestation. Every execution is an immutable attempt. Retries
never overwrite an attempt. A later policy step classifies the attempt set
as pass, fail, flaky, environment-invalid, or inconclusive.

### 3.6 Evidence artifact

Logs, screenshots, traces, packets, generated reports, and external
results are stored by digest. Journal entries reference artifact IDs and
redacted summaries; bulky content is retained under an explicit policy.

### 3.7 Verdict and seal

The verdict engine applies lens policy to check results, metric movement,
changed surfaces, approvals, and unresolved risk. A seal is an immutable
package containing the human report, machine summary, journal head,
evidence manifest, diffs or commit range, and final clean comparison.

## 4. Architecture

```text
                    Human / agent / scheduler
                               |
                         Loop control
              plan | claim | measure | verdict | seal
                               |
        ------------------------------------------------
        |              |               |               |
   Lens registry   Backlog       Workspace       Approvals
   definitions     findings      worktrees       exact-scope
        |          candidates    Git adapters    owner gates
        -------------+----------------+---------------
                               |
                    Sandboxed check runner
             tests | gates | probes | attacks | benches
                               |
                    Evidence + metrics store
                  raw artifacts | hashes | series
                               |
                  Signed append-only journal
                               |
                    Reports, seals, analytics
```

### 4.1 Components

| Component | Responsibility | May mutate target? |
|---|---|---:|
| Lens registry | Load and digest signed/versioned lens definitions | No |
| Planner | Convert findings into ranked candidates | No |
| Workspace manager | Create isolated worktrees/VMs, snapshot, clean up | Host only |
| Claim manager | Lease a pass to one owner and prevent collisions | Loop state only |
| Change applier | Apply a patch/action inside the pass workspace | Yes, scoped |
| Check runner | Execute declared commands/probes in a sandbox | Only declared side effects |
| Measurement engine | Repeat, aggregate, compare against baseline | No |
| Evidence vault | Redact, hash, retain, and reference artifacts | Artifact store only |
| Verdict engine | Apply deterministic acceptance policy | No |
| Journal | Append hash-chained lifecycle events | Loop state only |
| Seal builder | Produce human and machine seal packages | Destination repo only |
| Scheduler | Start due loops and continuous revalidation | Creates runs only |
| Analytics | Query historical runs and recurring defect classes | No |

### 4.2 Deployment forms

1. **Local CLI:** default, stdlib-first Python, Git-backed, no server.
2. **CI mode:** the same commands run in ephemeral workers; artifacts and
   signed journals are uploaded as build outputs.
3. **Hosted orchestrator:** schedules runs across machines, but uses the
   same manifests, journals, and seals. It never becomes a second source
   of truth.
4. **Agent/MCP mode:** exposes plan/claim/measure/status/seal tools with
   scoped credentials; mutation tools require the run's lease and policy.

## 5. Repository layout

The target repository controls loop state; the loop repository owns code.

```text
.loop/
  workspace.toml              # multi-repo manifest and shared policy
  loops/
    <run-id>/
      manifest.json           # immutable run definition digest + inputs
      journal.jsonl           # signed append-only events (tracked or exported)
      backlog.json            # generated current view, not source of truth
      artifacts/sha256/...    # optional local evidence cache
      seal/
        REPORT.md
        seal.json
        evidence-manifest.json
```

Large evidence may live in an external artifact store. The seal must
remain verifiable from hashes even when payload retention expires.

## 6. Configuration model

One versioned workspace manifest replaces per-clone divergent JSON files.
Repository-local overlays may set commands, but they cannot weaken the
workspace safety profile.

```json
{
  "apiVersion": "loops.slidphi.dev/v1",
  "workspace": {
    "id": "slidphi-lab",
    "repositories": [
      {"id": "arn", "path": "../Agent-Rider-Network", "remote": "origin"}
    ],
    "safetyProfile": "lab-standard",
    "evidence": {"store": "local", "retainDays": 365}
  },
  "defaults": {
    "timeoutSec": 300,
    "network": "deny",
    "maxOutputBytes": 10485760,
    "benchmarkRepeats": 5
  }
}
```

### 6.1 Lens manifest

```json
{
  "apiVersion": "loops.slidphi.dev/v1",
  "kind": "LoopDefinition",
  "id": "hardening",
  "version": "1.0.0",
  "question": "Can an unauthorized actor cross a declared trust boundary?",
  "riskClass": "security",
  "generators": ["dependency-audit", "endpoint-auth-matrix", "ssrf-corpus"],
  "checks": ["project-tests", "attack-reproducers", "secret-scan"],
  "metrics": [
    {"name": "open_critical_findings", "direction": "lower", "gate": "<=0"},
    {"name": "boundary_coverage_pct", "direction": "higher", "gate": ">=95"}
  ],
  "authority": {"workspaceWrite": true, "network": "allowlist", "production": "never"},
  "cadence": {"triggers": ["pull_request", "weekly", "dependency_change"]}
}
```

Unknown fields, unknown schema versions, and attempts to lower a workspace
safety floor are hard errors. The digest of the exact lens bytes is stored
in every run manifest.

### 6.2 Command declaration

Commands remain argv arrays, never shell strings:

```json
{
  "id": "unit-tests",
  "argv": ["python", "-m", "pytest", "-q"],
  "cwd": ".",
  "envAllow": ["PATH", "PYTHONPATH"],
  "network": "deny",
  "writes": ["workspace"],
  "timeoutSec": 180,
  "resources": {"cpu": 2, "memoryMb": 2048, "outputMb": 10}
}
```

The runner resolves and records the executable path and version where
available. Interactive commands are rejected unless a lens explicitly
declares a human-attestation check.

## 7. Core schemas

### 7.1 Finding

```json
{
  "id": "find_...",
  "fingerprint": "sha256:...",
  "source": "dependency-audit",
  "title": "Unauthenticated snapshot includes session material",
  "location": {"repo": "arn", "path": "app/server.py", "line": 412},
  "severity": "critical",
  "confidence": 0.98,
  "reachability": "internet",
  "evidence": ["sha256:..."],
  "status": "open"
}
```

Fingerprints normalize volatile values so the same defect is not counted
again because line numbers moved.

### 7.2 Candidate and pass

```json
{
  "id": "pass_...",
  "candidateId": "cand_...",
  "findingIds": ["find_..."],
  "title": "Redact session material from snapshots",
  "hypothesis": "Snapshot export contains no credential-shaped values",
  "expected": {"open_critical_findings": "-1"},
  "scope": {"repos": ["arn"], "paths": ["app/**", "tests/**"]},
  "status": "measured",
  "base": {"arn": "<sha>"},
  "head": {"arn": "<sha>"},
  "attempts": ["att_..."],
  "verdict": {"decision": "keep", "reasons": ["attack_reproducer_now_fails"]}
}
```

### 7.3 Journal event

```json
{
  "seq": 42,
  "ts": "2026-12-08T00:00:00Z",
  "runId": "run_...",
  "type": "pass.measured",
  "actor": {"kind": "agent", "id": "muse-code", "seat": "cli"},
  "subject": "pass_...",
  "prev": "sha256:...",
  "payloadHash": "sha256:...",
  "signature": "optional-detached-signature"
}
```

The journal is JSON Lines, append-only, and hash-chained. Derived
projections such as backlog state can be rebuilt from events.

### 7.4 Approval

An approval binds an exact action, target, commit or artifact digest,
scope, approver, and expiry. A conversational approval for one deploy
does not authorize another SHA, a later retry with different bytes, or a
different external destination.

## 8. Lifecycles

### 8.1 Run lifecycle

`planned → baselined → active → sealing → sealed`

Terminal variants: `abandoned`, `blocked`, and `invalidated` (baseline or
lens changed materially). Sealed runs are immutable; follow-up work opens
a new run linked to the predecessor.

### 8.2 Finding lifecycle

`observed → triaged → candidate → in-progress → resolved | accepted-risk |
false-positive | superseded → regression-watch`

### 8.3 Pass lifecycle

`proposed → claimed → implemented → measured → accepted | rejected |
reverted | blocked | inconclusive`

A pass may contain many attempts. Exactly one attempt set is designated
primary for the verdict, and flaky attempts remain visible.

## 9. Execution protocol

1. Resolve the workspace manifest and lens digest.
2. Acquire a run lease; refuse if another live owner holds the same target.
3. Create clean worktrees at recorded base revisions.
4. Run Pass 0 generators in read-only mode and freeze the finding set.
5. Measure the untouched baseline with the declared repeats.
6. Claim one candidate and record its intended file/action scope.
7. Implement exactly one intervention in the isolated workspace.
8. Run affected checks, required gates, and attack/property reproducers.
9. Run benchmarks and classify flakes without erasing attempts.
10. Compare against baseline using deterministic verdict policy.
11. Keep, reject, revert, block, or mark inconclusive.
12. At seal, repeat baseline and head measurements in clean worktrees.
13. Build the signed seal and update portfolio analytics.

## 10. Measurement and verdicts

- Benchmarks use warmups plus at least five measured repetitions unless a
  lens documents why fewer are valid.
- Store median, interquartile range, minimum/maximum, sample count, tool
  versions, machine profile, and dirty-state identity.
- A metric passes only when its confidence interval clears the configured
  guardband. Overlapping intervals produce `inconclusive`, not success.
- Test and gate failures are never converted to success by a retry.
  A pass marked flaky requires a root-cause finding or quarantine expiry.
- Primary metrics decide benefit; guardrails decide safety. Benefit
  cannot offset a failed guardrail.
- Verdicts are `keep`, `reject`, `revert`, `blocked`, or `inconclusive`.
  `REVIEW` is not terminal.

## 11. Safety architecture

### Trust classes

| Class | Typical config | Execution |
|---|---|---|
| Operator | Human-authored in the workspace manifest | Normal local policy |
| Repository | Included with a target we own | Read, approve digest, then run |
| Untrusted | Fresh clone or external submission | Read-only planning until commands are approved |

### Controls

- argv-only subprocesses; no implicit shell interpolation.
- Environment starts empty except an explicit allowlist; secrets are
  injected by reference to an approved broker, never copied into config.
- Default network denial, with host/method allowlists for lenses that need
  live probes.
- CPU, memory, process-count, disk, output, and wall-clock limits; timeout
  terminates the whole process tree/job.
- Writes are confined to the pass worktree and declared artifact paths.
- Git operations use protocol and config hardening; hooks and credential
  helpers are disabled unless a lens explicitly needs them.
- Output passes through deterministic secret/PII redaction before it is
  stored, printed, or included in a seal. Redactions are counted and
  typed without retaining the matched value.
- Production, payments, publishing, messaging, and destructive operations
  require exact-scope human approvals independent of loop success.
- The implementing agent does not receive holdout fixtures or oracle
  credentials. Holdout execution is performed by the kernel or a separate
  reviewer role.

## 12. Concurrency and recovery

- One active writer per repo worktree; read-only generators may run in
  parallel against immutable snapshots.
- Leases carry owner, heartbeat, expiry, and target base SHA. Expired
  leases can be reclaimed only after the previous workspace is quarantined.
- Journal append uses compare-and-swap on the previous hash. A conflict is
  a stop condition, not a merge performed silently.
- Every command is idempotent or records why it is not. Resume replays
  journal state, verifies hashes, and reuses sealed measurement artifacts.
- Concurrent loops that touch the same path or policy produce a conflict
  finding requiring a joint verdict.

## 13. CLI and MCP surface

Human CLI (working name `loopctl`, with `betterment` and `hardening`
compatibility aliases):

```text
loopctl init <workspace>
loopctl plan <lens> [--repo <id>] [--passes N]
loopctl baseline <run-id>
loopctl next <run-id>
loopctl claim <run-id> <candidate-id>
loopctl measure <run-id> <pass-id>
loopctl verdict <run-id> <pass-id>
loopctl revert <run-id> <pass-id>
loopctl status <run-id>
loopctl report <run-id>
loopctl seal <run-id>
loopctl verify <seal-path>
loopctl portfolio [--repo <id>] [--lens <id>]
```

The MCP surface mirrors these operations but separates read tools from
mutation tools and requires lease + approval context for writes. Machine
output is schema-versioned JSON; human output is rendered from the same data.

## 14. Scheduling and triggers

Loops may start from a commit, pull request, dependency change, live Drift
signal, calendar cadence, incident, release, score regression, or explicit
human request. Scheduling creates a planned run; it does not grant mutation
authority. Continuous lenses separate `observe` runs (no changes) from
`improve` runs (passes may mutate a workspace).

## 15. Loop catalog

The catalog has three layers:

- **Mutation loops** make bounded changes and keep or revert them.
- **Observation loops** produce findings and evidence but do not change the
  target.
- **Governance loops** decide whether an already-produced change may ship,
  remain, be promoted, or be retired.

A loop may hand a finding to another loop. It may not silently change its
own scope to perform the receiving loop's work.

### 15.1 Existing loops, redesigned as lenses

#### 1. Betterment

- **Question:** Is this change a measured improvement without breaking the
  existing contract?
- **Generators:** profiles, failing tests, static analysis, stale docs,
  price/claim drift, issue reports, scorecards, support evidence.
- **Pass:** one code, content, or configuration intervention.
- **Gates:** project tests; project-owned lint/type gates; primary metric
  does not regress beyond its guardband; all guardrails stay green.
- **Cadence/output:** on demand or per change train; `BETTERMENT-<n>.md`.
- **First lab target:** retain current SlidPhiLabs lab-wide profile.

#### 2. Hardening

- **Question:** Can an unauthorized actor cross a declared trust boundary?
- **Generators:** endpoint/auth inventory, dependency and secret scanners,
  SSRF corpus, snapshot/export review, privilege graph, revocation paths.
- **Pass:** close one boundary or one fail-open branch.
- **Gates:** attack reproducer changes from success to denial; normal-path
  tests stay green; secrets absent from evidence; boundary coverage does
  not fall.
- **Cadence/output:** pull request, weekly, dependency change; signed
  `HARDENING-<n>.md` plus machine-readable coverage.
- **First lab target:** ArN control plane and Rider issuance/verification.

#### 3. PSI thrift and self-improvement

- **Question:** Did the same outcome cost fewer tokens, calls, latency, or
  dollars without lowering answer quality?
- **Generators:** observatory entries, priced avoids, prompt-cache misses,
  duplicate discovery, retrieval misses, dead-end traces.
- **Pass:** one instruction, retrieval, routing, cap, stop-condition, or
  context-shape change.
- **Gates:** held-out task quality does not regress; cache/cost metrics are
  separated; avoided work is priced from a named counterfactual, never an
  invented blended percentage.
- **Cadence/output:** daily observation, weekly improvement; meter seal.
- **First lab target:** existing PSI `improve.py`, promoted from script
  conventions to kernel-managed attempts.

#### 4. Gap closure

- **Question:** Which known defect creates the most risk per unit effort?
- **Generators:** gap registers, scanner findings, failed monitors, TODOs
  with owners, accepted-risk expiries.
- **Pass:** one registered gap with an executable closure check.
- **Gates:** the named check flips from false to true; unrelated gaps are
  rescored rather than silently edited.
- **Cadence/output:** continuous queue; register export with burn-down.
- **First lab target:** generalize GitDepot's `gap_scan.py` scoring model.

#### 5. Benchmark and performance

- **Question:** Is the system faster, smaller, or cheaper on a fixed,
  representative workload?
- **Generators:** profiles, traces, slow queries, bundle/size reports,
  infrastructure bills, token ledgers.
- **Pass:** one algorithmic, caching, data-layout, or scheduling change.
- **Gates:** correctness suite, output equivalence, error budget, and a
  statistically clear primary-metric gain.
- **Cadence/output:** pull request for hot paths, nightly for full suites;
  benchmark report with environment and workload digests.
- **First lab target:** ArN bench, PCC/strand benches, site payload budget.

#### 6. Discovery, documentation, and honesty

- **Question:** Can a stranger or agent discover the current truth without
  encountering stale prices, dead links, wrong versions, or invented claims?
- **Generators:** crawlers, schema validators, price guards, link checkers,
  sitemap/llms/agents parity, package-registry comparison.
- **Pass:** repair one document surface or one derived artifact.
- **Gates:** rendered text is unchanged except intended destinations;
  every changed link resolves in the resulting commit; canonical data
  agrees with SoT.
- **Cadence/output:** on content change and weekly; docs-integrity seal.
- **First lab target:** generalize the ×212 documentation method.

#### 7. Fleet and live-operations sweep

- **Question:** Does deployed reality match the intended fleet state?
- **Generators:** health probes, cloud inventory, certificate/domain expiry,
  deployment digests, cost and orphan-resource reports.
- **Pass:** observation by default; remediation is handed to betterment,
  hardening, reliability, or deletion loops.
- **Gates:** every in-scope surface classified live, degraded, retired, or
  unknown—with evidence time and owner.
- **Cadence/output:** hourly light probes, weekly full sweep; fleet journal.
- **First lab target:** formalize the existing Fleet journals and uptime data.

#### 8. Knowledge and source-of-truth maintenance

- **Question:** Do memories, registries, scorebooks, and source-of-truth
  documents still agree with observed reality?
- **Generators:** contradiction search, stale-date scans, superseded claims,
  orphan references, duplicate entities, decisions without expiry/review.
- **Pass:** supersede one claim with a dated correction and provenance;
  never silently rewrite historical evidence.
- **Gates:** citations resolve; current-value queries return one answer;
  sensitive values remain vault-only.
- **Cadence/output:** weekly and after major seals; SoT health report.
- **First lab target:** PSI observatory, COMMS, lab scorebooks, partnership
  reports, and Slidphiclepedia.

### 15.2 Assurance loops not currently run as first-class loops

#### 9. Adversarial red-team

- **Question:** Can an attacker cause an unauthorized effect, not merely
  find a suspicious pattern?
- **Generators:** threat models, privilege graphs, prompt-injection corpora,
  replay/race scenarios, confused-deputy and budget-exhaustion attacks.
- **Pass:** one exploit chain in an isolated replica; a fix is handed to
  hardening, while the red team retains the reproducer.
- **Gates:** pre-fix exploit succeeds and post-fix attempt is denied;
  no production data, payment, or third-party target is touched.
- **Cadence/output:** per release and monthly; red-team report with safe
  synthetic payload hashes.
- **First lab target:** ArN MCP authorization and subagent delegation.

#### 10. Chaos, reliability, backup, and restore

- **Question:** Does the system recover within stated bounds when
  components fail or state is damaged?
- **Generators:** dependency map, failure modes, backup age, single points
  of failure, timeout/retry inventories.
- **Pass:** inject one fault (kill, latency, partition, corrupt copy,
  expired credential) or rehearse one restore path.
- **Gates:** measured RPO/RTO, no silent data loss, receipts remain
  verifiable, rollback completes without operator improvisation.
- **Cadence/output:** monthly game day and before major releases; restore
  certificate with timings.
- **First lab target:** ArN durable store and GitDepot volume restore.

#### 11. Clean-room consumer and compatibility

- **Question:** Can a stranger install and use the artifact in a fresh
  environment using only published instructions?
- **Generators:** package manifests, README quickstarts, examples, support
  questions, platform/version matrix.
- **Pass:** fix one onboarding break, then rerun from an untouched VM,
  container, browser profile, or package cache.
- **Gates:** scripted time-to-first-success, no undeclared local state,
  supported OS/runtime/browser matrix green.
- **Cadence/output:** every release candidate; clean-room transcript.
- **First lab target:** `@slidphi/sdk`, shard packages, ArN first run.

#### 12. Fuzzing, property, and formal verification

- **Question:** Which invariants hold for all generated or proven inputs,
  not just examples?
- **Generators:** parsers, codecs, canonicalizers, authorization policies,
  state machines, money/token arithmetic.
- **Pass:** add one property, shrink one counterexample into a regression,
  or discharge one proof obligation.
- **Gates:** corpus grows monotonically; crashes and invariant violations
  are zero; mutation score for critical modules does not fall.
- **Cadence/output:** pull-request smoke fuzz plus scheduled long runs;
  corpus and proof manifest.
- **First lab target:** CuNi exactness, receipt chains, shard codecs, PCC.

#### 13. Production SLO and incident game-day

- **Question:** Do detection, escalation, mitigation, and communication
  meet the service objective when production is unhealthy?
- **Generators:** SLO burn, alert history, incident postmortems, paging
  gaps, stale runbooks, single-owner services.
- **Pass:** rehearse one incident or close one detection/response gap.
- **Gates:** detection and mitigation times within objective; status and
  customer communications issued; action items become findings.
- **Cadence/output:** monthly/quarterly; incident timeline and scorecard.
- **First lab target:** ArN/site outage plus Fly control-plane invisibility.

#### 14. Privacy and compliance

- **Question:** Is personal or regulated data collected, retained, shared,
  deleted, and evidenced according to the declared policy?
- **Generators:** data inventory, consent records, subprocessors, retention
  schedules, access logs, deletion requests, control mappings.
- **Pass:** close one data-flow, retention, consent, or evidence gap.
- **Gates:** sample records prove minimization and deletion; exports do
  not leak restricted fields; control evidence is current.
- **Cadence/output:** monthly and on new data flow; compliance evidence pack.
- **First lab target:** ArN accounts/workspaces, receipts, email research data.

#### 15. Supply-chain, reproducibility, and provenance

- **Question:** Can every released artifact be rebuilt and traced to
  reviewed source and dependencies?
- **Generators:** SBOM diff, lockfile drift, unsigned artifacts, stale base
  images, unpinned actions/tools, license changes.
- **Pass:** pin, sign, reproduce, or replace one supply-chain element.
- **Gates:** clean rebuild digest matches or every difference is explained;
  provenance verifies; critical reachable vulnerabilities are zero.
- **Cadence/output:** every release and weekly dependency sweep; SBOM plus
  signed provenance attestation.
- **First lab target:** published npm packages, Fly images, strand binaries.

### 15.3 Product, market, and lifecycle loops

#### 16. Product, UX, accessibility, and experiment

- **Question:** Can the intended user complete the job quickly,
  accessibly, and with fewer errors?
- **Generators:** task recordings, funnel data, support themes, WCAG scans,
  first-run timing, experiment results.
- **Pass:** one user-visible flow or accessibility barrier.
- **Gates:** task success and time improve on a fixed script; no new WCAG
  criticals; experiments meet predeclared sample/decision rules.
- **Cadence/output:** per release and monthly cohort review; UX evidence pack.
- **First lab target:** ArN stranger onboarding and claim-to-first-value.

#### 17. Standards interoperability and conformance

- **Question:** Does the same contract work across independent
  implementations and versions?
- **Generators:** protocol suites, partner sandboxes, schema registries,
  version matrices, captured interoperability failures.
- **Pass:** close one conformance case or add one cross-vendor fixture.
- **Gates:** official/partner suite green; no private extension is required
  for baseline behavior; downgrade paths fail closed.
- **Cadence/output:** on protocol or dependency change; conformance matrix.
- **First lab target:** MCP Enterprise-Managed Authorization/XAA, SCIM, OIDC.

#### 18. Financial reconciliation

- **Question:** Do prices, quotes, charges, token debits, refunds, and
  ledger entries reconcile to the cent?
- **Generators:** pricing SoT, payment-provider exports, x402 proofs,
  token ledgers, invoices, refund and dispute records.
- **Pass:** explain or repair one class of variance; never edit the ledger
  to force a match.
- **Gates:** unexplained variance is zero above a declared tolerance;
  duplicate charges and orphaned debits are zero.
- **Cadence/output:** daily automated match, monthly close; reconciliation seal.
- **First lab target:** Stripe + x402 + ArN meter-token ledger.

#### 19. Model, prompt, and agent evaluation

- **Question:** Did a model, prompt, tool, or routing change improve task
  outcomes without hidden quality or safety regression?
- **Generators:** golden tasks, failed traces, judge disagreement, drift in
  tool choice, cost/latency outliers, unsafe completions.
- **Pass:** one model/prompt/tool/routing change evaluated on frozen tasks.
- **Gates:** primary quality score improves beyond guardband; safety and
  cost guardrails hold; holdout set is not used for tuning.
- **Cadence/output:** every model/prompt release; eval card with dataset hash.
- **First lab target:** slid-llm routing and ArN agent task outcomes.

#### 20. Simplification, deletion, and lifecycle

- **Question:** What can be removed while preserving every promised
  behavior and reducing maintenance or attack surface?
- **Generators:** dead code, unused flags/packages, duplicate services,
  orphan resources, expired experiments, unsupported versions.
- **Pass:** delete or formally deprecate one surface with migration notes.
- **Gates:** consumer search is empty or migrated; tests and contracts stay
  green; rollback window and data-retention duties are satisfied.
- **Cadence/output:** monthly deletion day and quarterly lifecycle review.
- **First lab target:** retired Fly apps, duplicate agent-rider packages,
  unresolved product-or-archive surfaces.

## 16. Cross-loop orchestration

### 16.1 Handoffs

Loops exchange typed findings; they do not edit one another's seals.

Examples:

- fleet observation finds an orphan service → deletion candidate;
- red team produces an exploit finding → hardening pass;
- hardening adds overhead → benchmark pass must re-measure the hot path;
- benchmark removes a validation step → hardening and formal loops must
  approve the invariant before it can be kept;
- financial reconciliation finds a duplicate debit → betterment fixes the
  code and financial loop verifies the ledger externally;
- model evaluation finds an unsafe completion → red team attempts to
  generalize it, hardening owns the control fix.

### 16.2 Conflict policy

Priority order for contradictory verdicts:

1. human safety and explicit owner stop;
2. security, privacy, and financial-integrity guardrails;
3. correctness and data durability;
4. contractual or standards conformance;
5. user-visible behavior already promised;
6. performance and cost;
7. local convenience.

A named human resolves conflicts only when two guardrails of the same tier
conflict. The decision, dissent, and expiry are journaled.

### 16.3 Portfolio scheduling

Candidate priority uses a transparent, lens-local score. Default inputs
are impact, likelihood, blast radius, evidence confidence, age, effort,
and reversibility. A portfolio view may rank across loops for planning,
but it must not convert unlike risks into a false universal currency.
Security and financial-integrity blockers preempt optimization work.

### 16.4 Cadence matrix

| Trigger | Default loops |
|---|---|
| Pull request | betterment, hardening, fuzz smoke, standards, supply-chain |
| Nightly | benchmark, fleet light sweep, dependency drift |
| Weekly | betterment train, hardening, docs/SoT, knowledge, model eval |
| Monthly | red team, chaos/restore, privacy, UX, deletion, financial close |
| Release candidate | clean-room, reproducibility, conformance, SLO rehearsal |
| Incident | incident loop first; all resulting findings enter normal backlogs |

## 17. Reporting model

Every seal has two renderings from the same journal:

- **Human report:** scope, base/head, single top finding, passes kept and
  rejected, failed attempts, residual risk, evidence table, next backlog.
- **Machine seal:** schema-versioned JSON with digests for lens, config,
  workspace, journal head, evidence manifest, test/gate outcomes, metrics,
  approvals, and commit ranges.

Portfolio analytics are derived, never hand-edited:

- pass yield and revert rate by lens/category;
- recurring findings and time-to-regression;
- flake rate and environment-invalid rate;
- median cycle time from finding to verified closure;
- cost per accepted pass (time, compute, tokens, external calls);
- sealed debt: accepted risk, expiring waivers, and overdue revalidation.

## 18. Migration from the current harnesses

### Phase 0 — stop divergence

- Freeze new feature work in both copied scripts except correctness fixes.
- Add this design and a compatibility test corpus made from existing
  journals (`betterment-loop`, SlidPhiLabs x44/rest-x47, ArN x40).
- Keep commands `baseline`, `pass`, `report`, `status`, and `seal`
  behavior-compatible during migration.

### Phase 1 — kernel state and execution safety

Implement, in order:

1. versioned config validation;
2. namespaced loop state and init/rebase;
3. clean-tree refusal and dirty patch identity;
4. journal locking, hash chain, and attempt records;
5. full artifact capture with redaction;
6. Windows-safe command resolution (`npm.cmd`, PowerShell where declared);
7. metric regression verdicts and repeated benchmark statistics.

Exit gate: replay an existing x44-style run from its journal and produce
the same verdicts; no journal entry is lost under concurrent writers.

### Phase 2 — first lenses on the new kernel

Port betterment, hardening, benchmark, docs-integrity, and gap closure.
Each lens must pass its own dogfood loop before replacing the old script.
The old scripts become thin aliases that warn for one release, then are
removed.

### Phase 3 — multi-repo and evidence integrity

- workspace manifests and per-repo base/head maps;
- cross-repo pass claims and conflict detection;
- signed journal export using Rider/PERsiST receipt machinery;
- clean-worktree base-vs-head sealing;
- portfolio report generated from all loop journals.

### Phase 4 — missing high-value loops

Build in this order unless an incident changes priority:

1. chaos/backup/restore;
2. adversarial red-team;
3. clean-room consumer/compatibility;
4. financial reconciliation;
5. supply-chain provenance;
6. standards conformance (XAA/SCIM first);
7. fuzz/property testing for codecs and authorization.

### Phase 5 — scheduled and hosted operation

- CI workers and optional hosted scheduler;
- MCP control surface;
- continuous revalidation of sealed hardening/privacy/financial passes;
- analytics-driven candidate generation with human-set budgets.

## 19. Acceptance tests for the design implementation

The implementation is not accepted until these are demonstrable:

1. Two agents cannot measure the same pass into inconsistent journal heads.
2. A dirty tree cannot produce a clean `HEAD` measurement.
3. Killing the runner during a pass preserves the prior journal and marks
   the active attempt incomplete, never successful.
4. A benchmark that regresses beyond its guardband cannot receive `keep`.
5. A secret printed by a test appears in no stored artifact, log tail,
   report, or seal; the redaction count is recorded.
6. A timed-out command leaves no surviving child process in the test job.
7. A network-denied check cannot reach a non-allowlisted host.
8. A tampered journal or evidence artifact fails `loopctl verify`.
9. The same seal verifies on a fresh clone with only Git history and the
   exported seal package.
10. A rejected pass can be reverted by command and the revert itself is
    journaled and remeasured.
11. An old 0.3.x journal imports losslessly and renders the same report
    facts as the legacy harness.
12. A multi-repo pass blocks when one repo advances past its recorded
    base and resumes only after explicit rebase.

## 20. Alternatives considered

- **Keep copying scripts per loop.** Rejected: fixes already diverge and
  every new loop would multiply runner, journal, and safety bugs.
- **Use a general workflow engine first.** Rejected for v1: Git worktrees,
  local commands, and journals cover the lab's current scale with fewer
  moving parts. Hosted scheduling remains an adapter.
- **One mega-loop with score weights.** Rejected: security, finance,
  privacy, and correctness failures must not be offset by speed or UX wins.
- **Issue tracker as the journal.** Rejected as source of truth: issue
  state is mutable and does not bind measurements to code/evidence digests.

## 21. Open decisions

1. Which signing identity is authoritative for seals: local operator key,
   Rider seat, or both (dual-sign during transition)?
2. Default evidence retention periods by risk class, especially security
   and privacy artifacts containing sensitive reproductions.
3. Whether the journal is committed by default or only exported at seal.
   Recommendation: commit redacted journal + seal; retain raw artifacts
   separately under retention policy.
4. The first hosted runner trust boundary (local Windows host, Linux CI,
   or isolated VM) for red-team and chaos lenses.
5. How loop scores feed the lab 1–1000 score without letting loop count
   become a vanity metric. Recommendation: evidence changes row scores;
   pass counts never earn points by themselves.



