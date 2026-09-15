import type { CheckState, ConsoleState, StepState, TimelineStep } from "./types";

type ApiProject = {
  project: Record<string, unknown>;
  current: Record<string, unknown> | null;
  previous: Record<string, unknown> | null;
  last_known_good: Record<string, unknown> | null;
  latest: Record<string, unknown> | null;
  rollback_available: boolean;
};

const text = (value: unknown, fallback = "—") => typeof value === "string" && value ? value : fallback;

const timelineStages = ["PREFLIGHT", "BUILDING", "DEPLOYING", "HEALTH_CHECKING", "DEPLOYED"] as const;

function timelineFor(latest: Record<string, unknown>): TimelineStep[] {
  const rawStatus = text(latest.status, "NOT_DEPLOYED");
  const normalized = rawStatus === "BUILD_FAILED" ? "BUILDING"
    : rawStatus === "DEPLOYMENT_FAILED" ? text(latest.failure_stage, "DEPLOYING")
    : rawStatus.startsWith("ROLLBACK") || rawStatus === "ROLLING_BACK" ? "DEPLOYED"
    : rawStatus;
  const activeIndex = Math.max(0, timelineStages.indexOf(normalized as typeof timelineStages[number]));
  const failed = ["DEPLOYMENT_BLOCKED", "BUILD_FAILED", "DEPLOYMENT_FAILED", "ROLLBACK_FAILED"].includes(rawStatus);
  const completed = rawStatus === "DEPLOYED" || rawStatus === "ROLLBACK_SUCCEEDED";
  return timelineStages.map((stage, index) => ({
    label: stage === "DEPLOYING" ? "CANDIDATE" : stage,
    state: (completed || index < activeIndex ? "complete" : index === activeIndex ? failed ? "failed" : "active" : "pending") as StepState,
    detail: stage === "PREFLIGHT" ? "Host and project readiness" : stage === "BUILDING" ? "Production image build" : stage === "DEPLOYING" ? "Isolated candidate release" : stage === "HEALTH_CHECKING" ? "Candidate and stable-route health" : "Healthy release promoted",
    time: index <= activeIndex ? text(latest.completed_at, text(latest.started_at, "Recorded")) : "Pending"
  }));
}

export async function loadFirstProject(): Promise<ConsoleState | null> {
  const listing = await fetch("/api/v1/projects", { headers: { Accept: "application/json" } });
  if (!listing.ok) throw new Error("Deployment API is unavailable.");
  const projects = (await listing.json()) as { projects: ApiProject[] };
  const source = projects.projects[0];
  if (!source) return null;
  const manifest = source.project;
  const current = source.current ?? {};
  const previous = source.previous ?? {};
  const lkg = source.last_known_good ?? {};
  const latest = source.latest ?? {};
  const projectId = text(manifest.project_id, text(manifest.projectId, "deployment"));
  const [historyResponse, preflightResponse] = await Promise.all([
    fetch(`/api/v1/projects/${encodeURIComponent(projectId)}/history`),
    fetch(`/api/v1/projects/${encodeURIComponent(projectId)}/preflight`, { method: "POST", headers: { "Content-Type": "application/json" }, body: "{}" })
  ]);
  const historyPayload = historyResponse.ok ? await historyResponse.json() as { history: Array<Record<string, unknown>> } : { history: [] };
  const preflightPayload = preflightResponse.ok ? await preflightResponse.json() as { checks?: Array<Record<string, unknown>> } : { checks: [] };
  return {
    projectId,
    applicationName: text(manifest.application_name, projectId),
    environment: text(manifest.environment, "local-production"),
    health: text(current.health_status, "Unknown") === "HEALTHY" ? "Healthy" : text(current.health_status) === "UNHEALTHY" ? "Unhealthy" : "Unknown",
    route: text(manifest.route),
    liveVersion: text(current.version),
    failedCandidateVersion: text(latest.version),
    previousVersion: text(previous.version),
    lastKnownGood: text(lkg.version),
    rollbackAvailable: source.rollback_available,
    lastDeployed: text(current.completed_at),
    deployedBy: "controller",
    readiness: (preflightPayload.checks ?? []).map((check) => ({ label: text(check.label), status: text(check.status, "FAIL") as CheckState, detail: text(check.detail) })),
    timeline: timelineFor(latest),
    history: historyPayload.history.slice(-10).reverse().map((item) => {
      const deployment = (item.deployment ?? {}) as Record<string, unknown>;
      return { version: text(deployment.version), status: text(deployment.status), deployedAt: text(item.recorded_at), deployedBy: "controller", notes: text(deployment.failure_summary, "Deployment lifecycle event"), healthy: deployment.health_status === "HEALTHY" };
    }),
    failure: text(latest.failure_summary, "") ? { title: "Deployment failed", summary: latest.live_affected ? "Live application requires attention" : "Live application unaffected", detail: text(latest.failure_summary) } : null,
    logs: { Build: [], Deployment: [], Health: [], Rollback: [] },
    migrationRisk: !["none", "low"].includes(text(manifest.migration_risk, "none"))
  };
}

export async function runPreflight(projectId: string): Promise<Record<string, unknown>> {
  const response = await fetch(`/api/v1/projects/${encodeURIComponent(projectId)}/preflight`, { method: "POST", headers: { "Content-Type": "application/json" }, body: "{}" });
  const payload = await response.json();
  if (!response.ok) throw new Error(String(payload.detail ?? "Preflight failed."));
  return payload;
}
