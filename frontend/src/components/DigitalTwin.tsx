import React from 'react';
import { TelemetryPacket, ActuatorItem } from '../types';
import { Cpu, AlertOctagon, Fan, Flame, Activity } from 'lucide-react';

interface DigitalTwinProps {
  packet: TelemetryPacket | null;
  actuators: Record<string, ActuatorItem>;
}

export const DigitalTwin: React.FC<DigitalTwinProps> = ({ packet, actuators }) => {
  const temp = packet?.telemetry?.temperature ?? 26.5;
  const hum = packet?.telemetry?.humidity ?? 48.0;
  const press = packet?.telemetry?.pressure ?? 101.3;
  const vib = packet?.telemetry?.vibration ?? 0.28;

  const isTempCritical = temp > 40.0;
  const isPressCritical = press > 125.0;
  const isVibCritical = vib > 0.80;
  const emergencyValveTripped = actuators.EMERGENCY_SHUTOFF_VALVE?.active;
  const coolantPumpActive = actuators.AUX_COOLANT_PUMP?.active;
  const damperActive = actuators.VIBRATION_DAMPER_RELAY?.active;

  // Temperature color gradient (Stone -> Amber -> Crimson Red)
  const getTempColor = (t: number) => {
    if (t > 40.0) return '#ef4444'; // Red
    if (t > 32.0) return '#f59e0b'; // Amber
    return '#10b981'; // Emerald
  };

  return (
    <div className="bg-white rounded-lg border border-stone-200 p-6 shadow-2xs">
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-3 pb-4 mb-4 border-b border-stone-100">
        <div>
          <h2 className="text-sm font-bold text-stone-900 tracking-tight flex items-center space-x-2">
            <span>PHYSICAL EQUIPMENT DIGITAL TWIN SCHEMATIC</span>
            <span className="text-[11px] font-mono px-2 py-0.5 rounded bg-stone-100 text-stone-700 border border-stone-200">
              Rotary Compression Stage & Safety Loops
            </span>
          </h2>
          <p className="text-xs text-stone-500 mt-0.5">
            Real-time physical spatial mapping of thermal, hydraulic, and vibrational telemetry across machine assets.
          </p>
        </div>

        {/* State Badges */}
        <div className="flex items-center space-x-2 text-xs font-mono">
          <span className={`px-2.5 py-1 rounded font-semibold border ${
            emergencyValveTripped ? 'bg-red-100 text-red-800 border-red-300' : 'bg-emerald-50 text-emerald-800 border-emerald-200'
          }`}>
            Valve: {emergencyValveTripped ? 'CLOSED (TRIPPED)' : 'OPEN (NOMINAL)'}
          </span>
          <span className={`px-2.5 py-1 rounded font-semibold border ${
            coolantPumpActive ? 'bg-amber-100 text-amber-800 border-amber-300' : 'bg-stone-100 text-stone-700 border-stone-200'
          }`}>
            Coolant: {coolantPumpActive ? 'PUMPING' : 'STANDBY'}
          </span>
        </div>
      </div>

      {/* Interactive SVG Digital Twin Asset Diagram */}
      <div className="relative w-full bg-stone-50/60 rounded-lg border border-stone-200 p-4 flex flex-col items-center justify-center overflow-hidden">
        <svg
          viewBox="0 0 800 360"
          className="w-full max-w-3xl h-auto"
          style={{ maxHeight: '340px' }}
        >
          {/* Subtle Grid Pattern Background */}
          <defs>
            <pattern id="twinGrid" width="20" height="20" patternUnits="userSpaceOnUse">
              <path d="M 20 0 L 0 0 0 20" fill="none" stroke="#e2e8f0" strokeWidth="0.75" />
            </pattern>
          </defs>
          <rect width="800" height="360" fill="url(#twinGrid)" rx="8" />

          {/* Machine Base Plate */}
          <rect x="60" y="270" width="680" height="22" rx="4" fill="#334155" stroke="#1e293b" strokeWidth="2" />
          <rect x="80" y="292" width="640" height="8" rx="2" fill="#64748b" />

          {/* Component 1: AC Induction Motor Drive */}
          <g transform="translate(90, 110)">
            {/* Motor Housing */}
            <rect x="0" y="0" width="160" height="150" rx="8" fill="#475569" stroke="#1e293b" strokeWidth="2" />
            {/* Cooling Fins */}
            {[20, 45, 70, 95, 120].map((y, idx) => (
              <line key={idx} x1="5" y1={y} x2="155" y2={y} stroke="#334155" strokeWidth="3" />
            ))}
            <text x="80" y="80" fill="#f8fafc" fontSize="12" fontWeight="bold" textAnchor="middle" fontFamily="sans-serif">
              DRIVE MOTOR
            </text>
            <text x="80" y="100" fill="#94a3b8" fontSize="10" textAnchor="middle" fontFamily="monospace">
              15 kW / 2950 RPM
            </text>
          </g>

          {/* Component 2: Rotating Shaft & Flexible Coupling */}
          <g transform="translate(250, 165)">
            <rect x="0" y="10" width="70" height="20" fill="#94a3b8" stroke="#475569" strokeWidth="1.5" />
            <circle cx="35" cy="20" r="18" fill="#64748b" stroke="#334155" strokeWidth="2" />
            <line x1="35" y1="2" x2="35" y2="38" stroke="#cbd5e1" strokeWidth="2" />
          </g>

          {/* Component 3: Roller Bearing Housing (Vibration & Thermal Sensor Node) */}
          <g transform="translate(320, 130)">
            <rect
              x="0"
              y="0"
              width="100"
              height="130"
              rx="6"
              fill={isVibCritical ? '#fee2e2' : '#f1f5f9'}
              stroke={isVibCritical ? '#ef4444' : '#64748b'}
              strokeWidth="2"
            />
            {/* Sensor Tag Beacon */}
            <circle
              cx="50"
              cy="35"
              r="10"
              fill={getTempColor(temp)}
              stroke="#ffffff"
              strokeWidth="2"
              className={isTempCritical || isVibCritical ? 'critical-pulse' : ''}
            />
            <text x="50" y="70" fill="#0f172a" fontSize="11" fontWeight="bold" textAnchor="middle" fontFamily="sans-serif">
              BEARING
            </text>
            <text x="50" y="90" fill="#475569" fontSize="10" textAnchor="middle" fontFamily="monospace">
              {vib.toFixed(3)} g RMS
            </text>
            <text x="50" y="110" fill={getTempColor(temp)} fontSize="10" fontWeight="bold" textAnchor="middle" fontFamily="monospace">
              {temp.toFixed(1)}°C
            </text>

            {/* Active Damper Clamps on Bearing */}
            {damperActive && (
              <rect x="-8" y="40" width="8" height="50" rx="2" fill="#f59e0b" stroke="#d97706" strokeWidth="1" />
            )}
          </g>

          {/* Component 4: Centrifugal Impeller Volute / Compression Chamber */}
          <g transform="translate(420, 95)">
            <path
              d="M 10 90 C 10 30, 90 20, 150 20 C 190 20, 200 60, 200 100 L 200 165 L 10 165 Z"
              fill={isPressCritical ? '#fef2f2' : '#e2e8f0'}
              stroke={isPressCritical ? '#dc2626' : '#475569'}
              strokeWidth="2.5"
            />
            {/* Volute Chamber Center */}
            <circle cx="105" cy="110" r="42" fill="#cbd5e1" stroke="#475569" strokeWidth="2" />
            {/* Impeller Blades */}
            {[0, 60, 120, 180, 240, 300].map((deg, idx) => (
              <line
                key={idx}
                x1="105"
                y1="110"
                x2={105 + 32 * Math.cos((deg * Math.PI) / 180)}
                y2={110 + 32 * Math.sin((deg * Math.PI) / 180)}
                stroke="#64748b"
                strokeWidth="2.5"
              />
            ))}
            <text x="105" y="114" fill="#0f172a" fontSize="11" fontWeight="bold" textAnchor="middle" fontFamily="sans-serif">
              VOLUTE
            </text>
            <text x="105" y="185" fill="#334155" fontSize="11" fontWeight="bold" textAnchor="middle" fontFamily="monospace">
              {press.toFixed(1)} kPa
            </text>
          </g>

          {/* Component 5: Discharge Pipe with Emergency Shutoff Valve */}
          <g transform="translate(620, 50)">
            {/* Vertical Flow Pipe */}
            <rect x="30" y="0" width="30" height="210" fill="#94a3b8" stroke="#475569" strokeWidth="2" />
            {/* Emergency Valve Gate Body */}
            <rect
              x="15"
              y="90"
              width="60"
              height="50"
              rx="4"
              fill={emergencyValveTripped ? '#ef4444' : '#10b981'}
              stroke="#0f172a"
              strokeWidth="2"
            />
            <text x="45" y="112" fill="#ffffff" fontSize="9" fontWeight="bold" textAnchor="middle" fontFamily="sans-serif">
              SHUTOFF
            </text>
            <text x="45" y="126" fill="#ffffff" fontSize="8" fontWeight="bold" textAnchor="middle" fontFamily="sans-serif">
              {emergencyValveTripped ? 'TRIPPED' : 'ARMED'}
            </text>
            {/* Handwheel / Actuator Cylinder */}
            <line x1="45" y1="90" x2="45" y2="60" stroke="#0f172a" strokeWidth="4" />
            <ellipse cx="45" cy="55" rx="18" ry="6" fill="#475569" stroke="#0f172a" strokeWidth="2" />
          </g>

          {/* Component 6: Auxiliary Coolant Heat Exchanger Jacket */}
          <g transform="translate(200, 310)">
            <rect
              x="0"
              y="0"
              width="360"
              height="35"
              rx="4"
              fill={coolantPumpActive ? '#fef3c7' : '#f8fafc'}
              stroke={coolantPumpActive ? '#f59e0b' : '#cbd5e1'}
              strokeWidth="2"
            />
            <text x="180" y="22" fill={coolantPumpActive ? '#b45309' : '#64748b'} fontSize="11" fontWeight="bold" textAnchor="middle" fontFamily="sans-serif">
              {coolantPumpActive ? '● AUXILIARY COOLANT PUMP ACTIVE (CIRCULATING)' : 'AUXILIARY COOLING JACKET (STANDBY)'}
            </text>
          </g>
        </svg>

        {/* Legend strip below schematic */}
        <div className="w-full mt-3 pt-3 border-t border-stone-200 flex flex-wrap items-center justify-between text-xs font-mono text-stone-600">
          <div className="flex items-center space-x-4">
            <span className="flex items-center space-x-1.5">
              <span className="w-3 h-3 rounded-full bg-emerald-500" />
              <span>Thermal: {temp.toFixed(1)}°C</span>
            </span>
            <span className="flex items-center space-x-1.5">
              <span className="w-3 h-3 rounded-full bg-stone-700" />
              <span>Hydraulic: {press.toFixed(1)} kPa</span>
            </span>
            <span className="flex items-center space-x-1.5">
              <span className="w-3 h-3 rounded-full bg-red-500" />
              <span>Bearing Vib: {vib.toFixed(3)} g</span>
            </span>
          </div>

          <div className="flex items-center space-x-2">
            <span className="text-stone-400">Response SLA:</span>
            <span className="font-bold text-stone-800">&lt; 1ms Edge Interlock</span>
          </div>
        </div>
      </div>
    </div>
  );
};
