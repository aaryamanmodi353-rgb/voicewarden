# Scaling and Deferred Work

## Measured baseline

The stated workload is approximately 100,000 calls/day, 1.2 calls/second average, and 12 calls/second at the assumed 10x peak. These are workload assumptions, not measured results. `scripts/bench.py` must measure actual tier-0/1 latency p50/p95/p99, sustained calls/second at 1x and 10x, 429 rate, holdout metrics, and shrinker reduction ratio on the demo machine. `reports/bench.md` records CPU, RAM, Python version, and random seed. No performance values are asserted before the benchmark runs.

## Expected first bottlenecks at 10x

1. **SQLite write serialization:** concurrent event and verdict writes share one SQLite database and can contend on its writer lock. Measure write wait and queue depth; retain batching and bounded queues. If measured saturation blocks the target, the prompt's deferred storage migration is the next step.
2. **Synchronous CPU work in async workers:** normalization, regex/checksum matching, shrinker predicates, and synthetic generation consume CPU. Measure per-stage time and event-loop lag. Keep shrink requests and benchmark generation out of the live ingest worker path as the route responsibilities already separate them; increase configured worker/shard counts only when the benchmark shows the benefit.
3. **Large calls and retained call state:** event volume per call drives memory, processing time, and SQLite growth. Use configured queue capacity and call-state TTL; report input bounds and abandoned-call eviction behavior in benchmark facts.
4. **Metrics and SSE fan-out:** per-event counters and simultaneous SSE consumers add in-process work. Measure at the stated 10x arrival rate and report throughput/429 behavior rather than assuming unlimited fan-out.

## Deferred exactly as directed

These are documented as future remediation only and are not part of the implementation: Kafka/Redpanda ingestion; PostgreSQL/ClickHouse storage; real ASR/audio analysis; a fine-tuned judge model; authentication/multi-tenancy. The repository interface is the storage seam for a later database implementation. The offline demo and default judge remain local, deterministic, and network-free.

