import React, { useState } from 'react';
import {
  ResponsiveContainer,
  LineChart,
  Line,
  XAxis,
  YAxis,
  Tooltip,
  Legend,
  CartesianGrid,
  ReferenceLine,
} from 'recharts';
import { TelemetryData } from '../types';

interface MultiAxisChartProps {
  history: TelemetryData[];
}

export const MultiAxisChart: React.FC<MultiAxisChartProps> = ({ history }) => {
  const [activeSeries, setActiveSeries] = useState({
    temperature: true,
    humidity: true,
    pressure: false,
    vibration: true,
  });

  const [selectedYAxis, setSelectedYAxis] = useState<'temp_vib' | 'all' | 'press_hum'>('temp_vib');

  // Format data for recharts
  const formattedData = history.slice(-40).map((d) => ({
    time: new Date(d.timestamp * 1000).toLocaleTimeString([], { hour12: false, minute: '2-digit', second: '2-digit' }),
    temperature: d.temperature,
    humidity: d.humidity,
    pressure: d.pressure,
    vibration: d.vibration,
    is_anomaly: d.is_anomaly || d.tier1_triggered || d.tier2_triggered || d.tier3_triggered,
    anomaly_score: d.anomaly_score ? (d.anomaly_score * 100).toFixed(0) : 0,
  }));

  const toggleSeries = (key: keyof typeof activeSeries) => {
    setActiveSeries((prev) => ({ ...prev, [key]: !prev[key] }));
  };

  return (
    <div className="bg-white rounded-lg border border-stone-200 p-5 shadow-2xs">
      {/* Chart Controls Bar */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 mb-4 pb-3 border-b border-stone-100">
        <div>
          <h2 className="text-sm font-bold text-stone-900 tracking-tight">
            REAL-TIME MULTI-AXIS TELEMETRY STREAM
          </h2>
          <p className="text-xs text-stone-500 mt-0.5">
            Continuous moving window with safety threshold references and anomaly markings.
          </p>
        </div>

        {/* Series Toggles (No blue, no purple) */}
        <div className="flex flex-wrap items-center gap-2 text-xs">
          <button
            onClick={() => toggleSeries('temperature')}
            className={`px-2.5 py-1 rounded-md font-mono text-[11px] font-semibold border transition cursor-pointer flex items-center space-x-1.5 ${
              activeSeries.temperature
                ? 'bg-amber-50 border-amber-400 text-amber-900'
                : 'bg-stone-50 border-stone-200 text-stone-400'
            }`}
          >
            <span className="w-2 h-2 rounded-full bg-amber-500" />
            <span>Temp (°C)</span>
          </button>

          <button
            onClick={() => toggleSeries('humidity')}
            className={`px-2.5 py-1 rounded-md font-mono text-[11px] font-semibold border transition cursor-pointer flex items-center space-x-1.5 ${
              activeSeries.humidity
                ? 'bg-emerald-50 border-emerald-400 text-emerald-900'
                : 'bg-stone-50 border-stone-200 text-stone-400'
            }`}
          >
            <span className="w-2 h-2 rounded-full bg-emerald-600" />
            <span>Humidity (%)</span>
          </button>

          <button
            onClick={() => toggleSeries('pressure')}
            className={`px-2.5 py-1 rounded-md font-mono text-[11px] font-semibold border transition cursor-pointer flex items-center space-x-1.5 ${
              activeSeries.pressure
                ? 'bg-stone-200 border-stone-400 text-stone-900'
                : 'bg-stone-50 border-stone-200 text-stone-400'
            }`}
          >
            <span className="w-2 h-2 rounded-full bg-stone-700" />
            <span>Pressure (kPa)</span>
          </button>

          <button
            onClick={() => toggleSeries('vibration')}
            className={`px-2.5 py-1 rounded-md font-mono text-[11px] font-semibold border transition cursor-pointer flex items-center space-x-1.5 ${
              activeSeries.vibration
                ? 'bg-red-50 border-red-400 text-red-900'
                : 'bg-stone-50 border-stone-200 text-stone-400'
            }`}
          >
            <span className="w-2 h-2 rounded-full bg-red-600" />
            <span>Vibration (g)</span>
          </button>
        </div>
      </div>

      {/* Recharts Canvas */}
      <div className="h-72 w-full">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={formattedData} margin={{ top: 10, right: 20, left: -10, bottom: 0 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" vertical={false} />
            <XAxis
              dataKey="time"
              stroke="#64748b"
              fontSize={11}
              fontFamily="monospace"
              tickLine={false}
              axisLine={{ stroke: '#cbd5e1' }}
            />
            {/* Primary Left Axis: Temperature & Pressure */}
            <YAxis
              yAxisId="left"
              domain={[10, 60]}
              stroke="#64748b"
              fontSize={11}
              fontFamily="monospace"
              tickLine={false}
              axisLine={{ stroke: '#cbd5e1' }}
            />
            {/* Secondary Right Axis: Vibration */}
            <YAxis
              yAxisId="right"
              orientation="right"
              domain={[0, 2.0]}
              stroke="#64748b"
              fontSize={11}
              fontFamily="monospace"
              tickLine={false}
              axisLine={{ stroke: '#cbd5e1' }}
            />

            {/* Safety Limit Lines */}
            <ReferenceLine yAxisId="left" y={40} stroke="#ef4444" strokeDasharray="4 4" label={{ value: 'T1 Max Temp (40°C)', fill: '#ef4444', fontSize: 10 }} />
            <ReferenceLine yAxisId="right" y={1.8} stroke="#dc2626" strokeDasharray="4 4" label={{ value: 'T1 Max Vib (1.8g)', fill: '#dc2626', fontSize: 10 }} />

            <Tooltip
              content={({ active, payload, label }) => {
                if (active && payload && payload.length) {
                  return (
                    <div className="bg-stone-900 text-stone-100 p-3 rounded-md shadow-lg border border-stone-700 text-xs font-mono">
                      <div className="text-stone-400 font-semibold mb-1 pb-1 border-b border-stone-800">
                        Timestamp: {label}
                      </div>
                      {payload.map((entry, index) => (
                        <div key={`item-${index}`} className="flex items-center justify-between space-x-3 py-0.5">
                          <span style={{ color: entry.color }} className="font-medium">
                            {entry.name}:
                          </span>
                          <span className="font-bold text-white">
                            {entry.value}
                          </span>
                        </div>
                      ))}
                    </div>
                  );
                }
                return null;
              }}
            />

            {activeSeries.temperature && (
              <Line
                yAxisId="left"
                type="monotone"
                dataKey="temperature"
                name="Temperature (°C)"
                stroke="#d97706"
                strokeWidth={2}
                dot={false}
                isAnimationActive={false}
              />
            )}

            {activeSeries.humidity && (
              <Line
                yAxisId="left"
                type="monotone"
                dataKey="humidity"
                name="Humidity (%)"
                stroke="#059669"
                strokeWidth={2}
                dot={false}
                isAnimationActive={false}
              />
            )}

            {activeSeries.pressure && (
              <Line
                yAxisId="left"
                type="monotone"
                dataKey="pressure"
                name="Pressure (kPa)"
                stroke="#475569"
                strokeWidth={2}
                dot={false}
                isAnimationActive={false}
              />
            )}

            {activeSeries.vibration && (
              <Line
                yAxisId="right"
                type="monotone"
                dataKey="vibration"
                name="Vibration (g)"
                stroke="#dc2626"
                strokeWidth={2}
                dot={false}
                isAnimationActive={false}
              />
            )}
          </LineChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
};

