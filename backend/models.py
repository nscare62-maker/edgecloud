"""
Pydantic Models for Telemetry, Alerts, Control, Auth, and Workload Telemetry
"""

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class TelemetryPayload(BaseModel):
    device_id: str = Field(
        "edge-node-alpha-01",
        min_length=1,
        max_length=64,
        pattern=r"^[A-Za-z0-9._-]+$",
        description="Device identifier",
    )
    timestamp: Optional[float] = Field(None, ge=0.0, le=10_000_000_000.0)
    tick: Optional[int] = Field(0, ge=0, le=10_000_000_000)
    temperature: float = Field(..., ge=-100.0, le=500.0, description="Temperature in °C")
    humidity: float = Field(..., ge=0.0, le=100.0, description="Relative Humidity in %")
    pressure: float = Field(..., ge=0.0, le=2000.0, description="Atmospheric/Process Pressure in kPa")
    vibration: float = Field(..., ge=0.0, le=100.0, description="3-axis Vibration RMS in g")
    battery: Optional[float] = Field(100.0, ge=0.0, le=100.0)
    firmware: Optional[str] = Field("v1.4.0", max_length=32)


class AnomalyInjectionRequest(BaseModel):
    anomaly_type: str = Field(
        ...,
        min_length=1,
        max_length=64,
        description=(
            "TIER1_THERMAL_CRITICAL, TIER1_PRESSURE_SURGE, TIER2_VIBRATION_SPIKE, "
            "TIER2_THERMAL_DRIFT, TIER3_COVARIANCE_ANOMALY, SENSOR_FREEZE, NONE"
        ),
    )
    duration_seconds: float = Field(10.0, ge=1.0, le=300.0, description="Duration in seconds")


class EdgeSyncBatch(BaseModel):
    records: List[Dict[str, Any]] = Field(..., max_length=500)


class NetworkToggleRequest(BaseModel):
    force_offline: Optional[bool] = None


class AlertAcknowledgeRequest(BaseModel):
    alert_id: int = Field(..., ge=1)


class AuthSessionRequest(BaseModel):
    api_key: str = Field(..., min_length=1, max_length=256)


class DatasetTextRequest(BaseModel):
    csv_text: Optional[str] = Field(None, max_length=2_000_000)
    rows: Optional[List[Dict[str, Any]]] = Field(None, max_length=5000)


class SupabaseConfigRequest(BaseModel):
    supabase_url: str = Field("", max_length=512)
    supabase_key: str = Field("", max_length=1024)
    enabled: bool = True
