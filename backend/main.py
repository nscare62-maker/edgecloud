"""
FastAPI Cloud ML Backend & Ingestion Engine
Orchestrates multi-tiered anomaly detection, WebSocket live streaming,
time-series database persistence, edge gateway sync, and ML inference.
"""

import asyncio
import json
import os
import secrets
import time
from contextlib import asynccontextmanager
from typing import List, Dict, Any, Optional

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException, BackgroundTasks, UploadFile, File, Body, Depends, Query, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, PlainTextResponse, HTMLResponse
from starlette.middleware.base import BaseHTTPMiddleware

from backend.ml_engine import CloudMLEngine
from backend.db import CloudDatabase
from backend.models import (
    TelemetryPayload,
    AnomalyInjectionRequest,
    EdgeSyncBatch,
    NetworkToggleRequest,
    AuthSessionRequest,
    DatasetTextRequest,
    SupabaseConfigRequest,
)
from backend.security import (
    SESSION_COOKIE_NAME,
    RateLimiter,
    create_session_token,
    get_api_key,
    is_auth_enabled,
    is_production,
    require_device_auth,
    require_operator_auth,
    require_strict_admin,
    sanitize_env_value,
    validate_supabase_url,
    verify_operator_credentials,
    verify_websocket_auth,
)
from simulator.sensor_engine import IndustrialSensorSimulator
from edge.gateway import EdgeGateway

# Initialize Core Services
cloud_db = CloudDatabase(db_path="backend/data/timeseries.db")
cloud_ml = CloudMLEngine()
sensor_sim = IndustrialSensorSimulator(device_id="edge-node-01", sample_rate_hz=2.0)
edge_gw = EdgeGateway(db_path="edge/data/edge_buffer.db", device_id="edge-node-01")

hardware_status = {
    "is_connected": False,
    "device_id": None,
    "last_seen": None,
    "packet_count": 0
}

def sync_forward_to_cloud(packet: Dict[str, Any]):
    try:
        sample = {
            "device_id": packet.get("device_id", "edge-node-01"),
            "timestamp": packet["timestamp"],
            "tick": packet.get("tick", 0),
            "temperature": packet["telemetry"]["temperature"],
            "humidity": packet["telemetry"]["humidity"],
            "pressure": packet["telemetry"]["pressure"],
            "vibration": packet["telemetry"]["vibration"],
        }
        t3 = cloud_ml.infer(sample)
        t1_trig = packet["tier1"]["triggered"] if packet.get("tier1") else False
        t2_trig = packet["tier2"]["triggered"] if packet.get("tier2") else False
        cloud_db.insert_telemetry(
            device_id=sample["device_id"],
            timestamp=sample["timestamp"],
            tick=sample["tick"],
            temperature=sample["temperature"],
            humidity=sample["humidity"],
            pressure=sample["pressure"],
            vibration=sample["vibration"],
            t1_triggered=t1_trig,
            t2_triggered=t2_trig,
            t3_triggered=t3["triggered"],
            anomaly_score=t3["anomaly_score"],
            source="sync_backfill"
        )
    except Exception as e:
        print(f"[SYNC BACKFILL ERROR] {e}")

edge_gw.cloud_forward_callback = sync_forward_to_cloud

# WebSocket Connection Manager
class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)

    async def broadcast(self, message: Dict[str, Any]):
        msg_text = json.dumps(message)
        dead_connections = []
        for connection in self.active_connections:
            try:
                await connection.send_text(msg_text)
            except Exception:
                dead_connections.append(connection)
        for dc in dead_connections:
            self.disconnect(dc)

ws_manager = ConnectionManager()

# Background Processing & Ingestion Loop
streaming_task = None
is_streaming_active = True

def process_and_dispatch_sample(raw_sample: Dict[str, Any], is_backfill: bool = False) -> Dict[str, Any]:
    """
    Executes the multi-tiered detection pipeline:
    1. Edge Gateway: Tier 1 Bound Check (<1ms)
    2. Edge Gateway: Tier 2 Statistical Z-Score / IQR (<10ms)
    3. Edge Gateway: Local Actuators & SQLite Ring Buffer
    4. Cloud Backend: Tier 3 Machine Learning Isolation Forest (20-60ms)
    5. Persistence & Alert logging
    """
    # Run Edge processing
    edge_packet = edge_gw.process_telemetry(raw_sample)
    
    t1 = edge_packet["tier1"]
    t2 = edge_packet["tier2"]
    is_offline = (edge_packet["edge_network_state"] == "OFFLINE" and not is_backfill)

    # Cloud ML Inference (Tier 3)
    if is_offline:
        t3 = {
            "tier": 3,
            "name": "Cloud Isolation Forest ML",
            "triggered": False,
            "anomaly_score": 0.0,
            "status": "OFFLINE_BUFFERED",
            "reason": "Edge network dropped; queued in local ring-buffer for sync",
            "execution_ms": 0.0
        }
    else:
        t3 = cloud_ml.infer(raw_sample)

        # Persist in Cloud Database when online or backfilling
        cloud_db.insert_telemetry(
            device_id=raw_sample.get("device_id", "edge-node-01"),
            timestamp=raw_sample["timestamp"],
            tick=raw_sample.get("tick", 0),
            temperature=raw_sample["temperature"],
            humidity=raw_sample["humidity"],
            pressure=raw_sample["pressure"],
            vibration=raw_sample["vibration"],
            t1_triggered=t1["triggered"],
            t2_triggered=t2["triggered"],
            t3_triggered=t3["triggered"],
            anomaly_score=t3["anomaly_score"],
            source="sync_backfill" if is_backfill else "edge_stream"
        )

        # Check and generate alerts when online
        if t1["triggered"]:
            for viol in t1.get("violations", []):
                cloud_db.insert_alert(
                    tier=1,
                    severity=t1.get("severity", "CRITICAL"),
                    title="Tier 1: Physical Boundary Breach",
                    description=viol,
                    timestamp=raw_sample["timestamp"],
                    device_id=raw_sample.get("device_id", "edge-node-01"),
                    sensor_values=raw_sample,
                    actuators=edge_packet.get("actuators_triggered", [])
                )

        if t2["triggered"]:
            for viol in t2.get("violations", []):
                cloud_db.insert_alert(
                    tier=2,
                    severity="WARNING",
                    title="Tier 2: Statistical Drift / Z-Score Spike",
                    description=viol,
                    timestamp=raw_sample["timestamp"],
                    device_id=raw_sample.get("device_id", "edge-node-01"),
                    sensor_values=raw_sample,
                    actuators=edge_packet.get("actuators_triggered", [])
                )

        if t3["triggered"]:
            cloud_db.insert_alert(
                tier=3,
                severity="ANALYTIC",
                title="Tier 3: Multi-Variable ML Anomaly",
                description=t3.get("reason", "Multivariate covariance anomaly detected by Isolation Forest"),
                timestamp=raw_sample["timestamp"],
                device_id=raw_sample.get("device_id", "edge-node-01"),
                sensor_values=raw_sample,
                actuators=[]
            )

    full_payload = {
        "type": "telemetry_packet",
        "device_id": raw_sample.get("device_id", "edge-node-01"),
        "timestamp": raw_sample["timestamp"],
        "tick": raw_sample.get("tick", 0),
        "telemetry": {
            "temperature": raw_sample["temperature"],
            "humidity": raw_sample["humidity"],
            "pressure": raw_sample["pressure"],
            "vibration": raw_sample["vibration"],
        },
        "tier1": t1,
        "tier2": t2,
        "tier3": t3,
        "actuators_triggered": edge_packet.get("actuators_triggered", []),
        "edge_network_state": edge_packet["edge_network_state"],
        "buffered_pending_count": edge_packet["buffered_pending_count"],
        "sync_status": edge_packet["sync_status"],
        "is_backfilled": is_backfill,
        "active_anomaly_mode": sensor_sim.active_anomaly,
        "anomaly_remaining_ticks": sensor_sim.anomaly_remaining_ticks
    }

    return full_payload

async def background_telemetry_loop():
    """Continuous simulation & processing loop running at 2 Hz."""
    print("[CLOUD CORE] Starting background telemetry simulation pipeline...")
    while is_streaming_active:
        try:
            # 1. Generate next industrial sample from simulator
            sample = sensor_sim.generate_sample()
            
            # 2. Process through Edge & Cloud pipeline
            result_payload = process_and_dispatch_sample(sample)
            
            # 3. Broadcast to all active WebSocket clients (Frontend UI)
            await ws_manager.broadcast(result_payload)
            
            await asyncio.sleep(0.5)  # 2 Hz telemetry stream
        except Exception as e:
            print(f"[BACKGROUND LOOP] Telemetry cycle error: {e}")
            await asyncio.sleep(1.0)

@asynccontextmanager
async def lifespan(app: FastAPI):
    global streaming_task
    streaming_task = asyncio.create_task(background_telemetry_loop())
    yield
    global is_streaming_active
    is_streaming_active = False
    if streaming_task:
        streaming_task.cancel()

_prod_mode = is_production()
app = FastAPI(
    title="Edge-Cloud Live Industrial Anomaly Detection Platform",
    description="High-performance edge-to-cloud telemetry and multi-tiered anomaly detection core.",
    version="1.0.0",
    lifespan=lifespan,
    docs_url=None if _prod_mode else "/docs",
    redoc_url=None if _prod_mode else "/redoc",
    openapi_url=None if _prod_mode else "/openapi.json",
)


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"

        proto = request.headers.get("x-forwarded-proto", request.url.scheme)
        if proto == "https":
            response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"

        path = request.url.path
        if not (path.startswith("/docs") or path.startswith("/redoc") or path == "/openapi.json"):
            response.headers["Content-Security-Policy"] = (
                "default-src 'self'; "
                "script-src 'self'; "
                "style-src 'self' 'unsafe-inline'; "
                "img-src 'self' data:; "
                "font-src 'self' data:; "
                "connect-src 'self' ws: wss:; "
                "object-src 'none'; "
                "base-uri 'self'; "
                "frame-ancestors 'none'"
            )
        return response


app.add_middleware(SecurityHeadersMiddleware)

# Restrictive CORS policy (same-origin served in production unless ALLOWED_ORIGINS configured)
_raw_origins = os.getenv("ALLOWED_ORIGINS", "").strip()
if _raw_origins:
    _allowed_origins = [o.strip().rstrip("/") for o in _raw_origins.split(",") if o.strip() and o.strip() != "*"]
elif _prod_mode:
    _allowed_origins = []
else:
    _allowed_origins = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:8000",
        "http://127.0.0.1:8000",
    ]

app.add_middleware(
    CORSMiddleware,
    allow_origins=_allowed_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization", "X-API-Key", "X-Device-Key"],
)

# Rate limiters
_auth_limiter = RateLimiter(max_requests=10, window_seconds=60, scope="auth")
_telemetry_limiter = RateLimiter(max_requests=120, window_seconds=10, scope="telemetry")
_upload_limiter = RateLimiter(max_requests=10, window_seconds=60, scope="upload")
_heavy_ops_limiter = RateLimiter(max_requests=10, window_seconds=60, scope="heavy_ops")

MAX_UPLOAD_BYTES = 5 * 1024 * 1024  # 5 MB
MAX_DATASET_ROWS = 5000

# ----------------- Authentication APIs -----------------

@app.get("/api/auth/status")
def get_auth_status(request: Request):
    enabled = is_auth_enabled()
    return {
        "auth_enabled": enabled,
        "authenticated": verify_operator_credentials(request) if enabled else True,
    }


@app.post("/api/auth/session", dependencies=[Depends(_auth_limiter)])
def create_auth_session(req: AuthSessionRequest, request: Request, response: Response):
    api_key = get_api_key()
    if not api_key:
        return {"status": "auth_disabled", "authenticated": True}
    if not secrets.compare_digest(req.api_key.strip(), api_key):
        raise HTTPException(status_code=401, detail="Invalid API key")

    token = create_session_token(role="operator", ttl_seconds=86400)
    is_https = request.headers.get("x-forwarded-proto", request.url.scheme) == "https"
    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=token,
        httponly=True,
        samesite="strict",
        secure=is_https,
        max_age=86400,
        path="/",
    )
    return {"status": "authenticated", "authenticated": True}


@app.post("/api/auth/logout")
def clear_auth_session(response: Response):
    response.delete_cookie(key=SESSION_COOKIE_NAME, path="/")
    return {"status": "logged_out"}


# ----------------- REST & WebSocket APIs -----------------

@app.websocket("/ws/telemetry")
async def websocket_telemetry_endpoint(websocket: WebSocket):
    """Real-time bi-directional WebSocket connection for industrial UI."""
    if not await verify_websocket_auth(websocket):
        await websocket.close(code=1008, reason="Authentication required")
        return

    await ws_manager.connect(websocket)
    try:
        # Send initial handshake with recent history and system metadata
        recent_data = cloud_db.get_recent_telemetry(limit=60)
        recent_alerts = cloud_db.get_alerts(limit=25)
        edge_status = edge_gw.get_status()
        
        await websocket.send_text(json.dumps({
            "type": "handshake",
            "recent_telemetry": recent_data,
            "recent_alerts": recent_alerts,
            "edge_status": edge_status,
            "simulator_state": {
                "active_anomaly": sensor_sim.active_anomaly,
                "anomaly_remaining_ticks": sensor_sim.anomaly_remaining_ticks,
                "auto_random_anomalies": sensor_sim.auto_random_anomalies
            }
        }))
        
        while True:
            # Keep-alive or handle client messages
            data = await websocket.receive_text()
            try:
                cmd = json.loads(data)
                if cmd.get("action") == "ping":
                    await websocket.send_text(json.dumps({"type": "pong", "time": time.time()}))
            except Exception:
                pass
    except WebSocketDisconnect:
        ws_manager.disconnect(websocket)
    except Exception as e:
        print(f"[WEBSOCKET] Error: {e}")
        ws_manager.disconnect(websocket)

@app.get("/api/telemetry/recent", dependencies=[Depends(require_operator_auth)])
def get_recent_telemetry(limit: int = Query(60, ge=1, le=500)):
    """Fetches recent historical telemetry for charts."""
    return cloud_db.get_recent_telemetry(limit=limit)

@app.post("/api/telemetry", dependencies=[Depends(require_device_auth), Depends(_telemetry_limiter)])
async def ingest_telemetry(payload: TelemetryPayload):
    """
    Direct ingestion endpoint for physical ESP32 or external sensor hardware.
    """
    now = time.time()
    sample = {
        "device_id": payload.device_id,
        "timestamp": payload.timestamp or now,
        "tick": payload.tick or 0,
        "temperature": payload.temperature,
        "humidity": payload.humidity,
        "pressure": payload.pressure,
        "vibration": payload.vibration,
    }
    hardware_status["is_connected"] = True
    hardware_status["device_id"] = payload.device_id
    hardware_status["last_seen"] = now
    hardware_status["packet_count"] += 1

    result = process_and_dispatch_sample(sample)
    await ws_manager.broadcast(result)
    return {"status": "ingested", "record": result}

@app.get("/api/hardware/status", dependencies=[Depends(require_operator_auth)])
def get_hardware_status():
    """Returns heartbeat status of physical ESP32 microcontroller."""
    is_live = bool(
        hardware_status["is_connected"]
        and hardware_status["last_seen"] is not None
        and (time.time() - hardware_status["last_seen"]) < 6.0
    )
    return {
        "is_connected": is_live,
        "device_id": hardware_status["device_id"],
        "last_seen": hardware_status["last_seen"],
        "seconds_ago": round(time.time() - hardware_status["last_seen"], 1) if hardware_status["last_seen"] else None,
        "packet_count": hardware_status["packet_count"]
    }

@app.get("/api/alerts", dependencies=[Depends(require_operator_auth)])
def get_alerts(limit: int = Query(50, ge=1, le=500), acknowledged: Optional[bool] = None):
    """Returns alerts logged across all tiers."""
    return cloud_db.get_alerts(limit=limit, acknowledged=acknowledged)

@app.post("/api/alerts/{alert_id}/acknowledge", dependencies=[Depends(require_operator_auth)])
async def acknowledge_alert(alert_id: int):
    """Marks an alert as acknowledged by plant operator."""
    success = cloud_db.acknowledge_alert(alert_id)
    if not success:
        raise HTTPException(status_code=404, detail="Alert not found")
    await ws_manager.broadcast({
        "type": "alert_acknowledged",
        "alert_id": alert_id,
        "timestamp": time.time()
    })
    return {"status": "success", "alert_id": alert_id}

@app.post("/api/simulator/anomaly", dependencies=[Depends(require_operator_auth)])
async def inject_anomaly(req: AnomalyInjectionRequest):
    """Injects simulated anomaly (Tier 1, Tier 2, Tier 3, or Freeze)."""
    sensor_sim.set_anomaly(req.anomaly_type, duration_seconds=req.duration_seconds)
    await ws_manager.broadcast({
        "type": "simulator_updated",
        "active_anomaly": sensor_sim.active_anomaly,
        "duration_seconds": req.duration_seconds
    })
    return {
        "status": "anomaly_injected",
        "anomaly_type": sensor_sim.active_anomaly,
        "duration_seconds": req.duration_seconds
    }

@app.post("/api/simulator/clear", dependencies=[Depends(require_operator_auth)])
async def clear_anomaly():
    """Resets simulator to nominal operation."""
    sensor_sim.clear_anomaly()
    await ws_manager.broadcast({
        "type": "simulator_updated",
        "active_anomaly": "NONE"
    })
    return {"status": "cleared", "mode": "NOMINAL"}

@app.post("/api/simulator/toggle-auto", dependencies=[Depends(require_operator_auth)])
def toggle_auto_random_anomalies():
    """Toggles intermittent automatic random anomaly injection."""
    sensor_sim.auto_random_anomalies = not sensor_sim.auto_random_anomalies
    return {
        "status": "success",
        "auto_random_anomalies": sensor_sim.auto_random_anomalies
    }

@app.post("/api/edge/network-toggle", dependencies=[Depends(require_operator_auth)])
async def toggle_edge_network(req: NetworkToggleRequest):
    """
    Simulates edge network disconnect / reconnect.
    When disconnected, edge buffers locally without data loss.
    When reconnected, auto-sync can be triggered.
    """
    is_online = edge_gw.toggle_network(force_offline=req.force_offline)
    status_payload = {
        "type": "edge_network_state_changed",
        "network_status": "ONLINE" if is_online else "OFFLINE",
        "simulated_offline": edge_gw.simulated_offline,
        "pending_sync_count": edge_gw.buffer.get_pending_sync_count()
    }
    await ws_manager.broadcast(status_payload)
    return status_payload

@app.post("/api/edge/trigger-sync", dependencies=[Depends(require_operator_auth)])
async def trigger_edge_sync(background_tasks: BackgroundTasks):
    """
    Flushes local SQLite ring-buffer to cloud in chronological batches.
    """
    def do_sync():
        edge_gw.trigger_sync(batch_size=50)
    
    background_tasks.add_task(do_sync)
    return {"status": "sync_initiated", "pending_before_sync": edge_gw.buffer.get_pending_sync_count()}

@app.post("/api/actuators/reset", dependencies=[Depends(require_operator_auth)])
async def reset_emergency_shutoff():
    """Manually clears emergency shutoff valve latch."""
    edge_gw.actuators.reset_emergency_shutoff()
    await ws_manager.broadcast({
        "type": "actuators_updated",
        "actuators": edge_gw.actuators.get_status()
    })
    return {"status": "reset", "actuators": edge_gw.actuators.get_status()}

@app.get("/api/edge/status", dependencies=[Depends(require_operator_auth)])
def get_edge_status():
    """Returns edge gateway node health and buffer count."""
    return edge_gw.get_status()

@app.get("/api/workload/status", dependencies=[Depends(require_operator_auth)])
def get_workload_status():
    """Returns dynamic workload distribution engine metrics."""
    return edge_gw.workload.get_status()

@app.get("/api/ml/status", dependencies=[Depends(require_operator_auth)])
def get_ml_status():
    """Returns Isolation Forest model metrics."""
    return {
        "model_version": cloud_ml.model_version,
        "contamination": cloud_ml.contamination,
        "n_estimators": cloud_ml.n_estimators,
        "is_fitted": cloud_ml.is_fitted,
        "training_samples_count": cloud_ml.training_samples_count,
        "training_time_sec": cloud_ml.training_time_sec,
    }

@app.post("/api/ml/retrain", dependencies=[Depends(require_operator_auth), Depends(_heavy_ops_limiter)])
def retrain_ml_model():
    """Retrains Tier 3 Isolation Forest model using recent database telemetry."""
    recent = cloud_db.get_recent_telemetry(limit=500)
    if len(recent) < 50:
        # Bootstrap with nominal distribution
        cloud_ml._bootstrap_model()
        return {"status": "re_bootstrapped", "samples": cloud_ml.training_samples_count}
    result = cloud_ml.retrain(recent)
    return result

@app.post("/api/benchmark/run", dependencies=[Depends(require_operator_auth), Depends(_heavy_ops_limiter)])
def run_latency_benchmark(iterations: int = Query(50, ge=10, le=100)):
    """Executes microsecond-resolution SLA latency profiling across all tiers."""
    from backend.benchmark import PipelineBenchmarkRunner
    runner = PipelineBenchmarkRunner(iterations=iterations)
    return runner.run_benchmark()

# ----------------- Dataset Upload & Offline Batch Analyzer -----------------
from backend.dataset_analyzer import DatasetAnalyzer
dataset_analyzer = DatasetAnalyzer()

@app.post("/api/dataset/upload", dependencies=[Depends(require_operator_auth), Depends(_upload_limiter)])
async def upload_and_analyze_dataset(file: UploadFile = File(...)):
    """Receives uploaded CSV or JSON dataset (max 5 MB / 5000 rows) and batch-processes it."""
    raw_chunks = []
    total_bytes = 0
    while True:
        chunk = await file.read(1024 * 256)
        if not chunk:
            break
        total_bytes += len(chunk)
        if total_bytes > MAX_UPLOAD_BYTES:
            raise HTTPException(status_code=413, detail="Uploaded dataset exceeds 5 MB limit")
        raw_chunks.append(chunk)

    contents = b"".join(raw_chunks).decode("utf-8", errors="replace")
    if file.filename and file.filename.lower().endswith(".json"):
        try:
            data = json.loads(contents)
        except json.JSONDecodeError:
            raise HTTPException(status_code=400, detail="Invalid JSON dataset format")
        rows = data if isinstance(data, list) else data.get("rows", [])
        if not isinstance(rows, list):
            raise HTTPException(status_code=400, detail="JSON dataset must contain a list of rows")
    else:
        rows = dataset_analyzer.parse_csv(contents)

    if len(rows) > MAX_DATASET_ROWS:
        raise HTTPException(status_code=413, detail=f"Dataset exceeds maximum {MAX_DATASET_ROWS} rows")
    return dataset_analyzer.analyze_dataset(rows)

@app.post("/api/dataset/analyze-text", dependencies=[Depends(require_operator_auth), Depends(_upload_limiter)])
async def analyze_dataset_text(payload: DatasetTextRequest):
    """Analyzes raw CSV text or array of rows directly."""
    if payload.csv_text:
        rows = dataset_analyzer.parse_csv(payload.csv_text)
    else:
        rows = payload.rows or []
    if len(rows) > MAX_DATASET_ROWS:
        raise HTTPException(status_code=413, detail=f"Dataset exceeds maximum {MAX_DATASET_ROWS} rows")
    return dataset_analyzer.analyze_dataset(rows)

@app.get("/api/dataset/sample-csv", dependencies=[Depends(require_operator_auth)])
def get_sample_csv():
    """Returns sample industrial telemetry CSV for instant 1-click testing."""
    csv_str = DatasetAnalyzer.generate_sample_csv()
    return PlainTextResponse(content=csv_str, media_type="text/csv")

@app.get("/api/system/status", dependencies=[Depends(require_operator_auth)])
def get_system_status():
    """Comprehensive system-wide diagnostic status."""
    db_stats = cloud_db.get_stats()
    return {
        "platform": "Edge-Cloud Industrial Anomaly Detection Core",
        "version": "1.0.0",
        "system_time": time.time(),
        "database": db_stats,
        "supabase": cloud_db.supabase.get_status() if cloud_db.supabase else None,
        "edge_node": edge_gw.get_status(),
        "ml_engine": {
            "model_version": cloud_ml.model_version,
            "is_fitted": cloud_ml.is_fitted
        },
        "security": {
            "auth_enabled": is_auth_enabled(),
            "device_key_configured": bool(os.getenv("VORTEX_DEVICE_KEY", "").strip()),
            "production_mode": _prod_mode,
        },
        "simulator": {
            "device_id": sensor_sim.device_id,
            "active_anomaly": sensor_sim.active_anomaly,
            "remaining_ticks": sensor_sim.anomaly_remaining_ticks,
            "sample_rate_hz": sensor_sim.sample_rate_hz
        }
    }

@app.get("/api/supabase/status", dependencies=[Depends(require_operator_auth)])
def get_supabase_status():
    if cloud_db.supabase:
        return cloud_db.supabase.get_status()
    return {"status": "unsupported", "message": "Supabase sync module not loaded"}

@app.post("/api/supabase/test", dependencies=[Depends(require_operator_auth), Depends(_heavy_ops_limiter)])
def test_supabase_connection():
    if cloud_db.supabase:
        return cloud_db.supabase.test_connection()
    return {"status": "unsupported", "message": "Supabase sync module not loaded"}

@app.post("/api/supabase/config", dependencies=[Depends(require_strict_admin), Depends(_heavy_ops_limiter)])
def configure_supabase(payload: SupabaseConfigRequest):
    url = validate_supabase_url(payload.supabase_url)
    key = sanitize_env_value(payload.supabase_key, "supabase_key")
    enabled = bool(payload.enabled)

    if cloud_db.supabase:
        cloud_db.supabase.url = url
        cloud_db.supabase.key = key
        cloud_db.supabase.enabled = enabled

        if os.getenv("ALLOW_RUNTIME_ENV_WRITE", "").lower() in ("1", "true", "yes"):
            env_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env")
            try:
                with open(env_path, "w", encoding="utf-8") as f:
                    f.write(f"SUPABASE_URL={url}\nSUPABASE_KEY={key}\nSUPABASE_ENABLED={'true' if enabled else 'false'}\n")
            except Exception as e:
                print(f"[ENV SAVE ERROR] {e}")

        test_res = cloud_db.supabase.test_connection()
        return {
            "status": "updated",
            "connection_test": test_res,
            "supabase_status": cloud_db.supabase.get_status()
        }
    return {"status": "error", "message": "Supabase module not loaded"}

@app.get("/mobile/app.js")
async def mobile_telemetry_script():
    js_content = """
let isStreaming = false;
let streamTimer = null;
let currentTemp = 32.0;
let currentVib = 0.15;
let tickCount = 0;

function appendLog(msg) {
  const box = document.getElementById('logBox');
  const line = document.createElement('div');
  line.textContent = msg;
  box.prepend(line);
  while (box.children.length > 50) {
    box.removeChild(box.lastChild);
  }
}

function updateTemp(val) {
  currentTemp = parseFloat(val);
  document.getElementById('tempDisp').textContent = currentTemp.toFixed(1) + '°C';
}

function setTemp(val) {
  document.getElementById('tempSlider').value = val;
  updateTemp(val);
}

function attachMotionListener() {
  let lastX = 0, lastY = 0, lastZ = 0;
  window.addEventListener('devicemotion', (e) => {
    const acc = e.accelerationIncludingGravity || e.acceleration;
    if (acc) {
      const dx = (acc.x || 0) - lastX;
      const dy = (acc.y || 0) - lastY;
      const dz = (acc.z || 0) - lastZ;
      const delta = Math.sqrt(dx*dx + dy*dy + dz*dz) / 9.81;
      currentVib = Math.max(0.12, Math.min(3.0, parseFloat(delta.toFixed(2))));
      document.getElementById('vibDisp').textContent = currentVib.toFixed(2) + ' g';
      lastX = acc.x || 0; lastY = acc.y || 0; lastZ = acc.z || 0;
    }
  });
  appendLog('Motion sensor activated! Shake phone to vary vibration.');
}

function initMotion() {
  if (typeof DeviceMotionEvent !== 'undefined') {
    if (typeof DeviceMotionEvent.requestPermission === 'function') {
      DeviceMotionEvent.requestPermission().then(resp => {
        if (resp === 'granted') attachMotionListener();
      });
    } else {
      attachMotionListener();
    }
  } else {
    appendLog('DeviceMotionEvent not supported on this browser.');
  }
}

async function sendPacket() {
  tickCount++;
  const deviceId = (document.getElementById('deviceId').value || 'mobile-node').trim();
  const deviceKey = (document.getElementById('deviceKey').value || '').trim();
  const payload = {
    device_id: deviceId,
    temperature: currentTemp,
    humidity: 48.0,
    pressure: 101.32,
    vibration: currentVib
  };
  const headers = { 'Content-Type': 'application/json' };
  if (deviceKey) headers['X-Device-Key'] = deviceKey;

  try {
    const res = await fetch('/api/telemetry', {
      method: 'POST',
      headers,
      body: JSON.stringify(payload)
    });
    if (res.status === 401) {
      document.getElementById('authCard').style.display = 'block';
      appendLog('[AUTH] Server requires Device/Operator Key (HTTP 401).');
      if (isStreaming) toggleStreaming();
      return;
    }
    const data = await res.json();
    const r = data.record;
    const t1 = r.tier1 && r.tier1.triggered ? 'T1_FAIL' : 'T1_OK';
    const t3 = r.tier3 && r.tier3.triggered
      ? 'T3_ANOMALY (' + r.tier3.anomaly_score + ')'
      : 'T3_OK (' + r.tier3.anomaly_score + ')';
    appendLog('[#' + tickCount + '] Temp: ' + currentTemp + '°C | Vib: ' + currentVib + 'g -> ' + t1 + ' | ' + t3);

    const badge = document.getElementById('statusBadge');
    if ((r.tier1 && r.tier1.triggered) || (r.tier3 && r.tier3.triggered)) {
      badge.className = 'badge badge-alert';
      badge.textContent = 'ANOMALY DETECTED';
    } else {
      badge.className = 'badge badge-on';
      badge.textContent = 'TRANSMITTING';
    }
  } catch (err) {
    appendLog('Transmission error: ' + err.message);
  }
}

function toggleStreaming() {
  const btn = document.getElementById('toggleBtn');
  const badge = document.getElementById('statusBadge');
  if (!isStreaming) {
    isStreaming = true;
    btn.className = 'btn-stream btn-stop';
    btn.textContent = 'STOP TRANSMITTING';
    badge.className = 'badge badge-on';
    badge.textContent = 'TRANSMITTING';
    sendPacket();
    streamTimer = setInterval(sendPacket, 1500);
  } else {
    isStreaming = false;
    clearInterval(streamTimer);
    btn.className = 'btn-stream btn-start';
    btn.textContent = 'START TRANSMITTING';
    badge.className = 'badge badge-off';
    badge.textContent = 'IDLE';
  }
}

document.addEventListener('DOMContentLoaded', () => {
  document.getElementById('tempSlider').addEventListener('input', (e) => updateTemp(e.target.value));
  document.querySelectorAll('[data-temp]').forEach((btn) => {
    btn.addEventListener('click', () => setTemp(btn.getAttribute('data-temp')));
  });
  document.getElementById('motionBtn').addEventListener('click', initMotion);
  document.getElementById('toggleBtn').addEventListener('click', toggleStreaming);
  fetch('/api/auth/status').then(r => r.json()).then(d => {
    if (d.auth_enabled && !d.authenticated) {
      document.getElementById('authCard').style.display = 'block';
    }
  }).catch(() => {});
});
"""
    return PlainTextResponse(content=js_content, media_type="application/javascript")

@app.get("/mobile", response_class=HTMLResponse)
async def mobile_telemetry_page():
    html_content = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
  <title>Vortex Edge - Mobile Node</title>
  <style>
    * { box-sizing: border-box; margin: 0; padding: 0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; }
    body { background: #141413; color: #f5f5f4; padding: 16px; min-height: 100vh; }
    .card { background: #1c1917; border-radius: 14px; padding: 18px; margin-bottom: 14px; border: 1px solid #292524; }
    h1 { font-size: 1.2rem; font-weight: 700; color: #10b981; margin-bottom: 4px; }
    .sub { font-size: 0.78rem; color: #a8a29e; margin-bottom: 12px; }
    .row { display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px; }
    label { font-size: 0.85rem; color: #d6d3d1; font-weight: 500; }
    .val { font-size: 1.25rem; font-weight: 700; color: #10b981; font-family: monospace; }
    input[type=range] { width: 100%; margin: 8px 0; accent-color: #10b981; height: 6px; }
    input[type=text], input[type=password] { width: 100%; background: #0c0a09; border: 1px solid #44403c; color: #fafaf9; padding: 10px 12px; border-radius: 8px; font-size: 0.9rem; margin-top: 4px; }
    .btn-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px; margin: 10px 0; }
    button { padding: 10px; border-radius: 8px; border: none; font-weight: 600; font-size: 0.82rem; cursor: pointer; }
    .btn-sec { background: #292524; color: #e7e5e4; }
    .btn-crit { background: #991b1b; color: #fecaca; }
    .btn-stream { width: 100%; padding: 14px; font-size: 1rem; margin-top: 8px; }
    .btn-start { background: #10b981; color: white; }
    .btn-stop { background: #dc2626; color: white; }
    .badge { padding: 4px 10px; border-radius: 9999px; font-size: 0.75rem; font-weight: 600; }
    .badge-off { background: #292524; color: #a8a29e; }
    .badge-on { background: #064e3b; color: #34d399; }
    .badge-alert { background: #7f1d1d; color: #fca5a5; }
    .log-box { background: #0c0a09; border-radius: 8px; padding: 10px; font-size: 0.75rem; font-family: monospace; max-height: 140px; overflow-y: auto; color: #a8a29e; }
    .tip { font-size: 0.75rem; color: #a8a29e; line-height: 1.4; margin-top: 8px; }
  </style>
</head>
<body>
  <div class="card">
    <h1>Mobile Edge Node</h1>
    <p class="sub">Stream phone sensor &amp; temperature telemetry directly to Vortex Edge.</p>
    <label for="deviceId">Device Identifier:</label>
    <input type="text" id="deviceId" value="mobile-user-phone" maxlength="64">
  </div>

  <div class="card" id="authCard" style="display:none;">
    <label for="deviceKey">Device / API Key (Server Auth Enabled):</label>
    <input type="password" id="deviceKey" placeholder="Enter VORTEX_DEVICE_KEY or VORTEX_API_KEY">
  </div>

  <div class="card">
    <div class="row">
      <label for="tempSlider">Phone Temperature</label>
      <span class="val" id="tempDisp">32.0°C</span>
    </div>
    <input type="range" id="tempSlider" min="20" max="55" step="0.5" value="32.0">
    <div class="btn-grid">
      <button class="btn-sec" type="button" data-temp="30.0">Normal 30°C</button>
      <button class="btn-sec" type="button" data-temp="37.5">Warm 37.5°C</button>
      <button class="btn-crit" type="button" data-temp="43.0">Critical 43°C</button>
    </div>
    <p class="tip">&gt; 40°C trips Tier 1 Emergency Interlock on the dashboard.</p>
  </div>

  <div class="card">
    <div class="row">
      <label>Live Motion / Vibration</label>
      <span class="val" id="vibDisp">0.15 g</span>
    </div>
    <button id="motionBtn" class="btn-sec" type="button" style="width:100%">Enable Motion Sensor (Shake Phone)</button>
    <p class="tip">Shake or tap your phone to observe physical vibration spike in real-time.</p>
  </div>

  <div class="card">
    <div class="row">
      <label>Status</label>
      <span id="statusBadge" class="badge badge-off">IDLE</span>
    </div>
    <button id="toggleBtn" class="btn-stream btn-start" type="button">START TRANSMITTING</button>
  </div>

  <div class="card">
    <label>Cloud Pipeline Response</label>
    <div id="logBox" class="log-box" style="margin-top:8px;">Ready to transmit...</div>
  </div>
  <script src="/mobile/app.js" defer></script>
</body>
</html>"""
    return HTMLResponse(content=html_content)


# Mount built frontend SPA
dist_dir = os.path.realpath(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "frontend", "dist"))
if os.path.exists(dist_dir):
    assets_dir = os.path.join(dist_dir, "assets")
    if os.path.exists(assets_dir):
        app.mount("/assets", StaticFiles(directory=assets_dir), name="assets")

    @app.get("/{full_path:path}")
    async def serve_spa(full_path: str):
        if full_path.startswith("api") or full_path.startswith("ws"):
            raise HTTPException(status_code=404, detail="API route not found")
        target_path = os.path.realpath(os.path.join(dist_dir, full_path))
        if target_path.startswith(dist_dir + os.sep) and os.path.isfile(target_path):
            return FileResponse(target_path)
        index_file = os.path.join(dist_dir, "index.html")
        if os.path.exists(index_file):
            return FileResponse(index_file)
        raise HTTPException(status_code=404, detail="Frontend index.html not found")

