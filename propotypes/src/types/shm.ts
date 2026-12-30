export type TabId = 'bridge' | 'wtg3' | 'alerts' | 'config' | 'parity';

export type AlarmStatus = 'GREEN' | 'YELLOW' | 'RED';

export type BridgeScenario =
  | 'TRANS_BASE_TO_D3_CUT'
  | 'BASE_HEAVY'
  | 'D1_T20'
  | 'D2_T45';

export type Wtg3Segment =
  | 'holdout_then_shock'
  | 'test_normal_holdout'
  | 'field_install_shock'
  | 'field_parked';

export type TransportMode = 'local' | 'mqtt';

export interface BridgeLogEntry {
  id: string;
  timeStr: string;
  status: AlarmStatus;
  desc: string;
}

export interface IncidentRecord {
  id: string;
  time: string;
  range: '24h' | '7d' | '30d';
  source: 'BRIDGE' | 'WTG3';
  sourceLabel: string;
  status: Exclude<AlarmStatus, 'GREEN'>;
  channel: string;
  score: string;
  title: string;
  freq: string;
  km: string;
  pca: string;
  series: number[];
  labels: string[];
  desc: string;
  note: string;
}

export interface ModelConfig {
  artifact: 'bridge_60' | 'wtg3_dyn17';
  nu: number;
  gamma: 'scale' | 'auto' | '0.05';
  tau: number;
  pcaVar: number;
  pcaQuantile: 'p99' | 'p95';
  pcaLogDefault: boolean;
  k: number;
  m: number;
  autoReset: boolean;
}

export interface ParityTestItem {
  name: string;
  status: 'PASS' | 'RUN';
  time: string;
  desc: string;
}
