# Decisions, Assumptions, and Tradeoffs

## Policy-as-data

Lender guidelines are represented as normalized lender, program, and criterion records. Criteria hold structured rule JSON instead of hardcoded lender-specific Python conditionals.

**Why:** Equipment-finance lender criteria change often. Storing policy as data makes lender additions, edits, versioning, audit, and testing simpler.

## Rule strategy and factory

Each rule type is implemented by a small strategy class and registered in a factory.

**Why:** This keeps matching behavior DRY and extensible. New checks can be added without rewriting the engine or duplicating lender logic.

## Program/tier selection

Every lender program or rate tier is modeled as a program with its own criteria and metadata.

**Why:** PDFs often express criteria by tier. Treating tiers as programs avoids special-case tier code and keeps selected-program reasoning explicit.

## Fit score

Fit score is a weighted pass ratio across applicable required and preference criteria. Documentation criteria produce warnings but do not reduce score.

**Why:** This is explainable, stable, and easy to audit. It separates eligibility from relative fit.

## Hatchet workflow integration

The code includes a Hatchet workflow module and a workflow orchestrator abstraction. Local development and tests use a ThreadPool-based orchestrator with retry behavior.

**Why:** Hatchet should own production orchestration, fan-out, and retries. The local fallback keeps the assignment runnable without a Hatchet server.

## PostgreSQL with SQLite local fallback

The schema is PostgreSQL-ready and `docker-compose.yml` includes PostgreSQL. The backend defaults to SQLite when no `DATABASE_URL` is provided.

**Why:** This makes review and tests easy while preserving the requested PostgreSQL deployment target.

## PDF translation assumptions

The uploaded lender PDFs are guideline documents, not machine-readable source-of-truth data. Seed policies were translated conservatively:

- Citizens Bank: California, cannabis, refinance, sale-leaseback, citizenship, bankruptcy seasoning, FICO, homeownership, and tier amount guidance are encoded.
- Falcon: minimum FICO, PayNet, time in business, comparable credit, bankruptcy seasoning, industry amount limits, and trucking-specific rules are encoded.
- Advantage+: non-trucking focus, amount bounds, FICO, startup FICO, negative credit history exclusions, citizenship, tax lien, and recent collection restrictions are encoded.
- Apex: excluded states, industry/equipment exclusions, soft cost limit, comparable credit, broker point caps, and A/B/C/A+/medical program criteria are encoded.
- EF Credit Box: bankruptcy seasoning, restricted industries, and tiered FICO/PayNet/time-in-business thresholds are encoded.

Where PDFs mention subjective phrases such as "not desired", "may require", "preferred", or "call to discuss", those are represented as preference or documentation criteria unless the guideline clearly says "does not lend", "not offered", or "required".

## Simplifications

- The UI is intentionally lightweight and focuses on the core assignment workflows.
- Document upload/verification is represented as documentation criteria, not full document management.
- Policy editing accepts JSON rules directly. A production version would add a form builder around the same rule schema.
- Authentication, multi-tenant isolation, and lender version publishing workflows are out of scope for this assignment submission.
- Rates are stored as display metadata; pricing calculations are not modeled beyond program/rate labels.
- The seeded PDF extraction should receive credit-policy review before production use.

## Future extensions

- Add explicit policy version publishing and effective dates.
- Add a rule-builder UI with schema-aware validation.
- Store source PDF excerpts with every criterion.
- Add document checklist and fulfillment tracking.
- Add adverse-action style reason code exports.
- Add lender-specific pricing and term calculators as separate strategy families.
