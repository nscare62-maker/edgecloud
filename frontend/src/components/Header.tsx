import React from 'react';
import { Activity, Wifi, WifiOff, RefreshCw, AlertTriangle, ShieldCheck, Lock } from 'lucide-react';
import { EdgeStatus } from '../types';

interface HeaderProps {
  connected: boolean;
  edgeStatus: EdgeStatus | null;
  activeAnomaly: string;
  anomalyRemainingTicks: number;
  onClearAnomaly: () => void;
  onResetEmergency: () => void;
  authEnabled?: boolean;
  onLockSession?: () => void;
}

export const Header: React.FC<HeaderProps> = ({
  connected,
  edgeStatus,
  activeAnomaly,
  anomalyRemainingTicks,
  onClearAnomaly,
  onResetEmergency,
  authEnabled = false,
  onLockSession,
}) => {
  const isEdgeOffline = edgeStatus?.simulated_offline || edgeStatus?.network_status === 'OFFLINE';
  const pendingBuffer = edgeStatus?.pending_sync_count ?? 0;
  const emergencyValveTripped = edgeStatus?.actuators?.actuators?.EMERGENCY_SHUTOFF_VALVE?.active;

  return (
    <header className="bg-white border-b border-stone-200 px-6 py-3.5 sticky top-0 z-30 shadow-xs">
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-3">
        {/* Left: Device & System Info */}
        <div className="flex items-center space-x-4">
          <div className="flex items-center space-x-2.5">
            <div className="w-9 h-9 rounded-lg bg-stone-900 flex items-center justify-center text-emerald-400 font-mono font-bold text-sm shadow-sm">
              <Activity className="w-5 h-5 text-emerald-400" />
            </div>
            <div>
              <div className="flex items-center space-x-2">
                <h1 className="text-base font-semibold text-stone-900 tracking-tight">
                  EDGE-CLOUD ANOMALY DETECTION
                </h1>
                <span className="px-2 py-0.5 text-xs font-mono font-medium rounded-md bg-stone-100 text-stone-700 border border-stone-200">
                  NODE: {edgeStatus?.device_id || 'EDGE-01'}
                </span>
              </div>
              <p className="text-xs text-stone-500 font-medium">
                Autonomous Industrial Telemetry & Multi-Tiered ML Pipeline
              </p>
            </div>
          </div>
        </div>

        {/* Center: Active Anomaly or Status Alert Banner */}
        <div className="flex items-center space-x-3">
          {emergencyValveTripped && (
            <div className="flex items-center space-x-2 px-3 py-1.5 rounded-md bg-red-50 border border-red-300 text-red-800 text-xs font-semibold critical-pulse">
              <AlertTriangle className="w-4 h-4 text-red-600" />
              <span>EMERGENCY VALVE TRIPPED (LOCAL EDGE INTERLOCK)</span>
              <button
                onClick={onResetEmergency}
                className="ml-2 px-2 py-0.5 bg-red-600 hover:bg-red-700 text-white rounded text-[11px] font-medium transition cursor-pointer"
              >
                Reset Latch
              </button>
            </div>
          )}

          {activeAnomaly && activeAnomaly !== 'NONE' && (
            <div className="flex items-center space-x-2 px-3 py-1.5 rounded-md bg-amber-50 border border-amber-300 text-amber-900 text-xs font-semibold">
              <span className="w-2 h-2 rounded-full bg-amber-500 animate-ping" />
              <span>INJECTED: {activeAnomaly.replace(/_/g, ' ')}</span>
              {anomalyRemainingTicks > 0 && (
                <span className="font-mono text-amber-700">({Math.ceil(anomalyRemainingTicks / 2)}s left)</span>
              )}
              <button
                onClick={onClearAnomaly}
                className="ml-2 px-2 py-0.5 bg-stone-800 hover:bg-stone-900 text-white rounded text-[11px] font-medium transition cursor-pointer"
              >
                Clear
              </button>
            </div>
          )}
        </div>

        {/* Right: Edge Connectivity & Buffer Stats */}
        <div className="flex items-center space-x-4 text-xs">
          {/* Edge Connection State */}
          <div className="flex items-center space-x-2 px-2.5 py-1.5 rounded-md bg-stone-50 border border-stone-200">
            {isEdgeOffline ? (
              <>
                <WifiOff className="w-4 h-4 text-red-500" />
                <span className="font-semibold text-red-700">EDGE OFFLINE</span>
                <span className="text-[11px] text-stone-500 font-mono">(BUFFERING)</span>
              </>
            ) : (
              <>
                <Wifi className="w-4 h-4 text-emerald-600" />
                <span className="font-semibold text-emerald-700">EDGE CONNECTED</span>
                <span className="text-[11px] text-stone-400 font-mono">
                  {edgeStatus?.workload?.network?.latency_ms ?? 22}ms
                </span>
              </>
            )}
          </div>

          {/* Pending Ring-Buffer Counter */}
          <div className={`flex items-center space-x-2 px-2.5 py-1.5 rounded-md border ${
            pendingBuffer > 0 ? 'bg-amber-50 border-amber-300 text-amber-800 font-semibold' : 'bg-stone-50 border-stone-200 text-stone-600'
          }`}>
            <RefreshCw className={`w-3.5 h-3.5 ${edgeStatus?.sync_in_progress ? 'animate-spin text-amber-600' : ''}`} />
            <span>Buffer Queue:</span>
            <span className="font-mono font-bold">{pendingBuffer}</span>
          </div>

          {/* UI WebSocket Status */}
          <div className="flex items-center space-x-1.5">
            <span className={`w-2.5 h-2.5 rounded-full ${connected ? 'bg-emerald-500 radar-live' : 'bg-stone-400'}`} />
            <span className="text-stone-500 font-medium">{connected ? 'Live 2Hz' : 'Connecting...'}</span>
          </div>

          {authEnabled && (
            <button
              onClick={onLockSession}
              title="Lock operator session"
              className="flex items-center space-x-1.5 px-2.5 py-1.5 rounded-md bg-emerald-50 border border-emerald-200 text-emerald-800 hover:bg-emerald-100 font-semibold transition cursor-pointer"
            >
              <ShieldCheck className="w-3.5 h-3.5 text-emerald-600" />
              <span>SECURED</span>
              <Lock className="w-3 h-3 text-emerald-700" />
            </button>
          )}
        </div>
      </div>
    </header>
  );
};

