"""
Supabase Cloud Synchronization Engine
Provides asynchronous, non-blocking batch synchronization from edge SQLite
to Supabase PostgreSQL via PostgREST REST API.
"""

import os
import time
import json
import queue
import threading
import requests
from typing import Dict, Any, List, Optional
from dotenv import load_dotenv

# Load .env file from root
load_dotenv()

class SupabaseSyncService:
    def __init__(self):
        self.url = os.getenv("SUPABASE_URL", "").strip().rstrip("/")
        self.key = os.getenv("SUPABASE_KEY", "").strip()
        self.enabled = os.getenv("SUPABASE_ENABLED", "true").lower() in ("true", "1", "yes")
        
        self.queue: queue.Queue = queue.Queue(maxsize=10000)
        self.alert_queue: queue.Queue = queue.Queue(maxsize=1000)
        
        self.total_synced_telemetry = 0
        self.total_synced_alerts = 0
        self.last_sync_time: Optional[float] = None
        self.last_error: Optional[str] = None
        self.is_connected: bool = False

        self._running = True
        self._worker_thread = threading.Thread(target=self._sync_worker, daemon=True)
        self._worker_thread.start()

        if self.is_configured():
            # Quick async test connection
            threading.Thread(target=self.test_connection, daemon=True).start()

    def is_configured(self) -> bool:
        return bool(self.url and self.key and self.enabled)

    def get_headers(self) -> Dict[str, str]:
        return {
            "apikey": self.key,
            "Authorization": f"Bearer {self.key}",
            "Content-Type": "application/json",
            "Prefer": "return=minimal"
        }

    def test_connection(self) -> Dict[str, Any]:
        if not self.url or not self.key:
            return {"status": "unconfigured", "message": "SUPABASE_URL and SUPABASE_KEY not set in .env"}

        endpoint = f"{self.url}/rest/v1/telemetry_history?select=id&limit=1"
        try:
            res = requests.get(endpoint, headers=self.get_headers(), timeout=5.0)
            if res.status_code in (200, 206):
                self.is_connected = True
                self.last_error = None
                return {"status": "connected", "message": "Successfully connected to Supabase!"}
            elif res.status_code == 401 or res.status_code == 403:
                self.is_connected = False
                self.last_error = f"Authentication failed (HTTP {res.status_code})"
                return {"status": "auth_error", "message": self.last_error}
            elif res.status_code == 404:
                self.is_connected = False
                self.last_error = "Table 'telemetry_history' not found. Please run the SQL migration."
                return {"status": "table_missing", "message": self.last_error}
            else:
                self.is_connected = False
                self.last_error = f"HTTP {res.status_code}: {res.text[:100]}"
                return {"status": "error", "message": self.last_error}
        except Exception as e:
            self.is_connected = False
            self.last_error = str(e)
            return {"status": "network_error", "message": str(e)}

    def queue_telemetry(self, sample: Dict[str, Any]):
        """Non-blocking queueing of telemetry sample for async batch delivery."""
        if not self.is_configured():
            return
        try:
            self.queue.put_nowait(sample)
        except queue.Full:
            pass

    def queue_alert(self, alert: Dict[str, Any]):
        """Non-blocking queueing of incident alert."""
        if not self.is_configured():
            return
        try:
            self.alert_queue.put_nowait(alert)
        except queue.Full:
            pass

    def _sync_worker(self):
        """Worker thread that flushes queues to Supabase in chunked batches."""
        while self._running:
            if not self.is_configured():
                time.sleep(2.0)
                continue

            # 1. Drain Telemetry Queue (Batches of up to 50)
            telemetry_batch = []
            while len(telemetry_batch) < 50:
                try:
                    item = self.queue.get_nowait()
                    telemetry_batch.append(item)
                except queue.Empty:
                    break

            if telemetry_batch:
                self._send_telemetry_batch(telemetry_batch)

            # 2. Drain Alert Queue
            alert_batch = []
            while len(alert_batch) < 20:
                try:
                    alert = self.alert_queue.get_nowait()
                    alert_batch.append(alert)
                except queue.Empty:
                    break

            if alert_batch:
                self._send_alert_batch(alert_batch)

            # Idle between flushes
            time.sleep(1.0)

    def _send_telemetry_batch(self, batch: List[Dict[str, Any]]):
        endpoint = f"{self.url}/rest/v1/telemetry_history"
        try:
            res = requests.post(
                endpoint,
                headers=self.get_headers(),
                json=batch,
                timeout=8.0
            )
            if res.status_code in (200, 201):
                self.total_synced_telemetry += len(batch)
                self.last_sync_time = time.time()
                self.is_connected = True
                self.last_error = None
            else:
                self.is_connected = False
                self.last_error = f"HTTP {res.status_code}: {res.text[:100]}"
        except Exception as e:
            self.is_connected = False
            self.last_error = str(e)

    def _send_alert_batch(self, batch: List[Dict[str, Any]]):
        endpoint = f"{self.url}/rest/v1/alert_logs"
        try:
            res = requests.post(
                endpoint,
                headers=self.get_headers(),
                json=batch,
                timeout=8.0
            )
            if res.status_code in (200, 201):
                self.total_synced_alerts += len(batch)
                self.last_sync_time = time.time()
                self.is_connected = True
                self.last_error = None
            else:
                self.is_connected = False
                self.last_error = f"HTTP {res.status_code}: {res.text[:100]}"
        except Exception as e:
            self.is_connected = False
            self.last_error = str(e)

    def get_status(self) -> Dict[str, Any]:
        return {
            "enabled": self.enabled,
            "configured": self.is_configured(),
            "target": "Supabase Cloud Database (Protected)",
            "is_connected": self.is_connected,
            "pending_telemetry_queue": self.queue.qsize(),
            "pending_alert_queue": self.alert_queue.qsize(),
            "total_synced_telemetry": self.total_synced_telemetry,
            "total_synced_alerts": self.total_synced_alerts,
            "last_sync_time": self.last_sync_time,
            "last_error": self.last_error
        }

    def close(self):
        self._running = False

