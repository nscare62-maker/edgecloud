export interface TelemetryData {
  id?: number;
  device_id: string;
  timestamp: number;
  tick?: number;
  temperature: number;
  humidity: number;
  pressure: number;
  vibration: number;
  tier1_triggered?: boolean | number;
  tier2_triggered?: boolean | number;
  tier3_triggered?: boolean | number;
  anomaly_score?: number;
  is_anomaly?: boolean | number;
  source?: string;
}

export interface Tier1Result {
  tier: number;
  name: string;
  triggered: boolean;
  severity: string;
  violations: string[];
  execution_ms: number;
}

export interface Tier2Result {
  tier: number;
  name: string;
  triggered: boolean;
  severity: string;
  violations: string[];
  metrics: Record<string, {
    value: number;
    mean: number;
    std: number;
    z_score: number;
    iqr_lower: number;
    iqr_upper: number;
  }>;
  execution_ms: number;
}

export interface Tier3Result {
  tier: number;
  name: string;
  triggered: boolean;
  anomaly_score: number;
  raw_decision_score?: number;
  model_version?: string;
  reason?: string | null;
  execution_ms?: number;
}

export interface ActuatorItem {
  active: boolean;
  name: string;
  triggered_by: string | null;
  last_activated: number | null;
  type: string;
}

export interface EdgeStatus {
  device_id: string;
  network_status: string;
  simulated_offline: boolean;
  pending_sync_count: number;
  total_buffer_count: number;
  sync_in_progress: boolean;
  last_sync_stats: {
    last_synced_at: number | null;
    total_synced_records: number;
    last_batch_size: number;
    status: string;
  };
  actuators: {
    actuators: Record<string, ActuatorItem>;
    recent_actions: Array<{
      timestamp: number;
      actuator: string;
      event: string;
      reason: string;
    }>;
  };
  workload: WorkloadStatus;
}

export interface WorkloadStatus {
  edge_resources: {
    cpu_percent: number;
    ram_used_mb: number;
    ram_total_mb: number;
    ram_percent: number;
    architecture: string;
    temperature_chip_c: number;
  };
  network: {
    status: string;
    latency_ms: number;
    packet_loss_percent: number;
    heartbeat_age_sec: number;
  };
  task_routing_matrix: Record<string, {
    task: string;
    target_node: string;
    reason: string;
    estimated_latency_ms: number;
    network_status: string;
  }>;
}

export interface AlertLog {
  id: number;
  tier: number;
  severity: 'CRITICAL' | 'WARNING' | 'ANALYTIC' | string;
  title: string;
  description: string;
  timestamp: number;
  device_id: string;
  sensor_values?: Record<string, any>;
  actuators_triggered?: string[];
  acknowledged: boolean;
  acknowledged_at?: number | null;
}

export interface TelemetryPacket {
  type: string;
  device_id: string;
  timestamp: number;
  tick: number;
  telemetry: {
    temperature: number;
    humidity: number;
    pressure: number;
    vibration: number;
  };
  tier1: Tier1Result;
  tier2: Tier2Result;
  tier3: Tier3Result;
  actuators_triggered: string[];
  edge_network_state: string;
  buffered_pending_count: number;
  sync_status: string;
  is_backfilled?: boolean;
  active_anomaly_mode?: string;
  anomaly_remaining_ticks?: number;
}

