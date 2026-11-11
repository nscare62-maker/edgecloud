"""
Cloud Backend Time-Series Storage & Alert Repository
Handles high-throughput ingestion, indexed queries, and alert state management.
"""

import sqlite3
import json
import os
import time
from typing import List, Dict, Any, Optional

try:
    from backend.supabase_client import SupabaseSyncService
except ImportError:
    SupabaseSyncService = None

class CloudDatabase:
    def __init__(self, db_path: str = "backend/data/timeseries.db"):
        self.db_path = db_path
        self._init_db()
        self.supabase = SupabaseSyncService() if SupabaseSyncService else None

    def _get_connection(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, timeout=15.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode = WAL;")
        conn.execute("PRAGMA synchronous = NORMAL;")
        return conn

    def _init_db(self):
        os.makedirs(os.path.dirname(os.path.abspath(self.db_path)), exist_ok=True)
        with self._get_connection() as conn:
            # 1. Telemetry Time-Series Table
            conn.execute("""
                CREATE TABLE IF NOT EXISTS telemetry_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    device_id TEXT NOT NULL,
                    timestamp REAL NOT NULL,
                    tick INTEGER NOT NULL,
                    temperature REAL NOT NULL,
                    humidity REAL NOT NULL,
                    pressure REAL NOT NULL,
                    vibration REAL NOT NULL,
                    tier1_triggered INTEGER NOT NULL,
                    tier2_triggered INTEGER NOT NULL,
                    tier3_triggered INTEGER NOT NULL,
                    anomaly_score REAL NOT NULL,
                    is_anomaly INTEGER NOT NULL,
                    source TEXT DEFAULT 'edge_stream', -- 'edge_stream', 'sync_backfill', 'esp32_direct'
                    created_at REAL NOT NULL
                );
            """)
            conn.execute("CREATE INDEX IF NOT EXISTS idx_telemetry_ts ON telemetry_history(timestamp DESC);")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_telemetry_anomaly ON telemetry_history(is_anomaly);")

            # 2. Alert Feed Table
            conn.execute("""
                CREATE TABLE IF NOT EXISTS alert_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    tier INTEGER NOT NULL, -- 1, 2, or 3
                    severity TEXT NOT NULL, -- 'CRITICAL', 'WARNING', 'ANALYTIC'
                    title TEXT NOT NULL,
                    description TEXT NOT NULL,
                    timestamp REAL NOT NULL,
                    device_id TEXT NOT NULL,
                    sensor_values TEXT NOT NULL,
                    actuators_triggered TEXT,
                    acknowledged INTEGER DEFAULT 0,
                    acknowledged_at REAL,
                    created_at REAL NOT NULL
                );
            """)
            conn.execute("CREATE INDEX IF NOT EXISTS idx_alert_ts ON alert_logs(timestamp DESC);")
            conn.commit()

    def insert_telemetry(
        self,
        device_id: str,
        timestamp: float,
        tick: int,
        temperature: float,
        humidity: float,
        pressure: float,
        vibration: float,
        t1_triggered: bool,
        t2_triggered: bool,
        t3_triggered: bool,
        anomaly_score: float,
        source: str = "edge_stream"
    ) -> int:
        now = time.time()
        is_anomaly = 1 if (t1_triggered or t2_triggered or t3_triggered) else 0
        with self._get_connection() as conn:
            cur = conn.execute("""
                INSERT INTO telemetry_history (
                    device_id, timestamp, tick, temperature, humidity, pressure, vibration,
                    tier1_triggered, tier2_triggered, tier3_triggered, anomaly_score, is_anomaly,
                    source, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
            """, (
                device_id, timestamp, tick, temperature, humidity, pressure, vibration,
                1 if t1_triggered else 0,
                1 if t2_triggered else 0,
                1 if t3_triggered else 0,
                anomaly_score,
                is_anomaly,
                source,
                now
            ))
            conn.commit()
            last_id = cur.lastrowid

        # Async queue to Supabase
        if self.supabase and self.supabase.is_configured():
            self.supabase.queue_telemetry({
                "device_id": device_id,
                "timestamp": timestamp,
                "tick": tick,
                "temperature": temperature,
                "humidity": humidity,
                "pressure": pressure,
                "vibration": vibration,
                "tier1_triggered": bool(t1_triggered),
                "tier2_triggered": bool(t2_triggered),
                "tier3_triggered": bool(t3_triggered),
                "anomaly_score": float(anomaly_score),
                "is_anomaly": bool(is_anomaly),
                "source": source
            })

        return last_id

    def insert_alert(
        self,
        tier: int,
        severity: str,
        title: str,
        description: str,
        timestamp: float,
        device_id: str,
        sensor_values: Dict[str, Any],
        actuators: Optional[List[str]] = None
    ) -> int:
        now = time.time()
        with self._get_connection() as conn:
            cur = conn.execute("""
                INSERT INTO alert_logs (
                    tier, severity, title, description, timestamp, device_id,
                    sensor_values, actuators_triggered, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?);
            """, (
                tier, severity, title, description, timestamp, device_id,
                json.dumps(sensor_values),
                json.dumps(actuators or []),
                now
            ))
            conn.commit()
            last_id = cur.lastrowid

        # Async queue to Supabase
        if self.supabase and self.supabase.is_configured():
            self.supabase.queue_alert({
                "tier": tier,
                "severity": severity,
                "title": title,
                "description": description,
                "timestamp": timestamp,
                "device_id": device_id,
                "sensor_values": sensor_values,
                "actuators_triggered": actuators or [],
                "acknowledged": False
            })

        return last_id

    def get_recent_telemetry(self, limit: int = 60) -> List[Dict[str, Any]]:
        """Returns the most recent N telemetry records in chronological order."""
        with self._get_connection() as conn:
            cur = conn.execute("""
                SELECT id, device_id, timestamp, tick, temperature, humidity, pressure, vibration,
                       tier1_triggered, tier2_triggered, tier3_triggered, anomaly_score, is_anomaly, source
                FROM telemetry_history
                ORDER BY timestamp DESC
                LIMIT ?;
            """, (limit,))
            rows = cur.fetchall()
            # Return ascending order for charts
            records = [dict(r) for r in reversed(rows)]
            return records

    def get_alerts(self, limit: int = 50, acknowledged: Optional[bool] = None) -> List[Dict[str, Any]]:
        """Returns recent alert logs with optional filter."""
        with self._get_connection() as conn:
            query = "SELECT * FROM alert_logs"
            params = []
            if acknowledged is not None:
                query += " WHERE acknowledged = ?"
                params.append(1 if acknowledged else 0)
            query += " ORDER BY timestamp DESC LIMIT ?;"
            params.append(limit)
            
            cur = conn.execute(query, params)
            rows = cur.fetchall()
            
            alerts = []
            for r in rows:
                alerts.append({
                    "id": r["id"],
                    "tier": r["tier"],
                    "severity": r["severity"],
                    "title": r["title"],
                    "description": r["description"],
                    "timestamp": r["timestamp"],
                    "device_id": r["device_id"],
                    "sensor_values": json.loads(r["sensor_values"]) if r["sensor_values"] else {},
                    "actuators_triggered": json.loads(r["actuators_triggered"]) if r["actuators_triggered"] else [],
                    "acknowledged": bool(r["acknowledged"]),
                    "acknowledged_at": r["acknowledged_at"],
                })
            return alerts

    def acknowledge_alert(self, alert_id: int) -> bool:
        with self._get_connection() as conn:
            cur = conn.execute("""
                UPDATE alert_logs 
                SET acknowledged = 1, acknowledged_at = ? 
                WHERE id = ?;
            """, (time.time(), alert_id))
            conn.commit()
            return cur.rowcount > 0

    def get_stats(self) -> Dict[str, Any]:
        with self._get_connection() as conn:
            cur = conn.execute("SELECT COUNT(*) as total, SUM(is_anomaly) as anomalies FROM telemetry_history;")
            row = cur.fetchone()
            total_telemetry = row["total"] or 0
            total_anomalies = row["anomalies"] or 0

            cur2 = conn.execute("SELECT COUNT(*) as total_alerts FROM alert_logs;")
            total_alerts = cur2.fetchone()["total_alerts"] or 0

            return {
                "total_telemetry_samples": total_telemetry,
                "total_anomalies_detected": total_anomalies,
                "total_alerts_logged": total_alerts
            }

