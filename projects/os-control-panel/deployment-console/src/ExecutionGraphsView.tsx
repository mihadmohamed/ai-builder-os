import { useEffect, useMemo, useState } from "react";
import { loadExecutionGraphs } from "./api";
import { Back, ChevronRight, Search } from "./icons";
import type { ExecutionGraphNode, ExecutionGraphsResponse, GraphNodeState } from "./types";

const stateLabel: Record<GraphNodeState, string> = {
  pending: "Pending", ready: "Ready", running: "Running", waiting: "Waiting",
  waiting_approval: "Approval required", blocked: "Blocked", failed: "Failed",
  completed: "Completed", cancelled: "Cancelled"
};

function StatePill({ state }: { state: GraphNodeState }) {
  return <span className={`graph-state ${state}`}><i />{stateLabel[state]}</span>;
}

function GraphMap({ nodes, selected, onSelect }: { nodes: ExecutionGraphNode[]; selected: string; onSelect: (id: string) => void }) {
  return <div className="graph-map" aria-label="Execution graph map">
    {nodes.map((node, index) => <div className="graph-map-step" key={node.node_id}>
      <button className={`graph-node-card ${selected === node.node_id ? "selected" : ""}`} onClick={() => onSelect(node.node_id)}>
        <small>{node.kind.replace("_", " ")}</small><strong>{node.title}</strong><StatePill state={node.state} />
        <span>{node.executor || "Executor pending"}</span>
      </button>
      {index < nodes.length - 1 && <span className="graph-connector">→</span>}
    </div>)}
  </div>;
}

function NodeDetail({ node, onBack }: { node: ExecutionGraphNode; onBack?: () => void }) {
  return <aside className="graph-detail">
    {onBack && <button className="graph-mobile-back" onClick={onBack}><Back /> Execution graph</button>}
    <header><div><small>NODE DETAIL</small><h2>{node.title}</h2><p>{node.node_id} · {node.kind.replace("_", " ")}</p></div><StatePill state={node.state} /></header>
    <nav><button className="active">Overview</button><button>Evidence</button><button>Attempts</button></nav>
    <section><h3>Execution identity</h3><dl><div><dt>Executor</dt><dd>{node.executor || "Not assigned"}</dd></div><div><dt>Risk boundary</dt><dd>{node.risk}</dd></div><div><dt>Duration</dt><dd>{node.duration_ms ? `${node.duration_ms.toLocaleString()} ms` : "Not started"}</dd></div><div><dt>Validation</dt><dd>{node.validation_passed ? "Passed" : "Pending"}</dd></div></dl></section>
    <section><h3>Dependencies</h3><p>{node.dependencies.length ? node.dependencies.join(" · ") : "No upstream dependency"}</p></section>
    <section><h3>Checkpoint</h3><p className="graph-mono">{node.checkpoint_id || "No compatible checkpoint"}</p></section>
    <footer><strong>{node.reason || "Controller decision recorded"}</strong><p>This surface is observation-only. It cannot schedule, retry, approve, or mutate canonical work.</p></footer>
  </aside>;
}

function ExceptionsView({ nodes, onBack }: { nodes: ExecutionGraphNode[]; onBack: () => void }) {
  const exceptions = nodes.filter((node) => ["waiting", "waiting_approval", "blocked", "failed"].includes(node.state));
  return <main className="execution-page">
    <button className="graph-back-link" onClick={onBack}><Back /> Execution graphs</button>
    <div className="execution-heading"><div><h1>Exceptions and waits</h1><p>Controller-derived reasons that need evidence, authority, or an external state change.</p></div><div className="authority"><strong>Controller-authoritative</strong><span>Read-only projection</span></div></div>
    <section className="exception-panel"><header><span>Node</span><span>State</span><span>Reason</span><span>Safe next condition</span></header>{exceptions.length ? exceptions.map((node) => <div key={node.node_id}><strong>{node.title}</strong><StatePill state={node.state} /><code>{node.reason || "WAITING"}</code><span>{node.state === "waiting_approval" ? "Exact human approval" : "Validated dependency or executor evidence"}</span></div>) : <p className="graph-empty">No exceptions are present in the current projection.</p>}</section>
  </main>;
}

export default function ExecutionGraphsView() {
  const [payload, setPayload] = useState<ExecutionGraphsResponse>({ authority: "controller-read-only", available: false, graphs: [] });
  const [error, setError] = useState("");
  const [query, setQuery] = useState("");
  const [stateFilter, setStateFilter] = useState("all");
  const [selected, setSelected] = useState("");
  const [mobileDetail, setMobileDetail] = useState(false);
  const [exceptions, setExceptions] = useState(false);

  useEffect(() => { document.title = "Execution graphs · AI Builder OS"; }, []);
  useEffect(() => { loadExecutionGraphs().then(setPayload).catch((reason: Error) => setError(reason.message)); }, []);
  const graph = payload.graphs[0];
  const nodes = useMemo(() => graph?.nodes.filter((node) => (stateFilter === "all" || node.state === stateFilter) && `${node.title} ${node.node_id} ${node.executor}`.toLowerCase().includes(query.toLowerCase())) ?? [], [graph, query, stateFilter]);
  const selectedNode = graph?.nodes.find((node) => node.node_id === selected) ?? graph?.nodes[0];

  if (exceptions && graph) return <ExceptionsView nodes={graph.nodes} onBack={() => setExceptions(false)} />;
  if (!graph) return <main className="execution-page graph-unavailable-page"><section className="graph-unavailable-card"><span className="graph-unavailable-icon">i</span><h1>Execution evidence is unavailable</h1><p>The private console is healthy, but no compatible controller graph projection is currently available.</p><dl><div><dt>Console</dt><dd>Healthy</dd></div><div><dt>Authority</dt><dd>Controller read-only</dd></div><div><dt>Reason</dt><dd className="graph-mono">{error || payload.reason || "NO_EXECUTION_GRAPH_RUNTIME"}</dd></div><div><dt>Safe behavior</dt><dd>No cached or invented graph is shown</dd></div></dl><aside>Deployments and Local intelligence remain available. This page cannot start, retry, approve or mutate work.</aside></section></main>;

  const completed = graph.nodes.filter((node) => node.state === "completed").length;
  const waiting = graph.nodes.filter((node) => node.state.includes("waiting") || node.state === "blocked").length;
  return <main className={`execution-page ${mobileDetail ? "show-mobile-detail" : ""}`}>
    <div className="execution-breadcrumb">Operations <ChevronRight /> Execution graphs</div>
    <div className="execution-heading"><div><h1>Execution graphs</h1><p>Inspect node routing, checkpoints, critical path and controller decisions across governed work.</p></div><div className="authority"><strong>Controller-authoritative</strong><span>Read-only projection</span></div></div>
    <div className="execution-toolbar"><label>Graph<select><option>{graph.requirement_id} · Task {graph.task_number}</option></select></label><label>State<select value={stateFilter} onChange={(event) => setStateFilter(event.target.value)}><option value="all">All states</option>{Object.entries(stateLabel).map(([value, label]) => <option value={value} key={value}>{label}</option>)}</select></label><label className="graph-search"><span>Search nodes</span><div><Search /><input value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Node, executor, reason…" /></div></label><button className="exception-link" onClick={() => setExceptions(true)}>Exceptions and waits <span>{waiting}</span></button></div>
    <section className="graph-summary"><div><span>Current graph</span><strong>{graph.requirement_id} · Task {graph.task_number}</strong><small>{graph.graph_id}</small></div><div><span>Progress</span><strong>{completed} of {graph.nodes.length} nodes</strong><small>{Math.round(completed / graph.nodes.length * 100)}% validated</small></div><div><span>Active lane</span><strong>Serialized mutation</strong><small>Bounded read concurrency</small></div><div><span>Recovery</span><strong>{graph.nodes.filter((node) => node.checkpoint_id).length} checkpoints</strong><small>Exact compatibility required</small></div></section>
    <div className="execution-workspace">
      <section className="graph-main"><header><div><h2>Graph topology</h2><p>Dependency order · critical path highlighted by active state</p></div><span>Observation only</span></header><GraphMap nodes={nodes} selected={selectedNode?.node_id ?? ""} onSelect={(id) => { setSelected(id); setMobileDetail(true); }} /><div className="node-table"><header><span>Node</span><span>Kind</span><span>State</span><span>Executor</span><span>Checkpoint</span><span>Duration</span></header>{nodes.map((node) => <button key={node.node_id} className={selectedNode?.node_id === node.node_id ? "selected" : ""} onClick={() => { setSelected(node.node_id); setMobileDetail(true); }}><strong>{node.title}<small>{node.node_id}</small></strong><span>{node.kind.replace("_", " ")}</span><StatePill state={node.state} /><span>{node.executor || "—"}</span><span>{node.checkpoint_id ? "Reusable" : "—"}</span><span>{node.duration_ms ? `${node.duration_ms} ms` : "—"}</span></button>)}</div></section>
      {selectedNode && <NodeDetail node={selectedNode} onBack={() => setMobileDetail(false)} />}
    </div>
  </main>;
}
