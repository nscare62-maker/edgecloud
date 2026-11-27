import type { TelemetryData, AlertLog, EdgeStatus, WorkloadStatus } from '../types';

const API_BASE = '/api';

export interface AuthStatus {
  auth_enabled: boolean;
  authenticated: boolean;
}

export async function fetchAuthStatus(): Promise<AuthStatus> {
  const res = await fetch(`${API_BASE}/auth/status`, { credentials: 'same-origin' });
  if (!res.ok) throw new Error('Failed to fetch auth status');
  return res.json();
}

export async function createAuthSession(apiKey: string): Promise<void> {
  const res = await fetch(`${API_BASE}/auth/session`, {
    method: 'POST',
    credentials: 'same-origin',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ api_key: apiKey }),
  });
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new Error(body.detail || 'Invalid API key');
  }
}

export async function logoutAuthSession(): Promise<void> {
  await fetch(`${API_BASE}/auth/logout`, {
    method: 'POST',
    credentials: 'same-origin',
  });
}

export async function fetchRecentTelemetry(limit = 60): Promise<TelemetryData[]> {
  const res = await fetch(`${API_BASE}/telemetry/recent?limit=${limit}`);
  if (!res.ok) throw new Error('Failed to fetch recent telemetry');
  return res.json();
}

export async function fetchAlerts(limit = 50, acknowledged?: boolean): Promise<AlertLog[]> {
  const url = acknowledged !== undefined 
    ? `${API_BASE}/alerts?limit=${limit}&acknowledged=${acknowledged}`
    : `${API_BASE}/alerts?limit=${limit}`;
  const res = await fetch(url);
  if (!res.ok) throw new Error('Failed to fetch alerts');
  return res.json();
}

export async function acknowledgeAlert(alertId: number): Promise<void> {
  const res = await fetch(`${API_BASE}/alerts/${alertId}/acknowledge`, {
    method: 'POST',
  });
  if (!res.ok) throw new Error('Failed to acknowledge alert');
}

export async function injectAnomaly(anomalyType: string, durationSeconds = 10.0): Promise<any> {
  const res = await fetch(`${API_BASE}/simulator/anomaly`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ anomaly_type: anomalyType, duration_seconds: durationSeconds }),
  });
  if (!res.ok) throw new Error('Failed to inject anomaly');
  return res.json();
}

export async function clearAnomaly(): Promise<any> {
  const res = await fetch(`${API_BASE}/simulator/clear`, { method: 'POST' });
  if (!res.ok) throw new Error('Failed to clear anomaly');
  return res.json();
}

export async function toggleEdgeNetwork(forceOffline?: boolean): Promise<any> {
  const res = await fetch(`${API_BASE}/edge/network-toggle`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ force_offline: forceOffline }),
  });
  if (!res.ok) throw new Error('Failed to toggle edge network');
  return res.json();
}

export async function triggerEdgeSync(): Promise<any> {
  const res = await fetch(`${API_BASE}/edge/trigger-sync`, { method: 'POST' });
  if (!res.ok) throw new Error('Failed to trigger edge sync');
  return res.json();
}

export async function resetEmergencyShutoff(): Promise<any> {
  const res = await fetch(`${API_BASE}/actuators/reset`, { method: 'POST' });
  if (!res.ok) throw new Error('Failed to reset emergency shutoff');
  return res.json();
}

export async function fetchEdgeStatus(): Promise<EdgeStatus> {
  const res = await fetch(`${API_BASE}/edge/status`);
  if (!res.ok) throw new Error('Failed to fetch edge status');
  return res.json();
}

export async function fetchWorkloadStatus(): Promise<WorkloadStatus> {
  const res = await fetch(`${API_BASE}/workload/status`);
  if (!res.ok) throw new Error('Failed to fetch workload status');
  return res.json();
}

export async function retrainMLModel(): Promise<any> {
  const res = await fetch(`${API_BASE}/ml/retrain`, { method: 'POST' });
  if (!res.ok) throw new Error('Failed to retrain ML model');
  return res.json();
}

export async function sendDirectHardwareSample(sample: {
  temperature: number;
  humidity: number;
  pressure: number;
  vibration: number;
  device_id?: string;
}): Promise<any> {
  const res = await fetch(`${API_BASE}/telemetry`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(sample),
  });
  if (!res.ok) throw new Error('Failed to send hardware sample');
  return res.json();
}

export async function runLatencyBenchmark(iterations = 50): Promise<any> {
  const res = await fetch(`${API_BASE}/benchmark/run?iterations=${iterations}`, {
    method: 'POST',
  });
  if (!res.ok) throw new Error('Failed to run latency benchmark');
  return res.json();
}

export async function uploadDatasetFile(file: File): Promise<any> {
  const formData = new FormData();
  formData.append('file', file);
  const res = await fetch(`${API_BASE}/dataset/upload`, {
    method: 'POST',
    body: formData,
  });
  if (!res.ok) throw new Error('Failed to upload and analyze dataset');
  return res.json();
}

export async function analyzeDatasetText(csvText: string): Promise<any> {
  const res = await fetch(`${API_BASE}/dataset/analyze-text`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ csv_text: csvText }),
  });
  if (!res.ok) throw new Error('Failed to analyze dataset text');
  return res.json();
}

export async function fetchSampleCSV(): Promise<string> {
  const res = await fetch(`${API_BASE}/dataset/sample-csv`);
  if (!res.ok) throw new Error('Failed to fetch sample CSV');
  return res.text();
}
