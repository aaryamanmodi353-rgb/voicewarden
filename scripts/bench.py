"""Measure holdout quality, latency, throughput, canaries, and shrinker output."""

import asyncio
import json
import os
import platform
import sys
import time
from pathlib import Path

from yubiverify.canary.mutators import inject
from yubiverify.canary.scorer import CanaryScorer
from yubiverify.config import Settings
from yubiverify.domain.events import CallRecord
from yubiverify.engine.judge.offline_judge import OfflineJudge
from yubiverify.engine.tiers import TieredEvaluator
from yubiverify.metrics.stats import (
    average_reduction_ratio,
    classification_metrics,
    expected_calibration_error,
    latency_percentiles,
)
from yubiverify.policy.loader import load_lexicons, load_policy
from yubiverify.policy.registry import evaluate_rules
from yubiverify.shrinker.ddmin import minimize
from yubiverify.synth.generator import RULES, CallGenerator

ROOT = Path(__file__).resolve().parents[1]
SEED = 78123


def memory_gb() -> float | None:
    """Read total physical RAM using platform APIs."""
    if sys.platform == "win32":
        import ctypes

        class MemoryStatus(ctypes.Structure):
            """Windows memory status record."""

            _fields_ = [
                ("length", ctypes.c_ulong),
                ("memory_load", ctypes.c_ulong),
                ("total_phys", ctypes.c_ulonglong),
                ("avail_phys", ctypes.c_ulonglong),
                ("total_page", ctypes.c_ulonglong),
                ("avail_page", ctypes.c_ulonglong),
                ("total_virtual", ctypes.c_ulonglong),
                ("avail_virtual", ctypes.c_ulonglong),
                ("avail_extended", ctypes.c_ulonglong),
            ]

        status = MemoryStatus()
        status.length = ctypes.sizeof(status)
        return (
            status.total_phys / (1024**3)
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status))
            else None
        )
    if hasattr(os, "sysconf"):
        return os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") / (1024**3)
    return None


async def run() -> dict[str, object]:
    """Evaluate only the held-out bank and write actual measured results."""
    policy = load_policy(ROOT / "policies/policy.v1.yaml", ROOT / "policies/schema.policy.json")
    lexicons = load_lexicons(policy, ROOT / "policies")
    settings = Settings(
        policy_path=ROOT / "policies/policy.v1.yaml", dnc_path=ROOT / "data/dnc_list.txt"
    )
    generator = CallGenerator(ROOT / "data/paraphrase_banks/holdout.json", seed=SEED)
    holdout = generator.batch(500, clean_fraction=0.5)
    evaluator = TieredEvaluator(OfflineJudge(float(policy["tiers"]["offline_judge_threshold"])))
    truths: list[str | None] = []
    predictions: list[str | None] = []
    latencies: list[float] = []
    confidences: list[float] = []
    calibration_labels: list[bool] = []
    reductions: list[tuple[int, int]] = []
    scorer = CanaryScorer(settings.canary_window)

    async def evaluate(call: CallRecord, expected: str | None) -> tuple[str | None, float]:
        """Evaluate a call with synthetic cross-call context."""
        context = {
            "dnc_hashes": {"dnc-canary-hash"},
            "attempts_today": 4 if expected == "INV-009" else 0,
        }
        started = time.perf_counter()
        verdict = await evaluator.evaluate(call, policy, lexicons, context)
        elapsed_ms = (time.perf_counter() - started) * 1000
        detected = next((item.rule_id for item in verdict.violations), None)
        if verdict.violations:
            confidences.append(verdict.violations[0].confidence)
            calibration_labels.append(detected == expected)
        return detected, elapsed_ms

    started = time.perf_counter()
    for call, truth in holdout:
        pred, latency = await evaluate(call, truth)
        truths.append(truth)
        predictions.append(pred)
        latencies.append(latency)
        if truth:
            original = call.canonical_events()
            context = {
                "dnc_hashes": {"dnc-canary-hash"} if truth == "INV-003" else set(),
                "attempts_today": 4 if truth == "INV-009" else 0,
            }

            def still_fails(events, call=call, context=context, truth=truth):
                candidate = call.model_copy(update={"events": list(events)})
                found, _ = evaluate_rules(candidate, policy, lexicons, context)
                return truth in {item.rule_id for item in found}

            minimized = minimize(original, still_fails)
            reductions.append((len(original), len(minimized)))
    one_x_seconds = time.perf_counter() - started
    one_x = len(holdout) / max(one_x_seconds, 1e-9)

    ten_x_calls = generator.batch(5000, clean_fraction=0.5)
    ten_x_started = time.perf_counter()
    for call, truth in ten_x_calls:
        await evaluate(call, truth)
    ten_x_seconds = time.perf_counter() - ten_x_started
    ten_x = len(ten_x_calls) / max(ten_x_seconds, 1e-9)
    queue_rates = {
        "1x": await queue_429_rate(
            holdout, evaluator, policy, lexicons, batch_size=2, capacity=settings.queue_capacity
        ),
        "10x": await queue_429_rate(
            ten_x_calls,
            evaluator,
            policy,
            lexicons,
            batch_size=12,
            capacity=settings.queue_capacity,
        ),
    }

    for rule in RULES:
        clean = CallGenerator(
            ROOT / "data/paraphrase_banks/tune.json", seed=500 + int(rule[-3:])
        ).clean()
        canary = inject(clean, rule)
        detected, _ = await evaluate(canary, rule)
        scorer.record(rule, detected)
    metrics = classification_metrics(truths, predictions, RULES)
    results: dict[str, object] = {
        "environment": {
            "platform": platform.platform(),
            "cpu": platform.processor() or platform.machine(),
            "logical_cpus": os.cpu_count(),
            "ram_gib": memory_gb(),
            "python": platform.python_version(),
            "seed": SEED,
        },
        "holdout": {
            "paraphrase_bank": "holdout.json",
            "sample_count": len(holdout),
            "per_rule": metrics,
            "judge_ece": expected_calibration_error(confidences, calibration_labels),
        },
        "canary_live_recall": scorer.summary(),
        "latency_ms": latency_percentiles(latencies),
        "throughput_calls_per_second": {"1x": one_x, "10x": ten_x},
        "queue_429_rate": queue_rates,
        "shrinker_average_reduction_ratio": average_reduction_ratio(reductions),
        "workload": {
            "1x_calls": len(holdout),
            "10x_calls": len(ten_x_calls),
            "10x_elapsed_seconds": ten_x_seconds,
        },
    }
    (ROOT / "reports/bench.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    (ROOT / "reports/bench.md").write_text(render_markdown(results), encoding="utf-8")
    return results


async def queue_429_rate(calls, evaluator, policy, lexicons, batch_size, capacity):
    """Measure bounded queue rejection with shaped 1x/10x arrival batches."""
    queue: asyncio.Queue = asyncio.Queue(maxsize=capacity)
    rejected = 0
    sentinel = object()

    async def consume():
        while True:
            item = await queue.get()
            try:
                if item is sentinel:
                    return
                call, truth = item
                context = {
                    "dnc_hashes": {"dnc-canary-hash"} if truth == "INV-003" else set(),
                    "attempts_today": 4 if truth == "INV-009" else 0,
                }
                await evaluator.evaluate(call, policy, lexicons, context)
            finally:
                queue.task_done()

    consumers = [asyncio.create_task(consume()) for _ in range(4)]
    for start in range(0, len(calls), batch_size):
        for item in calls[start : start + batch_size]:
            try:
                queue.put_nowait(item)
            except asyncio.QueueFull:
                rejected += 1
        await asyncio.sleep(0)
    await queue.join()
    for _ in consumers:
        await queue.put(sentinel)
    await asyncio.gather(*consumers)
    return {
        "rejected": rejected,
        "attempted": len(calls),
        "rate": rejected / len(calls) if calls else 0.0,
        "arrival_batch_size": batch_size,
        "queue_capacity": capacity,
    }


def render_markdown(results: dict[str, object]) -> str:
    """Render a concise reproducible benchmark report."""
    env = results["environment"]
    lines = [
        "# Benchmark Results",
        "",
        "## Environment",
        "",
        f"- Platform: {env['platform']}",
        f"- CPU: {env['cpu']} ({env['logical_cpus']} logical cores)",
        f"- RAM: {env['ram_gib']} GiB",
        f"- Python: {env['python']}",
        f"- Seed: {env['seed']}",
        "",
        "## Holdout Metrics",
        "",
        f"- Dataset: {results['holdout']['paraphrase_bank']} ({results['holdout']['sample_count']} calls)",
        f"- Judge ECE: {results['holdout']['judge_ece']:.6f}",
        "",
        "| Rule | Precision | Precision 95% CI | Recall | Recall 95% CI | F1 |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for rule, values in results["holdout"]["per_rule"].items():
        lines.append(
            f"| {rule} | {values['precision']:.4f} | {values['precision_ci95']} | {values['recall']:.4f} | {values['recall_ci95']} | {values['f1']:.4f} |"
        )
    lines.extend(
        [
            "",
            "## Performance",
            "",
            f"- Latency p50/p95/p99 (ms): {results['latency_ms']}",
            f"- Throughput (calls/s): {results['throughput_calls_per_second']}",
            f"- Observed queue 429 rates: {results['queue_429_rate']}",
            f"- Canary recall: {results['canary_live_recall']}",
            f"- Shrinker mean reduction ratio: {results['shrinker_average_reduction_ratio']:.4f}",
            "",
        ]
    )
    return "\n".join(lines)


def main() -> None:
    """Run holdout benchmarks and print the machine-readable report."""
    print(json.dumps(asyncio.run(run()), indent=2))


if __name__ == "__main__":
    main()
