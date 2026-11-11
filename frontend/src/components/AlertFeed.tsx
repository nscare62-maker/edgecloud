import React, { useState } from 'react';
import {
  Bell,
  AlertOctagon,
  AlertTriangle,
  BrainCircuit,
  CheckCircle2,
  Filter,
  Download,
  Clock,
  Check,
} from 'lucide-react';
import { AlertLog } from '../types';

interface AlertFeedProps {
  alerts: AlertLog[];
  onAcknowledge: (alertId: number) => void;
}

export const AlertFeed: React.FC<AlertFeedProps> = ({ alerts, onAcknowledge }) => {
  const [selectedTier, setSelectedTier] = useState<number | 'all'>('all');
  const [showAcknowledged, setShowAcknowledged] = useState<boolean>(true);

  const filteredAlerts = alerts.filter((a) => {
    if (selectedTier !== 'all' && a.tier !== selectedTier) return false;
    if (!showAcknowledged && a.acknowledged) return false;
    return true;
  });

  const exportCSV = () => {
    const headers = ['ID', 'Tier', 'Severity', 'Title', 'Timestamp', 'Device', 'Description', 'Acknowledged'];
    const rows = filteredAlerts.map((a) => [
      a.id,
      `Tier ${a.tier}`,
      a.severity,
      `"${a.title.replace(/"/g, '""')}"`,
      new Date(a.timestamp * 1000).toISOString(),
      a.device_id,
      `"${a.description.replace(/"/g, '""')}"`,
      a.acknowledged ? 'YES' : 'NO',
    ]);
    const csvContent = 'data:text/csv;charset=utf-8,' + [headers.join(','), ...rows.map((r) => r.join(','))].join('\n');
    const encodedUri = encodeURI(csvContent);
    const link = document.createElement('a');
    link.setAttribute('href', encodedUri);
    link.setAttribute('download', `industrial_alerts_${Date.now()}.csv`);
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
  };

  const getTierBadge = (tier: number) => {
    switch (tier) {
      case 1:
        return (
          <span className="inline-flex items-center space-x-1 px-2 py-0.5 rounded text-[10px] font-bold bg-red-100 text-red-800 border border-red-200">
            <AlertOctagon className="w-3 h-3 text-red-600" />
            <span>TIER 1 (BOUND)</span>
          </span>
        );
      case 2:
        return (
          <span className="inline-flex items-center space-x-1 px-2 py-0.5 rounded text-[10px] font-bold bg-amber-100 text-amber-900 border border-amber-200">
            <AlertTriangle className="w-3 h-3 text-amber-600" />
            <span>TIER 2 (Z-SCORE)</span>
          </span>
        );
      case 3:
        return (
          <span className="inline-flex items-center space-x-1 px-2 py-0.5 rounded text-[10px] font-bold bg-stone-100 text-stone-900 border border-stone-300">
            <BrainCircuit className="w-3 h-3 text-stone-700" />
            <span>TIER 3 (CLOUD ML)</span>
          </span>
        );
      default:
        return null;
    }
  };

  return (
    <div className="bg-white rounded-lg border border-stone-200 p-6 shadow-2xs">
      {/* Feed Header & Filters */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 pb-4 mb-4 border-b border-stone-100">
        <div>
          <h2 className="text-base font-bold text-stone-900 tracking-tight flex items-center space-x-2">
            <span>LIVE INDUSTRIAL ALERT FEED & INCIDENT LOG</span>
            <span className="text-xs font-mono font-normal px-2 py-0.5 rounded bg-stone-100 text-stone-600 border border-stone-200">
              {filteredAlerts.length} Events
            </span>
          </h2>
          <p className="text-xs text-stone-500 mt-0.5">
            Real-time multi-tiered incident records with microsecond timestamps and actuator correlation.
          </p>
        </div>

        {/* Filter Controls */}
        <div className="flex flex-wrap items-center gap-2 text-xs font-mono">
          <div className="flex items-center space-x-1 bg-stone-100 p-1 rounded-md border border-stone-200">
            <button
              onClick={() => setSelectedTier('all')}
              className={`px-2.5 py-1 rounded text-[11px] font-semibold transition cursor-pointer ${
                selectedTier === 'all' ? 'bg-white text-stone-900 shadow-2xs' : 'text-stone-500'
              }`}
            >
              All Tiers
            </button>
            <button
              onClick={() => setSelectedTier(1)}
              className={`px-2.5 py-1 rounded text-[11px] font-semibold transition cursor-pointer ${
                selectedTier === 1 ? 'bg-red-600 text-white shadow-2xs' : 'text-red-700'
              }`}
            >
              Tier 1
            </button>
            <button
              onClick={() => setSelectedTier(2)}
              className={`px-2.5 py-1 rounded text-[11px] font-semibold transition cursor-pointer ${
                selectedTier === 2 ? 'bg-amber-600 text-white shadow-2xs' : 'text-amber-800'
              }`}
            >
              Tier 2
            </button>
            <button
              onClick={() => setSelectedTier(3)}
              className={`px-2.5 py-1 rounded text-[11px] font-semibold transition cursor-pointer ${
                selectedTier === 3 ? 'bg-stone-800 text-white shadow-2xs' : 'text-stone-700'
              }`}
            >
              Tier 3 ML
            </button>
          </div>

          <button
            onClick={exportCSV}
            className="px-3 py-1.5 rounded bg-white hover:bg-stone-50 border border-stone-200 text-stone-700 flex items-center space-x-1.5 transition cursor-pointer"
          >
            <Download className="w-3.5 h-3.5" />
            <span>Export CSV</span>
          </button>
        </div>
      </div>

      {/* Alert Feed List */}
      <div className="space-y-2.5 max-h-[500px] overflow-y-auto pr-1">
        {filteredAlerts.length === 0 ? (
          <div className="p-8 text-center text-stone-400 font-mono text-xs border border-dashed border-stone-200 rounded-lg">
            No incidents matching current criteria. All monitored tiers operating nominally.
          </div>
        ) : (
          filteredAlerts.map((alert) => (
            <div
              key={alert.id}
              className={`p-3.5 rounded-lg border transition-all flex flex-col md:flex-row md:items-center justify-between gap-3 ${
                alert.acknowledged
                  ? 'bg-stone-50/60 border-stone-200 opacity-75'
                  : alert.tier === 1
                  ? 'bg-red-50/40 border-red-200'
                  : alert.tier === 2
                  ? 'bg-amber-50/40 border-amber-200'
                  : 'bg-stone-50/40 border-stone-300'
              }`}
            >
              <div className="space-y-1">
                <div className="flex items-center space-x-2">
                  {getTierBadge(alert.tier)}
                  <span className="text-xs font-bold text-stone-900 font-mono">
                    {alert.title}
                  </span>
                  <span className="text-[11px] text-stone-400 font-mono flex items-center space-x-1">
                    <Clock className="w-3 h-3" />
                    <span>{new Date(alert.timestamp * 1000).toLocaleTimeString()}</span>
                  </span>
                </div>
                <p className="text-xs text-stone-600 font-mono leading-relaxed">
                  {alert.description}
                </p>
                {alert.actuators_triggered && alert.actuators_triggered.length > 0 && (
                  <div className="text-[10px] font-mono text-red-700 font-semibold flex items-center space-x-1">
                    <span>Actuator tripped:</span>
                    <span>{alert.actuators_triggered.join(', ')}</span>
                  </div>
                )}
              </div>

              {/* Action Button */}
              <div className="shrink-0 flex items-center space-x-2">
                {alert.acknowledged ? (
                  <span className="flex items-center space-x-1 text-[11px] font-mono text-emerald-700 font-medium bg-emerald-50 px-2 py-1 rounded border border-emerald-200">
                    <Check className="w-3 h-3 text-emerald-600" />
                    <span>Acknowledged</span>
                  </span>
                ) : (
                  <button
                    onClick={() => onAcknowledge(alert.id)}
                    className="px-2.5 py-1 rounded text-xs font-semibold bg-stone-800 hover:bg-stone-900 text-white transition cursor-pointer shadow-2xs"
                  >
                    Acknowledge
                  </button>
                )}
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  );
};

