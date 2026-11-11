"""
Pydantic Models for Telemetry, Alerts, Control, and Workload Telemetry
"""

from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any

class TelemetryPayload(BaseModel):
    device_id: str = "edge-node-alpha-01"
    timestamp: Optional[float] = None
    tick: Optional[int] = 0
    temperature: float = Field(..., description="Temperature in °C")
    humidity: float = Field(..., description="Relative Humidity in %")
    pressure: float = Field(..., description="Atmospheric/Process Pressure in kPa")
    vibration: float = Field(..., description="3-axis Vibration RMS in g")
    battery: Optional[float] = 100.0
    firmware: Optional[str] = "v1.4.0"

class AnomalyInjectionRequest(BaseModel):
    anomaly_type: str = Field(..., description="TIER1_THERMAL_CRITICAL, TIER1_PRESSURE_SURGE, TIER2_VIBRATION_SPIKE, TIER2_THERMAL_DRIFT, TIER3_COVARIANCE_ANOMALY, SENSOR_FREEZE, NONE")
    duration_seconds: float = Field(10.0, description="Duration in seconds")

class EdgeSyncBatch(BaseModel):
    records: List[Dict[str, Any]]

class NetworkToggleRequest(BaseModel):
    force_offline: Optional[bool] = None

class AlertAcknowledgeRequest(BaseModel):
    alert_id: int

