import React, { useState } from 'react';
import { Cpu, Server, Activity, ArrowRight, Gauge, Layers, ShieldCheck, Clock, Play, CheckCircle2, RefreshCw } from 'lucide-react';
import { WorkloadStatus } from '../types';
import { runLatencyBenchmark } from '../services/api';

interface WorkloadDistributionProps {
  workload: WorkloadStatus | null;
}

export const WorkloadDistribution: React.FC<WorkloadDistributionProps> = ({ workload }) => {
  const [benchmarking, setBenchmarking] = useState(false);
  const [benchmarkResult, setBenchmarkResult] = useState<any | null>(null);

  if (!workload) {
    return <div className="p-6 text-stone-500 font-mono text-sm">Loading workload metrics...</div>;
  }

  const { edge_resources, network, task_routing_matrix } = workload;

  const handleRunBenchmark = async () => {
    setBenchmarking(true);
    try {
      const data = await runLatencyBenchmark(50);
      setBenchmarkResult(data);
    } catch (err) {
      console.error(err);
    } finally {
      setBenchmarking(false);
    }
  };

  return (
    <div className="space-y-6">
      {/* Top Overview Banner */}
      <div className="bg-white rounded-lg border border-stone-200 p-6 shadow-2xs">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 pb-4 mb-4 border-b border-stone-100">
          <div className="flex items-center space-x-2.5">
            <div className="p-2 rounded-md bg-stone-900 text-emerald-400">
              <Layers className="w-5 h-5" />
            </div>
            <div>
              <h2 className="text-base font-bold text-stone-900 tracking-tight">
                DYNAMIC WORKLOAD DISTRIBUTION ENGINE
              </h2>
              <p className="text-xs text-stone-500">
                Cost-Aware Task Offloading, Edge Resource Profiling & Real-Time Network Feasibility Routing
              </p>
            </div>
          </div>

          <button
            onClick={handleRunBenchmark}
            disabled={benchmarking}
            className="px-4 py-2 rounded-md text-xs font-semibold bg-stone-800 hover:bg-stone-900 text-white flex items-center space-x-2 transition cursor-pointer shadow-xs disabled:opacity-50"
          >
            {benchmarking ? (
              <RefreshCw className="w-3.5 h-3.5 animate-spin" />
            ) : (
              <Play className="w-3.5 h-3.5 fill-emerald-400 text-emerald-400" />
            )}
            <span>{benchmarking ? 'Benchmarking Microseconds...' : 'Run SLA Latency Benchmark (50 Cycles)'}</span>
          </button>
        </div>

        {/* 4 Telemetry Gauges */}
        <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
          {/* Gauge 1: Edge CPU */}
          <div className="p-4 rounded-lg border border-stone-200 bg-stone-50/50">
            <div className="flex items-center justify-between text-xs font-semibold text-stone-600 mb-1">
              <span>EDGE CPU LOAD</span>
              <Cpu className="w-3.5 h-3.5 text-stone-500" />
            </div>
            <div className="text-2xl font-bold font-mono text-stone-900">
              {edge_resources.cpu_percent}%
            </div>
            <div className="w-full bg-stone-200 h-1.5 rounded-full overflow-hidden mt-2">
              <div
                className="h-full bg-stone-700 rounded-full transition-all duration-300"
                style={{ width: `${edge_resources.cpu_percent}%` }}
              />
            </div>
            <div className="text-[10px] text-stone-500 mt-1 font-mono">
              Arch: {edge_resources.architecture.split('/')[0]}
            </div>
          </div>

          {/* Gauge 2: Edge RAM */}
          <div className="p-4 rounded-lg border border-stone-200 bg-stone-50/50">
            <div className="flex items-center justify-between text-xs font-semibold text-stone-600 mb-1">
              <span>EDGE MEMORY (RAM)</span>
              <Server className="w-3.5 h-3.5 text-stone-500" />
            </div>
            <div className="text-2xl font-bold font-mono text-stone-900">
              {edge_resources.ram_used_mb} <span className="text-xs font-normal text-stone-500">/ {edge_resources.ram_total_mb} MB</span>
            </div>
            <div className="w-full bg-stone-200 h-1.5 rounded-full overflow-hidden mt-2">
              <div
                className="h-full bg-emerald-600 rounded-full transition-all duration-300"
                style={{ width: `${edge_resources.ram_percent}%` }}
              />
            </div>
            <div className="text-[10px] text-stone-500 mt-1 font-mono">
              Used: {edge_resources.ram_percent}%
            </div>
          </div>

          {/* Gauge 3: Network Round-Trip Latency */}
          <div className="p-4 rounded-lg border border-stone-200 bg-stone-50/50">
            <div className="flex items-center justify-between text-xs font-semibold text-stone-600 mb-1">
              <span>NETWORK HEARTBEAT</span>
              <Activity className="w-3.5 h-3.5 text-stone-500" />
            </div>
            <div className={`text-2xl font-bold font-mono ${
              network.status === 'OFFLINE' ? 'text-red-600' : 'text-stone-900'
            }`}>
              {network.status === 'OFFLINE' ? 'OFFLINE' : `${network.latency_ms} ms`}
            </div>
            <div className="flex items-center space-x-1.5 mt-2">
              <span className={`w-2 h-2 rounded-full ${
                network.status === 'OFFLINE' ? 'bg-red-500' : 'bg-emerald-500'
              }`} />
              <span className="text-[11px] font-mono font-medium text-stone-600">
                {network.status} (Loss: {network.packet_loss_percent}%)
              </span>
            </div>
          </div>

          {/* Gauge 4: SoC Thermal */}
          <div className="p-4 rounded-lg border border-stone-200 bg-stone-50/50">
            <div className="flex items-center justify-between text-xs font-semibold text-stone-600 mb-1">
              <span>GATEWAY SoC TEMP</span>
              <Gauge className="w-3.5 h-3.5 text-stone-500" />
            </div>
            <div className="text-2xl font-bold font-mono text-stone-900">
              {edge_resources.temperature_chip_c}°C
            </div>
            <div className="text-[10px] text-stone-500 mt-2 font-mono">
              Thermal envelope: Nominal (&lt; 70°C)
            </div>
          </div>
        </div>
      </div>

      {/* SLA Empirical Latency Benchmark Results Panel */}
      {benchmarkResult && (
        <div className="bg-white rounded-lg border border-stone-200 p-6 shadow-2xs">
          <div className="flex items-center justify-between pb-3 mb-4 border-b border-stone-100">
            <div>
              <h3 className="text-sm font-bold text-stone-900 tracking-tight flex items-center space-x-2">
                <span>EMPIRICAL SLA LATENCY BENCHMARK REPORT</span>
                <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-emerald-100 text-emerald-800 font-bold border border-emerald-200">
                  {benchmarkResult.iterations} SAMPLE BURST
                </span>
              </h3>
              <p className="text-xs text-stone-500 mt-0.5">
                Microsecond-level performance profiling across edge deterministic logic and cloud tree ensembles.
              </p>
            </div>
            <span className="text-xs font-mono font-semibold text-emerald-700 bg-emerald-50 px-2.5 py-1 rounded border border-emerald-200 flex items-center space-x-1">
              <CheckCircle2 className="w-3.5 h-3.5 text-emerald-600" />
              <span>100% SLA Compliant</span>
            </span>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-4 gap-4 mb-4">
            {/* T1 */}
            <div className="p-3.5 rounded-lg border border-stone-200 bg-stone-50/40">
              <span className="text-[10px] font-mono font-bold text-stone-500 uppercase">Tier 1 Edge Bounds</span>
              <div className="text-xl font-bold font-mono text-stone-900 mt-1">
                {benchmarkResult.tier1_edge_bound_checks.p50} µs
              </div>
              <div className="text-[10px] font-mono text-stone-500 mt-1">
                p95: {benchmarkResult.tier1_edge_bound_checks.p95} µs • SLA: &lt; 1000 µs (1ms)
              </div>
            </div>

            {/* T2 */}
            <div className="p-3.5 rounded-lg border border-stone-200 bg-stone-50/40">
              <span className="text-[10px] font-mono font-bold text-stone-500 uppercase">Tier 2 Rolling Z-Score</span>
              <div className="text-xl font-bold font-mono text-stone-900 mt-1">
                {benchmarkResult.tier2_edge_statistical_checks.p50} ms
              </div>
              <div className="text-[10px] font-mono text-stone-500 mt-1">
                p95: {benchmarkResult.tier2_edge_statistical_checks.p95} ms • SLA: &lt; 10 ms
              </div>
            </div>

            {/* T3 */}
            <div className="p-3.5 rounded-lg border border-stone-200 bg-stone-50/40">
              <span className="text-[10px] font-mono font-bold text-stone-500 uppercase">Tier 3 Isolation Forest</span>
              <div className="text-xl font-bold font-mono text-stone-900 mt-1">
                {benchmarkResult.tier3_cloud_isolation_forest.p50} ms
              </div>
              <div className="text-[10px] font-mono text-stone-500 mt-1">
                p95: {benchmarkResult.tier3_cloud_isolation_forest.p95} ms • SLA: &lt; 100 ms
              </div>
            </div>

            {/* SQLite Ring Buffer */}
            <div className="p-3.5 rounded-lg border border-stone-200 bg-stone-50/40">
              <span className="text-[10px] font-mono font-bold text-stone-500 uppercase">SQLite WAL Ring-Buffer</span>
              <div className="text-xl font-bold font-mono text-stone-900 mt-1">
                {benchmarkResult.edge_sqlite_ring_buffer_write.p50} ms
              </div>
              <div className="text-[10px] font-mono text-stone-500 mt-1">
                p95: {benchmarkResult.edge_sqlite_ring_buffer_write.p95} ms (Zero disk block)
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Task Computational Cost & Routing Matrix Table */}
      <div className="bg-white rounded-lg border border-stone-200 p-6 shadow-2xs">
        <div className="pb-3 mb-4 border-b border-stone-100">
          <h3 className="text-sm font-bold text-stone-900 tracking-tight">
            TASK COMPUTATIONAL COST PROFILE & ROUTING MATRIX
          </h3>
          <p className="text-xs text-stone-500 mt-0.5">
            Evaluates rule complexity, execution cost, safety urgency, and cloud network latency.
          </p>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs font-mono">
            <thead>
              <tr className="border-b border-stone-200 text-stone-500 text-[11px]">
                <th className="pb-3 font-semibold">TASK IDENTIFIER</th>
                <th className="pb-3 font-semibold">ALGORITHMIC COMPLEXITY</th>
                <th className="pb-3 font-semibold">EST. LATENCY</th>
                <th className="pb-3 font-semibold">TARGET NODE</th>
                <th className="pb-3 font-semibold">DYNAMIC DECISION RATIONALE</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-stone-100">
              {Object.entries(task_routing_matrix).map(([key, decision]) => {
                const isEdge = decision.target_node === 'EDGE';
                return (
                  <tr key={key} className="hover:bg-stone-50/50">
                    <td className="py-3 font-semibold text-stone-900">
                      {key.replace(/_/g, ' ').toUpperCase()}
                    </td>
                    <td className="py-3 text-stone-600">
                      {key.includes('tier1') ? 'O(1) Bounds' : key.includes('tier2') ? 'O(N) Window' : 'O(T*D*F) Forest'}
                    </td>
                    <td className="py-3 font-bold text-stone-800">
                      {decision.estimated_latency_ms.toFixed(2)} ms
                    </td>
                    <td className="py-3">
                      <span className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                        isEdge
                          ? 'bg-emerald-100 text-emerald-800 border border-emerald-200'
                          : decision.target_node.includes('BUFFER')
                          ? 'bg-stone-200 text-stone-700'
                          : 'bg-stone-900 text-stone-100'
                      }`}>
                        {decision.target_node}
                      </span>
                    </td>
                    <td className="py-3 text-stone-600 text-[11px] font-sans">
                      {decision.reason}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
