import type { ConsoleState } from "./types";

export const previewState: ConsoleState = {
  projectId: "career-coach-assistant",
  applicationName: "Career Coach Assistant",
  environment: "local-production",
  health: "Healthy",
  route: "career-coach.local",
  liveVersion: "1.5.3",
  failedCandidateVersion: "R122",
  previousVersion: "1.4.8",
  lastKnownGood: "1.5.3",
  rollbackAvailable: true,
  lastDeployed: "May 12, 2025 at 14:32",
  deployedBy: "jdoe",
  readiness: [
    { label: "Build completed", status: "PASS", detail: "Version 1.6.0 built successfully" },
    { label: "All tests passing", status: "PASS", detail: "Unit, integration and e2e tests passed" },
    { label: "Requirements validated", status: "PASS", detail: "All required items completed" },
    { label: "Environment configured", status: "PASS", detail: "local-production is ready" },
    { label: "Database migrations reviewed", status: "PASS", detail: "2 migrations reviewed" },
    { label: "Backups verified", status: "PASS", detail: "Recent backup available" },
    { label: "Monitoring configured", status: "PASS", detail: "Health checks configured" },
    { label: "Rollback plan available", status: "PASS", detail: "Previous version 1.5.3 ready" },
    { label: "Manual approval (high risk)", status: "NOT_APPLICABLE", detail: "No high-risk changes" },
    { label: "Security scan", status: "FAIL", detail: "1 medium severity issue (review required)" }
  ],
  timeline: [
    { label: "PREFLIGHT", state: "complete", detail: "Environment checks completed", time: "14:17" },
    { label: "BUILDING", state: "complete", detail: "Application build completed", time: "14:19" },
    { label: "CANDIDATE", state: "failed", detail: "Candidate failed during tests", time: "14:23" },
    { label: "HEALTH CHECKING", state: "pending", detail: "Run health checks on candidate", time: "Pending" },
    { label: "PROMOTING", state: "pending", detail: "Switch traffic to new version", time: "Pending" },
    { label: "DEPLOYED", state: "pending", detail: "Deployment complete", time: "Pending" }
  ],
  history: [
    { version: "1.5.3", status: "Deployed", deployedAt: "May 12, 2025 14:32", deployedBy: "jdoe", notes: "Bug fixes and improvements", healthy: true },
    { version: "1.5.2", status: "Failed", deployedAt: "May 10, 2025 11:03", deployedBy: "jdoe", notes: "Failed health checks", healthy: false },
    { version: "1.5.1", status: "Deployed", deployedAt: "Apr 28, 2025 09:21", deployedBy: "asmith", notes: "Model updates", healthy: true },
    { version: "1.5.0", status: "Deployed", deployedAt: "Apr 14, 2025 16:05", deployedBy: "jdoe", notes: "New coaching workflows", healthy: true },
    { version: "1.4.9", status: "Deployed", deployedAt: "Mar 30, 2025 10:12", deployedBy: "jdoe", notes: "Stability improvements", healthy: true }
  ],
  failure: {
    title: "Candidate deployment failed",
    summary: "Live application unaffected",
    detail: "The candidate version 1.6.0 failed during automated tests and was not promoted. The current live version remains healthy."
  },
  logs: {
    Build: ["14:19:02  Starting build for version 1.6.0", "14:19:03  Installing dependencies...", "14:19:14  Running unit tests...", "14:19:37  Building application...", "14:20:11  Build completed successfully", "14:20:12  Creating deployment package...", "14:20:28  Build artifacts ready"],
    Deployment: ["14:20:32  Candidate slot created", "14:20:41  Starting candidate service", "14:20:49  Candidate process running"],
    Health: ["14:21:03  Checking application endpoint...", "14:21:08  Health check failed: /health returned 503", "14:21:08  Candidate version not promoted"],
    Rollback: ["No rollback was required. The active route was unchanged."]
  },
  migrationRisk: true
};
