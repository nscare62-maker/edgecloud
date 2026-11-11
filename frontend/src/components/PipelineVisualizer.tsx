import React from 'react';
import { ArrowRight, Cpu, HardDrive, BrainCircuit, ShieldAlert, CheckCircle2, AlertTriangle, AlertOctagon } from 'lucide-react';
import { Tier1Result, Tier2Result, Tier3Result } from '../types';

interface PipelineVisualizerProps {
  tier1: Tier1Result | null;
  tier2: Tier2Result | null;
  tier3: Tier3Result | null;
  edgeNetworkState: string;
}

export const PipelineVisualizer: React.FC<PipelineVisualizerProps> = ({
  tier1,
  tier2,
  tier3,
  edgeNetworkState,
}) => {
  const isOffline = edgeNetworkState === 'OFFLINE';

  return (
    <div className="bg-white rounded-lg border border-stone-200 p-5 shadow-2xs">
      <div className="flex items-center justify-between mb-4 pb-3 border-b border-stone-100">
        <div>
          <h2 className="text-sm font-bold text-stone-900 tracking-tight flex items-center space-x-2">
            <span>MULTI-TIERED ANOMALY DETECTION PIPELINE</span>
            <span className="text-[11px] font-mono font-normal px-2 py-0.5 rounded bg-stone-100 text-stone-600 border border-stone-200">
              Deterministic Edge-to-Cloud Topology
            </span>
          </h2>
          <p className="text-xs text-stone-500 mt-0.5">
            Distributed execution across physical safety limits, rolling statistical models, and cloud unsupervised ML.
          </p>
        </div>
        <div className="flex items-center space-x-3 text-xs">
          <div className="flex items-center space-x-1.5">
            <span className="w-2.5 h-2.5 rounded-full bg-emerald-500" />
            <span className="text-stone-600">Nominal</span>
          </div>
          <div className="flex items-center space-x-1.5">
            <span className="w-2.5 h-2.5 rounded-full bg-amber-500" />
            <span className="text-stone-600">Warning / Drift</span>
          </div>
          <div className="flex items-center space-x-1.5">
            <span className="w-2.5 h-2.5 rounded-full bg-red-500" />
            <span className="text-stone-600">Critical Breach</span>
          </div>
        </div>
      </div>

      {/* Visual Flow Grid */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-3 items-center">
        {/* Step 0: Raw Ingestion */}
        <div className="rounded-lg border border-stone-200 bg-stone-50/80 p-3.5 relative">
          <div className="flex items-center justify-between mb-2">
            <span className="text-[10px] font-mono uppercase tracking-wider text-stone-500 font-semibold">
              INGESTION STREAM
            </span>
            <span className="w-2 h-2 rounded-full bg-emerald-500 radar-live" />
          </div>
          <div className="flex items-center space-x-2 mb-1.5">
            <Cpu className="w-4 h-4 text-stone-700" />
            <span className="text-xs font-bold text-stone-900">ESP32 / Sensor Engine</span>
          </div>
          <p className="text-[11px] text-stone-500 mb-2">
            Multi-variable industrial telemetry sampled at 2.0 Hz.
          </p>
          <div className="text-[10px] font-mono text-stone-400 bg-stone-100 px-2 py-1 rounded">
            Protocol: MQTT / WebSockets
          </div>
        </div>

        {/* Arrow 1 */}
        <div className="hidden md:flex justify-center text-stone-400">
          <ArrowRight className="w-4 h-4" />
        </div>

        {/* Step 1: Tier 1 Edge */}
        <div
          className={`rounded-lg border p-3.5 transition-all ${
            tier1?.triggered
              ? 'border-red-400 bg-red-50/40 critical-pulse'
              : 'border-stone-200 bg-white'
          }`}
        >
          <div className="flex items-center justify-between mb-2">
            <span className="text-[10px] font-mono uppercase tracking-wider text-stone-500 font-semibold">
              TIER 1 (EDGE NODE)
            </span>
            <span
              className={`text-[10px] font-mono font-bold px-1.5 py-0.5 rounded ${
                tier1?.triggered ? 'bg-red-600 text-white' : 'bg-emerald-100 text-emerald-800'
              }`}
            >
              {tier1?.triggered ? 'TRIPPED' : 'CLEAR'}
            </span>
          </div>
          <div className="flex items-center space-x-2 mb-1">
            <AlertOctagon className={`w-4 h-4 ${tier1?.triggered ? 'text-red-600' : 'text-stone-700'}`} />
            <span className="text-xs font-bold text-stone-900">Physical Boundary Check</span>
          </div>
          <p className="text-[11px] text-stone-500 mb-2">
            Hard safety bounds (e.g. T &gt; 40°C, P &gt; 125kPa). Instant local interlock.
          </p>
          <div className="flex items-center justify-between text-[10px] font-mono text-stone-500 pt-1.5 border-t border-stone-100">
            <span>Latency:</span>
            <span className="font-bold text-stone-800">{tier1?.execution_ms ?? 0.08} ms (&lt; 1ms)</span>
          </div>
        </div>

        {/* Arrow 2 */}
        <div className="hidden md:flex justify-center text-stone-400">
          <ArrowRight className="w-4 h-4" />
        </div>

        {/* Step 2: Tier 2 Edge Gateway */}
        <div
          className={`rounded-lg border p-3.5 transition-all ${
            tier2?.triggered
              ? 'border-amber-400 bg-amber-50/40'
              : 'border-stone-200 bg-white'
          }`}
        >
          <div className="flex items-center justify-between mb-2">
            <span className="text-[10px] font-mono uppercase tracking-wider text-stone-500 font-semibold">
              TIER 2 (EDGE GATEWAY)
            </span>
            <span
              className={`text-[10px] font-mono font-bold px-1.5 py-0.5 rounded ${
                tier2?.triggered ? 'bg-amber-600 text-white' : 'bg-emerald-100 text-emerald-800'
              }`}
            >
              {tier2?.triggered ? 'WARNING' : 'CLEAR'}
            </span>
          </div>
          <div className="flex items-center space-x-2 mb-1">
            <HardDrive className={`w-4 h-4 ${tier2?.triggered ? 'text-amber-600' : 'text-stone-700'}`} />
            <span className="text-xs font-bold text-stone-900">Statistical Z-Score / IQR</span>
          </div>
          <p className="text-[11px] text-stone-500 mb-2">
            Rolling historical window (N=30). Detects fast drift and variance (|Z| &gt; 3.0).
          </p>
          <div className="flex items-center justify-between text-[10px] font-mono text-stone-500 pt-1.5 border-t border-stone-100">
            <span>Latency:</span>
            <span className="font-bold text-stone-800">{tier2?.execution_ms ?? 1.85} ms (&lt; 10ms)</span>
          </div>
        </div>

        {/* Arrow 3 */}
        <div className="hidden md:flex justify-center text-stone-400">
          <ArrowRight className="w-4 h-4" />
        </div>

        {/* Step 3: Tier 3 Cloud ML */}
        <div
          className={`rounded-lg border p-3.5 transition-all ${
            isOffline
              ? 'border-stone-300 bg-stone-100 opacity-75'
              : tier3?.triggered
              ? 'border-amber-500 bg-amber-50/50'
              : 'border-stone-200 bg-white'
          }`}
        >
          <div className="flex items-center justify-between mb-2">
            <span className="text-[10px] font-mono uppercase tracking-wider text-stone-500 font-semibold">
              TIER 3 (CLOUD ML)
            </span>
            <span
              className={`text-[10px] font-mono font-bold px-1.5 py-0.5 rounded ${
                isOffline
                  ? 'bg-stone-300 text-stone-700'
                  : tier3?.triggered
                  ? 'bg-amber-600 text-white'
                  : 'bg-emerald-100 text-emerald-800'
              }`}
            >
              {isOffline ? 'BUFFERED' : tier3?.triggered ? 'ML ANOMALY' : 'NORMAL'}
            </span>
          </div>
          <div className="flex items-center space-x-2 mb-1">
            <BrainCircuit className={`w-4 h-4 ${tier3?.triggered ? 'text-amber-700' : 'text-stone-700'}`} />
            <span className="text-xs font-bold text-stone-900">Isolation Forest Model</span>
          </div>
          <p className="text-[11px] text-stone-500 mb-2">
            {isOffline
              ? 'Cloud link disconnected; queued in edge ring-buffer for batch sync.'
              : 'Multi-variable covariance & subtle correlation pattern shift detection.'}
          </p>
          <div className="flex items-center justify-between text-[10px] font-mono text-stone-500 pt-1.5 border-t border-stone-100">
            <span>Anomaly Score:</span>
            <span className={`font-bold ${tier3?.triggered ? 'text-amber-700' : 'text-stone-800'}`}>
              {isOffline ? 'N/A' : `${((tier3?.anomaly_score ?? 0) * 100).toFixed(1)}%`}
            </span>
          </div>
        </div>
      </div>
    </div>
  );
};

