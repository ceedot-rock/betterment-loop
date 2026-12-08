# BetterLoop productization and packaging

Status: proposal for owner approval
Date: 2026-12-08
Related design: [`DESIGN.md`](DESIGN.md)

## 1. Decision

Keep every loop free for Slid Phi Labs' own internal use and sell the same
shared loop kernel externally as job-family bundles. Do not sell 20
unrelated scripts. Sell one loop operating system, plus validated lens
packs grouped around outcomes a buyer recognizes.

The suite metapackage is **`better_loop_all`**. It installs compatible
versions of the kernel and every generally available lens pack. Existing
entry points and names remain as compatibility aliases:

- `betterment-loop` → BetterLoop Core;
- `hardening-loop` → BetterLoop Security's hardening lens;
- `better-loop` → product family and CLI namespace.

This does not alter the price or license of the current tree until the
owner approves the packaging and final price book below.

### 1.1 Customer independence — non-negotiable

External customers run BetterLoop entirely against **their own** code,
infrastructure, AI agents, documents, and operational data. It has no
operational dependency on Slid Phi Labs:

- no Slid Phi account, cloud service, API, license server, or product is
  required to run a loop;
- customer source code, prompts, journals, evidence, benchmarks, secrets,
  and findings stay inside the customer's chosen environment by default;
- no telemetry or phone-home is required for licensing; signed
  entitlements verify locally and offline;
- the standard product works air-gapped after installation;
- checks connect directly from the customer's runner to the customer's
  own repositories and services, never through Slid Phi infrastructure;
- ArN, Rider, CuNi, PSI/PERsiST, Chamber, and other Slid Phi products are
  optional adapters or reference targets, never prerequisites;
- vendor-neutral operation covers the customer's Git host, CI, cloud,
  identity provider, languages, MCP servers, and agent frameworks;
- Slid Phi receives customer material only when the customer explicitly
  exports a redacted seal or grants access under a separate support,
  design-partner, implementation, or managed-services agreement.

Slid Phi's free internal use is only a licensing entitlement. The lab runs
the same kernel and lens packs against lab-owned targets; there is no
hidden internal edition and no customer data path back to the lab.

## 2. Packaging principle

Customers buy **outcomes and risk ownership**, not loop count:

| Buyer problem | Bundle |
|---|---|
| Make code and docs measurably better | BetterLoop Core |
| Close trust-boundary and dependency risk | BetterLoop Security |
| Prove recovery and keep production healthy | BetterLoop Reliability |
| Govern AI agents, prompts, tools, and spend | BetterLoop Agents |
| Produce audit-ready product and business evidence | BetterLoop Governance |
| Run every loop through one portfolio and evidence chain | BetterLoop All |

Shared checks are implemented once as capabilities. Bundles compose
capabilities; buying two bundles never installs two competing copies of
the same checker.

## 3. Bundle catalog

### 3.1 BetterLoop Core

**Promise:** every improvement is measured, reviewable, and reversible.

Included lenses:

- Betterment;
- Gap closure;
- Benchmark and performance;
- Discovery, documentation, and honesty;
- Knowledge and source-of-truth maintenance;
- Simplification, deletion, and lifecycle.

Included kernel capabilities:

- one repository at a time;
- baseline, candidate, pass, verdict, report, and seal;
- local Git worktrees;
- unsigned local journal export;
- standard evidence summaries.

This is the successor to today's `betterment-loop` seat. Existing buyers
keep the scope already promised to them; no existing feature moves behind
a more expensive bundle retroactively.

### 3.2 BetterLoop Security

**Promise:** prove that unauthorized actors cannot cross declared trust
boundaries, and keep proving it after every change.

Included lenses and capability packs:

- Hardening;
- Adversarial red-team;
- Privacy and compliance;
- security-focused fuzz/property checks;
- supply-chain vulnerability, pinning, SBOM, and provenance checks;
- security-relevant standards checks (OIDC, OAuth, MCP authorization,
  SCIM security behavior).

Security-only kernel extensions:

- endpoint/tool/secret/egress trust-boundary inventory;
- exploit-reproducer manager with safe synthetic payload hashes;
- continuous revalidation of sealed security passes;
- signed deployment attestations;
- redaction verification and canary-secret tests;
- network-denied default execution profile.

Not included: a penetration-testing service, compliance certification,
incident response, or a promise that passing checks makes a product secure.

### 3.3 BetterLoop Reliability

**Promise:** prove that the system recovers inside stated time and data-loss
bounds, not merely that its happy path is healthy.

Included lenses:

- Chaos, backup, and restore;
- production SLO and incident game-day;
- fleet and live-operations sweep;
- clean-room consumer and compatibility;
- reliability-focused fuzz/property checks.

Reliability-only capabilities:

- fault-injection plans with blast-radius limits;
- restore certificates with RPO/RTO timings;
- dependency and single-point-of-failure graph;
- clean VM/container/browser-profile runners;
- stale-backup, expired-credential, and orphan-resource findings.

### 3.4 BetterLoop Agents

**Promise:** govern what agents may do, what they did, and what they spent.

Included lenses and capability packs:

- PSI-style thrift and self-improvement method adapters;
- model, prompt, and agent evaluation;
- agent-focused red-team scenarios (prompt injection, replay, delegation
  widening, budget exhaustion);
- MCP/XAA/SCIM/OIDC conformance checks;
- agent spend reconciliation;
- PSI/thrift method adapters for customer-supplied meters and traces.

Explicit boundary: this bundle does **not** include Slid Phi Labs' PSI
engine, PERsiST service, Rider keys, Chamber, or compression engines.
Those remain separate products and can be used as optional evidence or
enforcement backends under their own licenses. BetterLoop Agents ships
interfaces, fixtures, and measurement loops—not the private engines.

### 3.5 BetterLoop Governance

**Promise:** produce current evidence for product, financial, compliance,
and release decisions.

Included lenses and capability packs:

- product, UX, accessibility, and experiments;
- financial reconciliation;
- release reproducibility and provenance reporting;
- non-security standards and compatibility matrices;
- knowledge/source-of-truth reports at portfolio level.

Governance-only capabilities:

- evidence expiry and waiver register;
- control-to-evidence mapping;
- release readiness and financial-close seals;
- executive and auditor report renderers.

### 3.6 BetterLoop All

**Distribution:** Python metapackage `better_loop_all`; commercial SKU
`better-loop-all`.

Includes:

- every generally available bundle above;
- the multi-repository workspace orchestrator;
- cross-loop conflict detection and joint verdicts;
- portfolio scheduling, analytics, and signed journal export;
- all generally available capability packs;
- priority compatibility guarantees between bundle versions.

BetterLoop All is a packaging and support commitment, not a separate
codebase. It pins tested component versions and installs them as one suite.

## 4. Package architecture

```text
better-loop                 # kernel CLI and schemas

better_loop_core            # Core lenses
better_loop_security        # Security lenses and checkers
better_loop_reliability     # Reliability lenses and fault runners
better_loop_agents          # Agent evaluation and conformance lenses
better_loop_governance      # Product/finance/evidence lenses
better_loop_all             # suite metapackage, no unique loop logic
```

Rules:

1. The kernel has no dependency on a paid lens.
2. A lens pack depends on a declared kernel version range.
3. Shared capabilities are versioned independently and deduplicated.
4. Lens packs cannot weaken kernel safety, redaction, approval, or verdict
   policy.
5. Bundle installation is additive; removing one bundle must not corrupt
   another bundle's journals or seals.
6. The suite metapackage contains pins and compatibility tests only.
7. Customer-authored custom lenses use the same public manifest API, but
   cannot label themselves as Slid Phi Labs certified lenses.

## 5. Licensing and internal use

### 5.1 Owner/internal license

Slid Phi Labs, Inc. and its controlled internal agent systems receive a
perpetual, royalty-free internal license for every bundle, including:

- unlimited internal repositories and loop runs;
- development and modification for lab products;
- use in delivering Slid Phi Labs' own products and services;
- no phone-home, seat counting, or expiry enforcement inside the lab.

This owner grant should be written into the commercial license rather
than implemented as a bypass key or undocumented exception.

### 5.2 External license

BetterLoop is **strictly commercial, closed-license software. It is not
open source and there is no open-core tier.** A bundle seat grants use of
its included kernel features and lenses for the paid term. It does not grant:

- redistribution or public mirroring;
- offering BetterLoop as a competing hosted service;
- trademark rights;
- private Slid Phi engines, keys, receipts, datasets, or unpublished methods;
- rights to historical MIT releases beyond their existing MIT terms.

Historical MIT releases remain MIT **only for those already-published
historical commits**. That exception does not extend to the current tree,
the shared-kernel redesign, future clean-room replacements, lens packs,
or any new bundle. No current or future BetterLoop code is licensed for
unpaid production/commercial use merely because it can be viewed, cloned,
or downloaded.

### 5.3 Evaluation

Offer a time-limited evaluation entitlement rather than a permanently
free production tier:

- 30 days;
- one repository;
- local CLI only;
- read-only planning plus a bounded number of measured passes;
- watermarked evaluation seals;
- no production or client work.

This requires an explicit license amendment before launch; it is not
granted by the current license text.

## 6. Entitlements without hostile DRM

Use an offline-verifiable, signed entitlement file:

```json
{
  "org": "customer-name",
  "skus": ["better-loop-security"],
  "seats": 10,
  "repositories": 25,
  "issuedAt": "2026-01-01T00:00:00Z",
  "expiresAt": "2027-01-01T00:00:00Z",
  "features": ["multi-repo", "signed-seals"],
  "signature": "..."
}
```

Rules:

- Verification is local and works offline.
- Missing or expired entitlement does not corrupt journals or delete user
  data. Existing runs remain readable, verifiable, and exportable.
- Evaluation can watermark new seals while allowing full local evaluation.
- Entitlement checks never collect source code, prompts, secrets, or loop
  evidence by default.
- Self-hosted customers can run an internal license mirror; no customer
  evidence needs to leave their environment.
- Slid Phi Labs internal use uses an owner entitlement with no expiry and
  no seat/repository cap.

## 7. Proposed launch pricing

These are validation bands for design-partner conversations, not a final
price book. Preserve the existing $25/month and $250/year commitment for
current `betterment-loop` buyers by mapping them to BetterLoop Core under
their agreed terms.

| SKU | Proposed monthly | Proposed annual | Intended buyer |
|---|---:|---:|---|
| `better-loop-core` | $49 | $490 | Solo/small team improving code and docs |
| `better-loop-security` | $249 | $2,490 | Product/security team with auth or agent surfaces |
| `better-loop-reliability` | $199 | $1,990 | Platform/SRE team |
| `better-loop-agents` | $299 | $2,990 | Team shipping or governing AI agents |
| `better-loop-governance` | $199 | $1,990 | Regulated or evidence-heavy product org |
| `better-loop-all` | $599 | $5,990 | Organization standardizing on one loop system |
| `better-loop-enterprise` | Custom | Custom, suggested floor $25,000/year | Unlimited repos, private runner, support SLA |

Pricing unit: organization seat with a stated operator/repository fair-use
band in the order form, consistent with today's org/solo framing. Hosted
runners, evidence storage, implementation, custom lenses, and support are
separate line items. Validate with at least five design partners before
publishing; do not anchor Security or Agents so low that support and
security-review costs erase margin.

## 8. Distribution

1. **Private signed downloads only** for commercial source, wheels,
   containers, and bundle manifests, authenticated by purchase entitlement.
2. **No public software distribution:** do not publish BetterLoop source,
   wheels, containers, or lens packs to public package indexes or public
   release artifacts. Public pages may carry documentation, version notes,
   checksums, and marketing material, but viewing them grants no license.
3. **Private container registry** for CI and clean-room runners, with
   signed images pinned by digest and access tied to entitlement.
4. **Private release artifacts** with checksums and provenance for every
   bundle version; checksum/manifest publication never includes a public
   download of the licensed software.
5. **Marketplace listings later** (GitHub, cloud marketplaces, partner
   catalogs) only where fulfillment remains private and entitlement-gated,
   after support and security-review material exists.

Every release publishes a bundle compatibility matrix. `better_loop_all`
must fail installation on an untested component combination rather than
resolve silently to mixed major versions.

## 9. Support and services

| Offer | Includes |
|---|---|
| Community/docs | Public docs, examples, issue tracker, no response SLA |
| Bundle support | Versioned docs, security advisories, standard support queue |
| Design partner | Named contact, one target loop, measured pilot, joint seal review |
| Implementation | Workspace setup, lens customization, CI/runner integration |
| Custom lens | Customer-specific generators/checks with ownership and reuse terms in writing |
| Managed loop operations | Slid Phi-operated scheduled loops under a separate services agreement |

Support never includes approving the customer's production change. Loop
verdicts are evidence for a human decision, not a warranty that software
is secure, compliant, or fit for a purpose.

## 10. Naming and storefront rules

Customer-facing names:

- **BetterLoop Core**
- **BetterLoop Security**
- **BetterLoop Reliability**
- **BetterLoop Agents**
- **BetterLoop Governance**
- **BetterLoop All**

Developer names use hyphens for distributions and underscores only where
Python identifiers require them:

| Distribution | Python import | SKU |
|---|---|---|
| `better-loop` | `better_loop` | kernel entitlement |
| `better-loop-core` | `better_loop_core` | `better-loop-core` |
| `better-loop-security` | `better_loop_security` | `better-loop-security` |
| `better-loop-reliability` | `better_loop_reliability` | `better-loop-reliability` |
| `better-loop-agents` | `better_loop_agents` | `better-loop-agents` |
| `better-loop-governance` | `better_loop_governance` | `better-loop-governance` |
| `better-loop-all` | `better_loop_all` | `better-loop-all` |

Annual forms append `-year`. Do not use a customer's bundle name to imply
certification by Slid Phi Labs unless a separate certification agreement
exists.

## 11. Launch sequence

### Milestone A — sellable foundation

- Shared kernel Phase 1 from `DESIGN.md`.
- Core and Security lenses ported; no placeholder bundles.
- Signed entitlements, clean installers, private downloads, support inbox.
- Security model, privacy note, subprocessors (none by default), and data
  retention statement published.
- Three reference seals generated from clean environments.

### Milestone B — paid design partners

- Recruit up to five partners across Security, Reliability, and Agents.
- Fixed pilot: one target, one primary metric, 10–20 passes, signed seal.
- Price discovery interviews after value is observed, not before.
- Publish only partner-approved metrics; never borrow their logos or numbers
  without written approval.

### Milestone C — bundle launch

- Core, Security, Reliability, Agents, Governance, and All reach GA only
  when every included lens has dogfood evidence.
- Compatibility matrix and upgrade tests run in release CI.
- Existing `betterment-loop` customers receive Core mapping and upgrade
  credit defined in writing.

### Milestone D — hosted option

- Optional hosted scheduler/runners and evidence storage.
- Self-hosted/private runner remains available; hosted operation is not a
  forced migration.
- Marketplace listings after support load is measured.

## 12. What not to sell

- A bundle whose included lenses are documents without executable checks.
- “AI security guaranteed,” compliance certification, or audit outcomes.
- Access to Slid Phi Labs' private engines, keys, lab receipts, customer
  data, or unpublished research unless separately contracted.
- Perpetual rights to future bundles under a term SKU.
- A public hosted loop service to third parties under the standard seat;
  that requires the existing separate written-deal restriction to be
  replaced deliberately, not ignored.

## 13. Decisions required before changing `PRICING.md` or `LICENSE`

1. Is the lab owner grant limited to Slid Phi Labs, Inc., or does it cover
   named affiliates and contractors under its control?
2. Does evaluation mean 30 days, a fixed pass count, or both?
3. Are bundle prices per organization, per operator seat, or hybrid bands?
4. Which bundle is the first paid design-partner offer: Security or Agents?
5. **Settled 2026-12-08:** all current and future BetterLoop kernel and
   lens code remains strictly commercial-licensed. There will be no
   open-source, open-core, or dual-license reset. Historical MIT commits
   are the sole exception and do not expand to later work.
6. What support response times can the lab actually staff at launch?

