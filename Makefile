.PHONY: run serve test bench lint lock frontend-build frontend-dev frontend-test

frontend-build:
	@if command -v npm >/dev/null 2>&1; then cd frontend && npm ci && npm run gen:api && npm run build; elif [ -f frontend/dist/index.html ]; then echo "Using frontend assets built in the Docker Node stage"; else echo "Node/npm is required to build frontend assets" >&2; exit 1; fi

frontend-dev:
	cd frontend && npm ci && npm run dev:mock

frontend-test:
	cd frontend && npm ci && npm run typecheck && npm run lint && npm run test && npm run build && npm run test:e2e

run: frontend-build
	uv run --locked python scripts/run_demo.py --serve

serve: frontend-build
	uv run --locked uvicorn yubiverify.api.app:create_app --factory --host 0.0.0.0 --port 8000

test:
	uv run --locked --extra dev pytest

bench:
	uv run --locked python scripts/bench.py

lint:
	uv run --locked --extra dev ruff check src tests scripts

lock:
	uv lock
