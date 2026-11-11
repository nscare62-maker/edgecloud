"""
Edge Gateway Detection Engine (Tier 1 & Tier 2)
Tier 1: Instantaneous Threshold-Based Safety Boundary Verification (< 1ms)
Tier 2: Rolling Window Statistical Z-Score and IQR Detection (< 10ms)
"""

import time
import math
from collections import deque
from typing import Dict, Any, List, Optional, Tuple

class SafetyBoundaries:
    """Absolute physical safety limits for Tier 1 detection."""
    TEMP_MIN = 5.0    # °C
    TEMP_MAX = 40.0   # °C
    HUM_MIN  = 15.0   # %RH
    HUM_MAX  = 85.0   # %RH
    PRESS_MIN = 85.0  # kPa
    PRESS_MAX = 125.0 # kPa
    VIB_MAX   = 1.80  # g RMS

class EdgeAnomalyDetector:
    def __init__(self, window_size: int = 30, z_threshold: float = 3.0):
        self.window_size = window_size
        self.z_threshold = z_threshold
        
        # Historical buffers for rolling statistical calculations
        self.history: Dict[str, deque] = {
            "temperature": deque(maxlen=window_size),
            "humidity": deque(maxlen=window_size),
            "pressure": deque(maxlen=window_size),
            "vibration": deque(maxlen=window_size),
        }

    def evaluate_tier1(self, sample: Dict[str, Any]) -> Dict[str, Any]:
        """
        Tier 1: Threshold-Based Detection (< 1ms execution).
        Immediate upper and lower bound verification against absolute physical safety limits.
        """
        start_t = time.perf_counter()
        violations: List[str] = []
        severity = "NORMAL"

        temp = sample.get("temperature", 0.0)
        hum = sample.get("humidity", 0.0)
        press = sample.get("pressure", 0.0)
        vib = sample.get("vibration", 0.0)

        # Check physical boundaries
        if temp > SafetyBoundaries.TEMP_MAX:
            violations.append(f"CRITICAL: Temperature {temp:.1f}°C exceeds safety ceiling ({SafetyBoundaries.TEMP_MAX}°C)")
            severity = "CRITICAL"
        elif temp < SafetyBoundaries.TEMP_MIN:
            violations.append(f"CRITICAL: Temperature {temp:.1f}°C below safe floor ({SafetyBoundaries.TEMP_MIN}°C)")
            severity = "CRITICAL"

        if hum > SafetyBoundaries.HUM_MAX:
            violations.append(f"WARNING: Humidity {hum:.1f}% exceeds max limit ({SafetyBoundaries.HUM_MAX}%)")
            severity = "WARNING" if severity != "CRITICAL" else severity
        elif hum < SafetyBoundaries.HUM_MIN:
            violations.append(f"WARNING: Humidity {hum:.1f}% below min limit ({SafetyBoundaries.HUM_MIN}%)")
            severity = "WARNING" if severity != "CRITICAL" else severity

        if press > SafetyBoundaries.PRESS_MAX:
            violations.append(f"CRITICAL: Pressure {press:.1f} kPa exceeds safety ceiling ({SafetyBoundaries.PRESS_MAX} kPa)")
            severity = "CRITICAL"
        elif press < SafetyBoundaries.PRESS_MIN:
            violations.append(f"CRITICAL: Pressure {press:.1f} kPa below safe floor ({SafetyBoundaries.PRESS_MIN} kPa)")
            severity = "CRITICAL"

        if vib > SafetyBoundaries.VIB_MAX:
            violations.append(f"CRITICAL: Vibration {vib:.3f}g exceeds structural ceiling ({SafetyBoundaries.VIB_MAX}g)")
            severity = "CRITICAL"

        elapsed_ms = (time.perf_counter() - start_t) * 1000.0
        
        triggered = len(violations) > 0
        return {
            "tier": 1,
            "name": "Threshold Safety Limit",
            "triggered": triggered,
            "severity": severity if triggered else "NOMINAL",
            "violations": violations,
            "execution_ms": round(elapsed_ms, 3)
        }

    def evaluate_tier2(self, sample: Dict[str, Any]) -> Dict[str, Any]:
        """
        Tier 2: Statistical Rolling Window Detection (< 10ms execution).
        Calculates moving mean, standard deviation, Z-Score and Interquartile Range (IQR).
        Detects fast spikes, unexpected variance, and rapid drift.
        """
        start_t = time.perf_counter()
        anomalies: List[str] = []
        stats_data: Dict[str, Any] = {}

        for metric in ["temperature", "humidity", "pressure", "vibration"]:
            val = float(sample.get(metric, 0.0))
            buffer = self.history[metric]

            if len(buffer) >= 10:
                # Compute sample mean and standard deviation
                n = len(buffer)
                mean_val = sum(buffer) / n
                variance = sum((x - mean_val) ** 2 for x in buffer) / (n - 1)
                std_val = math.sqrt(variance) if variance > 1e-9 else 0.001

                # Calculate Z-Score
                z_score = (val - mean_val) / std_val

                # Calculate IQR
                sorted_buf = sorted(list(buffer))
                q1 = sorted_buf[int(n * 0.25)]
                q3 = sorted_buf[int(n * 0.75)]
                iqr = q3 - q1
                iqr_lower = q1 - 1.5 * iqr
                iqr_upper = q3 + 1.5 * iqr

                stats_data[metric] = {
                    "value": val,
                    "mean": round(mean_val, 2),
                    "std": round(std_val, 3),
                    "z_score": round(z_score, 2),
                    "iqr_lower": round(iqr_lower, 2),
                    "iqr_upper": round(iqr_upper, 2),
                }

                # Anomaly condition: |Z| > threshold OR IQR boundary breach with non-zero variance
                if abs(z_score) >= self.z_threshold:
                    anomalies.append(
                        f"STATISTICAL SPIKE: {metric.capitalize()} |Z|={abs(z_score):.2f} > {self.z_threshold} "
                        f"(Val: {val:.2f}, Mean: {mean_val:.2f}, σ: {std_val:.2f})"
                    )
                elif iqr > 0.05 and (val < iqr_lower or val > iqr_upper):
                    anomalies.append(
                        f"STATISTICAL OUTLIER (IQR): {metric.capitalize()}={val:.2f} outside [{iqr_lower:.2f}, {iqr_upper:.2f}]"
                    )
            else:
                stats_data[metric] = {
                    "value": val,
                    "mean": val,
                    "std": 0.0,
                    "z_score": 0.0,
                    "iqr_lower": val,
                    "iqr_upper": val,
                }

            # Append current value to buffer for future window calculations
            buffer.append(val)

        elapsed_ms = (time.perf_counter() - start_t) * 1000.0
        triggered = len(anomalies) > 0

        return {
            "tier": 2,
            "name": "Statistical Rolling Z-Score / IQR",
            "triggered": triggered,
            "severity": "WARNING" if triggered else "NOMINAL",
            "violations": anomalies,
            "metrics": stats_data,
            "execution_ms": round(elapsed_ms, 3)
        }

