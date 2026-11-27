# VORTEX EDGE: Industrial Live Telemetry & Anomaly Detection Platform

[![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688.svg)](https://fastapi.tiangolo.com)
[![React](https://img.shields.io/badge/React-19.0-22c55e.svg)](https://react.dev)
[![scikit-learn](https://img.shields.io/badge/scikit--learn-Isolation_Forest-f59e0b.svg)](https://scikit-learn.org)
[![ESP32](https://img.shields.io/badge/Hardware-ESP32_WiFi-e11d48.svg)](https://espressif.com)

A production-grade, distributed edge-to-cloud industrial telemetry monitoring and anomaly detection platform. Designed for mission-critical industrial manufacturing, rotating machinery, and sensor networks with zero-downtime edge safety interlocks and cloud machine learning.

---

## 1. System Architecture

```
[ ESP32 Hardware / Software Simulator ]
                   │
                   ▼  (MQTT / WebSockets / HTTP)
       [ Edge Computing Gateway Node ]
       ├── Tier 1: Immediate Safety Threshold Limits (< 1ms)
       ├── Tier 2: Rolling Statistical Z-Score & IQR (< 10ms)
       ├── Local Safety Actuators (Emergency Shutoff, Coolant, Damper)
       └── SQLite WAL Ring-Buffer (Offline Autonomous Persistence)
                   │
                   ▼  (Chronological Chunked Batch Sync)
       [ Cloud ML Processing Core (FastAPI) ]
       ├── Tier 3: Unsupervised Isolation Forest Ensembles (20-60ms)
       ├── Time-Series SQLite / Columnar Database
       └── Real-Time WebSocket Telemetry Hub
                   │
                   ▼
       [ Industrial Dashboard Interface (React + TypeScript) ]
```

---

## 2. Multi-Tiered Detection Pipeline

| Tier | Engine Node | Algorithmic Mechanism | Target Failure Modes | Latency SLA |
| :--- | :--- | :--- | :--- | :--- |
| **Tier 1** | **Edge Node** | Instantaneous physical upper/lower safety bounds | Thermal runaway ($> 40^\circ\text{C}$), structural pressure surge ($> 125\text{ kPa}$), violent mechanical shock ($> 1.80\text{ g}$) | **$< 1\text{ ms}$** |
| **Tier 2** | **Edge Gateway** | Rolling window ($N=30$) moving $\mu, \sigma$, Z-Score ($|Z| > 3.0$), Interquartile Range (IQR) | Bearing ball defects, high-frequency rotational vibration spikes, rapid thermal drift rates | **$< 10\text{ ms}$** |
| **Tier 3** | **Cloud ML Core** | High-dimensional unsupervised **Isolation Forest** tree ensemble | Subtle multi-variable covariance anomalies (e.g. concurrent temperature rise + humidity drop + pressure shift) | **$20 - 60\text{ ms}$** |

---

## 3. Offline Buffering & Network Resiliency

1. **Zero Data Loss Local Storage**: When cloud connection drops, the edge gateway switches automatically to **Autonomous Edge Mode**, buffering all telemetry into a local **SQLite Ring-Buffer** (WAL mode).
2. **Autonomous Edge Safety**: Tier 1 and Tier 2 anomaly checks, along with physical actuator interlocks (Emergency Shutoff Valve, Auxiliary Coolant Pump, Active Vibration Damper), continue firing locally with zero cloud dependence.
3. **Chronological Re-Synchronization Protocol**: Upon network restoration, the edge gateway flushes buffered records in chunked batches (50 items/batch) in strict timestamp order (`ORDER BY timestamp ASC`) to eliminate server congestion while preserving temporal integrity.

---

## 4. Dynamic Workload Distribution Engine

The built-in routing engine dynamically distributes tasks based on:
- **Computational Cost**: $O(1)$ boundary checks stay on edge; $O(T \cdot D \cdot F)$ tree matrices route to cloud.
- **Edge Hardware Overhead**: Live monitoring of Edge CPU load, memory utilization (MB), and SoC chip temperature.
- **Network Feasibility**: Real-time heartbeat latency and packet loss tracking. If latency $> 200\text{ ms}$ or connection drops, critical tasks stay local and non-critical analytical tasks are buffered.

---

## 5. UI / UX Design Specifications

- **Color Palette**: Strictly professional, elegant, and light industrial aesthetic using warm alabaster, stone, deep graphite, precision emerald (`#10b981`), warm amber (`#f59e0b`), and crimson red (`#ef4444`). **Completely free of blue and purple tints.**
- **Components**:
  - Live Telemetry Cards with real-time statistical deviations ($Z$-score)
  - Interactive Multi-Axis Chart (Recharts) with toggleable metrics and threshold reference lines
  - Visual Pipeline Inspector tracking latencies across Tier 1, 2, and 3
  - Edge Gateway & Buffer Control Panel with live "Simulate Network Outage" toggle
  - Anomaly Injection Rack for on-the-fly fault testing
  - ESP32 Hardware Integration Hub with copy-ready Arduino C++ firmware
  - Incident Alert Feed with microsecond timestamps and CSV export

---

## 6. Quickstart Guide

### Prerequisites
- Python 3.10+ (tested with Python 3.14)
- Node.js 18+ & npm (for frontend modifications)

### Launch the Platform

```bash
# 1. Run the unified launcher script
python run_platform.py
```

The system will initialize the Cloud ML Core, bootstrap the Isolation Forest model, activate the sensor simulation engine (2.0 Hz), and serve the industrial dashboard at:
👉 **`http://localhost:8000`**

### Running Frontend in Development Mode (Optional)
```bash
cd frontend
npm run dev
```
Accessible at `http://localhost:5173` with instant hot-reloading and proxying to the FastAPI backend.

---

## 7. ESP32 Hardware Deployment

Physical ESP32 microcontrollers can be flashed with the included firmware in `simulator/esp32_firmware.ino`.
Telemetry payloads can be transmitted via HTTP POST to:
`POST http://<GATEWAY_IP>:8000/api/telemetry`

```json
{
  "device_id": "esp32-factory-node-01",
  "temperature": 27.2,
  "humidity": 48.5,
  "pressure": 101.4,
  "vibration": 0.285
}
```

