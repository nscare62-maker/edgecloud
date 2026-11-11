"""
Edge Gateway Local SQLite Ring-Buffer
Provides zero-data-loss local telemetry persistence during network outages.
Enables autonomous edge operation and chronologically ordered chunked re-synchronization.
"""

import sqlite3
import json
import os
import time
from typing import List, Dict, Any, Optional

class EdgeRingBuffer:
    def __init__(self, db_path: str = "edge_buffer.db", max_capacity: int = 5000):
        self.db_path = db_path
        self.max_capacity = max_capacity
        self._init_db()

    def _get_connection(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, timeout=10.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode = WAL;")
        conn.execute("PRAGMA synchronous = NORMAL;")
        return conn

    def _init_db(self):
        """Initializes the edge buffer schema and indexes."""
        os.makedirs(os.path.dirname(os.path.abspath(self.db_path)), exist_ok=True)
        with self._get_connection() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS telemetry_ring_buffer (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    device_id TEXT NOT NULL,
                    timestamp REAL NOT NULL,
                    tick INTEGER NOT NULL,
                    temperature REAL NOT NULL,
                    humidity REAL NOT NULL,
                    pressure REAL NOT NULL,
                    vibration REAL NOT NULL,
                    tier1_alert TEXT,
                    tier2_alert TEXT,
                    sync_status TEXT DEFAULT 'pending', -- 'pending' or 'synced'
                    created_at REAL NOT NULL
                );
            """)
            conn.execute("CREATE INDEX IF NOT EXISTS idx_sync ON telemetry_ring_buffer(sync_status, timestamp);")
            conn.commit()

    def store_sample(self, sample: Dict[str, Any], tier1_result: Dict[str, Any], tier2_result: Dict[str, Any], sync_status: str = "pending") -> int:
        """
        Stores incoming sample into the local edge ring-buffer.
        Maintains ring-buffer bounds by pruning oldest synced records when capacity is reached.
        """
        now = time.time()
        t1_json = json.dumps(tier1_result)
        t2_json = json.dumps(tier2_result)

        with self._get_connection() as conn:
            # Check capacity and rotate oldest synced items if needed
            cursor = conn.execute("SELECT COUNT(*) as cnt FROM telemetry_ring_buffer;")
            count = cursor.fetchone()["cnt"]
            
            if count >= self.max_capacity:
                # Prune oldest synced records first
                conn.execute("""
                    DELETE FROM telemetry_ring_buffer 
                    WHERE id IN (
                        SELECT id FROM telemetry_ring_buffer 
                        WHERE sync_status = 'synced' 
                        ORDER BY timestamp ASC 
                        LIMIT 100
                    );
                """)

            cur = conn.execute("""
                INSERT INTO telemetry_ring_buffer (
                    device_id, timestamp, tick, temperature, humidity, pressure, vibration,
                    tier1_alert, tier2_alert, sync_status, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
            """, (
                sample.get("device_id", "unknown"),
                sample.get("timestamp", now),
                sample.get("tick", 0),
                sample.get("temperature", 0.0),
                sample.get("humidity", 0.0),
                sample.get("pressure", 0.0),
                sample.get("vibration", 0.0),
                t1_json,
                t2_json,
                sync_status,
                now
            ))
            conn.commit()
            return cur.lastrowid

    def get_pending_sync_count(self) -> int:
        """Returns the number of buffered samples awaiting cloud synchronization."""
        with self._get_connection() as conn:
            cur = conn.execute("SELECT COUNT(*) as cnt FROM telemetry_ring_buffer WHERE sync_status = 'pending';")
            return cur.fetchone()["cnt"]

    def get_total_count(self) -> int:
        """Returns the total number of records in the buffer."""
        with self._get_connection() as conn:
            cur = conn.execute("SELECT COUNT(*) as cnt FROM telemetry_ring_buffer;")
            return cur.fetchone()["cnt"]

    def fetch_pending_batch(self, batch_size: int = 50) -> List[Dict[str, Any]]:
        """
        Fetches next batch of unsynced records in STRICT chronological order.
        """
        with self._get_connection() as conn:
            cur = conn.execute("""
                SELECT id, device_id, timestamp, tick, temperature, humidity, pressure, vibration,
                       tier1_alert, tier2_alert, sync_status, created_at
                FROM telemetry_ring_buffer
                WHERE sync_status = 'pending'
                ORDER BY timestamp ASC
                LIMIT ?;
            """, (batch_size,))
            rows = cur.fetchall()
            
            batch = []
            for r in rows:
                batch.append({
                    "id": r["id"],
                    "device_id": r["device_id"],
                    "timestamp": r["timestamp"],
                    "tick": r["tick"],
                    "temperature": r["temperature"],
                    "humidity": r["humidity"],
                    "pressure": r["pressure"],
                    "vibration": r["vibration"],
                    "tier1_result": json.loads(r["tier1_alert"]) if r["tier1_alert"] else None,
                    "tier2_result": json.loads(r["tier2_alert"]) if r["tier2_alert"] else None,
                    "created_at": r["created_at"]
                })
            return batch

    def mark_batch_as_synced(self, record_ids: List[int]):
        """Marks a batch of records as successfully uploaded and synchronized."""
        if not record_ids:
            return
        with self._get_connection() as conn:
            placeholders = ",".join(["?"] * len(record_ids))
            conn.execute(f"UPDATE telemetry_ring_buffer SET sync_status = 'synced' WHERE id IN ({placeholders});", record_ids)
            conn.commit()

    def get_recent_samples(self, limit: int = 50) -> List[Dict[str, Any]]:
        """Fetches recent samples for edge health diagnostics."""
        with self._get_connection() as conn:
            cur = conn.execute("""
                SELECT id, device_id, timestamp, tick, temperature, humidity, pressure, vibration,
                       tier1_alert, tier2_alert, sync_status
                FROM telemetry_ring_buffer
                ORDER BY timestamp DESC
                LIMIT ?;
            """, (limit,))
            rows = cur.fetchall()
            return [dict(r) for r in reversed(rows)]

