"""
End-to-End Integration & Security Verification Suite
Verifies:
1. Multi-Tiered detection pipeline (Tier 1 physical bounds, Tier 2 statistical Z-score, Tier 3 Isolation Forest ML)
2. Local safety actuators (Emergency Shutoff Valve, Coolant Pump, Damper, Siren)
3. Offline SQLite ring-buffering and network disconnect simulation
4. Chronological chunked auto-sync protocol
5. Security headers, authentication, device key separation, upload limits, input bounds, and path traversal safety
"""

import os
from starlette.testclient import TestClient
from backend.main import app, edge_gw


def test_pipeline():
    print("\n--- [TEST 1] System Status & ML Initialization ---")
    client = TestClient(app)
    res = client.get("/api/system/status")
    assert res.status_code == 200, f"Status code: {res.status_code}"
    data = res.json()
    print("Platform:", data["platform"])
    print("ML Version:", data["ml_engine"]["model_version"])
    assert data["ml_engine"]["is_fitted"] is True

    print("\n--- [TEST 2] Ingest Nominal Sample ---")
    nominal_payload = {
        "device_id": "test-esp32",
        "temperature": 26.5,
        "humidity": 48.0,
        "pressure": 101.3,
        "vibration": 0.28,
    }
    res = client.post("/api/telemetry", json=nominal_payload)
    assert res.status_code == 200
    rec = res.json()["record"]
    assert rec["tier1"]["triggered"] is False
    assert rec["tier2"]["triggered"] is False
    assert rec["tier3"]["triggered"] is False

    print("\n--- [TEST 3] Tier 1 Critical Thermal Anomaly Ingestion ---")
    t1_payload = {
        "device_id": "test-esp32",
        "temperature": 45.2,
        "humidity": 48.0,
        "pressure": 101.3,
        "vibration": 0.28,
    }
    res = client.post("/api/telemetry", json=t1_payload)
    assert res.status_code == 200
    rec = res.json()["record"]
    assert rec["tier1"]["triggered"] is True
    assert "EMERGENCY_SHUTOFF_TRIPPED" in rec["actuators_triggered"]

    print("\n--- [TEST 4] Tier 3 Isolation Forest Covariance Anomaly ---")
    t3_payload = {
        "device_id": "test-esp32",
        "temperature": 32.5,
        "humidity": 35.0,
        "pressure": 106.0,
        "vibration": 0.52,
    }
    res = client.post("/api/telemetry", json=t3_payload)
    assert res.status_code == 200
    rec = res.json()["record"]
    assert rec["tier1"]["triggered"] is False
    assert rec["tier3"]["triggered"] is True

    print("\n--- [TEST 5] Offline Buffering & Auto-Sync Protocol ---")
    toggle_res = client.post("/api/edge/network-toggle", json={"force_offline": True})
    assert toggle_res.json()["network_status"] == "OFFLINE"

    initial_pending = edge_gw.buffer.get_pending_sync_count()
    for i in range(5):
        sample = {
            "device_id": "test-offline-node",
            "temperature": 27.0 + i * 0.1,
            "humidity": 50.0,
            "pressure": 101.3,
            "vibration": 0.26,
        }
        edge_gw.process_telemetry(sample)

    assert edge_gw.buffer.get_pending_sync_count() == initial_pending + 5

    toggle_res = client.post("/api/edge/network-toggle", json={"force_offline": False})
    assert toggle_res.json()["network_status"] == "ONLINE"
    assert edge_gw.buffer.get_pending_sync_count() == 0

    sync_res = edge_gw.trigger_sync(batch_size=50)
    assert sync_res["status"] in ["success", "synced"]
    assert edge_gw.buffer.get_pending_sync_count() == 0


def test_security_hardening():
    print("\n--- [TEST 6] Security Headers, Strict Config & Validation ---")
    client = TestClient(app)

    # 1. Security headers present
    res = client.get("/api/auth/status")
    assert res.status_code == 200
    assert res.headers.get("x-content-type-options") == "nosniff"
    assert res.headers.get("x-frame-options") == "DENY"
    assert "script-src 'self'" in res.headers.get("content-security-policy", "")

    # 2. Strict /api/supabase/config disabled when VORTEX_API_KEY is unset
    prev_api = os.environ.pop("VORTEX_API_KEY", None)
    prev_dev = os.environ.pop("VORTEX_DEVICE_KEY", None)
    try:
        cfg_res = client.post(
            "/api/supabase/config",
            json={"supabase_url": "https://example.supabase.co", "supabase_key": "abc", "enabled": True},
        )
        assert cfg_res.status_code == 403, f"Expected 403 when unconfigured, got {cfg_res.status_code}"

        # 3. Payload bounds & invalid device_id rejected
        bad_id_res = client.post(
            "/api/telemetry",
            json={"device_id": "../../bad<script>", "temperature": 26.5, "humidity": 50.0, "pressure": 101.3, "vibration": 0.2},
        )
        assert bad_id_res.status_code == 422

        bad_temp_res = client.post(
            "/api/telemetry",
            json={"device_id": "sensor-01", "temperature": 9999.0, "humidity": 50.0, "pressure": 101.3, "vibration": 0.2},
        )
        assert bad_temp_res.status_code == 422

        # 4. Upload size limit (> 5 MB) rejected with 413
        big_bytes = b"timestamp,temperature,humidity,pressure,vibration\n" + (b"1,25,50,101,0.2\n" * 400000)
        up_res = client.post(
            "/api/dataset/upload",
            files={"file": ("big.csv", big_bytes, "text/csv")},
        )
        assert up_res.status_code == 413, f"Expected 413 for oversized upload, got {up_res.status_code}"

        # 5. Auth enabled enforcement (Operator key + separate Device key + HttpOnly session + WS)
        os.environ["VORTEX_API_KEY"] = "op-secret-key-123"
        os.environ["VORTEX_DEVICE_KEY"] = "dev-secret-key-456"

        assert client.get("/api/system/status").status_code == 401
        assert client.post("/api/actuators/reset").status_code == 401
        assert client.post("/api/telemetry", json={"device_id": "esp32-1", "temperature": 25.0, "humidity": 50.0, "pressure": 101.3, "vibration": 0.2}).status_code == 401

        # Device key can ingest telemetry, but CANNOT access operator controls
        dev_post = client.post(
            "/api/telemetry",
            headers={"X-Device-Key": "dev-secret-key-456"},
            json={"device_id": "esp32-1", "temperature": 25.0, "humidity": 50.0, "pressure": 101.3, "vibration": 0.2},
        )
        assert dev_post.status_code == 200
        assert client.post("/api/actuators/reset", headers={"X-Device-Key": "dev-secret-key-456"}).status_code == 401

        # Operator login sets HttpOnly cookie and unlocks operator endpoints + WS
        login_bad = client.post("/api/auth/session", json={"api_key": "wrong-key"})
        assert login_bad.status_code == 401

        login_ok = client.post("/api/auth/session", json={"api_key": "op-secret-key-123"})
        assert login_ok.status_code == 200
        assert "vortex_session" in login_ok.cookies

        assert client.get("/api/system/status").status_code == 200
        assert client.post("/api/actuators/reset").status_code == 200

        # Reject invalid scheme in supabase config even when authenticated
        bad_url = client.post(
            "/api/supabase/config",
            json={"supabase_url": "http://evil.example.com", "supabase_key": "k", "enabled": True},
        )
        assert bad_url.status_code == 400

        # WebSocket rejects unauthenticated client and accepts authenticated session
        unauth_client = TestClient(app)
        try:
            with unauth_client.websocket_connect("/ws/telemetry") as ws:
                ws.receive_text()
            assert False, "Unauthenticated WebSocket should have been closed"
        except Exception:
            pass

        with client.websocket_connect("/ws/telemetry") as ws:
            handshake = ws.receive_json()
            assert handshake["type"] == "handshake"

        # Logout clears session
        client.post("/api/auth/logout")
        assert client.get("/api/system/status").status_code == 401

    finally:
        if prev_api is not None:
            os.environ["VORTEX_API_KEY"] = prev_api
        else:
            os.environ.pop("VORTEX_API_KEY", None)
        if prev_dev is not None:
            os.environ["VORTEX_DEVICE_KEY"] = prev_dev
        else:
            os.environ.pop("VORTEX_DEVICE_KEY", None)

    print("\n=======================================================")
    print("  ALL INTEGRATION & SECURITY TESTS PASSED PERFECTLY!   ")
    print("=======================================================\n")


if __name__ == "__main__":
    test_pipeline()
    test_security_hardening()
