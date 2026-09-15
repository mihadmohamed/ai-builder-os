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
