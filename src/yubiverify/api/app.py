"""FastAPI app factory and coordinated service lifecycle."""

import asyncio
import random
from contextlib import asynccontextmanager
from datetime import UTC, datetime, timedelta
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import structlog
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, ORJSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from yubiverify.api.routes.canary import router as canary_router
from yubiverify.api.routes.health import router as health_router
from yubiverify.api.routes.ingest import router as ingest_router
from yubiverify.api.routes.ledger import router as ledger_router
from yubiverify.api.routes.policy import router as policy_router
from yubiverify.api.routes.review import router as review_router
from yubiverify.api.routes.shrink import router as shrink_router
from yubiverify.api.routes.stats import router as stats_router
from yubiverify.api.routes.stream import router as stream_router
from yubiverify.api.routes.verdicts import router as verdict_router
from yubiverify.api.static import SpaStaticFiles
from yubiverify.canary.injector import CanaryInjector
from yubiverify.canary.scorer import CanaryScorer
from yubiverify.config import Settings, get_settings
from yubiverify.domain.errors import DomainError
from yubiverify.engine.judge.llm_judge import AnthropicJudge
from yubiverify.engine.judge.offline_judge import OfflineJudge
from yubiverify.engine.tiers import TieredEvaluator
from yubiverify.logging import configure_logging
from yubiverify.metrics.collector import MetricsCollector
from yubiverify.pipeline.call_state import CallStateStore
from yubiverify.pipeline.crossc_call_index import CrossCallIndex
from yubiverify.pipeline.ingest import IngestService
from yubiverify.pipeline.queue import ShardedQueue
from yubiverify.pipeline.worker import CallWorker
from yubiverify.policy.hot_reload import PolicyManager
from yubiverify.policy.loader import load_lexicons
from yubiverify.review.queue import ReviewQueue
from yubiverify.storage.sqlite_repo import SqliteRepository
from yubiverify.synth.generator import RULES, CallGenerator

logger = structlog.get_logger(__name__)


def create_app(settings: Settings | None = None) -> FastAPI:
    """Create an app with isolated queues, workers, and storage state."""
    config = settings or get_settings()
    configure_logging(config.log_level)
    policy_path = config.policy_path.resolve()
    policies = PolicyManager(policy_path, policy_path.parent / "schema.policy.json")
    repository = SqliteRepository(config.database_url)
    queue = ShardedQueue(min(config.queue_shards, config.worker_count), config.queue_capacity)
    call_state = CallStateStore(config.call_state_ttl_seconds)
    dnc_path = config.dnc_path.resolve()
    if not dnc_path.exists():
        dnc_path.parent.mkdir(parents=True, exist_ok=True)
        dnc_path.write_text("", encoding="utf-8")
    cross_call = CrossCallIndex(repository, dnc_path)
    if config.external_judge_enabled:
        judge = AnthropicJudge(
            config.anthropic_api_key or "",
            config.anthropic_model,
            config.judge_timeout_seconds,
            config.judge_budget,
        )
    else:
        threshold = float(policies.snapshot()["tiers"]["offline_judge_threshold"])
        judge = OfflineJudge(threshold)
    evaluator = TieredEvaluator(judge=judge)
    metrics = MetricsCollector()
    worker = CallWorker(queue, repository, evaluator, policy_path.parent, cross_call, metrics)
    ingest = IngestService(repository, queue, policies, call_state, config.reorder_window)
    canary_scorer = CanaryScorer(config.canary_window)
    policy_dir = policy_path.parent
    tune_bank = policy_dir.parent / "data" / "paraphrase_banks" / "tune.json"
    services = SimpleNamespace(
        settings=config,
        policies=policies,
        repository=repository,
        queue=queue,
        call_state=call_state,
        cross_call=cross_call,
        evaluator=evaluator,
        worker=worker,
        metrics=metrics,
        ingest=ingest,
        review=ReviewQueue(repository),
        canary_scorer=canary_scorer,
        canary_injector=CanaryInjector(config.canary_rate),
        policy_dir=policy_dir,
        tune_bank=tune_bank,
        canary_seed=9107,
    )

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        """Initialize storage, serve pending calls, and continuously sample canaries."""
        await repository.initialize()
        await repository.save_policy(policies.snapshot())
        app.state.ready = True
        worker_tasks = [
            asyncio.create_task(worker.run_shard(index)) for index in range(len(queue.queues))
        ]
        await ingest.replay_pending()
        stop = asyncio.Event()

        async def canary_loop() -> None:
            """Audit isolated synthetic calls at the configured sample rate."""
            rng = random.Random(413)
            generator = CallGenerator(tune_bank, seed=173)
            while not stop.is_set():
                await asyncio.sleep(1.0)
                await call_state.evict_expired()
                clean = generator.clean()
                rule_id = rng.choice(RULES)
                case = services.canary_injector.create(clean, rule_id, rng.random())
                if case is None:
                    continue
                policy = policies.snapshot()
                context: dict[str, Any] = {
                    "dnc_hashes": cross_call.dnc_hashes,
                    "attempts_today": 4 if rule_id == "INV-009" else 0,
                }
                verdict = await evaluator.evaluate(
                    case.call, policy, load_lexicons(policy, policy_dir), context
                )
                detected = next((item.rule_id for item in verdict.violations), None)
                await repository.record_canary(
                    case.expected_rule, detected, detected == case.expected_rule
                )
                canary_scorer.record(case.expected_rule, detected)
                await metrics.increment("canaries_run")

        async def demo_traffic_loop() -> None:
            """Feed one timestamped synthetic violation into the live demo periodically."""
            seed = int(datetime.now(UTC).timestamp())
            generator = CallGenerator(tune_bank, seed=seed)
            rng = random.Random(seed)
            while not stop.is_set():
                await asyncio.sleep(30)
                call = generator.violating(rng.choice(RULES))
                started_at = datetime.now(UTC)
                call = call.model_copy(
                    update={
                        "started_at": started_at,
                        "events": [
                            event.model_copy(
                                update={"timestamp": started_at + timedelta(seconds=event.seq)}
                            )
                            for event in call.events
                        ],
                    }
                )
                await ingest.submit_call(call)
                await metrics.increment("calls_accepted")

        canary_task = asyncio.create_task(canary_loop())
        demo_traffic_task = asyncio.create_task(demo_traffic_loop())
        try:
            yield
        finally:
            app.state.ready = False
            stop.set()
            canary_task.cancel()
            demo_traffic_task.cancel()
            for task in worker_tasks:
                task.cancel()
            await asyncio.gather(
                canary_task, demo_traffic_task, *worker_tasks, return_exceptions=True
            )
            await repository.close()

    app = FastAPI(
        title="Yubi Voice Agent Verification",
        version="1.0.0",
        lifespan=lifespan,
        default_response_class=ORJSONResponse,
    )
    app.state.services = services
    app.state.ready = False
    for route in (
        ingest_router,
        verdict_router,
        shrink_router,
        canary_router,
        ledger_router,
        review_router,
        policy_router,
        stats_router,
        stream_router,
        health_router,
    ):
        app.include_router(route)

    frontend_dist = Path(__file__).resolve().parents[3] / "frontend" / "dist"
    if frontend_dist.is_dir():
        app.mount(
            "/",
            SpaStaticFiles(directory=frontend_dist, html=True),
            name="frontend",
        )

    def problem(status: int, title: str, detail: str, code: str, request: Request) -> JSONResponse:
        """Create a policy-versioned RFC 7807 response."""
        return JSONResponse(
            status_code=status,
            media_type="application/problem+json",
            content={
                "type": "about:blank",
                "title": title,
                "status": status,
                "detail": detail,
                "code": code,
                "instance": request.url.path,
                "policy_version": policies.snapshot()["version"],
            },
        )

    @app.exception_handler(DomainError)
    async def domain_error_handler(request: Request, exc: DomainError) -> JSONResponse:
        """Render typed domain failures using RFC 7807."""
        return problem(
            exc.status_code, exc.code.replace("_", " ").title(), str(exc), exc.code, request
        )

    @app.exception_handler(RequestValidationError)
    async def validation_error_handler(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        """Render strict request-validation errors using RFC 7807."""
        return problem(
            422, "Request validation failed", str(exc.errors()), "validation_error", request
        )

    @app.exception_handler(StarletteHTTPException)
    async def http_error_handler(request: Request, exc: StarletteHTTPException) -> JSONResponse:
        """Render framework HTTP errors using RFC 7807."""
        return problem(exc.status_code, "HTTP error", str(exc.detail), "http_error", request)

    @app.exception_handler(Exception)
    async def unexpected_error_handler(request: Request, exc: Exception) -> JSONResponse:
        """Hide implementation details in unexpected server errors."""
        logger.exception("unhandled_api_error", path=request.url.path)
        return problem(
            500,
            "Internal server error",
            "The request could not be completed.",
            "internal_error",
            request,
        )

    return app
