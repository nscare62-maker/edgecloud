import React, { useState, useEffect, useRef } from 'react';
import { Header } from './components/Header';
import { Sidebar } from './components/Sidebar';
import { TelemetryGrid } from './components/TelemetryGrid';
import { PipelineVisualizer } from './components/PipelineVisualizer';
import { MultiAxisChart } from './components/MultiAxisChart';
import { EdgeGatewayPanel } from './components/EdgeGatewayPanel';
import { WorkloadDistribution } from './components/WorkloadDistribution';
import { AnomalyInjector } from './components/AnomalyInjector';
import { HardwareConnector } from './components/HardwareConnector';
import { MLInspector } from './components/MLInspector';
import { AlertFeed } from './components/AlertFeed';
import { DigitalTwin } from './components/DigitalTwin';
import { DatasetAnalyzer } from './components/DatasetAnalyzer';

import {
  TelemetryData,
  TelemetryPacket,
  AlertLog,
  EdgeStatus,
  WorkloadStatus,
} from './types';

import {
  fetchRecentTelemetry,
  fetchAlerts,
  acknowledgeAlert,
  injectAnomaly,
  clearAnomaly,
  toggleEdgeNetwork,
  triggerEdgeSync,
  resetEmergencyShutoff,
  fetchEdgeStatus,
  fetchWorkloadStatus,
} from './services/api';

export const App: React.FC = () => {
  const [currentTab, setCurrentTab] = useState<string>('dashboard');
  const [connected, setConnected] = useState<boolean>(false);
  const [latestPacket, setLatestPacket] = useState<TelemetryPacket | null>(null);
  const [telemetryHistory, setTelemetryHistory] = useState<TelemetryData[]>([]);
  const [alerts, setAlerts] = useState<AlertLog[]>([]);
  const [edgeStatus, setEdgeStatus] = useState<EdgeStatus | null>(null);
  const [workloadStatus, setWorkloadStatus] = useState<WorkloadStatus | null>(null);
  const [activeAnomaly, setActiveAnomaly] = useState<string>('NONE');
  const [remainingTicks, setRemainingTicks] = useState<number>(0);

  const wsRef = useRef<WebSocket | null>(null);
  const reconnectTimeoutRef = useRef<number | null>(null);

  // Initial Data Load
  useEffect(() => {
    async function loadInitialData() {
      try {
        const [recent, initialAlerts, initialEdge, initialWorkload] = await Promise.all([
          fetchRecentTelemetry(60).catch(() => []),
          fetchAlerts(50).catch(() => []),
          fetchEdgeStatus().catch(() => null),
          fetchWorkloadStatus().catch(() => null),
        ]);

        if (recent.length > 0) {
          setTelemetryHistory(recent);
        }
        setAlerts(initialAlerts);
        if (initialEdge) setEdgeStatus(initialEdge);
        if (initialWorkload) setWorkloadStatus(initialWorkload);
      } catch (err) {
        console.error('Error fetching initial platform state:', err);
      }
    }
    loadInitialData();
  }, []);

  // WebSocket Connection
  useEffect(() => {
    function connectWS() {
      // Build proper ws URL based on current host or proxy
      const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
      const wsUrl = `${protocol}//${window.location.host}/ws/telemetry`;

      const ws = new WebSocket(wsUrl);
      wsRef.current = ws;

      ws.onopen = () => {
        console.log('[WEBSOCKET] Connected to Edge-Cloud Telemetry Hub');
        setConnected(true);
      };

      ws.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data);

          if (data.type === 'handshake') {
            if (data.recent_telemetry) setTelemetryHistory(data.recent_telemetry);
            if (data.recent_alerts) setAlerts(data.recent_alerts);
            if (data.edge_status) setEdgeStatus(data.edge_status);
            if (data.simulator_state) {
              setActiveAnomaly(data.simulator_state.active_anomaly || 'NONE');
              setRemainingTicks(data.simulator_state.anomaly_remaining_ticks || 0);
            }
          } else if (data.type === 'telemetry_packet') {
            const packet = data as TelemetryPacket;
            setLatestPacket(packet);

            if (packet.active_anomaly_mode !== undefined) {
              setActiveAnomaly(packet.active_anomaly_mode);
            }
            if (packet.anomaly_remaining_ticks !== undefined) {
              setRemainingTicks(packet.anomaly_remaining_ticks);
            }

            // Update edge buffer count if provided
            if (packet.buffered_pending_count !== undefined) {
              setEdgeStatus((prev) =>
                prev ? { ...prev, pending_sync_count: packet.buffered_pending_count } : null
              );
            }

            // Append to chart history (keep last 80 items) safely
            if (packet.telemetry) {
              const newRecord: TelemetryData = {
                device_id: packet.device_id || 'edge-01',
                timestamp: packet.timestamp || Date.now() / 1000,
                tick: packet.tick || 0,
                temperature: packet.telemetry.temperature ?? 26.5,
                humidity: packet.telemetry.humidity ?? 48.0,
                pressure: packet.telemetry.pressure ?? 101.3,
                vibration: packet.telemetry.vibration ?? 0.28,
                tier1_triggered: packet.tier1?.triggered ?? false,
                tier2_triggered: packet.tier2?.triggered ?? false,
                tier3_triggered: packet.tier3?.triggered ?? false,
                anomaly_score: packet.tier3?.anomaly_score ?? 0,
                is_anomaly: Boolean(packet.tier1?.triggered || packet.tier2?.triggered || packet.tier3?.triggered),
              };

              setTelemetryHistory((prev) => {
                const updated = [...prev, newRecord];
                return updated.slice(-80);
              });
            }

            // If an anomaly triggered, refresh alerts
            if (packet.tier1?.triggered || packet.tier2?.triggered || packet.tier3?.triggered) {
              fetchAlerts(50).then(setAlerts).catch(console.error);
              fetchEdgeStatus().then(setEdgeStatus).catch(console.error);
            }
          } else if (data.type === 'edge_network_state_changed') {
            setEdgeStatus((prev) =>
              prev
                ? {
                    ...prev,
                    network_status: data.network_status,
                    simulated_offline: data.simulated_offline,
                    pending_sync_count: data.pending_sync_count,
                  }
                : null
            );
          } else if (data.type === 'simulator_updated') {
            setActiveAnomaly(data.active_anomaly);
          } else if (data.type === 'actuators_updated') {
            setEdgeStatus((prev) =>
              prev ? { ...prev, actuators: data.actuators } : null
            );
          }
        } catch (err) {
          console.error('[WEBSOCKET] Message parsing error:', err);
        }
      };

      ws.onclose = () => {
        console.log('[WEBSOCKET] Closed. Reconnecting in 2 seconds...');
        setConnected(false);
        reconnectTimeoutRef.current = window.setTimeout(connectWS, 2000);
      };

      ws.onerror = (err) => {
        console.error('[WEBSOCKET] Socket error:', err);
        ws.close();
      };
    }

    connectWS();

    return () => {
      if (wsRef.current) wsRef.current.close();
      if (reconnectTimeoutRef.current) clearTimeout(reconnectTimeoutRef.current);
    };
  }, []);

  // Periodic status poll (every 4 seconds) to refresh edge and workload diagnostics
  useEffect(() => {
    const timer = setInterval(() => {
      fetchEdgeStatus().then(setEdgeStatus).catch(() => {});
      fetchWorkloadStatus().then(setWorkloadStatus).catch(() => {});
    }, 4000);
    return () => clearInterval(timer);
  }, []);

  // Handlers
  const handleAcknowledgeAlert = async (alertId: number) => {
    try {
      await acknowledgeAlert(alertId);
      setAlerts((prev) =>
        prev.map((a) => (a.id === alertId ? { ...a, acknowledged: true } : a))
      );
    } catch (err) {
      console.error(err);
    }
  };

  const handleInjectAnomaly = async (type: string, duration: number) => {
    try {
      await injectAnomaly(type, duration);
      setActiveAnomaly(type);
      setRemainingTicks(duration * 2);
    } catch (err) {
      console.error(err);
    }
  };

  const handleClearAnomaly = async () => {
    try {
      await clearAnomaly();
      setActiveAnomaly('NONE');
      setRemainingTicks(0);
    } catch (err) {
      console.error(err);
    }
  };

  const handleToggleNetwork = async () => {
    try {
      const res = await toggleEdgeNetwork();
      setEdgeStatus((prev) =>
        prev
          ? {
              ...prev,
              network_status: res.network_status,
              simulated_offline: res.simulated_offline,
              pending_sync_count: res.pending_sync_count,
            }
          : null
      );
    } catch (err) {
      console.error(err);
    }
  };

  const handleTriggerSync = async () => {
    try {
      await triggerEdgeSync();
      const updated = await fetchEdgeStatus();
      setEdgeStatus(updated);
    } catch (err) {
      console.error(err);
    }
  };

  const handleResetEmergency = async () => {
    try {
      await resetEmergencyShutoff();
      const updated = await fetchEdgeStatus();
      setEdgeStatus(updated);
    } catch (err) {
      console.error(err);
    }
  };

  const unacknowledgedCount = alerts.filter((a) => !a.acknowledged).length;
  const isEdgeOffline = edgeStatus?.simulated_offline || edgeStatus?.network_status === 'OFFLINE';

  return (
    <div className="flex h-screen bg-stone-100/60 overflow-hidden text-stone-900">
      {/* Sidebar with dark graphite/stone styling (strictly no blue/purple) */}
      <Sidebar
        currentTab={currentTab}
        onTabChange={setCurrentTab}
        unacknowledgedAlertsCount={unacknowledgedCount}
        isEdgeOffline={isEdgeOffline}
        onToggleNetwork={handleToggleNetwork}
      />

      {/* Main Content Area */}
      <div className="flex-1 flex flex-col min-w-0 overflow-y-auto">
        <Header
          connected={connected}
          edgeStatus={edgeStatus}
          activeAnomaly={activeAnomaly}
          anomalyRemainingTicks={remainingTicks}
          onClearAnomaly={handleClearAnomaly}
          onResetEmergency={handleResetEmergency}
        />

        <main className="p-6 space-y-6 max-w-7xl mx-auto w-full">
          {currentTab === 'dashboard' && (
            <>
              {/* Telemetry Metric Cards */}
              <TelemetryGrid packet={latestPacket} />

              {/* Physical Equipment Digital Twin */}
              <DigitalTwin
                packet={latestPacket}
                actuators={edgeStatus?.actuators?.actuators ?? {}}
              />

              {/* 3-Tier Pipeline Flow Visualizer */}
              <PipelineVisualizer
                tier1={latestPacket?.tier1 ?? null}
                tier2={latestPacket?.tier2 ?? null}
                tier3={latestPacket?.tier3 ?? null}
                edgeNetworkState={latestPacket?.edge_network_state ?? (isEdgeOffline ? 'OFFLINE' : 'ONLINE')}
              />

              {/* Real-Time Multi-Axis Chart */}
              <MultiAxisChart history={telemetryHistory} />

              {/* Recent Alerts Feed Component */}
              <AlertFeed alerts={alerts.slice(0, 10)} onAcknowledge={handleAcknowledgeAlert} />
            </>
          )}

          {currentTab === 'twin' && (
            <div className="space-y-6">
              <DigitalTwin
                packet={latestPacket}
                actuators={edgeStatus?.actuators?.actuators ?? {}}
              />
              <TelemetryGrid packet={latestPacket} />
            </div>
          )}

          {currentTab === 'dataset' && (
            <DatasetAnalyzer />
          )}

          {currentTab === 'charts' && (
            <div className="space-y-6">
              <MultiAxisChart history={telemetryHistory} />
              <TelemetryGrid packet={latestPacket} />
            </div>
          )}

          {currentTab === 'edge' && (
            <EdgeGatewayPanel
              edgeStatus={edgeStatus}
              onToggleNetwork={handleToggleNetwork}
              onTriggerSync={handleTriggerSync}
              onResetEmergency={handleResetEmergency}
            />
          )}

          {currentTab === 'ml' && (
            <MLInspector tier3={latestPacket?.tier3 ?? null} packet={latestPacket} />
          )}

          {currentTab === 'workload' && (
            <WorkloadDistribution workload={workloadStatus} />
          )}

          {currentTab === 'simulator' && (
            <AnomalyInjector
              activeAnomaly={activeAnomaly}
              remainingTicks={remainingTicks}
              onInject={handleInjectAnomaly}
              onClear={handleClearAnomaly}
            />
          )}

          {currentTab === 'esp32' && <HardwareConnector />}

          {currentTab === 'alerts' && (
            <AlertFeed alerts={alerts} onAcknowledge={handleAcknowledgeAlert} />
          )}
        </main>
      </div>
    </div>
  );
};

export default App;
