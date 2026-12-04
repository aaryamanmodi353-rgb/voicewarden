# VoiceWarden frontend

Desktop operations console for the existing VoiceWarden API. The app is in `frontend/`, Vite outputs `frontend/dist`, and FastAPI serves that folder at `/` when it exists. The interface targets desktop widths from 1280px and degrades to a narrower tablet layout.

## Run and build

Use Node `24.11.1` and npm `11.10.1`, matching the exact versions in `package.json`. Dependencies are exact-pinned and `package-lock.json` is committed; install with `npm ci`.

```powershell
cd frontend
npm ci
npm run dev
```

The Vite server proxies `/v1`, `/healthz`, `/readyz`, and `/metrics` to `http://localhost:8000`. Start the API separately. For a frontend-only local workflow, `npm run dev:mock` uses development-only MSW fixtures; fixtures live in `src/mocks/` and follow the response shapes validated by the app. Production code only contacts the same-origin backend.

```powershell
npm run typecheck
npm run lint
npm run test
npm run build
npm run preview
```

`npm run test:e2e` runs the Playwright smoke suite with Vite in mock mode. The browser must be installed for Playwright (`npx playwright install chromium`). At repository root, `make frontend-build`, `make frontend-dev`, and `make frontend-test` provide the matching targets. `make run` builds the UI where Node is installed, seeds the configured database with checked-in sample calls once, then starts the FastAPI service. In Docker, the Node build stage creates the assets; the Python runtime reuses those files and does not need npm.

## API code generation

`openapi.snapshot.json` is the committed OpenAPI snapshot from the backend's `/openapi.json`. Regenerate the frontend schema with:

```powershell
npm run gen:api
```

`src/api/schema.d.ts` is generated and must not be edited by hand. The `openapi-fetch` client uses it for paths and request bodies. Several backend handlers currently return `dict[str, Any]`, so OpenAPI cannot describe their response properties; `src/api/schemas.ts` validates those actual documented runtime payload shapes with Zod. Update the snapshot and runtime schemas together when the backend contract changes.

## Design and accessibility

- Inter and JetBrains Mono are bundled from `@fontsource`; no CDN or Google Fonts requests are used.
- Dark mode is the default; light and system themes are available. Surfaces use high contrast, local focus rings and solid fallbacks if backdrop filters are unsupported or reduced transparency is preferred.
- Live feed entries are announced politely. SSE input is Zod-validated, malformed messages are dropped and counted, reconnection backs off with jitter, and the retained buffer is capped at 500.
- Transcript and evidence strings are rendered as escaped React text. Evidence offsets create inline marks; raw HTML is never inserted.
- The table uses cursor-based paging, keyboard row navigation, density and column controls, and exports the filtered current result page.

## Backend contract questions

These are omitted from the UI where the current backend does not return the data; the frontend does not manufacture values for them.

- Overview does not return a 24-hour call window, time-series buckets, previous-window deltas, or latency percentiles. It returns cumulative verdict totals, mean latency and current queue depth.
- Violations rows do not include `agent_id`, `campaign_id`, detected tier, or detection timestamp. The filters exist on the API, but rows cannot populate those columns from the response.
- Canary status returns per-rule recall, correct/total counts, Wilson interval and drift alerts, but not the configured SLO value or a historical trend series. The chart marker shows the challenge's default 95% SLO.
- Shrink returns the minimal trace and event counts/ratio, but not the original event payloads or a human-readable explanation; a side-by-side deleted-row diff cannot be computed.
- Ledger verify returns `valid`, `first_broken_index`, and `entries_checked`; it does not return ordered entries, a head hash, duration, or expected/actual block hashes. Receipt lookup provides the immutable per-verdict hashes and timestamp.
- Review returns open and claimed items only. It omits queue age, escalation reason, resolved labels, and aggregate precision feedback.
- Policy returns version and content hash, but no loaded-at timestamp.
- Agent stats return only agent identifiers and violation counts; calls, violation rate, campaign, top rule and NEEDS_REVIEW counts are absent.
- Health/metrics expose one queue depth and the currently emitted Prometheus samples. There is no per-shard queue depth, HTTP 429 counter, throughput counter, latency histogram, or calibration bins/ECE.
- The canary run operation returns a completed result batch in one response; there is no progress stream for the request.

## Docker and FastAPI integration

The root `Dockerfile` builds the frontend in a pinned Node stage and copies `frontend/dist` into the Python runtime. The Node base uses tag `node:24.11.1-bookworm-slim` and Docker Hub multi-platform index digest `sha256:48abc13a19400ca3985071e287bd405a1d99306770eb81d61202fb6b65cf0b57`.

FastAPI integration in `src/yubiverify/api/app.py` mounts `SpaStaticFiles` after the API routes when `frontend/dist` exists. `src/yubiverify/api/static.py` falls back to `index.html` for client routes, sets `Cache-Control: public, max-age=31536000, immutable` on `assets/`, and `Cache-Control: no-cache` on the HTML shell.

```python
frontend_dist = Path(__file__).resolve().parents[3] / "frontend" / "dist"
if frontend_dist.is_dir():
    app.mount("/", SpaStaticFiles(directory=frontend_dist, html=True), name="frontend")
```

The root `Makefile` adds `frontend-build`, `frontend-dev`, and `frontend-test`; `make run` builds frontend assets and starts the seeded API.

## Future work

- Authentication and RBAC UI
- Multi-tenant switching
- Audio playback and waveform
- i18n beyond English
- Mobile-native layout
