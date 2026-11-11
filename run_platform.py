"""
=============================================================================
VORTEX EDGE: INDUSTRIAL TELEMETRY & ANOMALY DETECTION PLATFORM
=============================================================================
Unified Platform Launcher:
- Starts FastAPI Cloud ML Backend & Ingestion Engine
- Spawns Industrial Telemetry Simulation Engine (2.0 Hz)
- Initializes Edge Gateway Node with SQLite WAL Ring-Buffer & Safety Interlocks
- Serves Industrial React Dashboard at http://localhost:8000
=============================================================================
"""

import sys
import os
import time
import webbrowser
import uvicorn

def main():
    print("=" * 75)
    print("  VORTEX EDGE: INDUSTRIAL ANOMALY DETECTION PLATFORM")
    print("=" * 75)
    print("  * Architecture: Multi-Tiered Edge-to-Cloud Distributed Engine")
    print("  * Tier 1: Instantaneous Threshold Limit Verification (< 1ms)")
    print("  * Tier 2: Rolling Window Statistical Z-Score / IQR (< 10ms)")
    print("  * Tier 3: Cloud Machine Learning Isolation Forest (20-60ms)")
    print("  * Resiliency: Edge SQLite Ring-Buffer with Chronological Auto-Sync")
    print("  * Hardware: Dual-Mode ESP32 Microcontroller & Simulator Ingestion")
    print("=" * 75)
    print("  -> Web Dashboard:  http://localhost:8000")
    print("  -> WebSocket Hub:  ws://localhost:8000/ws/telemetry")
    print("  -> REST API Docs:  http://localhost:8000/docs")
    print("=" * 75)
    
    # Check if frontend is built
    dist_index = os.path.join(os.path.dirname(__file__), "frontend", "dist", "index.html")
    if not os.path.exists(dist_index):
        print("[WARNING] Frontend dist/ not found. Run 'cd frontend && npm run build' first.")
    else:
        print("[INFO] Production Frontend SPA loaded and mounted at /")

    # Start Uvicorn
    port = int(os.environ.get("PORT", 8000))
    uvicorn.run(
        "backend.main:app",
        host="0.0.0.0",
        port=port,
        log_level="info",
        reload=False
    )

if __name__ == "__main__":
    main()

