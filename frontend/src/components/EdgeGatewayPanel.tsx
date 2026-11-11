import React from 'react';
import {
  HardDrive,
  Wifi,
  WifiOff,
  RefreshCw,
  ShieldAlert,
  Sliders,
  CheckCircle2,
  AlertOctagon,
  Fan,
  Flame,
  Volume2,
  Database,
  ArrowDownUp,
} from 'lucide-react';
import { EdgeStatus } from '../types';

interface EdgeGatewayPanelProps {
  edgeStatus: EdgeStatus | null;
  onToggleNetwork: () => void;
  onTriggerSync: () => void;
  onResetEmergency: () => void;
}

export const EdgeGatewayPanel: React.FC<EdgeGatewayPanelProps> = ({
  edgeStatus,
  onToggleNetwork,
  onTriggerSync,
  onResetEmergency,
}) => {
  if (!edgeStatus) {
    return <div className="p-6 text-stone-500 font-mono text-sm">Loading Edge Gateway status...</div>;
  }

  const isOffline = edgeStatus.simulated_offline || edgeStatus.network_status === 'OFFLINE';
  const pendingCount = edgeStatus.pending_sync_count;
  const totalCount = edgeStatus.total_buffer_count;
  const maxCapacity = 5000;
  const bufferPercent = Math.min(100, Math.round((pendingCount / maxCapacity) * 100));

  const actuators = edgeStatus.actuators?.actuators || {};
  const recentActions = edgeStatus.actuators?.recent_actions || [];

  return (
    <div className="space-y-6">
      {/* Top Banner: Resiliency Showcase Controls */}
      <div className="bg-white rounded-lg border border-stone-200 p-6 shadow-2xs">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 pb-4 mb-4 border-b border-stone-100">
          <div>
            <div className="flex items-center space-x-2.5">
              <div className="p-2 rounded-md bg-stone-900 text-emerald-400">
                <HardDrive className="w-5 h-5" />
              </div>
              <div>
                <h2 className="text-base font-bold text-stone-900 tracking-tight">
                  EDGE COMPUTING GATEWAY & OFFLINE BUFFER RESILIENCY
                </h2>
                <p className="text-xs text-stone-500">
                  SQLite Write-Ahead Logging (WAL) Ring-Buffer with Autonomous Zero-Downtime Actuation
                </p>
              </div>
            </div>
          </div>

          {/* Interactive Network Failure & Sync Buttons */}
          <div className="flex flex-wrap items-center gap-3">
            <button
              onClick={onToggleNetwork}
              className={`px-4 py-2 rounded-md text-xs font-semibold flex items-center space-x-2 transition cursor-pointer shadow-xs ${
                isOffline
                  ? 'bg-emerald-600 hover:bg-emerald-700 text-white'
                  : 'bg-stone-800 hover:bg-stone-900 text-white'
              }`}
            >
              {isOffline ? (
                <>
                  <Wifi className="w-4 h-4 text-emerald-200" />
                  <span>Restore Cloud Connection</span>
                </>
              ) : (
                <>
                  <WifiOff className="w-4 h-4 text-amber-400" />
                  <span>Simulate Network Outage</span>
                </>
              )}
            </button>

            <button
              onClick={onTriggerSync}
              disabled={isOffline || pendingCount === 0 || edgeStatus.sync_in_progress}
              className={`px-4 py-2 rounded-md text-xs font-semibold flex items-center space-x-2 border transition ${
                isOffline || pendingCount === 0 || edgeStatus.sync_in_progress
                  ? 'bg-stone-100 border-stone-200 text-stone-400 cursor-not-allowed'
                  : 'bg-white hover:bg-stone-50 border-stone-300 text-stone-800 cursor-pointer shadow-xs'
              }`}
            >
              <RefreshCw className={`w-3.5 h-3.5 ${edgeStatus.sync_in_progress ? 'animate-spin text-amber-600' : ''}`} />
              <span>Flush Buffer to Cloud</span>
            </button>
          </div>
        </div>

        {/* 3 Metric Cards for Edge Buffer Status */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          {/* Card 1: Network Link State */}
          <div className={`p-4 rounded-lg border ${
            isOffline ? 'bg-red-50/40 border-red-200' : 'bg-emerald-50/40 border-emerald-200'
          }`}>
            <div className="flex items-center justify-between text-xs font-semibold text-stone-600 mb-1">
              <span>CLOUD UPLINK STATUS</span>
              <span className={`w-2.5 h-2.5 rounded-full ${isOffline ? 'bg-red-500' : 'bg-emerald-500 radar-live'}`} />
            </div>
            <div className={`text-xl font-bold font-mono ${isOffline ? 'text-red-700' : 'text-emerald-800'}`}>
              {isOffline ? 'OFFLINE (ISOLATED)' : 'ONLINE (SYNCHRONIZING)'}
            </div>
            <p className="text-[11px] text-stone-500 mt-1">
              {isOffline
                ? 'Edge running in full autonomous safety mode. Ring-buffer active.'
                : 'Zero latency telemetry forwarding enabled.'}
            </p>
          </div>

          {/* Card 2: SQLite Ring-Buffer Capacity */}
          <div className="p-4 rounded-lg border border-stone-200 bg-stone-50/50">
            <div className="flex items-center justify-between text-xs font-semibold text-stone-600 mb-1">
              <span>LOCAL RING-BUFFER QUEUE</span>
              <Database className="w-3.5 h-3.5 text-stone-500" />
            </div>
            <div className="text-xl font-bold font-mono text-stone-900">
              {pendingCount} <span className="text-xs font-normal text-stone-500">/ {maxCapacity} records</span>
            </div>
            <div className="w-full bg-stone-200 h-1.5 rounded-full overflow-hidden mt-2">
              <div
                className={`h-full rounded-full transition-all duration-300 ${
                  pendingCount > 100 ? 'bg-amber-500' : 'bg-emerald-500'
                }`}
                style={{ width: `${Math.max(2, bufferPercent)}%` }}
              />
            </div>
            <div className="flex justify-between text-[10px] font-mono text-stone-500 mt-1">
              <span>Total in buffer: {totalCount}</span>
              <span>Chunk size: 50/batch</span>
            </div>
          </div>

          {/* Card 3: Auto-Sync Telemetry Integrity */}
          <div className="p-4 rounded-lg border border-stone-200 bg-stone-50/50">
            <div className="flex items-center justify-between text-xs font-semibold text-stone-600 mb-1">
              <span>RE-SYNCHRONIZATION PROTOCOL</span>
              <ArrowDownUp className="w-3.5 h-3.5 text-stone-500" />
            </div>
            <div className="text-sm font-semibold text-stone-900 mt-1">
              Chronological Chunk Batching
            </div>
            <div className="text-[11px] text-stone-600 mt-1 space-y-0.5">
              <div>Synced so far: <span className="font-mono font-bold">{edgeStatus.last_sync_stats?.total_synced_records ?? 0}</span></div>
              <div>Timestamp Order: <span className="text-emerald-700 font-semibold">Strict Chronological</span></div>
            </div>
          </div>
        </div>
      </div>

      {/* Autonomous Edge Actuators & Relays */}
      <div className="bg-white rounded-lg border border-stone-200 p-6 shadow-2xs">
        <div className="flex items-center justify-between pb-3 mb-4 border-b border-stone-100">
          <div>
            <h3 className="text-sm font-bold text-stone-900 tracking-tight flex items-center space-x-2">
              <span>AUTONOMOUS EDGE ACTUATORS & HARDWARE SAFETY INTERLOCKS</span>
              <span className="text-[11px] font-mono px-2 py-0.5 rounded bg-emerald-50 text-emerald-700 border border-emerald-200">
                0ms Cloud Latency Dependency
              </span>
            </h3>
            <p className="text-xs text-stone-500 mt-0.5">
              These relays and trips are evaluated and triggered locally by the edge microprocessor without needing internet.
            </p>
          </div>
          {actuators.EMERGENCY_SHUTOFF_VALVE?.active && (
            <button
              onClick={onResetEmergency}
              className="px-3 py-1.5 rounded bg-red-600 hover:bg-red-700 text-white text-xs font-semibold cursor-pointer shadow-xs transition"
            >
              Reset Emergency Latch
            </button>
          )}
        </div>

        {/* 4 Industrial Actuators */}
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          {/* Actuator 1: Emergency Shutoff */}
          <div className={`p-4 rounded-lg border transition-all ${
            actuators.EMERGENCY_SHUTOFF_VALVE?.active
              ? 'bg-red-50 border-red-300 critical-pulse'
              : 'bg-stone-50/50 border-stone-200'
          }`}>
            <div className="flex items-center justify-between mb-2">
              <div className="p-1.5 rounded bg-white border border-stone-200 text-stone-800">
                <AlertOctagon className={`w-4 h-4 ${actuators.EMERGENCY_SHUTOFF_VALVE?.active ? 'text-red-600' : 'text-stone-500'}`} />
              </div>
              <span className={`text-[10px] font-mono font-bold px-2 py-0.5 rounded ${
                actuators.EMERGENCY_SHUTOFF_VALVE?.active ? 'bg-red-600 text-white' : 'bg-emerald-100 text-emerald-800'
              }`}>
                {actuators.EMERGENCY_SHUTOFF_VALVE?.active ? 'TRIPPED' : 'ARMED / SAFE'}
              </span>
            </div>
            <div className="text-xs font-bold text-stone-900 mb-1">
              Pneumatic Shutoff Valve
            </div>
            <p className="text-[11px] text-stone-500">
              {actuators.EMERGENCY_SHUTOFF_VALVE?.active
                ? actuators.EMERGENCY_SHUTOFF_VALVE.triggered_by
                : 'Trips on Tier 1 Temp > 40°C or Pressure > 125kPa'}
            </p>
          </div>

          {/* Actuator 2: Aux Coolant Pump */}
          <div className={`p-4 rounded-lg border transition-all ${
            actuators.AUX_COOLANT_PUMP?.active
              ? 'bg-amber-50 border-amber-300'
              : 'bg-stone-50/50 border-stone-200'
          }`}>
            <div className="flex items-center justify-between mb-2">
              <div className="p-1.5 rounded bg-white border border-stone-200 text-stone-800">
                <Fan className={`w-4 h-4 ${actuators.AUX_COOLANT_PUMP?.active ? 'text-amber-600 animate-spin' : 'text-stone-500'}`} />
              </div>
              <span className={`text-[10px] font-mono font-bold px-2 py-0.5 rounded ${
                actuators.AUX_COOLANT_PUMP?.active ? 'bg-amber-600 text-white' : 'bg-stone-200 text-stone-700'
              }`}>
                {actuators.AUX_COOLANT_PUMP?.active ? 'PUMP ACTIVE' : 'STANDBY'}
              </span>
            </div>
            <div className="text-xs font-bold text-stone-900 mb-1">
              Auxiliary Coolant Pump
            </div>
            <p className="text-[11px] text-stone-500">
              {actuators.AUX_COOLANT_PUMP?.active
                ? actuators.AUX_COOLANT_PUMP.triggered_by
                : 'Engages when Temp > 35.0°C'}
            </p>
          </div>

          {/* Actuator 3: Active Damper */}
          <div className={`p-4 rounded-lg border transition-all ${
            actuators.VIBRATION_DAMPER_RELAY?.active
              ? 'bg-amber-50 border-amber-300'
              : 'bg-stone-50/50 border-stone-200'
          }`}>
            <div className="flex items-center justify-between mb-2">
              <div className="p-1.5 rounded bg-white border border-stone-200 text-stone-800">
                <Flame className={`w-4 h-4 ${actuators.VIBRATION_DAMPER_RELAY?.active ? 'text-amber-600' : 'text-stone-500'}`} />
              </div>
              <span className={`text-[10px] font-mono font-bold px-2 py-0.5 rounded ${
                actuators.VIBRATION_DAMPER_RELAY?.active ? 'bg-amber-600 text-white' : 'bg-stone-200 text-stone-700'
              }`}>
                {actuators.VIBRATION_DAMPER_RELAY?.active ? 'ENGAGED' : 'IDLE'}
              </span>
            </div>
            <div className="text-xs font-bold text-stone-900 mb-1">
              Magnetic Vibration Damper
            </div>
            <p className="text-[11px] text-stone-500">
              {actuators.VIBRATION_DAMPER_RELAY?.active
                ? actuators.VIBRATION_DAMPER_RELAY.triggered_by
                : 'Engages on Tier 2 Vibration Spike (|Z| > 3.0)'}
            </p>
          </div>

          {/* Actuator 4: Siren Beacon */}
          <div className={`p-4 rounded-lg border transition-all ${
            actuators.AUDIBLE_SIREN_BEACON?.active
              ? 'bg-red-50 border-red-300'
              : 'bg-stone-50/50 border-stone-200'
          }`}>
            <div className="flex items-center justify-between mb-2">
              <div className="p-1.5 rounded bg-white border border-stone-200 text-stone-800">
                <Volume2 className={`w-4 h-4 ${actuators.AUDIBLE_SIREN_BEACON?.active ? 'text-red-600' : 'text-stone-500'}`} />
              </div>
              <span className={`text-[10px] font-mono font-bold px-2 py-0.5 rounded ${
                actuators.AUDIBLE_SIREN_BEACON?.active ? 'bg-red-600 text-white' : 'bg-stone-200 text-stone-700'
              }`}>
                {actuators.AUDIBLE_SIREN_BEACON?.active ? 'ALARM ON' : 'SILENT'}
              </span>
            </div>
            <div className="text-xs font-bold text-stone-900 mb-1">
              Siren & Strobe Beacon
            </div>
            <p className="text-[11px] text-stone-500">
              {actuators.AUDIBLE_SIREN_BEACON?.active
                ? 'Plant siren alerting floor personnel'
                : 'Activates during any Tier 1 condition'}
            </p>
          </div>
        </div>

        {/* Recent Edge Actuator Action Log */}
        {recentActions.length > 0 && (
          <div className="mt-4 pt-4 border-t border-stone-100">
            <div className="text-xs font-semibold text-stone-700 mb-2">
              Recent Edge Trip / Actuator Events:
            </div>
            <div className="space-y-1.5 max-h-36 overflow-y-auto font-mono text-[11px]">
              {recentActions.map((action, i) => (
                <div key={i} className="flex items-center justify-between p-2 rounded bg-stone-50 border border-stone-200">
                  <div className="flex items-center space-x-2">
                    <span className="font-bold text-stone-900">{action.actuator}</span>
                    <span className="text-stone-400">→</span>
                    <span className={`font-semibold ${action.event === 'ACTIVATED' ? 'text-red-600' : 'text-stone-700'}`}>
                      {action.event}
                    </span>
                    <span className="text-stone-500 text-[10px]">({action.reason})</span>
                  </div>
                  <span className="text-stone-400 text-[10px]">
                    {new Date(action.timestamp * 1000).toLocaleTimeString()}
                  </span>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  );
};

