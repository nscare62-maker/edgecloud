"""
Dynamic Workload Distribution Engine
Assesses task computational cost, active edge CPU/RAM resources, and network latency/status
to intelligently route tasks between Edge Gateway and Cloud ML Core.
"""

import time
import random
from typing import Dict, Any

class DynamicWorkloadEngine:
    def __init__(self):
        # Baseline edge resource telemetry
        self.edge_cpu_percent: float = 24.5
        self.edge_ram_used_mb: float = 142.0
        self.edge_ram_total_mb: float = 512.0
        self.network_status: str = "ONLINE"  # "ONLINE", "DEGRADED", "OFFLINE"
        self.network_latency_ms: float = 24.0
        self.last_heartbeat_time: float = time.time()
        
        # Computational profile costs (typical execution times in milliseconds)
        self.task_cost_profile = {
            "tier1_threshold": {
                "name": "Tier 1 Safety Bound Check",
                "complexity": "O(1)",
                "edge_cost_ms": 0.08,
                "cloud_cost_ms": 1.2,
                "preferred_node": "EDGE",
                "priority": "CRITICAL_IMMEDIATE"
            },
            "tier2_statistical": {
                "name": "Tier 2 Rolling Z-Score / IQR",
                "complexity": "O(N)",
                "edge_cost_ms": 1.85,
                "cloud_cost_ms": 3.5,
                "preferred_node": "EDGE",
                "priority": "HIGH"
            },
            "tier3_ml_isolation_forest": {
                "name": "Tier 3 Isolation Forest Inference",
                "complexity": "O(T * D * F)",
                "edge_cost_ms": 95.0,   # Heavy matrix compute on small edge core
                "cloud_cost_ms": 28.0,  # Fast SIMD/GPU/multicore on cloud
                "preferred_node": "CLOUD",
                "priority": "ANALYTIC_DEEP"
            },
            "timeseries_indexing": {
                "name": "Long-Term Columnar Storage & Compression",
                "complexity": "O(log N)",
                "edge_cost_ms": 45.0,
                "cloud_cost_ms": 6.0,
                "preferred_node": "CLOUD",
                "priority": "PERSISTENCE"
            }
        }

    def update_telemetry(self, simulated_offline: bool = False, latency_override: float = None):
        """Refreshes simulated edge hardware utilization and ping latency."""
        # Fluctuate edge CPU and RAM slightly
        self.edge_cpu_percent = round(max(15.0, min(88.0, self.edge_cpu_percent + random.uniform(-3.0, 3.0))), 1)
        self.edge_ram_used_mb = round(max(120.0, min(420.0, self.edge_ram_used_mb + random.uniform(-5.0, 5.0))), 1)
        
        if simulated_offline:
            self.network_status = "OFFLINE"
            self.network_latency_ms = 9999.0
        else:
            if latency_override is not None:
                self.network_latency_ms = latency_override
            else:
                self.network_latency_ms = round(max(12.0, min(180.0, self.network_latency_ms + random.uniform(-4.0, 4.0))), 1)
            
            if self.network_latency_ms > 200.0:
                self.network_status = "DEGRADED"
            else:
                self.network_status = "ONLINE"
                
        self.last_heartbeat_time = time.time()

    def decide_routing(self, task_type: str) -> Dict[str, Any]:
        """
        Dynamic decision algorithm:
        - Safety-critical tasks (Tier 1 & Tier 2) ALWAYS run at the edge regardless of network state.
        - Deep ML tasks (Tier 3) route to Cloud ML backend if network is ONLINE.
        - If network is OFFLINE or DEGRADED, cloud tasks are queued or skipped locally.
        """
        profile = self.task_cost_profile.get(task_type, {})
        priority = profile.get("priority", "NORMAL")
        
        # Priority 1: Instantaneous safety alarms stay on edge with 0ms network penalty
        if priority in ["CRITICAL_IMMEDIATE", "HIGH"]:
            return {
                "task": task_type,
                "target_node": "EDGE",
                "reason": "Safety-critical low-latency constraint; deterministic edge execution",
                "estimated_latency_ms": profile.get("edge_cost_ms", 1.0),
                "network_status": self.network_status
            }

        # Priority 2: Deep ML matrix computation
        if self.network_status == "OFFLINE":
            return {
                "task": task_type,
                "target_node": "EDGE_BUFFER_QUEUE",
                "reason": "Network offline; task buffered for chronological cloud sync",
                "estimated_latency_ms": 0.0,
                "network_status": "OFFLINE"
            }
        elif self.network_status == "DEGRADED":
            # Cloud latency is high; check edge CPU headroom
            if self.edge_cpu_percent < 45.0:
                return {
                    "task": task_type,
                    "target_node": "EDGE_LOCAL_FALLBACK",
                    "reason": "Network degraded (>200ms); sufficient local edge CPU available",
                    "estimated_latency_ms": profile.get("edge_cost_ms", 50.0),
                    "network_status": self.network_status
                }
            else:
                return {
                    "task": task_type,
                    "target_node": "CLOUD",
                    "reason": "Network degraded but Edge CPU is high (>45%); routed to cloud",
                    "estimated_latency_ms": profile.get("cloud_cost_ms", 25.0) + self.network_latency_ms,
                    "network_status": self.network_status
                }
        else:
            # Optimal distributed pipeline
            return {
                "task": task_type,
                "target_node": "CLOUD",
                "reason": "Nominal cloud offload: low network latency and scalable cloud compute",
                "estimated_latency_ms": profile.get("cloud_cost_ms", 25.0) + self.network_latency_ms,
                "network_status": "ONLINE"
            }

    def get_status(self) -> Dict[str, Any]:
        """Provides full metrics payload for industrial UI display."""
        return {
            "edge_resources": {
                "cpu_percent": self.edge_cpu_percent,
                "ram_used_mb": self.edge_ram_used_mb,
                "ram_total_mb": self.edge_ram_total_mb,
                "ram_percent": round((self.edge_ram_used_mb / self.edge_ram_total_mb) * 100.0, 1),
                "architecture": "ARM Cortex-A72 / ESP32-DualCore Hybrid",
                "temperature_chip_c": round(41.2 + (self.edge_cpu_percent * 0.15), 1)
            },
            "network": {
                "status": self.network_status,
                "latency_ms": self.network_latency_ms,
                "packet_loss_percent": 0.0 if self.network_status == "ONLINE" else (100.0 if self.network_status == "OFFLINE" else 6.5),
                "heartbeat_age_sec": round(time.time() - self.last_heartbeat_time, 2)
            },
            "task_routing_matrix": {
                "tier1_threshold": self.decide_routing("tier1_threshold"),
                "tier2_statistical": self.decide_routing("tier2_statistical"),
                "tier3_ml_isolation_forest": self.decide_routing("tier3_ml_isolation_forest"),
            }
        }

