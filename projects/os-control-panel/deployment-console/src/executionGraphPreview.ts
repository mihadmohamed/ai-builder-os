import type { ExecutionGraphsResponse } from "./types";

export const executionGraphPreview: ExecutionGraphsResponse = {
  authority: "controller-read-only",
  available: true,
  graphs: [{
    graph_id: "graph_7b3ce82c77c12876a31b008f",
    requirement_id: "R130",
    task_number: 471,
    authority: "controller-read-only",
    observation_only: true,
    fingerprint: "7b3ce82c77c12876a31b008fe588df733bdba68226c3dffef0f61d9406e78b47",
    terminal_outcome: "",
    updated_at: "2026-10-12T10:42:00+00:00",
    nodes: [
      { node_id: "inspect", title: "Inspect canonical state", kind: "read_only", dependencies: [], risk: "low", state: "completed", executor: "deterministic", reason: "", checkpoint_id: "ckpt_8fb1c2a4d9e703ab294cbe12", duration_ms: 84, validation_passed: true },
      { node_id: "architecture", title: "Validate architecture boundaries", kind: "read_only", dependencies: ["inspect"], risk: "low", state: "completed", executor: "local", reason: "", checkpoint_id: "ckpt_19d84bc02e68fc11a8b6a8c0", duration_ms: 890, validation_passed: true },
      { node_id: "implement", title: "Implement bounded work packet", kind: "mutation", dependencies: ["architecture"], risk: "high", state: "running", executor: "codex-sol", reason: "SERIALIZED_MUTATION", checkpoint_id: "", duration_ms: 3118, validation_passed: false },
      { node_id: "approval", title: "Product approval", kind: "approval", dependencies: ["implement"], risk: "high", state: "waiting_approval", executor: "controller", reason: "APPROVAL_REQUIRED", checkpoint_id: "", duration_ms: 0, validation_passed: false },
      { node_id: "verify", title: "Verify quality and economics", kind: "read_only", dependencies: ["implement"], risk: "medium", state: "pending", executor: "", reason: "DEPENDENCY_PENDING", checkpoint_id: "", duration_ms: 0, validation_passed: false },
      { node_id: "reconcile", title: "Reconcile terminal outcome", kind: "terminal", dependencies: ["approval", "verify"], risk: "high", state: "pending", executor: "controller", reason: "DEPENDENCY_PENDING", checkpoint_id: "", duration_ms: 0, validation_passed: false }
    ]
  }]
};

export const executionGraphExceptionPreview: ExecutionGraphsResponse = {
  ...executionGraphPreview,
  graphs: executionGraphPreview.graphs.map((graph) => ({
    ...graph,
    nodes: graph.nodes.map((node) => node.node_id === "implement"
      ? { ...node, state: "failed", reason: "NODE_OUTPUT_INVALID", validation_passed: false }
      : node.node_id === "approval"
        ? { ...node, state: "blocked", reason: "DEPENDENCY_FAILED" }
        : node.node_id === "verify"
          ? { ...node, state: "waiting", executor: "local", reason: "INSUFFICIENT_EVIDENCE" }
          : node),
  })),
};
