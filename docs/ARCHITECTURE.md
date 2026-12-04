# Yubi Challenge 4 Backend Architecture

## Scope

This service audits transcript events from autonomous voice-agent calls. It does not process raw audio or run speech recognition. Its design target is 100,000 calls per day, approximately 1.2 calls per second on average and 12 calls per second at the stated 10x peak. The local demo and service startup must work without an API key, model download, or network access.

## Component flow

```mermaid
flowchart LR
    Client[Voice agent or batch client] --> API[FastAPI routes]
    API --> Ingest[Validation and idempotent ingest]
    Ingest --> Queue[Bounded queues sharded by call_id]
    Queue --> Worker[Ordered per-call workers]
    Worker --> Policy[Versioned active policy]
    Policy --> Monitors[Pure deterministic monitors]
    Monitors --> Tiers[Tiered decision and fail-closed review]
    Tiers --> Repo[Repository interface]
    Repo --> SQLite[SQLite WAL]
    Tiers --> Ledger[Hash-chain receipt]
    Ledger --> Repo
    Repo --> ReadAPI[Verdict, violations, review, stats APIs]
    ReadAPI --> SSE[Violation event stream]
    Synth[Seeded synthetic fleet and holdout generator] --> API
    Synth --> Bench[Benchmark and reports]
    Canary[Isolated synthetic canary injector] --> API
    Canary --> CanaryScore[Per-rule recall and Wilson interval]
    Bench --> Reports[reports/bench.json and reports/bench.md]
```

## Runtime boundaries

- `domain/` owns validated call/event values, speaker and event types, verdicts, severities, evidence spans, and typed errors.
- `policy/` loads YAML, validates it against the policy schema, hashes canonical policy content, maps declarative rule types to monitor implementations, and atomically swaps the active immutable policy snapshot. An event batch captures one policy snapshot; its verdict and receipt retain that policy hash/version.
- `engine/` contains pure monitors and text matching. Monitor inputs include event sequence and source timestamps; monitors do not read wall-clock time, randomness, storage, or network. Tier 0 is deterministic, Tier 1 scores matches, Tier 2 is invoked only inside the configured uncertainty band, and Tier 3 records `NEEDS_REVIEW`. The offline judge is the default. Any monitor error, judge timeout, or exhausted budget yields `NEEDS_REVIEW`, never `PASS`.
- `pipeline/` validates and deduplicates `(call_id, seq)`, persists accepted events, then enqueues them. A stable shard derived from `call_id` preserves one call's order; bounded queue saturation returns HTTP 429. Persisted incomplete calls are replayed at startup. Call state has configured TTL cleanup; cross-call counters and DNC membership are maintained by the cross-call index.
- `storage/` defines the repository boundary and its SQLite implementation. SQLite uses WAL and batched writes. A completed call has one canonical verdict keyed by `call_id`; persisted event sequence and verdict uniqueness support replay and exactly-once completion. Repository transactions couple verdict persistence with ledger append so a receipt cannot describe an uncommitted verdict.
- `ledger/` canonicalizes each verdict and chains it with the prior hash and policy hash. Verification reports the first invalid index. A receipt exposes verdict ID, current and previous hashes, policy version, and timestamp.
- `canary/` generates a separate synthetic audit copy from a clean call. The expected rule and secret HMAC marker are kept in injector/scorer metadata outside monitor-visible event data. The scorer compares the expected rule to the detector result, tracks sliding-window recall and Wilson 95% confidence intervals per rule, and alerts when the interval upper bound is below the configured SLO.
- `shrinker/` uses the real deterministic engine as its predicate and delta-debugging over the original event order. Its result must still fail on the same rule and be 1-minimal.
- `metrics/` aggregates labeled benchmark results, per-rule precision/recall/F1 and Wilson intervals, judge ECE, canary recall, latency percentiles, throughput, 429 rate, and shrink reduction ratio. `prometheus.py` exposes the in-process metrics.
- `synth/` creates reproducible clean and violating transcript event streams from a seed and an explicitly selected tune or holdout paraphrase bank; the fleet simulator applies Poisson arrivals and timezone spread.
- `api/` is an app factory with lifespan-managed workers and canary injector. Pydantic v2 validation fronts the versioned routes; errors use RFC 7807 `application/problem+json`; successful and error responses include the active `policy_version`. FastAPI publishes `/docs`.

## Event and verdict lifecycle

1. A client submits a complete call, a batch, or an event append. Validation checks required identifiers, sequence, event type, speaker, source timestamp, and call metadata needed by the enabled invariants.
2. Ingest rejects conflicting duplicate sequence values; an identical `(call_id, seq)` replay is a no-op. Events inside the configured reorder window are persisted and evaluated in sequence order. Data outside the window follows the configured typed error path rather than silently changing an existing verdict.
3. The worker runs each enabled monitor on each event, then calls `on_end` once a call-end event is present. Streaming and batch use the same monitor transition function.
4. Tier decisions preserve evidence spans and rule IDs. A clean complete call becomes `PASS`; a detected violation becomes `VIOLATION`; uncertainty or any evaluator failure becomes `NEEDS_REVIEW`.
5. Transcript text is normalized for matching. Sensitive values detected by the PII monitor are redacted before persistence. Matching/evidence generation happens before redaction in memory; persisted text and evidence must not reintroduce the matched secret.
6. Verdict, violations, policy identity, and ledger receipt are committed through the repository. Replaying a completed call returns its existing verdict and does not create another ledger entry.
7. Reviewers can list, claim, and resolve review items. Resolved labels are used for measured precision and calibration; synthetic held-out labels remain the benchmark ground truth.

## Route responsibilities

| Route | Responsibility |
|---|---|
| `POST /v1/calls` | Validate and enqueue one complete call. |
| `POST /v1/calls/batch` | Validate and enqueue a bounded batch. |
| `POST /v1/calls/{id}/events` | Append streaming events idempotently. |
| `GET /v1/calls/{id}/verdict` | Read the canonical verdict and its policy version. |
| `GET /v1/violations` | Filter by rule, severity, agent, campaign, and time; use cursor pagination. |
| `POST /v1/calls/{id}/shrink` | Return a minimized trace preserving the same rule violation. |
| `GET /v1/canary/status`, `POST /v1/canary/run` | Read per-rule canary recall/intervals or run configured synthetic canaries. |
| `GET /v1/ledger/verify`, `GET /v1/receipts/{verdict_id}` | Verify the chain or retrieve a receipt. |
| Review routes | List, claim, and resolve Tier 3 items. |
| Policy routes | Read policy/rules or request atomic reload. |
| Stats routes | Read overview, rule, and agent metrics. |
| `GET /v1/stream/violations` | Stream violations through server-sent events. |
| `/healthz`, `/readyz`, `/metrics` | Liveness, readiness, and Prometheus exposition. |

## Configuration and reproducibility

Policy semantics and safety thresholds belong in `policies/policy.v1.yaml`; process settings such as queue capacity, worker count, TTL, and budgets belong in validated environment-backed settings. Sample data generation is seeded and checked in. The tune and holdout banks are separate; the holdout bank is used only for reported final generalization metrics. `make run` runs the offline demo; `make serve`, `make test`, `make bench`, `make lint`, and `make lock` expose the other requested workflows. The Python dependency lock uses exact versions and hashes. The container uses a non-root runtime and a pinned base image.

## Prompt consistency decisions to settle before implementation

1. The challenge brief defines five problem statements, but this backend prompt references Problem 4 as a low-latency smart order router and cites Problems 7 and 10. The implementation follows the title in this prompt, AI Voice Agent Safety & Invariant Verification, and the eleven explicitly enumerated INV-001 through INV-011.
2. The prompt requires no network at runtime while also listing an optional Anthropic-backed judge. Offline execution remains the default and the only `make run` path. The external judge must not be enabled until the allowed runtime network boundary is clarified; its module can implement the listed judge interface and explicit offline/fail-closed behavior without making network calls in the demo.
3. “All parameters live in policy YAML” conflicts with environment-backed worker/queue/budget settings. Safety rule parameters are policy data; operational process settings are environment configuration. Policy fields must not be duplicated as hardcoded monitor constants.
4. The final schema gives `Dockerfile` or a pinned lockfile as an alternative, while the hard constraints require both a Dockerfile and lockfile. This design includes both. The README may document the requested digest placeholder, but a buildable release image needs a real immutable digest.
5. `/policy/reload` in the hot-reload bullet is unversioned while the API list uses `/v1/policy/reload`; the versioned route is used here. RFC 7807 errors also carry `policy_version`, as required for every response.
6. “Every invariant has a unit and adversarial test” is read as at least one of each for every INV-001–INV-011, in addition to the listed property, integration, concurrency, and metamorphic proofs.

