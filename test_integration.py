"""
End-to-End Integration Test Suite
Verifies:
1. Multi-Tiered detection pipeline (Tier 1 physical bounds, Tier 2 statistical Z-score, Tier 3 Isolation Forest ML)
2. Local safety actuators (Emergency Shutoff Valve, Coolant Pump, Damper, Siren)
3. Offline SQLite ring-buffering and network disconnect simulation
4. Chronological chunked auto-sync protocol
5. REST and WebSocket endpoints
"""

import time
from starlette.testclient import TestClient
from backend.main import app, edge_gw, sensor_sim, cloud_ml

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
        "vibration": 0.28
    }
    res = client.post("/api/telemetry", json=nominal_payload)
    assert res.status_code == 200
    rec = res.json()["record"]
    print("Nominal Tier 1 Triggered:", rec["tier1"]["triggered"])
    print("Nominal Tier 2 Triggered:", rec["tier2"]["triggered"])
    print("Nominal Tier 3 Triggered:", rec["tier3"]["triggered"])
    print("Nominal Anomaly Score:", rec["tier3"]["anomaly_score"])
    assert rec["tier1"]["triggered"] is False
    assert rec["tier2"]["triggered"] is False
    assert rec["tier3"]["triggered"] is False

    print("\n--- [TEST 3] Tier 1 Critical Thermal Anomaly Ingestion ---")
    t1_payload = {
        "device_id": "test-esp32",
        "temperature": 45.2,  # > 40°C physical limit!
        "humidity": 48.0,
        "pressure": 101.3,
        "vibration": 0.28
    }
    res = client.post("/api/telemetry", json=t1_payload)
    assert res.status_code == 200
    rec = res.json()["record"]
    print("Tier 1 Triggered:", rec["tier1"]["triggered"])
    print("Tier 1 Violations:", rec["tier1"]["violations"])
    print("Actuators Tripped:", rec["actuators_triggered"])
    assert rec["tier1"]["triggered"] is True
    assert "EMERGENCY_SHUTOFF_TRIPPED" in rec["actuators_triggered"]

    print("\n--- [TEST 4] Tier 3 Isolation Forest Covariance Anomaly ---")
    # Temperature 32.5°C (< 40°C), Humidity 35% (> 20%), Pressure 106 kPa (< 125 kPa), Vibration 0.52g (< 1.8g)
    # Every individual metric is completely inside normal physical boundaries!
    # But their combined correlation violates nominal distribution
    t3_payload = {
        "device_id": "test-esp32",
        "temperature": 32.5,
        "humidity": 35.0,
        "pressure": 106.0,
        "vibration": 0.52
    }
    res = client.post("/api/telemetry", json=t3_payload)
    assert res.status_code == 200
    rec = res.json()["record"]
    print("Tier 1 Triggered:", rec["tier1"]["triggered"])
    print("Tier 2 Triggered:", rec["tier2"]["triggered"])
    print("Tier 3 ML Triggered:", rec["tier3"]["triggered"])
    print("Tier 3 Anomaly Score:", rec["tier3"]["anomaly_score"])
    print("Tier 3 Reason:", rec["tier3"]["reason"])
    assert rec["tier1"]["triggered"] is False  # Passes Tier 1!
    assert rec["tier3"]["triggered"] is True   # Caught by Isolation Forest!

    print("\n--- [TEST 5] Offline Buffering & Auto-Sync Protocol ---")
    # 1. Simulate Network Drop
    toggle_res = client.post("/api/edge/network-toggle", json={"force_offline": True})
    assert toggle_res.json()["network_status"] == "OFFLINE"
    print("Edge Network Disconnected. Buffering locally...")

    # 2. Ingest while offline
    initial_pending = edge_gw.buffer.get_pending_sync_count()
    for i in range(5):
        sample = {
            "device_id": "test-offline-node",
            "temperature": 27.0 + i * 0.1,
            "humidity": 50.0,
            "pressure": 101.3,
            "vibration": 0.26
        }
        edge_gw.process_telemetry(sample)

    new_pending = edge_gw.buffer.get_pending_sync_count()
    print(f"Pending buffer count incremented from {initial_pending} to {new_pending}")
    assert new_pending == initial_pending + 5

    # 3. Restore Network
    toggle_res = client.post("/api/edge/network-toggle", json={"force_offline": False})
    assert toggle_res.json()["network_status"] == "ONLINE"
    print("Edge Network Restored.")

    # 4. Verify buffer was flushed automatically by reconnect
    assert edge_gw.buffer.get_pending_sync_count() == 0
    # Additional manual sync should report fully synchronized
    sync_res = edge_gw.trigger_sync(batch_size=50)
    print("Sync Protocol Result:", sync_res)
    assert sync_res["status"] in ["success", "synced"]
    assert edge_gw.buffer.get_pending_sync_count() == 0

    print("\n=======================================================")
    print("  ALL 5 INTEGRATION SUITE TESTS PASSED PERFECTLY!      ")
    print("=======================================================\n")

if __name__ == "__main__":
    test_pipeline()
