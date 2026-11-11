import React from 'react';
import { Thermometer, Droplets, Gauge, Vibrate, ShieldCheck, AlertCircle, AlertOctagon } from 'lucide-react';
import { TelemetryPacket, Tier2Result } from '../types';

interface TelemetryGridProps {
  packet: TelemetryPacket | null;
}

export const TelemetryGrid: React.FC<TelemetryGridProps> = ({ packet }) => {
  if (!packet) {
    return (
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4 animate-pulse">
        {[1, 2, 3, 4].map((i) => (
          <div key={i} className="h-36 bg-white rounded-lg border border-stone-200 p-4" />
        ))}
      </div>
    );
  }

  const { telemetry, tier1, tier2, tier3 } = packet;

  // Temperature status
  const tempZ = tier2?.metrics?.temperature?.z_score ?? 0;
  const isTempT1 = tier1?.triggered && tier1.violations?.some((v) => v.toLowerCase().includes('temperature'));
  const isTempT2 = tier2?.triggered && tier2.violations?.some((v) => v.toLowerCase().includes('temperature'));

  // Humidity status
  const humZ = tier2?.metrics?.humidity?.z_score ?? 0;
  const isHumT1 = tier1?.triggered && tier1.violations?.some((v) => v.toLowerCase().includes('humidity'));
  const isHumT2 = tier2?.triggered && tier2.violations?.some((v) => v.toLowerCase().includes('humidity'));

  // Pressure status
  const pressZ = tier2?.metrics?.pressure?.z_score ?? 0;
  const isPressT1 = tier1?.triggered && tier1.violations?.some((v) => v.toLowerCase().includes('pressure'));
  const isPressT2 = tier2?.triggered && tier2.violations?.some((v) => v.toLowerCase().includes('pressure'));

  // Vibration status
  const vibZ = tier2?.metrics?.vibration?.z_score ?? 0;
  const isVibT1 = tier1?.triggered && tier1.violations?.some((v) => v.toLowerCase().includes('vibration'));
  const isVibT2 = tier2?.triggered && tier2.violations?.some((v) => v.toLowerCase().includes('vibration'));

  const getStatusBadge = (t1: boolean, t2: boolean, metricName: string) => {
    if (t1) {
      return (
        <span className="inline-flex items-center space-x-1 px-2 py-0.5 rounded text-[11px] font-bold bg-red-100 text-red-800 border border-red-200">
          <AlertOctagon className="w-3 h-3 text-red-600" />
          <span>TIER 1 CRITICAL</span>
        </span>
      );
    }
    if (t2) {
      return (
        <span className="inline-flex items-center space-x-1 px-2 py-0.5 rounded text-[11px] font-bold bg-amber-100 text-amber-900 border border-amber-200">
          <AlertCircle className="w-3 h-3 text-amber-600" />
          <span>TIER 2 SPIKE</span>
        </span>
      );
    }
    if (tier3?.triggered) {
      return (
        <span className="inline-flex items-center space-x-1 px-2 py-0.5 rounded text-[11px] font-bold bg-stone-100 text-stone-800 border border-stone-300">
          <span>TIER 3 ML FLAG</span>
        </span>
      );
    }
    return (
      <span className="inline-flex items-center space-x-1 px-2 py-0.5 rounded text-[11px] font-medium bg-emerald-50 text-emerald-700 border border-emerald-200">
        <ShieldCheck className="w-3 h-3 text-emerald-600" />
        <span>NOMINAL</span>
      </span>
    );
  };

  const cards = [
    {
      id: 'temp',
      title: 'PROCESS TEMPERATURE',
      value: `${telemetry.temperature.toFixed(1)}°C`,
      icon: Thermometer,
      bounds: '5.0°C - 40.0°C',
      zScore: tempZ,
      mean: tier2?.metrics?.temperature?.mean ?? 26.5,
      isT1: isTempT1,
      isT2: isTempT2,
      accentColor: 'border-l-amber-500',
      badge: getStatusBadge(isTempT1, isTempT2, 'temp'),
      progressPercent: Math.min(100, Math.max(0, ((telemetry.temperature - 5) / 45) * 100)),
    },
    {
      id: 'hum',
      title: 'RELATIVE HUMIDITY',
      value: `${telemetry.humidity.toFixed(1)}%`,
      icon: Droplets,
      bounds: '15.0% - 85.0%',
      zScore: humZ,
      mean: tier2?.metrics?.humidity?.mean ?? 48.0,
      isT1: isHumT1,
      isT2: isHumT2,
      accentColor: 'border-l-emerald-500',
      badge: getStatusBadge(isHumT1, isHumT2, 'hum'),
      progressPercent: Math.min(100, Math.max(0, ((telemetry.humidity - 15) / 70) * 100)),
    },
    {
      id: 'press',
      title: 'PROCESS PRESSURE',
      value: `${telemetry.pressure.toFixed(1)} kPa`,
      icon: Gauge,
      bounds: '85.0 - 125.0 kPa',
      zScore: pressZ,
      mean: tier2?.metrics?.pressure?.mean ?? 101.3,
      isT1: isPressT1,
      isT2: isPressT2,
      accentColor: 'border-l-stone-500',
      badge: getStatusBadge(isPressT1, isPressT2, 'press'),
      progressPercent: Math.min(100, Math.max(0, ((telemetry.pressure - 85) / 45) * 100)),
    },
    {
      id: 'vib',
      title: 'BEARING VIBRATION RMS',
      value: `${telemetry.vibration.toFixed(3)} g`,
      icon: Vibrate,
      bounds: '< 1.800 g RMS',
      zScore: vibZ,
      mean: tier2?.metrics?.vibration?.mean ?? 0.28,
      isT1: isVibT1,
      isT2: isVibT2,
      accentColor: 'border-l-red-500',
      badge: getStatusBadge(isVibT1, isVibT2, 'vib'),
      progressPercent: Math.min(100, Math.max(0, (telemetry.vibration / 1.8) * 100)),
    },
  ];

  return (
    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
      {cards.map((card) => {
        const Icon = card.icon;
        const isAlertActive = card.isT1 || card.isT2;
        return (
          <div
            key={card.id}
            className={`bg-white rounded-lg border p-4 shadow-2xs transition-all relative overflow-hidden ${
              card.isT1
                ? 'border-red-400 bg-red-50/20 critical-pulse'
                : card.isT2
                ? 'border-amber-400 bg-amber-50/20'
                : 'border-stone-200'
            }`}
          >
            {/* Top Row: Icon, Title & Badge */}
            <div className="flex items-center justify-between mb-2">
              <div className="flex items-center space-x-2">
                <div className={`p-1.5 rounded-md ${
                  card.isT1 ? 'bg-red-100 text-red-700' : card.isT2 ? 'bg-amber-100 text-amber-800' : 'bg-stone-100 text-stone-700'
                }`}>
                  <Icon className="w-4 h-4" />
                </div>
                <span className="text-[11px] font-mono font-semibold tracking-wider text-stone-500 uppercase">
                  {card.title}
                </span>
              </div>
              {card.badge}
            </div>

            {/* Middle: Big Value */}
            <div className="my-2">
              <div className="text-2xl font-bold font-mono tracking-tight text-stone-900">
                {card.value}
              </div>
            </div>

            {/* Progress bar visual indicator */}
            <div className="w-full bg-stone-100 h-1.5 rounded-full overflow-hidden mb-3">
              <div
                className={`h-full rounded-full transition-all duration-300 ${
                  card.isT1
                    ? 'bg-red-500'
                    : card.isT2
                    ? 'bg-amber-500'
                    : 'bg-emerald-500'
                }`}
                style={{ width: `${card.progressPercent}%` }}
              />
            </div>

            {/* Bottom Row: Statistical Deviation & Bounds */}
            <div className="flex items-center justify-between text-[11px] font-mono text-stone-500 pt-2 border-t border-stone-100">
              <div>
                <span>Limits: </span>
                <span className="text-stone-700 font-medium">{card.bounds}</span>
              </div>
              <div>
                <span>Z-Score: </span>
                <span className={`font-semibold ${
                  Math.abs(card.zScore) >= 3.0 ? 'text-amber-600' : 'text-stone-700'
                }`}>
                  {card.zScore >= 0 ? `+${card.zScore.toFixed(2)}` : card.zScore.toFixed(2)}σ
                </span>
              </div>
            </div>
          </div>
        );
      })}
    </div>
  );
};

