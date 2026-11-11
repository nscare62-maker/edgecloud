import React, { useState, useRef } from 'react';
import {
  Upload,
  FileSpreadsheet,
  AlertOctagon,
  AlertTriangle,
  BrainCircuit,
  CheckCircle2,
  Download,
  Filter,
  RefreshCw,
  Sparkles,
  FileText,
  Search,
} from 'lucide-react';
import { uploadDatasetFile, analyzeDatasetText, fetchSampleCSV } from '../services/api';

export const DatasetAnalyzer: React.FC = () => {
  const [analyzing, setAnalyzing] = useState(false);
  const [result, setResult] = useState<any | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [filterTier, setFilterTier] = useState<string>('all');
  const [searchQuery, setSearchQuery] = useState<string>('');
  const fileInputRef = useRef<HTMLInputElement>(null);

  const handleFileUpload = async (file: File) => {
    setAnalyzing(true);
    setErrorMsg(null);
    try {
      const data = await uploadDatasetFile(file);
      if (data.status === 'error') {
        setErrorMsg(data.message || 'Dataset processing error');
      } else {
        setResult(data);
      }
    } catch (err: any) {
      setErrorMsg(err.message || 'Failed to analyze uploaded file.');
    } finally {
      setAnalyzing(false);
    }
  };

  const handleLoadSample = async () => {
    setAnalyzing(true);
    setErrorMsg(null);
    try {
      const csvContent = await fetchSampleCSV();
      const data = await analyzeDatasetText(csvContent);
      setResult(data);
    } catch (err: any) {
      setErrorMsg(err.message || 'Failed to load sample dataset.');
    } finally {
      setAnalyzing(false);
    }
  };

  const onDrop = (e: React.DragEvent) => {
    e.preventDefault();
    if (e.dataTransfer.files && e.dataTransfer.files.length > 0) {
      handleFileUpload(e.dataTransfer.files[0]);
    }
  };

  const downloadAnnotatedCSV = () => {
    if (!result || !result.analyzed_rows) return;
    const headers = [
      'Row',
      'Timestamp',
      'Temperature_C',
      'Humidity_Pct',
      'Pressure_kPa',
      'Vibration_g',
      'Is_Anomaly',
      'Classification_Tier',
      'Anomaly_Score',
      'Failure_Reason',
    ];
    const rows = result.analyzed_rows.map((r: any) => [
      r.row_index,
      r.timestamp,
      r.temperature,
      r.humidity,
      r.pressure,
      r.vibration,
      r.is_anomaly ? 'TRUE' : 'FALSE',
      `"${r.primary_tier}"`,
      r.anomaly_score,
      `"${r.reason.replace(/"/g, '""')}"`,
    ]);
    const csvContent = 'data:text/csv;charset=utf-8,' + [headers.join(','), ...rows.map((e: any[]) => e.join(','))].join('\n');
    const encodedUri = encodeURI(csvContent);
    const link = document.createElement('a');
    link.setAttribute('href', encodedUri);
    link.setAttribute('download', `classified_dataset_export_${Date.now()}.csv`);
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
  };

  const filteredRows = (result?.analyzed_rows || []).filter((r: any) => {
    if (filterTier === 'anomalies_only' && !r.is_anomaly) return false;
    if (filterTier === 'tier1' && !r.tier1_triggered) return false;
    if (filterTier === 'tier2' && !r.tier2_triggered) return false;
    if (filterTier === 'tier3' && !r.tier3_triggered) return false;
    if (filterTier === 'nominal' && r.is_anomaly) return false;

    if (searchQuery) {
      const q = searchQuery.toLowerCase();
      return (
        r.primary_tier.toLowerCase().includes(q) ||
        r.reason.toLowerCase().includes(q) ||
        r.row_index.toString().includes(q)
      );
    }
    return true;
  });

  return (
    <div className="space-y-6">
      {/* Upload Zone & Overview Banner */}
      <div className="bg-white rounded-lg border border-stone-200 p-6 shadow-2xs">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 pb-4 mb-4 border-b border-stone-100">
          <div className="flex items-center space-x-2.5">
            <div className="p-2 rounded-md bg-stone-900 text-emerald-400">
              <FileSpreadsheet className="w-5 h-5" />
            </div>
            <div>
              <h2 className="text-base font-bold text-stone-900 tracking-tight">
                DATASET INGESTION & PIPELINE BATCH ANALYZER
              </h2>
              <p className="text-xs text-stone-500">
                Upload historical sensor records (CSV / JSON) to batch-evaluate Tier 1 bounds, Tier 2 rolling Z-Scores, and Tier 3 Isolation Forest ML.
              </p>
            </div>
          </div>

          <button
            onClick={handleLoadSample}
            disabled={analyzing}
            className="px-4 py-2 rounded-md text-xs font-semibold bg-stone-800 hover:bg-stone-900 text-white flex items-center space-x-2 transition cursor-pointer shadow-xs disabled:opacity-50"
          >
            <Sparkles className="w-3.5 h-3.5 text-amber-400" />
            <span>Load Pre-Built Industrial Sample Dataset</span>
          </button>
        </div>

        {errorMsg && (
          <div className="mb-4 p-3 rounded bg-red-50 border border-red-200 text-red-800 text-xs font-mono">
            {errorMsg}
          </div>
        )}

        {/* Drag and Drop Box */}
        <div
          onDragOver={(e) => e.preventDefault()}
          onDrop={onDrop}
          onClick={() => fileInputRef.current?.click()}
          className="border-2 border-dashed border-stone-300 hover:border-stone-500 rounded-lg p-8 text-center bg-stone-50/60 hover:bg-stone-50 transition cursor-pointer"
        >
          <input
            type="file"
            ref={fileInputRef}
            onChange={(e) => {
              if (e.target.files && e.target.files[0]) {
                handleFileUpload(e.target.files[0]);
              }
            }}
            accept=".csv,.json,.txt"
            className="hidden"
          />
          <div className="w-12 h-12 rounded-full bg-stone-200 text-stone-700 flex items-center justify-center mx-auto mb-3">
            <Upload className="w-6 h-6" />
          </div>
          <h3 className="text-sm font-bold text-stone-800 mb-1">
            Drag & Drop CSV / JSON File Here, or Click to Browse
          </h3>
          <p className="text-xs text-stone-500 max-w-md mx-auto">
            Supports columns: <code className="text-stone-700 font-mono">temperature, humidity, pressure, vibration</code> (case-insensitive with auto-mapping).
          </p>
        </div>
      </div>

      {analyzing && (
        <div className="p-8 bg-white rounded-lg border border-stone-200 text-center shadow-2xs">
          <RefreshCw className="w-6 h-6 text-emerald-600 animate-spin mx-auto mb-2" />
          <h4 className="text-sm font-bold text-stone-800">Processing Dataset Through 3-Tier Pipeline...</h4>
          <p className="text-xs text-stone-500 mt-1">Executing Tier 1 limits, Tier 2 rolling window Z-scores, and Tier 3 Isolation Forest ML inference.</p>
        </div>
      )}

      {/* Analysis Results Display */}
      {result && result.status === 'success' && (
        <div className="space-y-6">
          {/* Executive Metrics Cards */}
          <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3">
            <div className="p-3.5 rounded-lg border border-stone-200 bg-white shadow-2xs">
              <span className="text-[10px] font-mono text-stone-500 uppercase">Total Records</span>
              <div className="text-xl font-bold font-mono text-stone-900 mt-1">
                {result.summary.total_rows}
              </div>
            </div>

            <div className="p-3.5 rounded-lg border border-stone-200 bg-white shadow-2xs">
              <span className="text-[10px] font-mono text-stone-500 uppercase">Anomaly Rate</span>
              <div className={`text-xl font-bold font-mono mt-1 ${
                result.summary.anomaly_rate_percent > 0 ? 'text-amber-700' : 'text-emerald-700'
              }`}>
                {result.summary.anomaly_rate_percent}%
              </div>
            </div>

            <div className="p-3.5 rounded-lg border border-red-200 bg-red-50/40 shadow-2xs">
              <span className="text-[10px] font-mono text-red-700 font-semibold uppercase">Tier 1 Breaches</span>
              <div className="text-xl font-bold font-mono text-red-800 mt-1">
                {result.summary.tier1_count}
              </div>
            </div>

            <div className="p-3.5 rounded-lg border border-amber-200 bg-amber-50/40 shadow-2xs">
              <span className="text-[10px] font-mono text-amber-800 font-semibold uppercase">Tier 2 Spikes</span>
              <div className="text-xl font-bold font-mono text-amber-900 mt-1">
                {result.summary.tier2_count}
              </div>
            </div>

            <div className="p-3.5 rounded-lg border border-stone-300 bg-stone-100 shadow-2xs">
              <span className="text-[10px] font-mono text-stone-700 font-semibold uppercase">Tier 3 ML Flags</span>
              <div className="text-xl font-bold font-mono text-stone-900 mt-1">
                {result.summary.tier3_count}
              </div>
            </div>

            <div className="p-3.5 rounded-lg border border-emerald-200 bg-emerald-50/40 shadow-2xs">
              <span className="text-[10px] font-mono text-emerald-700 font-semibold uppercase">Nominal Rows</span>
              <div className="text-xl font-bold font-mono text-emerald-800 mt-1">
                {result.summary.nominal_count}
              </div>
            </div>
          </div>

          {/* Sensor Statistical Summary Table */}
          <div className="bg-white rounded-lg border border-stone-200 p-5 shadow-2xs">
            <h3 className="text-xs font-bold text-stone-900 uppercase tracking-wider font-mono mb-3">
              Dataset Statistical Distribution & Dispersion
            </h3>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs font-mono">
                <thead>
                  <tr className="border-b border-stone-200 text-stone-500 text-[11px]">
                    <th className="pb-2 font-semibold">SENSOR METRIC</th>
                    <th className="pb-2 font-semibold">MINIMUM</th>
                    <th className="pb-2 font-semibold">MAXIMUM</th>
                    <th className="pb-2 font-semibold">MEAN (μ)</th>
                    <th className="pb-2 font-semibold">STANDARD DEV (σ)</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-stone-100">
                  {Object.entries(result.sensor_distributions || {}).map(([metric, stats]: [string, any]) => (
                    <tr key={metric} className="hover:bg-stone-50/50">
                      <td className="py-2.5 font-bold text-stone-900 uppercase">
                        {metric} {metric === 'temperature' ? '(°C)' : metric === 'humidity' ? '(%)' : metric === 'pressure' ? '(kPa)' : '(g)'}
                      </td>
                      <td className="py-2.5 text-stone-700">{stats.min}</td>
                      <td className="py-2.5 text-stone-700">{stats.max}</td>
                      <td className="py-2.5 text-stone-900 font-semibold">{stats.mean}</td>
                      <td className="py-2.5 text-stone-600">±{stats.std}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          {/* Detailed Analyzed Records Table */}
          <div className="bg-white rounded-lg border border-stone-200 p-5 shadow-2xs">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 pb-3 mb-4 border-b border-stone-100">
              <div className="flex items-center space-x-2">
                <h3 className="text-sm font-bold text-stone-900 tracking-tight">
                  CLASSIFIED TELEMETRY SAMPLES ({filteredRows.length} Records Shown)
                </h3>
              </div>

              {/* Controls: Search, Filter & CSV Export */}
              <div className="flex flex-wrap items-center gap-2 text-xs font-mono">
                {/* Search */}
                <div className="relative">
                  <Search className="w-3.5 h-3.5 text-stone-400 absolute left-2.5 top-2" />
                  <input
                    type="text"
                    placeholder="Search tier or reason..."
                    value={searchQuery}
                    onChange={(e) => setSearchQuery(e.target.value)}
                    className="pl-8 pr-3 py-1 rounded border border-stone-200 bg-stone-50 text-xs focus:outline-none focus:border-stone-400"
                  />
                </div>

                {/* Filter */}
                <select
                  value={filterTier}
                  onChange={(e) => setFilterTier(e.target.value)}
                  className="px-2.5 py-1 rounded border border-stone-200 bg-stone-50 text-xs text-stone-700 focus:outline-none cursor-pointer"
                >
                  <option value="all">All Records</option>
                  <option value="anomalies_only">Anomalies Only</option>
                  <option value="tier1">Tier 1 Breaches</option>
                  <option value="tier2">Tier 2 Spikes</option>
                  <option value="tier3">Tier 3 ML Flags</option>
                  <option value="nominal">Nominal Rows</option>
                </select>

                <button
                  onClick={downloadAnnotatedCSV}
                  className="px-3 py-1 rounded bg-stone-900 hover:bg-black text-white font-sans font-semibold text-xs flex items-center space-x-1.5 transition cursor-pointer"
                >
                  <Download className="w-3.5 h-3.5" />
                  <span>Download Classified CSV</span>
                </button>
              </div>
            </div>

            {/* Table */}
            <div className="overflow-x-auto max-h-96 overflow-y-auto">
              <table className="w-full text-left text-xs font-mono">
                <thead>
                  <tr className="border-b border-stone-200 text-stone-500 text-[11px] sticky top-0 bg-white z-10">
                    <th className="pb-2 font-semibold">#</th>
                    <th className="pb-2 font-semibold">TEMP</th>
                    <th className="pb-2 font-semibold">HUM</th>
                    <th className="pb-2 font-semibold">PRESS</th>
                    <th className="pb-2 font-semibold">VIB</th>
                    <th className="pb-2 font-semibold">CLASSIFICATION TIER</th>
                    <th className="pb-2 font-semibold">ML SCORE</th>
                    <th className="pb-2 font-semibold">EVALUATION RATIONALE</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-stone-100">
                  {filteredRows.map((r: any) => (
                    <tr
                      key={r.row_index}
                      className={`hover:bg-stone-50/70 ${
                        r.tier1_triggered
                          ? 'bg-red-50/40'
                          : r.tier2_triggered
                          ? 'bg-amber-50/40'
                          : r.tier3_triggered
                          ? 'bg-stone-100/60'
                          : ''
                      }`}
                    >
                      <td className="py-2 font-bold text-stone-500">{r.row_index}</td>
                      <td className="py-2 text-stone-800">{r.temperature}°C</td>
                      <td className="py-2 text-stone-800">{r.humidity}%</td>
                      <td className="py-2 text-stone-800">{r.pressure} kPa</td>
                      <td className="py-2 text-stone-800">{r.vibration} g</td>
                      <td className="py-2">
                        <span
                          className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                            r.tier1_triggered
                              ? 'bg-red-600 text-white'
                              : r.tier2_triggered
                              ? 'bg-amber-600 text-white'
                              : r.tier3_triggered
                              ? 'bg-stone-800 text-white'
                              : 'bg-emerald-100 text-emerald-800'
                          }`}
                        >
                          {r.primary_tier}
                        </span>
                      </td>
                      <td className="py-2 font-semibold text-stone-700">
                        {(r.anomaly_score * 100).toFixed(0)}%
                      </td>
                      <td className="py-2 text-stone-600 text-[11px] font-sans truncate max-w-xs">
                        {r.reason}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

