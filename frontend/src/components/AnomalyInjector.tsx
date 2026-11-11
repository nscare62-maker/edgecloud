import React, { useState } from 'react';
import {
  Flame,
  Gauge,
  Vibrate,
  TrendingUp,
  BrainCircuit,
  Snowflake,
  RotateCcw,
  Sparkles,
  CheckCircle2,
  AlertOctagon,
  AlertTriangle,
} from 'lucide-react';

interface AnomalyInjectorProps {
  activeAnomaly: string;
  remainingTicks: number;
  onInject: (type: string, durationSeconds: number) => void;
  onClear: () => void;
}

export const AnomalyInjector: React.FC<AnomalyInjectorProps> = ({
  activeAnomaly,
  remainingTicks,
  onInject,
  onClear,
}) => {
  const [duration, setDuration] = useState<number>(10);

  const anomalyOptions = [
    {
      id: 'TIER1_THERMAL_CRITICAL',
      title: 'Tier 1: Thermal Runaway (>44°C)',
      description: 'Breaches absolute physical safety ceiling (40°C). Triggers instant edge emergency shutoff & siren.',
      tier: 'TIER 1 (EDGE)',
      tierColor: 'bg-red-100 text-red-800 border-red-200',
      icon: Flame,
      severity: 'CRITICAL',
    },
    {
      id: 'TIER1_PRESSURE_SURGE',
      title: 'Tier 1: Pressure Surge (>130 kPa)',
      description: 'Breaches structural pressure safety limit (125 kPa). Immediate edge interlock trip.',
      tier: 'TIER 1 (EDGE)',
      tierColor: 'bg-red-100 text-red-800 border-red-200',
      icon: Gauge,
      severity: 'CRITICAL',
    },
    {
      id: 'TIER2_VIBRATION_SPIKE',
      title: 'Tier 2: Bearing Vibration Spike (|Z| > 3.8)',
      description: 'Severe rotational harmonics spike within physical safety limit (1.4g < 1.8g). Triggers edge active damper relay.',
      tier: 'TIER 2 (GATEWAY)',
      tierColor: 'bg-amber-100 text-amber-900 border-amber-200',
      icon: Vibrate,
      severity: 'WARNING',
    },
    {
      id: 'TIER2_THERMAL_DRIFT',
      title: 'Tier 2: Rapid Thermal Drift Rate',
      description: 'Abnormal rate of temperature climb. Rolling Z-Score exceeds threshold before crossing absolute boundary.',
      tier: 'TIER 2 (GATEWAY)',
      tierColor: 'bg-amber-100 text-amber-900 border-amber-200',
      icon: TrendingUp,
      severity: 'WARNING',
    },
    {
      id: 'TIER3_COVARIANCE_ANOMALY',
      title: 'Tier 3: Multi-Variable ML Correlation Shift',
      description: 'Temp=32°C, Hum=36%, Press=105kPa. Each variable is nominal individually, but joint correlation triggers Isolation Forest!',
      tier: 'TIER 3 (CLOUD ML)',
      tierColor: 'bg-stone-100 text-stone-900 border-stone-300',
      icon: BrainCircuit,
      severity: 'ANALYTIC',
    },
    {
      id: 'SENSOR_FREEZE',
      title: 'Sensor Freeze / Value Flatline',
      description: 'Sensor output locks to static value with 0 variance, indicating sensor ADC stall.',
      tier: 'DIAGNOSTIC',
      tierColor: 'bg-stone-100 text-stone-700 border-stone-200',
      icon: Snowflake,
      severity: 'MAINTENANCE',
    },
  ];

  return (
    <div className="space-y-6">
      {/* Rack Banner */}
      <div className="bg-white rounded-lg border border-stone-200 p-6 shadow-2xs">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 pb-4 mb-4 border-b border-stone-100">
          <div>
            <h2 className="text-base font-bold text-stone-900 tracking-tight flex items-center space-x-2">
              <span>INDUSTRIAL TELEMETRY ANOMALY INJECTION RACK</span>
              <span className="text-[11px] font-mono px-2 py-0.5 rounded bg-amber-50 text-amber-800 border border-amber-200">
                Live Simulation Control
              </span>
            </h2>
            <p className="text-xs text-stone-500 mt-0.5">
              Select any fault pattern below to test how Tier 1, Tier 2, and Tier 3 ML independently react.
            </p>
          </div>

          {/* Reset button & Duration slider */}
          <div className="flex items-center space-x-4">
            <div className="flex items-center space-x-2 text-xs font-mono">
              <span className="text-stone-500">Duration:</span>
              <input
                type="range"
                min="5"
                max="30"
                step="5"
                value={duration}
                onChange={(e) => setDuration(Number(e.target.value))}
                className="w-24 accent-stone-800 cursor-pointer"
              />
              <span className="font-bold text-stone-800 w-8">{duration}s</span>
            </div>

            <button
              onClick={onClear}
              className="px-3.5 py-1.5 rounded-md bg-stone-800 hover:bg-stone-900 text-white text-xs font-semibold flex items-center space-x-1.5 transition cursor-pointer shadow-xs"
            >
              <RotateCcw className="w-3.5 h-3.5" />
              <span>Reset Nominal</span>
            </button>
          </div>
        </div>

        {/* Active Banner */}
        {activeAnomaly !== 'NONE' && (
          <div className="mb-4 p-3 rounded-lg bg-amber-50 border border-amber-200 flex items-center justify-between text-xs font-semibold text-amber-900">
            <div className="flex items-center space-x-2">
              <span className="w-2.5 h-2.5 rounded-full bg-amber-500 animate-ping" />
              <span>CURRENTLY INJECTING: {activeAnomaly.replace(/_/g, ' ')}</span>
            </div>
            <span className="font-mono text-amber-700">
              Remaining: ~{Math.ceil(remainingTicks / 2)}s
            </span>
          </div>
        )}

        {/* Anomaly Cards Grid */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {anomalyOptions.map((opt) => {
            const Icon = opt.icon;
            const isCurrent = activeAnomaly === opt.id;
            return (
              <div
                key={opt.id}
                className={`p-4 rounded-lg border transition-all flex flex-col justify-between ${
                  isCurrent
                    ? 'border-amber-500 bg-amber-50/40 shadow-xs'
                    : 'border-stone-200 bg-stone-50/40 hover:bg-white hover:border-stone-300'
                }`}
              >
                <div>
                  <div className="flex items-center justify-between mb-2">
                    <span className={`text-[10px] font-mono font-bold px-2 py-0.5 rounded border ${opt.tierColor}`}>
                      {opt.tier}
                    </span>
                    <div className="p-1.5 rounded bg-white border border-stone-200 text-stone-700">
                      <Icon className="w-4 h-4" />
                    </div>
                  </div>
                  <h3 className="text-xs font-bold text-stone-900 mb-1">
                    {opt.title}
                  </h3>
                  <p className="text-[11px] text-stone-500 leading-relaxed mb-4">
                    {opt.description}
                  </p>
                </div>

                <button
                  onClick={() => onInject(opt.id, duration)}
                  className={`w-full py-2 rounded text-xs font-semibold flex items-center justify-center space-x-1.5 transition cursor-pointer ${
                    isCurrent
                      ? 'bg-amber-600 text-white'
                      : 'bg-white hover:bg-stone-900 hover:text-white text-stone-800 border border-stone-300'
                  }`}
                >
                  <Icon className="w-3.5 h-3.5" />
                  <span>{isCurrent ? 'Active Injection' : 'Inject Anomaly'}</span>
                </button>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
};

