"""
Industrial Telemetry Simulation Engine
Generates continuous multi-variable industrial telemetry streams
(Temperature, Humidity, Pressure, Vibration) with configurable anomaly injection.
Supports standalone streaming, WebSocket emission, and direct pipeline piping.
"""

import math
import random
import time
from typing import Dict, Any, Optional

class IndustrialSensorSimulator:
    def __init__(self, device_id: str = "edge-node-alpha-01", sample_rate_hz: float = 2.0):
        self.device_id = device_id
        self.sample_rate_hz = sample_rate_hz
        self.interval = 1.0 / sample_rate_hz
        self.tick = 0
        
        # Nominal Baseline Parameters
        self.base_temp = 26.5      # °C
        self.base_hum = 48.0       # %RH
        self.base_press = 101.32   # kPa
        self.base_vib = 0.28       # g RMS (rotary machinery baseline)
        
        # Active Anomaly Mode
        # Options: "NONE", "TIER1_THERMAL_CRITICAL", "TIER1_PRESSURE_SURGE",
        #          "TIER2_VIBRATION_SPIKE", "TIER2_THERMAL_DRIFT", 
        #          "TIER3_COVARIANCE_ANOMALY", "SENSOR_FREEZE"
        self.active_anomaly: str = "NONE"
        self.anomaly_remaining_ticks: int = 0
        self.auto_random_anomalies: bool = False
        
        # Internal state for drift and freeze
        self._frozen_values: Optional[Dict[str, float]] = None
        self._drift_offset_temp: float = 0.0

    def set_anomaly(self, anomaly_type: str, duration_seconds: float = 10.0):
        """Injects a specific anomaly for a designated duration."""
        self.active_anomaly = anomaly_type.upper()
        self.anomaly_remaining_ticks = int(duration_seconds * self.sample_rate_hz)
        if self.active_anomaly == "SENSOR_FREEZE":
            self._frozen_values = self.generate_nominal()
        print(f"[SIMULATOR] Anomaly Injected: {self.active_anomaly} for {duration_seconds}s ({self.anomaly_remaining_ticks} ticks)")

    def clear_anomaly(self):
        """Immediately resets anomaly state to nominal."""
        self.active_anomaly = "NONE"
        self.anomaly_remaining_ticks = 0
        self._frozen_values = None
        self._drift_offset_temp = 0.0
        print("[SIMULATOR] Anomaly cleared. Operating in NOMINAL state.")

    def generate_nominal(self) -> Dict[str, float]:
        """Generates realistic industrial nominal telemetry with physical noise and harmonics."""
        t = self.tick * self.interval
        
        # Thermal: slow industrial cycle + Gaussian sensor noise
        temp = self.base_temp + 1.2 * math.sin(t * 0.03) + random.gauss(0, 0.25)
        
        # Humidity: inverse thermal correlation + slight noise
        hum = self.base_hum - 0.8 * math.sin(t * 0.03) + random.gauss(0, 0.45)
        hum = max(10.0, min(95.0, hum))
        
        # Pressure: compressor pump pulsation (~0.2 Hz) + noise
        press = self.base_press + 0.4 * math.sin(t * 0.4) + random.gauss(0, 0.15)
        
        # Vibration: bearing shaft rotation harmonics + mechanical vibration noise
        vib = self.base_vib + 0.05 * math.sin(t * 1.5) + abs(random.gauss(0, 0.04))
        
        return {
            "temperature": round(temp, 2),
            "humidity": round(hum, 2),
            "pressure": round(press, 2),
            "vibration": round(vib, 3),
        }

    def generate_sample(self) -> Dict[str, Any]:
        """
        Produces next telemetry sample, applying active anomaly injection if enabled.
        """
        self.tick += 1
        now_ts = time.time()
        
        # Automatic random intermittent anomaly generation
        if self.auto_random_anomalies and self.active_anomaly == "NONE":
            if random.random() < 0.02:  # ~2% chance per tick
                chosen = random.choice([
                    "TIER1_THERMAL_CRITICAL",
                    "TIER2_VIBRATION_SPIKE",
                    "TIER3_COVARIANCE_ANOMALY"
                ])
                self.set_anomaly(chosen, duration_seconds=random.uniform(5.0, 12.0))
        
        # Decrement remaining duration
        if self.anomaly_remaining_ticks > 0:
            self.anomaly_remaining_ticks -= 1
            if self.anomaly_remaining_ticks == 0:
                print(f"[SIMULATOR] Anomaly {self.active_anomaly} completed. Returning to NOMINAL.")
                self.active_anomaly = "NONE"
                self._frozen_values = None
                self._drift_offset_temp = 0.0

        sample_values = self.generate_nominal()

        # Apply specific anomaly distortions
        if self.active_anomaly == "TIER1_THERMAL_CRITICAL":
            # Exceeds Tier 1 threshold (> 40.0°C physical limit)
            # Simulates coolant failure or friction runaway
            sample_values["temperature"] = round(44.5 + random.uniform(1.5, 6.0), 2)
            sample_values["vibration"] = round(sample_values["vibration"] + 0.25, 3)

        elif self.active_anomaly == "TIER1_PRESSURE_SURGE":
            # Exceeds Tier 1 threshold (> 125.0 kPa physical safety limit)
            # Simulates pressure relief valve failure
            sample_values["pressure"] = round(132.0 + random.uniform(2.0, 9.0), 2)

        elif self.active_anomaly == "TIER2_VIBRATION_SPIKE":
            # High variance and sudden spike: |Z| > 3.5, but < 1.8g physical safety limit
            # Simulates bearing ball race defect or misalignment
            spike_multiplier = random.uniform(3.5, 5.0)
            sample_values["vibration"] = round(min(1.65, self.base_vib * spike_multiplier + abs(random.gauss(0, 0.15))), 3)

        elif self.active_anomaly == "TIER2_THERMAL_DRIFT":
            # Rapid rate of change (thermal drift), high Z-score without crossing 40°C yet
            self._drift_offset_temp += 0.8
            sample_values["temperature"] = round(min(38.8, self.base_temp + self._drift_offset_temp + random.gauss(0, 0.2)), 2)

        elif self.active_anomaly == "TIER3_COVARIANCE_ANOMALY":
            # Subtly shifted multivariate relationship!
            # Temp rises slightly (+5.5°C -> ~32°C, well below Tier 1 40°C and normal Z ~ 1.5)
            # Humidity drops (-12% -> ~36%, well above Tier 1 20%)
            # Pressure fluctuates (+3.8 kPa -> ~105 kPa, well below Tier 1 125 kPa)
            # Vibration rises slightly (+0.22g -> ~0.50g, well below Tier 1 1.8g)
            # All metrics pass Tier 1 and Tier 2 individually,
            # BUT their simultaneous joint correlation is highly abnormal!
            # Isolation Forest will spot this immediately!
            sample_values["temperature"] = round(32.2 + random.gauss(0, 0.2), 2)
            sample_values["humidity"] = round(36.5 + random.gauss(0, 0.3), 2)
            sample_values["pressure"] = round(105.4 + random.gauss(0, 0.15), 2)
            sample_values["vibration"] = round(0.52 + random.gauss(0, 0.03), 3)

        elif self.active_anomaly == "SENSOR_FREEZE":
            if self._frozen_values:
                sample_values = dict(self._frozen_values)

        return {
            "device_id": self.device_id,
            "timestamp": now_ts,
            "tick": self.tick,
            "temperature": sample_values["temperature"],
            "humidity": sample_values["humidity"],
            "pressure": sample_values["pressure"],
            "vibration": sample_values["vibration"],
            "injected_anomaly": self.active_anomaly,
            "status": "nominal" if self.active_anomaly == "NONE" else "anomaly_injected"
        }

