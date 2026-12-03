# Backend guide

What is specific to the API and the domain. Read `principles.md` first; this
guide does not repeat it. Examples use Kotlin / Spring, but every rule applies
to any stack (Node, Laravel, Go…): keep the rule, swap the tool.

---

## In this repository

The rules below come from the shared engineering playbook. Examples use Kotlin /
Spring; here is how each tool maps onto this repository's stack. Keep the rule,
swap the tool.

| Rule | `hq` (Go) | `general`, `lab`, `bench` (Python) | Agents (Rust) |
|---|---|---|---|
| Module boundaries tested | `depguard` / `go-arch-lint` in `golangci-lint` | `import-linter` once `general` has modules | crate visibility (`pub(crate)`) |
| Configuration | one typed config struct, env vars, validated at start | `pydantic-settings` (general), env vars (lab) | `figment` / env vars |
| Migrations | `goose` or `atlas`, additive only | — | — |
| Integration tests | `testcontainers-go` (real PostgreSQL, NATS) | the lab itself | lab + bench |
| Error model | domain errors mapped centrally, request id | typed results, no bare `except` | `thiserror` domain errors |
| API contract | OpenAPI generated from `hq`, consumed by `armee-ia-clients` | — | — |
| Agent contract | Protobuf in `proto/`, `buf lint` + `buf breaking` | generated | generated |

Agents talk to `hq` over NATS with signed Protobuf messages (ADR-004), not over the
REST API; the REST API serves the console, the mobile app and the installer CLI.


## 1. Architecture: a modular monolith

- One deployable, split into **business modules** (`tenant`, `catalog`,
  `booking`, `billing`, `messaging`…), one package or folder each. A module owns
  its tables, entities, repositories and rules.
- A module is used by others **only** through its public surface:
  - a `*ModuleApi` interface (synchronous questions and commands), or
  - **application events** (something happened; others react).
- Never import another module's repository, entity or internal package. Never
  join across two modules' tables in SQL.
- The boundaries are **tested**: an architecture test (Spring Modulith
  `ApplicationModules.verify()`, ArchUnit, dependency-cruiser, deptrac…) fails the
  build on a forbidden import or a dependency cycle.
- `shared` holds only genuinely cross-cutting code (money type, clock, error
  model, pagination). If only one module uses it, it belongs to that module.
- Split into services only when a real constraint forces it (independent
  scaling, a separate team, a different runtime). Not before.

Inside a module, the request flow is:

```
Controller (HTTP)  →  Service (use case, transaction)  →  Repository (data)
      ↓                        ↓
   Request/Response DTOs    Domain entities & rules
```

- **Controller:** parse, validate, authorize, call one service method, map the
  result to a response DTO. No business logic, no repository calls.
- **Service:** one public method per use case. Owns the transaction. Enforces
  the business rules. Publishes events.
- **Repository:** data access only. No business rules, no HTTP concepts.
  Method names describe the data, not the caller (`findByEventId`, not
  `findForDashboard`).
- Dependencies are **injected through the constructor**, never instantiated
  inside a class, never static singletons. That keeps everything testable.

## 2. API conventions

- Every endpoint lives under one **versioned base path read from configuration**
  (`api.base-path`, default `/api/v1`), applied centrally. Controllers declare
  only their resource path (`/events`). Never hardcode the version in a
  controller or a security rule.
- **Additive changes only** on a published version: new endpoints, new optional
  fields. Renaming, removing or changing the meaning of a field is a breaking
  change → a new version, kept alongside the old one until clients migrate.
- Resources are nouns, plural, kebab-case (`/events/{id}/guest-lists`). Actions
  that are not CRUD are explicit sub-resources (`POST /tickets/{id}/check-in`).
- **DTOs at every boundary.** Request and response types are dedicated classes.
  Never serialize an entity; never accept an entity as input. Response DTOs
  expose only what the client needs (no internal ids of other tenants, no
  secrets, no audit columns unless asked).
- **Validate at the edge**: bean validation / schema on the request DTO (sizes,
  formats, ranges, enums). The service still checks business invariants.
- Status codes say what happened:
  | Case | Status |
  |---|---|
  | Created | `201` + `Location` or the created DTO |
  | Accepted for async processing | `202` |
  | No body | `204` |
  | Invalid input | `400` (field errors) or `422` (business rule) |
  | Not authenticated / not allowed | `401` / `403` |
  | Not found (or not yours — do not reveal existence) | `404` |
  | Conflict (duplicate, stale version, already done) | `409` |
  | Rate limited | `429` |
  | Unexpected | `500` with a correlation id |
- Lists are **paginated** (page/size or cursor) with a hard maximum page size.
- The API contract (OpenAPI) is **generated from the code** and published; clients
  generate their types from it.
- Times in responses are ISO-8601 UTC, plus the IANA timezone of the thing they
  belong to when the client must display local time.

## 3. Error model

One consistent error shape for the whole API, for example:

```json
{ "message": "This slot is no longer available.", "code": "SLOT_UNAVAILABLE",
  "requestId": "3f1c…", "fields": { "email": "must be a valid email" } }
```

Rules:

- **Expected outcomes** (not found, conflict, limit reached, invalid state) are
  signalled with a **specific domain exception** mapped to a precise status, or
  a `ResponseStatusException`-style exception with the status and a user-safe
  message. Never a generic `RuntimeException` / `IllegalStateException` with a
  string.

  ```kotlin
  class SlotUnavailableException(slotId: SlotId) :
      DomainException(HttpStatus.CONFLICT, "SLOT_UNAVAILABLE", "slot $slotId is taken")
  ```

- **One global exception handler** (`@RestControllerAdvice` extending
  `ResponseEntityExceptionHandler`, an Express error middleware, Laravel's
  handler…):
  - maps domain exceptions to their status and code;
  - maps validation errors to `400` with per-field messages;
  - lets **security exceptions** reach the security layer (so they stay 401/403);
  - for anything else: generates or reuses the **request id**, **reports** the
    error with its stack trace to logs and error tracking, and returns a
    generic `500` body — **no stack trace, SQL, class name or input echo**.
- Never catch-and-ignore. `catch (e: Exception) {}` is forbidden. Catch only
  what you can handle, where you can handle it.
- Never use exceptions for normal control flow in hot paths (e.g. "does it
  exist?" → a query returning null/Optional, not a thrown exception).
- Messages meant for end users are short, polite and translatable; technical
  detail stays in logs, keyed by the request id.

## 4. Persistence

- Repositories live inside their module and are not visible outside it.
- **Select only what you need**: projections/DTO queries for reads, no
  "load everything then filter in memory". Watch for N+1 (fetch joins, batch
  size, or a dedicated query).
- **Migrations** (Flyway, Liquibase, Prisma, Laravel…): versioned, additive,
  forward-only. A merged migration is never edited; fix with a new one. Split a
  destructive change into expand → migrate data → contract, across releases.
- Constraints live in the database too: `NOT NULL`, foreign keys, unique
  indexes, check constraints. The database is the last line of defence against
  duplicates and races.
- **Concurrency:** use optimistic locking (`@Version`) or a unique constraint for
  "only one can win" rules (last seat, double check-in). Test it with two
  concurrent requests.
- **Multi-tenancy:** every tenant-scoped table has `tenant_id`. Isolation is
  enforced **centrally** (a Hibernate filter / row-level security / a global
  scope) from a request-scoped tenant context — never only by hand-written
  `WHERE tenant_id = ?`. Every tenant-scoped feature has a test proving tenant A
  cannot read or change tenant B's data.
- A query that deliberately bypasses isolation (a public link lookup, a
  platform-admin report) is a named, reviewed exception with a comment saying
  why, and its own test.
- Money: integer minor units + currency code. Time: `Instant`/UTC in storage;
  `ZoneId` alongside anything that happens somewhere.

## 5. Transactions, events and side effects

- The **service method is the transaction boundary**. Controllers and
  repositories do not open their own.
- Side effects that leave the system (email, SMS, webhook, payment capture) run
  **after commit** (transactional event listener, outbox), so a rollback never
  sends a message about something that did not happen.
- Event handlers are **idempotent**: the same event delivered twice produces the
  same result (dedupe key, unique constraint, state check).
- Long or unreliable work goes to a background job with retries and a
  dead-letter path, not into the request.

## 6. External providers

- Each provider (payment, messaging, storage, maps) sits **behind an interface**
  owned by the module that needs it; the implementation is selected by
  configuration. Tests use a fake implementation.
- Every call has a **timeout**, bounded **retries with backoff** for idempotent
  operations, and an idempotency key where the provider supports one.
- Webhooks from providers are **verified** (signature), **idempotent**, and
  acknowledged quickly; heavy work is queued.
- Provider errors are translated into the module's own exceptions; provider
  types never leak into other modules or into API responses.

## 7. Configuration

- One configuration file (e.g. a single `application.yaml`, no per-profile
  copies). Every value that differs between environments is a
  `${ENV_VAR:local-default}` placeholder.
- Values are bound to **typed configuration classes** (`@ConfigurationProperties`,
  a validated config object), validated at startup.
- Secrets ship only a clearly fake development default and **must** be set
  outside local; production refuses to start without them.
- Infrastructure names match between the app and `docker-compose.yml` (same
  `POSTGRES_*` variables) so one `.env` drives both.
- `.env.example` is updated in the same PR that adds a variable.

## 8. Security

- Authentication with short-lived tokens in **httpOnly, Secure, SameSite**
  cookies (or a BFF holding them); never tokens in browser storage.
- Authorization on **every** endpoint, declared close to the endpoint (method
  security or a policy), deny by default.
- Passwords hashed with a slow algorithm (argon2 / bcrypt); reset and invite
  tokens single-use, hashed at rest, short-lived.
- Public tokens in URLs are long, random and scoped to one resource.
- Rate limiting on login, sign-up, password reset and any public form.
- CORS restricted to known origins from configuration.
- Dependency scan in CI (Trivy, OWASP, `npm audit`); fixable high/critical
  vulnerabilities fail the build.

## 9. Observability

- A **request id** on every request (read the incoming header or generate one),
  put in the logging context and returned in error responses.
- Structured logs (JSON in production): level, message, request id, tenant id,
  user id — never passwords, tokens, full card numbers or personal data beyond
  what is necessary.
- Log levels mean something: `ERROR` = someone must act; `WARN` = unexpected but
  handled; `INFO` = business milestones; `DEBUG` = off in production.
- Unexpected errors go to error tracking (Sentry…) with the request id.
- Health endpoints (liveness, readiness) for the platform; metrics for the
  things that matter (request latency, error rate, queue depth).

## 10. Testing

| Kind | What | Tooling example |
|---|---|---|
| Unit | Domain rules, calculations, mappers | JUnit/Kotest + MockK |
| Integration | Repositories, migrations, transactions, security, full HTTP slice | Testcontainers (real Postgres) |
| Architecture | Module boundaries, no cycles | Spring Modulith / ArchUnit |
| Contract | OpenAPI generated and valid | build step |
| End-to-end smoke | The few journeys that must never break, against a deployed stack | Playwright / REST client |

- Integration tests run against the **real database engine** in a container,
  not an in-memory substitute.
- Each story's tests include the **isolation** (other tenant), **concurrency**
  (two requests at once) and **limit** cases it names.
- Tests do not depend on the wall clock, the timezone or execution order: inject
  a `Clock`, fix the zone, create their own data.
- A coverage gate on business logic (e.g. 70 %) runs in CI.

## 11. CI/CD pipeline

In order, each step blocking:

1. Format / lint check.
2. Architecture tests.
3. Build + unit + integration tests.
4. Coverage gate.
5. Dependency / container vulnerability scan.
6. Build the image.
7. After deploy: **post-deploy verification** (health, migrations applied, smoke
   tests). A failure alerts and blocks the frontend release.

## 12. Checklist for a new endpoint

- [ ] Resource path only; version from config
- [ ] Request DTO validated; response DTO exposes only what is needed
- [ ] Authorization rule declared; tenant isolation applies
- [ ] Expected failures mapped to specific statuses; no generic exception
- [ ] Transaction in the service; side effects after commit
- [ ] Pagination for lists
- [ ] Integration test: happy path, validation error, forbidden, other tenant,
      conflict/limit
- [ ] OpenAPI regenerated; frontend types regenerated in the consumer PR
- [ ] New variables in `.env.example`
