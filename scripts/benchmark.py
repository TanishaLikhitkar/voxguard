import argparse
import json
import math
import statistics
import time

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from uuid import uuid4

from voxguard.gateway import SafetyGateway
from voxguard.models import VoiceAgentEvent


ROOT = Path(__file__).resolve().parents[1]
EVENT_TEMPLATE = ROOT / "examples" / "valid_event.json"


def create_event(index):
    data = json.loads(EVENT_TEMPLATE.read_text(encoding="utf-8"))

    data["event_id"] = str(uuid4())
    data["conversation_id"] = f"benchmark-conversation-{index}"

    return VoiceAgentEvent.model_validate(data)


def run_benchmark(total_events, workers):
    gateway = SafetyGateway()
    events = [create_event(i) for i in range(total_events)]

    def process_event(event):
        start = time.perf_counter()
        result = gateway.process(event)
        latency_ms = (time.perf_counter() - start) * 1000

        return {
            "latency_ms": latency_ms,
            "executed": result.executed,
        }

    start_time = time.perf_counter()

    with ThreadPoolExecutor(max_workers=workers) as executor:
        results = list(executor.map(process_event, events))

    elapsed = time.perf_counter() - start_time

    latencies = [item["latency_ms"] for item in results]
    sorted_latencies = sorted(latencies)

    p95_index = max(
        0,
        math.ceil(0.95 * len(sorted_latencies)) - 1,
    )

    executed = sum(item["executed"] for item in results)

    return {
        "events": total_events,
        "workers": workers,
        "duration_seconds": round(elapsed, 4),
        "throughput_events_per_second": round(
            total_events / elapsed, 2
        ),
        "average_latency_ms": round(statistics.mean(latencies), 4),
        "median_latency_ms": round(statistics.median(latencies), 4),
        "p95_latency_ms": round(sorted_latencies[p95_index], 4),
        "executed_events": executed,
        "blocked_events": total_events - executed,
        "audit_records": gateway.audit_logger.count(),
        "execution_count": gateway.execution_count,
    }


def main():
    parser = argparse.ArgumentParser(
        description="VoxGuard concurrency benchmark"
    )

    parser.add_argument("--events", type=int, default=1000)
    parser.add_argument(
        "--workers",
        type=int,
        nargs="+",
        default=[1, 2, 4, 8],
    )

    args = parser.parse_args()

    if args.events < 1:
        parser.error("--events must be at least 1")

    if any(worker < 1 for worker in args.workers):
        parser.error("Every worker count must be at least 1")

    benchmark_results = []

    for worker_count in args.workers:
        print(f"Running {args.events} events with {worker_count} workers...")

        result = run_benchmark(args.events, worker_count)
        benchmark_results.append(result)

        print(json.dumps(result, indent=2))

    output_dir = ROOT / "artifacts"
    output_dir.mkdir(parents=True, exist_ok=True)

    output_file = output_dir / "benchmark.json"

    output_file.write_text(
        json.dumps(benchmark_results, indent=4),
        encoding="utf-8",
    )

    print(f"\nBenchmark results saved to: {output_file}")


if __name__ == "__main__":
    main()