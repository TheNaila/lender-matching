# Architecture Overview

## 1. Proposed architecture overview

The platform is split into six simple layers:

1. **Domain model** - application, borrower/business, guarantor, credit, request, equipment, lender, program/tier, criterion, underwriting run, match result, and criterion result.
2. **Policy representation** - normalized lender policies stored as editable lender/program/criterion rows. Criterion rules are JSON documents using a small rule DSL.
3. **Policy engine** - pure Python strategies that evaluate rule JSON against an immutable application snapshot and return criterion-level explanations.
4. **Service layer** - coordinates repositories, underwriting runs, policy loading, match persistence, and workflow execution.
5. **Workflow orchestration** - Hatchet task/workflow definitions for parallel lender evaluation and retryable lender checks, with a local executor for development/tests.
6. **API/UI** - FastAPI exposes CRUD and underwriting endpoints; React renders applications, lender policies, run status, and match explanations.

The core design goal is that adding or changing lender criteria does not require editing the matcher. A new PDF is converted into lender/program/criterion records using existing rule types. Only genuinely new kinds of checks require adding a small strategy class and registering it in the rule factory.

## 2. Domain model

### Borrower / Business

Represents the applicant business: legal name, industry, NAICS, geography, time in business, annual revenue, fleet size, ownership type, and whether a physical location exists.

### Personal Guarantor

Represents each owner/PG: ownership percent, FICO, homeowner status, residence duration, citizenship, CDL history, bankruptcy seasoning, judgments, foreclosures, repossessions, tax liens, and recent collections/charge-offs.

### Business Credit

Captures PayNet, comparable commercial installment credit, clean payment history, revolving availability, and defaults.

### Loan Request

Captures requested amount, requested term, private-party sale, sale-leaseback, refinance, soft-cost percentage, and broker points.

### Equipment Details

Captures equipment category/type, model year, mileage, titled status, condition, essential-use flag, and medical license context.

### Lender and Lender Program / Tier

A lender owns one or more programs/tiers. Program rows hold amount/term/rate metadata, while criteria define exact eligibility requirements.

### Policy Criteria / Rules

Criteria are editable policy rows with:

- `key`
- `description`
- `severity` (`required`, `preference`, or `documentation`)
- `weight`
- `source_reference`
- `rule_json`

The rule JSON is evaluated by registered strategies.

### Underwriting Run, Match Result, Criterion Evaluation Result

An underwriting run snapshots the evaluation event. Match results store lender/program eligibility, fit score, and summaries. Criterion results store pass/fail/warn/not-applicable outcomes and messages for auditability.

## 3. Database schema

The implementation uses SQLAlchemy models compatible with PostgreSQL. JSON columns use SQLAlchemy `JSON`; on PostgreSQL these can be switched to JSONB without changing the domain code.

```text
applications
  id uuid pk
  status varchar
  created_at datetime
  updated_at datetime

businesses
  id uuid pk
  application_id uuid fk applications.id
  legal_name varchar
  dba varchar nullable
  industry varchar
  naics varchar nullable
  state varchar
  years_in_business numeric
  annual_revenue numeric nullable
  fleet_size int nullable
  ownership_type varchar nullable
  has_physical_location bool

personal_guarantors
  id uuid pk
  application_id uuid fk applications.id
  name varchar
  ownership_percent numeric
  fico_score int nullable
  is_homeowner bool
  years_at_residence numeric nullable
  citizenship varchar nullable
  has_cdl bool
  cdl_years numeric nullable
  bankruptcies_discharged_years_ago numeric nullable
  has_judgments bool
  has_foreclosures bool
  has_repossessions bool
  has_tax_liens bool
  collections_or_chargeoffs_last_3_years bool

business_credit
  id uuid pk
  application_id uuid fk applications.id
  paynet_score int nullable
  comparable_credit_amount numeric
  clean_payment_months int
  revolving_available_percent numeric nullable
  has_recent_default bool

loan_requests
  id uuid pk
  application_id uuid fk applications.id
  amount numeric
  term_months int nullable
  purpose varchar nullable
  private_party_sale bool
  sale_leaseback bool
  refinance bool
  soft_cost_percent numeric
  broker_points numeric

equipment_details
  id uuid pk
  application_id uuid fk applications.id
  equipment_type varchar
  category varchar
  model_year int nullable
  mileage int nullable
  titled_asset bool
  condition varchar nullable
  essential_use bool
  medical_license_type varchar nullable

lenders
  id uuid pk
  name varchar unique
  contact json
  active bool
  version varchar

lender_programs
  id uuid pk
  lender_id uuid fk lenders.id
  name varchar
  tier varchar nullable
  min_amount numeric nullable
  max_amount numeric nullable
  max_term_months int nullable
  rate_text varchar nullable
  metadata_json json

policy_criteria
  id uuid pk
  lender_id uuid fk lenders.id
  program_id uuid nullable fk lender_programs.id
  key varchar
  description text
  severity varchar
  weight numeric
  rule_json json
  source_reference text
  enabled bool

underwriting_runs
  id uuid pk
  application_id uuid fk applications.id
  status varchar
  started_at datetime
  completed_at datetime nullable
  error text nullable

match_results
  id uuid pk
  run_id uuid fk underwriting_runs.id
  lender_id uuid fk lenders.id
  program_id uuid nullable fk lender_programs.id
  status varchar
  eligible bool
  fit_score numeric
  summary text

criterion_evaluation_results
  id uuid pk
  match_result_id uuid fk match_results.id
  criterion_id uuid nullable fk policy_criteria.id
  key varchar
  outcome varchar
  passed bool
  severity varchar
  weight numeric
  message text
  details_json json
```

## 4. API design

```text
GET    /health

POST   /applications
GET    /applications
GET    /applications/{application_id}
PUT    /applications/{application_id}
DELETE /applications/{application_id}

GET    /lenders
POST   /lenders
GET    /lenders/{lender_id}
PUT    /lenders/{lender_id}
DELETE /lenders/{lender_id}

POST   /underwriting-runs
GET    /underwriting-runs/{run_id}
GET    /underwriting-runs/{run_id}/results
```

The application endpoints accept nested borrower, guarantor, credit, loan request, and equipment payloads. Lender endpoints accept normalized programs and criteria. Underwriting endpoints initiate evaluation and retrieve match explanations.

## 5. Matching engine design

### Why each major abstraction exists

- **ApplicationSnapshot**: turns ORM data into immutable, serializable underwriting input. Workflows can pass this to tasks without holding DB sessions.
- **RuleCheck strategy**: one class per rule type. This keeps rule semantics centralized and testable.
- **RuleFactory**: maps `rule_json.type` to a strategy. Adding a new rule does not touch the underwriting service.
- **PolicyEngine**: evaluates lender-level criteria first, then each program/tier. It produces pure evaluation results.
- **Repositories**: isolate SQLAlchemy persistence from services and API routes.
- **UnderwritingService**: coordinates run lifecycle, workflow execution, and result persistence.
- **WorkflowOrchestrator**: hides Hatchet/local execution differences from business logic.

### How lender rules are represented

Rules are JSON documents such as:

```json
{
  "type": "min_value",
  "field": "business.years_in_business",
  "min": 3
}
```

Nested composition is supported:

```json
{
  "type": "all",
  "rules": [
    {"type": "min_guarantor_value", "field": "fico_score", "min": 700},
    {"type": "min_value", "field": "business_credit.paynet_score", "min": 680}
  ]
}
```

Conditional rules are explicit:

```json
{
  "type": "conditional",
  "when": {"type": "in_set", "field": "business.industry", "values": ["Trucking"]},
  "then": {"type": "min_value", "field": "business.fleet_size", "min": 5}
}
```

### How the matching engine evaluates rules

1. Load a lender with enabled lender-level criteria and programs.
2. Evaluate lender-level required criteria.
3. For each program, evaluate program-level criteria.
4. A program is eligible only when every applicable required criterion passes.
5. Criterion outcomes include:
   - `pass`
   - `fail`
   - `warn`
   - `not_applicable`
6. The best eligible program is selected as the lender match. Ineligible lenders still persist their highest-scoring program and all failure reasons.

### How fit score is calculated

The score is a weighted pass ratio:

```text
score = passed_weight / applicable_weight * 100
```

- Required and preference criteria both contribute.
- Documentation criteria emit warnings and explanations but do not penalize score.
- Not-applicable criteria are excluded from the denominator.
- A failed required criterion makes the program/lender ineligible, even if the numerical score is high.

This keeps scoring understandable and auditable. Future versions can add score modifiers without changing rule evaluation semantics.

### How the system remains extensible

- New lenders are added as rows or seed definitions, not code branches.
- New criteria use existing rule JSON types when possible.
- New rule types require a small `RuleCheck` implementation and one factory registration.
- Program/tier selection is generic because every tier is just criteria plus metadata.
- Criterion-level results persist exact rule keys, outcomes, messages, and source references.

## 6. Rule model examples from PDFs

### Falcon standard credit box

```json
{
  "key": "falcon_min_fico",
  "severity": "required",
  "rule_json": {"type": "min_guarantor_value", "field": "fico_score", "min": 680}
}
```

```json
{
  "key": "falcon_comparable_credit_70",
  "severity": "required",
  "rule_json": {"type": "comparable_credit_percent", "percent": 70}
}
```

### Apex geography exclusion

```json
{
  "key": "apex_excluded_states",
  "severity": "required",
  "rule_json": {"type": "not_in_set", "field": "business.state", "values": ["CA", "NV", "ND", "VT"]}
}
```

### Advantage+ startup FICO condition

```json
{
  "key": "advantage_startup_fico",
  "severity": "required",
  "rule_json": {
    "type": "conditional",
    "when": {"type": "max_value", "field": "business.years_in_business", "max": 1.99},
    "then": {"type": "min_guarantor_value", "field": "fico_score", "min": 700}
  }
}
```

### Citizens sale-leaseback exclusion

```json
{
  "key": "citizens_no_sale_leaseback",
  "severity": "required",
  "rule_json": {"type": "boolean_equals", "field": "loan_request.sale_leaseback", "expected": false}
}
```

## 7. Workflow design

Hatchet is used as the intended production orchestrator:

- `underwrite_application` workflow accepts `run_id` and `application_id`.
- `evaluate_lender` tasks are fan-out tasks, one per active lender.
- Each lender task loads policy data, evaluates one lender, and persists a match result.
- Retries are configured around lender evaluation tasks because transient DB/workflow failures should not fail the whole run immediately.
- The final workflow step marks the underwriting run complete once lender tasks finish.

For local development and tests, the same service calls a `LocalWorkflowOrchestrator` that uses a `ThreadPoolExecutor`, evaluates lenders in parallel, and retries failures with exponential backoff. This preserves behavior without requiring a Hatchet server in the assignment environment.

## 8. Frontend component structure

```text
frontend/src
  api.ts
  types.ts
  App.tsx
  components/
    Layout.tsx
    ApplicationForm.tsx
    ApplicationList.tsx
    ApplicationDetail.tsx
    ResultsView.tsx
    LenderPolicyList.tsx
    PolicyEditor.tsx
```

Views:

- Application form for borrower, guarantor, credit, loan, and equipment details.
- Application detail with run initiation and status.
- Results view showing matched/unmatched lenders, selected tiers/programs, fit score, and criterion explanations.
- Lender policy screen displaying programs and editable criterion JSON.

## 9. Testing strategy

Focused tests cover:

- Rule strategies for thresholds, exclusions, guarantor checks, comparable credit, conditionals, and equipment age.
- Engine behavior for eligible and ineligible program selection.
- API create-application and run-underwriting flow.

The highest-risk area is policy translation from PDFs. Each seeded criterion includes source references and should be reviewed by business/credit stakeholders before production use.

## 10. README outline

- Project summary
- Included features
- Backend quick start
- Frontend quick start
- PostgreSQL configuration
- Tests
- Documentation links
- PDF policy translation notes

## 11. DECISIONS.md outline

- Policy-as-data decision
- Rule strategy/factory decision
- Program/tier normalization
- Fit score formula
- Hatchet with local fallback
- PostgreSQL with SQLite for local tests
- PDF translation assumptions
- Known simplifications and future extensions

## 12. Implementation plan and module structure

```text
backend/
  requirements.txt
  app/
    main.py
    api/routes.py
    core/config.py
    core/database.py
    domain/application.py
    models.py
    schemas.py
    repositories.py
    policies/rules.py
    policies/engine.py
    seeds/lender_policies.py
    services/applications.py
    services/lenders.py
    services/underwriting.py
    workflows/orchestrator.py
    workflows/hatchet_workflows.py
  tests/
    test_policy_engine.py
    test_api.py

frontend/
  package.json
  src/
    api.ts
    types.ts
    App.tsx
    components/*

docker-compose.yml
DECISIONS.md
```
