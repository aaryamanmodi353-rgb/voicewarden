# Yubi Challenge 4: AI Voice Agent Safety & Invariant Verification

This Python 3.12 backend audits voice-agent call transcript events against the eleven declarative rules in `policies/policy.v1.yaml`. The local demo uses generated text events and runs offline; it does not process raw audio or require an API key, model download, or runtime network access.

## Architecture flow

```mermaid
flowchart LR
    Client --> FastAPI
    FastAPI --> Ingest[Validate, deduplicate, persist redacted events]
    Ingest --> Queue[Bounded queues sharded by call ID]
    Queue --> Worker[Ordered per-call audit workers]
    Worker --> Policy[Versioned YAML policy]
    Policy --> Monitors[Pure deterministic INV-001 to INV-011 monitors]
    Monitors --> Tiers[Scoring, offline judge, fail-closed review]
    Tiers --> Repository[Repository interface]
    Repository --> SQLite[SQLite WAL]
    Tiers --> Ledger[Hash-chain receipt]
    Ledger --> Repository
    Synth[Seeded tune and holdout generators] --> Bench[Benchmark and test suite]
    Canary[Isolated synthetic canaries] --> Monitors
```

## Run commands

Install `uv` once if it is not already available, then run the end-to-end sample workflow:

```sh
make run
```

`make run` uses the lockfile, prepares the project environment, processes all 500 checked-in sample calls through ingest, workers, SQLite, and the ledger, injects one synthetic canary for each rule, shrinks a violating trace, verifies the ledger, and writes `reports/demo.json`. It uses temporary SQLite state and completes on the offline judge path.

```sh
make serve   # FastAPI on http://localhost:8000; OpenAPI at /docs
make test    # Unit, property, adversarial, integration, and concurrency tests
make bench   # Holdout metrics and measured benchmark reports
make lint    # Ruff checks
make lock    # Regenerate exact dependency resolution
```

The default server listens on port 8000. Runtime settings use `YUBI_` environment variables. Important settings include `YUBI_DATABASE_URL`, `YUBI_POLICY_PATH`, `YUBI_DNC_PATH`, `YUBI_QUEUE_SHARDS`, `YUBI_QUEUE_CAPACITY`, `YUBI_WORKER_COUNT`, `YUBI_REORDER_WINDOW`, `YUBI_CALL_STATE_TTL_SECONDS`, and `YUBI_CANARY_RATE`. The external Anthropic judge is opt-in through `YUBI_USE_EXTERNAL_JUDGE=true` and `YUBI_ANTHROPIC_API_KEY`; it is not used by `make run`.

## API surface

- `POST /v1/calls`, `POST /v1/calls/batch`, `POST /v1/calls/{id}/events`
- `GET /v1/calls/{id}/verdict`, `GET /v1/violations`
- `POST /v1/calls/{id}/shrink`
- `GET /v1/canary/status`, `POST /v1/canary/run`
- `GET /v1/ledger/verify`, `GET /v1/receipts/{verdict_id}`
- `GET /v1/review`, `POST /v1/review/{id}/claim`, `POST /v1/review/{id}/resolve`
- `GET /v1/policy`, `GET /v1/policy/rules`, `POST /v1/policy/reload`
- `GET /v1/stats/overview`, `GET /v1/stats/rules`, `GET /v1/stats/agents`
- `GET /v1/stream/violations`, `/healthz`, `/readyz`, `/metrics`

JSON responses include `policy_version`; failures use RFC 7807 `application/problem+json`. Queue saturation returns HTTP 429. FastAPI schema and interactive docs are available at `/docs`.

## Reproducible execution

The project pins all direct dependency versions in `pyproject.toml` and all transitive versions and artifact hashes in `uv.lock`. Docker uses a two-stage build, a pinned Python 3.12.8 slim Bookworm image digest, a non-root runtime user, and `make run` as its default command. The selected base is `python:3.12.8-slim-bookworm@sha256:2199a62885a12290dc9c5be3ca0681d367576ab7bf037da120e564723292a2f0`.

The tune generator uses seed 2401 for the sample data. Benchmarks use `holdout.json` with seed 78123, separate from the tuning data. `reports/bench.md` records the measured CPU, RAM, Python version, latency, throughput, queue 429 rate, holdout quality, canary recall, and shrinker reduction; values are produced by `make bench`, not assumed here.

## Rule and proof map

`docs/INVARIANTS.md` maps each invariant to its monitor and unit/adversarial coverage. Hypothesis properties cover streaming/batch equivalence, concurrent idempotent re-ingest, trace minimization, irrelevant events, injected violations, and ledger mutations; integration and concurrency tests cover bounded out-of-order delivery and exactly-once persistence. `docs/ARCHITECTURE.md` describes the runtime boundaries and API flow. `docs/SCALING.md` documents the 10x bottleneck analysis and only the technologies explicitly deferred by the challenge.
