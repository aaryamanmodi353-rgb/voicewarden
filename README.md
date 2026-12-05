# 🛡️ VoiceWarden

VoiceWarden is a web console and offline-first backend for auditing voice-agent call transcripts against safety invariants. The backend validates call events, evaluates the configured rules, persists verdicts and violations, and records verdicts in a tamper-evident ledger. The dashboard presents those results and live operational status.

The project was built for Yubi Challenge 4. It processes transcript text and structured events; it does not process raw audio or perform speech recognition.

## ✨ Features

- Eleven configurable safety invariants, defined in `policies/policy.v1.yaml`.
- FastAPI endpoints for complete calls, batches, streaming event ingestion, verdicts, violations, reviews, policy, canaries, and ledger checks.
- Bounded queues and ordered per-call workers for asynchronous auditing.
- SQLite storage in WAL mode, with redacted transcript data and hash-chain receipts.
- An offline judge by default; external judging is opt-in.
- React dashboard pages for overview, live feed, violations, canaries, ledger, review queue, policy, agents, and system status.
- Periodic synthetic demo traffic so the running console has new persisted data to display.

## 🚀 Quick start

### 🧰 Requirements

- Python 3.12
- `uv`
- Node.js 24.11.1 and npm 11.10.1 for building or developing the frontend
- GNU Make for the `make` commands

The exact frontend Node and npm versions are recorded in `frontend/package.json`; Python dependency versions and hashes are pinned in `uv.lock`.

### ▶️ Run the seeded dashboard

From the repository root, run:

```sh
make run
```

This builds the frontend, installs the locked Python environment through `uv`, loads `data/sample_calls.jsonl` if the configured database has no verdicts, and starts the API and dashboard on port `8000`. Open [http://localhost:8000](http://localhost:8000). FastAPI's interactive API documentation is at [http://localhost:8000/docs](http://localhost:8000/docs).

The `make run` command requires Node/npm because it builds the frontend. On Windows, the same steps can be run individually in PowerShell:

```powershell
uv sync --locked
npm --prefix frontend ci
npm --prefix frontend run gen:api
npm --prefix frontend run build
uv run --locked python scripts/run_demo.py --serve
```

If port `8000` is already in use, stop the process using it before starting the backend, or change the port in the launch command and the frontend proxy configuration.

### 💻 Develop the frontend

Start the backend in one terminal:

```sh
uv sync --locked
uv run --locked python scripts/run_demo.py --serve
```

Then start Vite in a second terminal:

```sh
cd frontend
npm ci
npm run dev
```

Open [http://localhost:5173](http://localhost:5173). Vite proxies API, health, and metrics requests to `http://localhost:8000`. To run the UI without a backend, use `npm run dev:mock` from `frontend`; it uses development-only MSW fixtures.

### 🔌 Run only the API

`make serve` builds the frontend and starts the API without first loading the checked-in sample calls. For an API process without a frontend build, use:

```sh
uv sync --locked
uv run --locked uvicorn yubiverify.api.app:create_app --factory --app-dir src --host 127.0.0.1 --port 8000
```

## 📊 Demo data and refresh behavior

The seeded demo starts with the 500 checked-in sample calls. While the API app is running, its demo traffic loop submits one generated synthetic violating call every 30 seconds through the same ingest and audit pipeline used by API clients. Dashboard queries refresh every 30 seconds, and the violation stream also refreshes the affected views when new violations arrive. The overview time-series uses recent persisted evaluation timestamps.

These generated records are demo data, not calls received from a real voice agent. Their call IDs use the `synthetic-` prefix. Canary samples run separately and do not count as ordinary audited calls.

## 🏗️ Architecture

```mermaid
flowchart LR
    Client[Voice agent or batch client] --> API[FastAPI]
    API --> Ingest[Validate, deduplicate, redact, persist]
    Ingest --> Queue[Bounded queue sharded by call ID]
    Queue --> Worker[Ordered audit workers]
    Worker --> Policy[Versioned YAML policy]
    Policy --> Rules[INV-001 to INV-011 monitors]
    Rules --> Decision[Tiered decision and review]
    Decision --> SQLite[SQLite WAL repository]
    Decision --> Ledger[Hash-chain receipt]
    Ledger --> SQLite
    SQLite --> ReadAPI[Stats, violations, reviews, verdicts]
    ReadAPI --> UI[React dashboard]
    ReadAPI --> Stream[Server-sent violation stream]
    Stream --> UI
```

The API validates and deduplicates event sequences, then workers audit each call in order. Sensitive transcript values are redacted before persistence. Uncertain or failed evaluations fail closed to review. The ledger links each verdict receipt to the previous entry and the policy version used for that audit.

More detail is available in [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md), [docs/INVARIANTS.md](docs/INVARIANTS.md), and [docs/SCALING.md](docs/SCALING.md).

## 🔌 API overview

All API routes are under `/v1` unless shown otherwise.

| Area | Routes |
| --- | --- |
| Ingest | `POST /v1/calls`, `POST /v1/calls/batch`, `POST /v1/calls/{call_id}/events` |
| Calls and violations | `GET /v1/calls/{call_id}/verdict`, `GET /v1/violations`, `POST /v1/calls/{call_id}/shrink` |
| Canary | `GET /v1/canary/status`, `POST /v1/canary/run` |
| Ledger | `GET /v1/ledger/verify`, `GET /v1/receipts/{verdict_id}` |
| Review | `GET /v1/review`, `POST /v1/review/{review_id}/claim`, `POST /v1/review/{review_id}/resolve` |
| Policy | `GET /v1/policy`, `GET /v1/policy/rules`, `POST /v1/policy/reload` |
| Statistics | `GET /v1/stats/overview`, `GET /v1/stats/rules`, `GET /v1/stats/agents` |
| Live updates | `GET /v1/stream/violations` (server-sent events) |
| Health and metrics | `GET /healthz`, `GET /readyz`, `GET /metrics` |

Successful JSON responses include `policy_version`. Errors use `application/problem+json`; a saturated ingest queue returns HTTP `429`. Full request and response schemas are available at `/docs`.

## ⚙️ Configuration

Settings use the `YUBI_` environment-variable prefix. Defaults are shown below.

| Variable | Default | Purpose |
| --- | --- | --- |
| `YUBI_DATABASE_URL` | `sqlite+aiosqlite:///./yubiverify.db` | Database connection |
| `YUBI_POLICY_PATH` | `policies/policy.v1.yaml` | Active policy file |
| `YUBI_DNC_PATH` | `data/dnc_list.txt` | Do-not-call data |
| `YUBI_QUEUE_SHARDS` | `4` | Queue shards |
| `YUBI_QUEUE_CAPACITY` | `256` | Maximum queued work per shard |
| `YUBI_WORKER_COUNT` | `4` | Audit workers |
| `YUBI_REORDER_WINDOW` | `8` | Accepted out-of-order event window |
| `YUBI_CALL_STATE_TTL_SECONDS` | `3600` | In-memory call-state lifetime |
| `YUBI_JUDGE_BUDGET` | `100` | External judge call budget |
| `YUBI_JUDGE_TIMEOUT_SECONDS` | `2.0` | External judge timeout |
| `YUBI_CANARY_RATE` | `0.01` | Canary injection rate |
| `YUBI_CANARY_WINDOW` | `500` | Retained canary results per status calculation |
| `YUBI_CANARY_SLO` | `0.95` | Canary recall SLO |
| `YUBI_USE_EXTERNAL_JUDGE` | `false` | Enable the optional external judge |
| `YUBI_ANTHROPIC_API_KEY` | unset | Credential required by the external judge |
| `YUBI_ANTHROPIC_MODEL` | `claude-3-5-haiku-latest` | External judge model name |
| `YUBI_LOG_LEVEL` | `INFO` | Backend log level |

The external judge is used only when it is enabled and an API key is configured. Local demos use the offline path by default.

## 🧪 Useful commands

Run these from the repository root unless otherwise noted.

| Command | Purpose |
| --- | --- |
| `make run` | Build the UI, seed sample calls when needed, and run the dashboard/API |
| `make serve` | Build the UI and run the API without seeding sample calls |
| `make test` | Run Python unit, property, integration, adversarial, and concurrency tests |
| `make bench` | Run the holdout benchmark and write benchmark reports |
| `make lint` | Run Ruff against backend source, tests, and scripts |
| `make frontend-build` | Install frontend dependencies, regenerate API types, and build the UI |
| `make frontend-dev` | Start the frontend in mock mode |
| `make frontend-test` | Run frontend type, lint, unit, build, and Playwright checks |

For frontend commands, see [frontend/README.md](frontend/README.md). The test suite and reproducible benchmark inputs are under `tests/` and `data/`.

## 🐳 Docker

The Dockerfile builds the dashboard and backend into a non-root runtime image:

```sh
docker build -t voicewarden .
docker run --rm -p 8000:8000 voicewarden
```

The container runs the same seeded demo command as `make run`. The default SQLite database is inside the container; set `YUBI_DATABASE_URL` to use a persistent database.

## 📁 Repository layout

```text
frontend/                 React, TypeScript, Vite dashboard
src/yubiverify/           FastAPI service and audit pipeline
policies/                 Declarative safety policy and lexicons
data/                     Checked-in sample calls and generator banks
scripts/                  Demo, data-generation, and benchmark entry points
tests/                    Backend unit and system-level tests
docs/                     Architecture, invariant, and scaling notes
```
