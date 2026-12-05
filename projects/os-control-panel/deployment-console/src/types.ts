export type CheckState = "PASS" | "FAIL" | "NOT_APPLICABLE";
export type StepState = "complete" | "failed" | "pending" | "active";

export interface ReadinessCheck {
  label: string;
  status: CheckState;
  detail: string;
}

export interface TimelineStep {
  label: string;
  state: StepState;
  detail: string;
  time: string;
}

export interface HistoryItem {
  version: string;
  status: string;
  deployedAt: string;
  deployedBy: string;
  notes: string;
  healthy: boolean;
}

export interface ConsoleState {
  projectId: string;
  applicationName: string;
  environment: string;
  health: "Healthy" | "Unhealthy" | "Unknown";
  route: string;
  liveVersion: string;
  failedCandidateVersion: string;
  previousVersion: string;
  lastKnownGood: string;
  rollbackAvailable: boolean;
  lastDeployed: string;
  deployedBy: string;
  readiness: ReadinessCheck[];
  timeline: TimelineStep[];
  history: HistoryItem[];
  failure: { title: string; summary: string; detail: string } | null;
  logs: Record<string, string[]>;
  migrationRisk: boolean;
}

export type GraphNodeState = "pending" | "ready" | "running" | "waiting" | "waiting_approval" | "blocked" | "failed" | "completed" | "cancelled";

export interface ExecutionGraphNode {
  node_id: string;
  title: string;
  kind: "read_only" | "mutation" | "approval" | "terminal";
  dependencies: string[];
  risk: "low" | "medium" | "high";
  state: GraphNodeState;
  executor: string;
  reason: string;
  checkpoint_id: string;
  duration_ms: number;
  validation_passed: boolean;
}

export interface ExecutionGraphProjection {
  graph_id: string;
  requirement_id: string;
  task_number: number;
  authority: "controller-read-only";
  observation_only: boolean;
  fingerprint: string;
  nodes: ExecutionGraphNode[];
  terminal_outcome: string;
  updated_at: string;
}

export interface ExecutionGraphsResponse {
  authority: "controller-read-only";
  available: boolean;
  reason?: string;
  graphs: ExecutionGraphProjection[];
}

export interface LocalIntelligenceProfile {
  provider: string;
  model: string;
  version: string;
  quantisation: string;
  context_window: number;
  schema_support: boolean;
  tool_support: string[];
  privacy_boundary: string;
  state: string;
  state_reason: string;
  contract_version: string;
}

export interface LocalIntelligenceResponse {
  authority: "controller-read-only";
  available: boolean;
  reason?: string;
  profiles: LocalIntelligenceProfile[];
  eligibility: {
    state: string;
    reason: string;
    fallback: string;
  };
}

export type LaboratoryExperiment = {
  id: string; title: string; candidate_class: string; diagnosis_id: string;
  status: string; reason: string; source_sha256: string; fixture_sha256: string;
  executor: string; validator: string; fixture_count: number; minimum_pairs: number;
  repeats: number; timeout_seconds: number; seed: number; candidate_sha256: string;
  rollback_sha256: string; supersedes: string; superseded_by: string[]; expected_effect: string; falsification: string;
  difference: { field: string; baseline: string; candidate: string }[];
  metrics: { label: string; unit: string; baseline: number | null; candidate: number | null; provenance: string }[];
  effect: { metric: string; baseline: number; candidate: number; relative_reduction: number } | null;
  measurement_scope: string; causal_limit: string; unavailable_metrics: string[];
  proposal: { proposal_id: string; revision: number; result_id: string } | null;
  monitoring: { status: string; reason?: string; contract_id?: string; start?: string; end?: string; rollback_sha256?: string; rollback_executed?: boolean };
  actions: { prepare_adoption: boolean; execute_production: false };
};
export type LaboratoryResponse = {
  authority: "controller-read-only"; available: boolean; reason?: string; project?: string;
  qa?: { id: string; status: string; summary: string; failures: number } | null;
  experiments: LaboratoryExperiment[]; candidate_classes?: string[];
};
