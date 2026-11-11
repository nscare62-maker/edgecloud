"""
Industrial Telemetry Dataset Analysis Engine
Allows operators to upload historical CSV/JSON sensor datasets and batch-process
them through the 3-Tier Anomaly Detection Pipeline (Tier 1 bounds, Tier 2 rolling Z-score, Tier 3 Isolation Forest ML).
"""

import io
import csv
import json
import time
import math
import numpy as np
from typing import Dict, Any, List, Optional
from edge.detector import EdgeAnomalyDetector
from backend.ml_engine import CloudMLEngine

class DatasetAnalyzer:
    def __init__(self):
        self.ml_engine = CloudMLEngine()

    def parse_csv(self, content: str) -> List[Dict[str, Any]]:
        """Parses CSV text into a normalized list of telemetry dictionaries."""
        reader = csv.DictReader(io.StringIO(content.strip()))
        rows = []
        now = time.time()
        
        # Helper to find column case-insensitively
        def get_val(r: dict, keys: List[str], default: float) -> float:
            for k in keys:
                for col in r:
                    if col.strip().lower() == k.lower():
                        try:
                            return float(r[col])
                        except (ValueError, TypeError):
                            return default
            return default

        for idx, r in enumerate(reader):
            temp = get_val(r, ["temperature", "temp", "temp_c", "deg_c"], 26.5)
            hum = get_val(r, ["humidity", "hum", "rel_hum", "rh", "%rh"], 48.0)
            press = get_val(r, ["pressure", "press", "baro", "kpa", "press_kpa"], 101.3)
            vib = get_val(r, ["vibration", "vib", "vibration_g", "accel_rms", "rms"], 0.28)
            ts = get_val(r, ["timestamp", "time", "ts", "epoch"], now - (len(rows) * 0.5))
            
            rows.append({
                "row_index": idx + 1,
                "timestamp": ts,
                "temperature": round(temp, 2),
                "humidity": round(hum, 2),
                "pressure": round(press, 2),
                "vibration": round(vib, 3),
            })
        return rows

    def analyze_dataset(self, rows: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Processes dataset through Tier 1, Tier 2, and Tier 3.
        Returns detailed classifications and summary metrics.
        """
        if not rows:
            return {"status": "error", "message": "Dataset is empty."}

        # Dedicated detector for the sequence so historical rolling window reflects the dataset
        detector = EdgeAnomalyDetector(window_size=30, z_threshold=3.0)

        analyzed_rows = []
        t1_count = 0
        t2_count = 0
        t3_count = 0
        total_anomalies = 0

        temps = []
        hums = []
        presses = []
        vibs = []

        for r in rows:
            temps.append(r["temperature"])
            hums.append(r["humidity"])
            presses.append(r["pressure"])
            vibs.append(r["vibration"])

            # 1. Tier 1 Check
            t1 = detector.evaluate_tier1(r)

            # 2. Tier 2 Check (rolling Z-score/IQR over the sequence)
            t2 = detector.evaluate_tier2(r)

            # 3. Tier 3 Isolation Forest ML Check
            t3 = self.ml_engine.infer(r)

            is_t1 = bool(t1["triggered"])
            is_t2 = bool(t2["triggered"])
            is_t3 = bool(t3["triggered"])

            if is_t1: t1_count += 1
            if is_t2: t2_count += 1
            if is_t3: t3_count += 1

            is_any_anomaly = is_t1 or is_t2 or is_t3
            if is_any_anomaly:
                total_anomalies += 1

            # Primary classification tag
            primary_tier = "NOMINAL"
            reason = "Operating within normal nominal manifold"
            if is_t1:
                primary_tier = "TIER 1 (BOUND BREACH)"
                reason = "; ".join(t1.get("violations", []))
            elif is_t2:
                primary_tier = "TIER 2 (STATISTICAL SPIKE)"
                reason = "; ".join(t2.get("violations", []))
            elif is_t3:
                primary_tier = "TIER 3 (ISOLATION FOREST ML)"
                reason = t3.get("reason", "Multi-variable covariance breach")

            analyzed_rows.append({
                "row_index": r["row_index"],
                "timestamp": r["timestamp"],
                "temperature": r["temperature"],
                "humidity": r["humidity"],
                "pressure": r["pressure"],
                "vibration": r["vibration"],
                "tier1_triggered": is_t1,
                "tier2_triggered": is_t2,
                "tier3_triggered": is_t3,
                "anomaly_score": t3["anomaly_score"],
                "is_anomaly": is_any_anomaly,
                "primary_tier": primary_tier,
                "reason": reason,
            })

        total_rows = len(rows)
        anomaly_rate = round((total_anomalies / total_rows) * 100.0, 1) if total_rows > 0 else 0.0

        def stats_summary(arr: List[float]) -> Dict[str, float]:
            return {
                "min": round(float(np.min(arr)), 2),
                "max": round(float(np.max(arr)), 2),
                "mean": round(float(np.mean(arr)), 2),
                "std": round(float(np.std(arr)), 3)
            }

        return {
            "status": "success",
            "summary": {
                "total_rows": total_rows,
                "total_anomalies": total_anomalies,
                "anomaly_rate_percent": anomaly_rate,
                "tier1_count": t1_count,
                "tier2_count": t2_count,
                "tier3_count": t3_count,
                "nominal_count": total_rows - total_anomalies,
            },
            "sensor_distributions": {
                "temperature": stats_summary(temps),
                "humidity": stats_summary(hums),
                "pressure": stats_summary(presses),
                "vibration": stats_summary(vibs),
            },
            "analyzed_rows": analyzed_rows
        }

    @staticmethod
    def generate_sample_csv() -> str:
        """Generates a realistic 80-row industrial dataset with nominal telemetry and injected anomalies."""
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(["timestamp", "temperature", "humidity", "pressure", "vibration", "expected_condition"])
        
        base_time = time.time() - (80 * 2.0)
        np.random.seed(42)

        for i in range(80):
            ts = round(base_time + (i * 2.0), 1)
            # Default nominal
            temp = 26.5 + 0.8 * math.sin(i * 0.1) + np.random.normal(0, 0.2)
            hum = 48.0 - 0.5 * math.sin(i * 0.1) + np.random.normal(0, 0.3)
            press = 101.3 + 0.2 * math.sin(i * 0.3) + np.random.normal(0, 0.1)
            vib = 0.28 + abs(np.random.normal(0, 0.03))
            cond = "NOMINAL"

            # Row 25-28: Tier 1 Thermal Runaway (>40°C)
            if 25 <= i <= 27:
                temp = 44.5 + (i - 25) * 1.5
                cond = "INJECTED_TIER1_THERMAL_RUNAWAY"

            # Row 45-47: Tier 2 Vibration Spike (|Z| > 3.5, vib ~ 1.3g < 1.8g)
            elif 45 <= i <= 47:
                vib = 1.35 + np.random.normal(0, 0.05)
                cond = "INJECTED_TIER2_VIBRATION_SPIKE"

            # Row 62-66: Tier 3 Multi-Variable ML Anomaly (Covariance shift)
            # Temp 32.5°C, Hum 35%, Press 106 kPa - all within 1D boundaries!
            elif 62 <= i <= 65:
                temp = 32.4 + np.random.normal(0, 0.15)
                hum = 35.2 + np.random.normal(0, 0.2)
                press = 106.2 + np.random.normal(0, 0.1)
                vib = 0.52 + np.random.normal(0, 0.02)
                cond = "INJECTED_TIER3_COVARIANCE_ANOMALY"

            writer.writerow([
                ts,
                round(temp, 2),
                round(hum, 2),
                round(press, 2),
                round(vib, 3),
                cond
            ])

        return output.getvalue()

