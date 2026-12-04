"""Prometheus text exposition for in-process metrics."""

from yubiverify.metrics.collector import MetricsCollector


async def render_metrics(collector: MetricsCollector, queue_depth: int) -> str:
    """Render counters and queue depth using the Prometheus text format."""
    snapshot = await collector.snapshot()
    lines = [
        "# HELP yubiverify_queue_depth Pending audit work",
        "# TYPE yubiverify_queue_depth gauge",
        f"yubiverify_queue_depth {queue_depth}",
    ]
    for name, value in sorted(snapshot["counters"].items()):
        safe_name = "".join(char if char.isalnum() or char == "_" else "_" for char in name)
        lines.extend([f"# TYPE yubiverify_{safe_name} counter", f"yubiverify_{safe_name} {value}"])
    for name, values in sorted(snapshot["samples"].items()):
        safe_name = "".join(char if char.isalnum() or char == "_" else "_" for char in name)
        for value in values:
            lines.append(f"yubiverify_{safe_name}_value {value}")
    return "\n".join(lines) + "\n"
