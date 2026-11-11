"""
Edge Computing Gateway
Coordinates local ingestion, Tier 1 & 2 instantaneous detection, local actuator triggers,
SQLite ring-buffering, and chunked batch re-synchronization with Cloud ML Core.
"""

import time
import os
import requests
import json
from typing import Dict, Any, List, Optional, Callable

from edge.detector import EdgeAnomalyDetector
from edge.buffer import EdgeRingBuffer
from edge.actuators import EdgeActuatorManager
from edge.workload import DynamicWorkloadEngine

class EdgeGateway:
    def __init__(
        self,
        db_path: str = "edge/data/edge_buffer.db",
        cloud_api_url: str = "http://127.0.0.1:8000/api",
        device_id: str = "edge-gateway-node-01"
    ):
        self.device_id = device_id
        self.cloud_api_url = cloud_api_url
        
        # Subsystems
        self.detector = EdgeAnomalyDetector(window_size=30, z_threshold=3.0)
        self.buffer = EdgeRingBuffer(db_path=db_path, max_capacity=5000)
        self.actuators = EdgeActuatorManager()
        self.workload = DynamicWorkloadEngine()
        
        # State
        self.simulated_offline: bool = False
        self.sync_in_progress: bool = False
        self.last_sync_stats: Dict[str, Any] = {
            "last_synced_at": None,
            "total_synced_records": 0,
            "last_batch_size": 0,
            "status": "idle"
        }
        
        # Optional callback for cloud forwarding
        self.cloud_forward_callback: Optional[Callable[[Dict[str, Any]], None]] = None

    def toggle_network(self, force_offline: Optional[bool] = None) -> bool:
        """Toggles or sets the simulated network connection state."""
        if force_offline is not None:
            self.simulated_offline = force_offline
        else:
            self.simulated_offline = not self.simulated_offline
            
        self.workload.update_telemetry(simulated_offline=self.simulated_offline)
        state_str = "OFFLINE" if self.simulated_offline else "ONLINE"
        print(f"[EDGE GATEWAY] Network connectivity state changed to: {state_str}")
        
        # If transitioning back to ONLINE, trigger background sync
        if not self.simulated_offline:
            self.trigger_sync()
            
        return not self.simulated_offline

    def process_telemetry(self, sample: Dict[str, Any]) -> Dict[str, Any]:
        """
        Core Edge Processing Pipeline:
        1. Ingest raw telemetry
        2. Run Tier 1 bound check (<1ms)
        3. Run Tier 2 statistical Z-score/IQR check (<10ms)
        4. Trigger local actuators if safety conditions met
        5. Store into SQLite ring-buffer (marked 'pending' or 'synced')
        6. Forward to cloud if online, else buffer locally
        """
        # Ensure device_id and timestamp
        if "device_id" not in sample:
            sample["device_id"] = self.device_id
        if "timestamp" not in sample or not sample["timestamp"]:
            sample["timestamp"] = time.time()

        # 1. Tier 1 Check
        tier1_result = self.detector.evaluate_tier1(sample)

        # 2. Tier 2 Check
        tier2_result = self.detector.evaluate_tier2(sample)

        # 3. Local Actuators & Relays (Immediate local trip)
        actions = self.actuators.evaluate_and_trigger(tier1_result, tier2_result, sample)

        # Update workload engine state
        self.workload.update_telemetry(simulated_offline=self.simulated_offline)

        # 4. Storage & Routing Decision
        is_online = (not self.simulated_offline)
        sync_status = "synced" if is_online else "pending"

        record_id = self.buffer.store_sample(
            sample=sample,
            tier1_result=tier1_result,
            tier2_result=tier2_result,
            sync_status=sync_status
        )

        packet = {
            "record_id": record_id,
            "device_id": sample["device_id"],
            "timestamp": sample["timestamp"],
            "tick": sample.get("tick", 0),
            "telemetry": {
                "temperature": sample["temperature"],
                "humidity": sample["humidity"],
                "pressure": sample["pressure"],
                "vibration": sample["vibration"],
            },
            "tier1": tier1_result,
            "tier2": tier2_result,
            "actuators_triggered": actions,
            "edge_network_state": "OFFLINE" if self.simulated_offline else "ONLINE",
            "sync_status": sync_status,
            "buffered_pending_count": self.buffer.get_pending_sync_count(),
        }

        # If online and callback is registered, dispatch to cloud
        if is_online and self.cloud_forward_callback:
            try:
                self.cloud_forward_callback(packet)
            except Exception as e:
                print(f"[EDGE GATEWAY] Error forwarding to cloud callback: {e}")

        return packet

    def trigger_sync(self, batch_size: int = 50) -> Dict[str, Any]:
        """
        Re-Synchronization Protocol:
        Flushes buffered telemetry using chunked batch uploads with strict timestamp ordering.
        """
        if self.simulated_offline:
            return {"status": "error", "message": "Cannot synchronize while edge network is offline."}

        pending_count = self.buffer.get_pending_sync_count()
        if pending_count == 0:
            return {"status": "synced", "message": "Buffer is fully synchronized.", "synced_count": 0}

        self.sync_in_progress = True
        total_flushed = 0

        try:
            while True:
                batch = self.buffer.fetch_pending_batch(batch_size=batch_size)
                if not batch:
                    break

                batch_ids = [item["id"] for item in batch]

                # If cloud forward callback exists, stream batch items
                if self.cloud_forward_callback:
                    for item in batch:
                        payload = {
                            "record_id": item["id"],
                            "device_id": item["device_id"],
                            "timestamp": item["timestamp"],
                            "tick": item["tick"],
                            "telemetry": {
                                "temperature": item["temperature"],
                                "humidity": item["humidity"],
                                "pressure": item["pressure"],
                                "vibration": item["vibration"],
                            },
                            "tier1": item["tier1_result"],
                            "tier2": item["tier2_result"],
                            "actuators_triggered": [],
                            "edge_network_state": "ONLINE_SYNCED",
                            "sync_status": "synced",
                            "is_backfilled": True
                        }
                        self.cloud_forward_callback(payload)

                # Mark batch as synced locally
                self.buffer.mark_batch_as_synced(batch_ids)
                total_flushed += len(batch_ids)

            self.last_sync_stats = {
                "last_synced_at": time.time(),
                "total_synced_records": self.last_sync_stats["total_synced_records"] + total_flushed,
                "last_batch_size": total_flushed,
                "status": "success"
            }

            print(f"[EDGE GATEWAY] Auto-Sync complete. Flushed {total_flushed} records in chronological batches.")
            return {
                "status": "success",
                "synced_count": total_flushed,
                "remaining_pending": self.buffer.get_pending_sync_count()
            }

        except Exception as e:
            print(f"[EDGE GATEWAY] Sync error: {e}")
            return {"status": "error", "message": str(e)}
        finally:
            self.sync_in_progress = False

    def get_status(self) -> Dict[str, Any]:
        """Edge Gateway status snapshot for UI."""
        return {
            "device_id": self.device_id,
            "network_status": "OFFLINE" if self.simulated_offline else "ONLINE",
            "simulated_offline": self.simulated_offline,
            "pending_sync_count": self.buffer.get_pending_sync_count(),
            "total_buffer_count": self.buffer.get_total_count(),
            "sync_in_progress": self.sync_in_progress,
            "last_sync_stats": self.last_sync_stats,
            "actuators": self.actuators.get_status(),
            "workload": self.workload.get_status()
        }
