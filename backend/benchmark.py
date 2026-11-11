"""
High-Precision Pipeline Performance & Latency Benchmark Engine
Executes microsecond-resolution latency profiling across all tiers
and generates empirical p50, p95, p99 SLA verification metrics.
"""

import time
import numpy as np
from typing import Dict, Any, List

from edge.detector import EdgeAnomalyDetector
from backend.ml_engine import CloudMLEngine
from edge.buffer import EdgeRingBuffer

class PipelineBenchmarkRunner:
    def __init__(self, iterations: int = 50):
        self.iterations = iterations
        self.detector = EdgeAnomalyDetector(window_size=30)
        self.ml_engine = CloudMLEngine()
        self.buffer = EdgeRingBuffer(db_path="edge/data/benchmark_test.db")

    def run_benchmark(self) -> Dict[str, Any]:
        """Runs iterative benchmark runs and calculates percentiles."""
        t1_latencies_us: List[float] = []
        t2_latencies_ms: List[float] = []
        t3_latencies_ms: List[float] = []
        db_latencies_ms: List[float] = []
        total_latencies_ms: List[float] = []

        # Synthetic samples for benchmarking
        samples = []
        for i in range(self.iterations):
            samples.append({
                "device_id": f"benchmark-node-{i}",
                "timestamp": time.time(),
                "tick": i,
                "temperature": 26.5 + (i % 5) * 0.2,
                "humidity": 48.0 - (i % 4) * 0.3,
                "pressure": 101.3 + (i % 3) * 0.1,
                "vibration": 0.28 + (i % 6) * 0.02
            })

        for s in samples:
            cycle_start = time.perf_counter()

            # 1. Tier 1 Benchmark (microseconds)
            t0 = time.perf_counter()
            r1 = self.detector.evaluate_tier1(s)
            t1_us = (time.perf_counter() - t0) * 1_000_000.0
            t1_latencies_us.append(t1_us)

            # 2. Tier 2 Benchmark (milliseconds)
            t0 = time.perf_counter()
            r2 = self.detector.evaluate_tier2(s)
            t2_ms = (time.perf_counter() - t0) * 1000.0
            t2_latencies_ms.append(t2_ms)

            # 3. Local SQLite Ring-Buffer Write Benchmark (milliseconds)
            t0 = time.perf_counter()
            self.buffer.store_sample(s, r1, r2, sync_status="synced")
            db_ms = (time.perf_counter() - t0) * 1000.0
            db_latencies_ms.append(db_ms)

            # 4. Tier 3 Isolation Forest ML Benchmark (milliseconds)
            t0 = time.perf_counter()
            r3 = self.ml_engine.infer(s)
            t3_ms = (time.perf_counter() - t0) * 1000.0
            t3_latencies_ms.append(t3_ms)

            cycle_total_ms = (time.perf_counter() - cycle_start) * 1000.0
            total_latencies_ms.append(cycle_total_ms)

        def calc_stats(arr: List[float], unit: str) -> Dict[str, Any]:
            a = np.array(arr)
            return {
                "unit": unit,
                "min": round(float(np.min(a)), 3),
                "mean": round(float(np.mean(a)), 3),
                "p50": round(float(np.percentile(a, 50)), 3),
                "p95": round(float(np.percentile(a, 95)), 3),
                "p99": round(float(np.percentile(a, 99)), 3),
                "max": round(float(np.max(a)), 3),
            }

        return {
            "iterations": self.iterations,
            "timestamp": time.time(),
            "tier1_edge_bound_checks": calc_stats(t1_latencies_us, "microseconds (µs)"),
            "tier2_edge_statistical_checks": calc_stats(t2_latencies_ms, "milliseconds (ms)"),
            "tier3_cloud_isolation_forest": calc_stats(t3_latencies_ms, "milliseconds (ms)"),
            "edge_sqlite_ring_buffer_write": calc_stats(db_latencies_ms, "milliseconds (ms)"),
            "end_to_end_pipeline": calc_stats(total_latencies_ms, "milliseconds (ms)"),
            "sla_verification": {
                "tier1_sub_millisecond_compliant": bool(np.percentile(t1_latencies_us, 99) < 1000.0),
                "tier2_sub_10ms_compliant": bool(np.percentile(t2_latencies_ms, 99) < 10.0),
                "tier3_sub_100ms_compliant": bool(np.percentile(t3_latencies_ms, 99) < 100.0),
            }
        }

