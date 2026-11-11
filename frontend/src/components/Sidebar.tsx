import React from 'react';
import {
  Activity,
  LineChart,
  HardDrive,
  BrainCircuit,
  Sliders,
  Cpu,
  Radio,
  Bell,
  CheckCircle2,
  AlertTriangle,
  RotateCcw,
  Zap,
  FileSpreadsheet,
} from 'lucide-react';

interface SidebarProps {
  currentTab: string;
  onTabChange: (tab: string) => void;
  unacknowledgedAlertsCount: number;
  isEdgeOffline: boolean;
  onToggleNetwork: () => void;
}

export const Sidebar: React.FC<SidebarProps> = ({
  currentTab,
  onTabChange,
  unacknowledgedAlertsCount,
  isEdgeOffline,
  onToggleNetwork,
}) => {
  const menuItems = [
    { id: 'dashboard', label: 'Live Telemetry', icon: Activity },
    { id: 'twin', label: 'Equipment Digital Twin', icon: Zap },
    { id: 'dataset', label: 'Dataset ML Analyzer', icon: FileSpreadsheet },
    { id: 'charts', label: 'Multi-Axis Charts', icon: LineChart },
    { id: 'edge', label: 'Edge Gateway & Buffer', icon: HardDrive },
    { id: 'ml', label: 'Tier 3 ML (Isolation Forest)', icon: BrainCircuit },
    { id: 'workload', label: 'Workload Distribution', icon: Cpu },
    { id: 'simulator', label: 'Anomaly Injection', icon: Sliders },
    { id: 'esp32', label: 'ESP32 Hardware Stream', icon: Radio },
    { id: 'alerts', label: 'Alert History Feed', icon: Bell, badge: unacknowledgedAlertsCount },
  ];

  return (
    <aside className="w-64 bg-stone-900 border-r border-stone-800 flex flex-col justify-between shrink-0 select-none">
      {/* Brand Header */}
      <div>
        <div className="p-5 border-b border-stone-800 flex items-center space-x-3">
          <div className="w-8 h-8 rounded bg-stone-800 border border-stone-700 flex items-center justify-center text-emerald-400">
            <Zap className="w-4 h-4 fill-emerald-400 text-emerald-400" />
          </div>
          <div>
            <div className="text-stone-100 font-bold text-sm tracking-wider uppercase font-mono">
              VORTEX EDGE
            </div>
            <div className="text-[11px] text-stone-400 font-medium">
              Industrial ML Telemetry
            </div>
          </div>
        </div>

        {/* Navigation Tabs */}
        <nav className="p-3 space-y-1">
          {menuItems.map((item) => {
            const Icon = item.icon;
            const isActive = currentTab === item.id;
            return (
              <button
                key={item.id}
                onClick={() => onTabChange(item.id)}
                className={`w-full flex items-center justify-between px-3 py-2.5 rounded-md text-xs font-medium transition cursor-pointer ${
                  isActive
                    ? 'bg-stone-800 text-white font-semibold shadow-xs border-l-2 border-emerald-500 pl-2.5'
                    : 'text-stone-400 hover:text-stone-200 hover:bg-stone-850'
                }`}
              >
                <div className="flex items-center space-x-2.5">
                  <Icon className={`w-4 h-4 ${isActive ? 'text-emerald-400' : 'text-stone-400'}`} />
                  <span>{item.label}</span>
                </div>
                {item.badge !== undefined && item.badge > 0 && (
                  <span className="px-1.5 py-0.5 text-[10px] font-bold rounded-full bg-red-600 text-white">
                    {item.badge}
                  </span>
                )}
              </button>
            );
          })}
        </nav>
      </div>

      {/* Edge Quick Control Card at Bottom of Sidebar */}
      <div className="p-4 border-t border-stone-800 bg-stone-950/60">
        <div className="text-[11px] font-mono uppercase tracking-wider text-stone-400 mb-2 flex items-center justify-between">
          <span>EDGE NETWORK LINK</span>
          <span className={`w-2 h-2 rounded-full ${isEdgeOffline ? 'bg-red-500' : 'bg-emerald-400 radar-live'}`} />
        </div>

        <div className="p-2.5 rounded bg-stone-900 border border-stone-800 mb-3 text-xs">
          <div className="flex items-center justify-between mb-1">
            <span className="text-stone-400">Status:</span>
            <span className={`font-mono font-bold ${isEdgeOffline ? 'text-red-400' : 'text-emerald-400'}`}>
              {isEdgeOffline ? 'DISCONNECTED' : 'ONLINE'}
            </span>
          </div>
          <div className="flex items-center justify-between text-[11px] text-stone-500">
            <span>Local Buffer:</span>
            <span>SQLite WAL (Ring)</span>
          </div>
        </div>

        <button
          onClick={onToggleNetwork}
          className={`w-full py-2 px-3 rounded text-xs font-medium flex items-center justify-center space-x-2 transition cursor-pointer ${
            isEdgeOffline
              ? 'bg-emerald-600 hover:bg-emerald-500 text-white'
              : 'bg-stone-800 hover:bg-stone-700 text-stone-300 border border-stone-700'
          }`}
        >
          {isEdgeOffline ? (
            <>
              <RotateCcw className="w-3.5 h-3.5" />
              <span>Restore Cloud Link</span>
            </>
          ) : (
            <>
              <AlertTriangle className="w-3.5 h-3.5 text-amber-400" />
              <span>Simulate Network Drop</span>
            </>
          )}
        </button>
      </div>
    </aside>
  );
};

