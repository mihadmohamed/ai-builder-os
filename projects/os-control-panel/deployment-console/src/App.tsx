import { useEffect, useMemo, useState } from "react";
import { loadFirstProject, loadLocalIntelligence, runPreflight } from "./api";
import { Alert, ArrowRight, Back, Check, ChevronDown, ChevronRight, External, Info, Menu, Minus, MoreVertical, Search, X } from "./icons";
import type { CheckState, ConsoleState, LocalIntelligenceProfile, StepState } from "./types";
import ExecutionGraphsView from "./ExecutionGraphsView";
import LaboratoryView from "./LaboratoryView";


function StatusMark({ state, size = "normal" }: { state: CheckState | StepState; size?: "normal" | "small" }) {
  const kind = state === "PASS" || state === "complete" ? "success" : state === "FAIL" || state === "failed" ? "danger" : state === "active" ? "active" : "muted";
  const Icon = kind === "success" ? Check : kind === "danger" ? X : Minus;
  return <span className={`status-mark ${kind} ${size}`} aria-label={String(state).replace("_", " ")}><Icon /></span>;
}

function ConsoleHeader({ mobileOpen, onMobileToggle, section = "deploy" }: { mobileOpen: boolean; onMobileToggle: () => void; section?: "deploy" | "operations" }) {
  return <>
    <div className="private-route-bar desktop-route-bar"><span><i />Private Tailnet</span><code>/deployments/</code><small>Reboot-safe Mac service</small></div>
    <header className="desktop-header">
      <div className="brand">AI Builder OS</div>
      <nav aria-label="Console navigation"><a href="#overview">Workspace</a><a href="#project">Open project</a><a href="#inbox" className="inbox">Inbox<span /></a><a href="#new">New project</a></nav>
      <label className="search"><Search /><span className="sr-only">Search</span><input placeholder="Search projects, files, or agents..." /></label>
      <div className="avatar">JD</div><span className="user-name">John Doe</span><ChevronDown className="chevron" />
    </header>
    <div className="project-nav desktop-header">
      <button className="project-switch">Career Coach Assistant <ChevronDown /></button>
      <nav aria-label="Project navigation"><a href="#agents">Agents</a><a href="#requirements">Requirements</a><a href="#delivery">Delivery</a><a href="#quality">Quality</a><a href="#deploy" className={section === "deploy" ? "selected" : ""}>Deploy</a><a href="#local-intelligence" className={section === "operations" ? "selected" : ""}>Operations</a></nav>
    </div>
    <header className="mobile-header">
      <button className="icon-button" onClick={onMobileToggle} aria-expanded={mobileOpen} aria-label="Open menu"><Menu /></button>
      <div className="mobile-breadcrumb"><strong>AI Builder OS</strong><span>/</span><span>Projects</span><span>/</span><span>Career Coach Assistant</span></div>
      <div className="avatar">JD</div>
      {mobileOpen && <nav className="mobile-menu" aria-label="Mobile console navigation"><a href="#deploy">Deployments</a><a href="#local-intelligence">Local intelligence</a><a href="#execution-graphs">Execution graphs</a><a href="#laboratory">Laboratory</a><a href="#history">History</a><a href="#logs">Logs</a></nav>}
    </header>
    <div className="private-route-bar mobile-route-bar"><span><i />Private Tailnet</span><code>/deployments/</code></div>
  </>;
}

function OperationsNavigation({ active }: { active: "local-intelligence" | "execution-graphs" | "laboratory" }) {
  return <nav className="operations-subnav desktop-only" aria-label="Operations navigation">
    <a href="#local-intelligence" className={active === "local-intelligence" ? "selected" : ""} aria-current={active === "local-intelligence" ? "page" : undefined}>Local intelligence</a>
    <a href="#execution-graphs" className={active === "execution-graphs" ? "selected" : ""} aria-current={active === "execution-graphs" ? "page" : undefined}>Execution graphs</a>
    <a href="#laboratory" className={active === "laboratory" ? "selected" : ""}>Laboratory</a>
  </nav>;
}

function SectionTitle({ children, action }: { children: React.ReactNode; action?: React.ReactNode }) {
  return <div className="section-title"><h2>{children}</h2>{action}</div>;
}

function Readiness({ state }: { state: ConsoleState }) {
  return <section className="panel readiness" id="readiness">
    <SectionTitle action={<button className="link-action mobile-only">View details <ArrowRight /></button>}>Deployment readiness</SectionTitle>
    <p className="panel-caption desktop-only">Checks must pass before deploying to local-production.</p>
    <div className="readiness-head desktop-only"><span>Check</span><span>Status</span><span>Details</span></div>
    <div className="readiness-list">
      {state.readiness.map((check) => <div className="readiness-row" key={check.label}>
        <div className="check-name"><StatusMark state={check.status} size="small" /><span>{check.label}</span></div>
        <strong className={`check-status ${check.status.toLowerCase()}`}>{check.status === "NOT_APPLICABLE" ? "NOT APPLICABLE" : check.status}</strong>
        <span className="check-detail desktop-only">{check.detail}</span>
      </div>)}
    </div>
  </section>;
}

function CurrentDeployment({ state }: { state: ConsoleState }) {
  const routeHref = state.route.startsWith("/") ? `${window.location.origin}${state.route}` : `http://${state.route}`;
  return <section className="panel current">
    <SectionTitle action={<span className="health"><i />{state.health}</span>}>Current deployment</SectionTitle>
    <dl className="definition-list">
      <div><dt className="desktop-only">Environment</dt><dd className="desktop-only">{state.environment}</dd></div>
      <div><dt className="desktop-only">Status</dt><dd className="desktop-only"><span className="health compact"><i />{state.health}</span></dd></div>
      <div><dt>{window.innerWidth < 720 ? "Route" : "Stable route"}</dt><dd><a href={routeHref}>{window.innerWidth < 720 ? "Private · stable" : routeHref}<External className="desktop-only" /></a></dd></div>
      <div><dt>Live version</dt><dd>{state.liveVersion}<span className="mobile-health">Healthy</span></dd></div>
      <div><dt>Previous version</dt><dd>{state.previousVersion}</dd></div>
      <div><dt>Last known good</dt><dd className="lkg">{state.lastKnownGood}</dd></div>
      <div><dt>Rollback available</dt><dd className="yes">{state.rollbackAvailable ? "Yes" : "No"}</dd></div>
    </dl>
    <dl className="meta-list desktop-only"><div><dt>Last deployed</dt><dd>{state.lastDeployed}</dd></div><div><dt>Deployed by</dt><dd>{state.deployedBy}</dd></div></dl>
  </section>;
}

function Timeline({ state }: { state: ConsoleState }) {
  return <section className="panel timeline">
    <SectionTitle>Deployment timeline</SectionTitle>
    <ol>
      {state.timeline.map((step) => <li key={step.label} className={step.state}>
        <StatusMark state={step.state} size="small" />
        <div><strong>{step.label}</strong><span className="desktop-only">{step.detail}</span></div>
        <time>{step.state === "complete" ? <><span className="mobile-only">Completed</span><span>{step.time}</span></> : step.state === "failed" ? <><span className="mobile-only">Failed</span><span>{step.time}</span></> : <><span className="mobile-only">Pending</span><span className="desktop-only">{step.time}</span><span className="mobile-only">—</span></>}</time>
      </li>)}
    </ol>
  </section>;
}

function Failure({ state }: { state: ConsoleState }) {
  if (!state.failure) return null;
  return <section className="failure-notice"><span className="failure-icon"><X /></span><div><h2 className="desktop-only">{state.failure.title}</h2><strong>{state.failure.summary}</strong><p>{state.failure.detail}</p></div></section>;
}

function History({ state }: { state: ConsoleState }) {
  const [selected, setSelected] = useState("");
  return <section className="panel history" id="history">
    <SectionTitle action={<button className="link-action">View all <span className="desktop-only">deployment history</span> <ArrowRight /></button>}>Recent deployment history</SectionTitle>
    <div className="history-head desktop-only"><span>Version</span><span>Status</span><span>Deployed at</span><span>Deployed by</span><span>Notes</span></div>
    <div className="history-list">
      {state.history.map((item) => <button className={`history-row ${selected === item.version ? "selected-row" : ""}`} key={item.version} onClick={() => setSelected(item.version)}>
        <span className="mobile-only"><StatusMark state={item.healthy ? "PASS" : "FAIL"} size="small" /></span><strong>{item.version}</strong><span>{item.status}{!item.healthy && <span className="mobile-only"> (not promoted)</span>}</span><time>{item.deployedAt}</time><span className="desktop-only">{item.deployedBy}</span><span className="desktop-only">{item.notes}</span><ChevronRight className="mobile-only" />
      </button>)}
    </div>
  </section>;
}

function Logs({ state, recovery = false }: { state: ConsoleState; recovery?: boolean }) {
  const labels = recovery ? ["All", "System", "Application", "Actions"] : ["Build", "Deployment", "Health", "Rollback"];
  const [active, setActive] = useState(labels[0]);
  const recoveryLines = ["09:41:12  Starting rollback to R121", "09:41:28  Stopping failed candidate R122", "09:42:11  Restoring application configuration", "09:43:02  Rollback completed successfully"];
  const lines = recovery ? recoveryLines : state.logs[active] ?? [];
  return <section className={`panel logs ${recovery ? "recovery-log" : ""}`} id="logs">
    {!recovery && <SectionTitle>Logs</SectionTitle>}
    <div className="log-tabs" role="tablist">{labels.map((label) => <button role="tab" aria-selected={active === label} className={active === label ? "active" : ""} key={label} onClick={() => setActive(label)}>{label}</button>)}</div>
    <pre aria-live="polite">{lines.join("\n") || "No bounded log entries for this stage."}</pre>
  </section>;
}

function RollbackPanel({ state, onOpen }: { state: ConsoleState; onOpen: () => void }) {
  return <section className="panel rollback-panel desktop-only"><div className="rollback-title"><Back /><div><h2>Rollback to previous version</h2><strong>Return to version {state.previousVersion}?</strong><p>This will redeploy the previous version to local-production. The current version will be replaced.</p></div></div><div className="rollback-actions"><button className="secondary">Cancel</button><button className="primary" onClick={onOpen}>Rollback to previous version</button></div></section>;
}

function MigrationRisk({ checked, onChecked }: { checked: boolean; onChecked: (value: boolean) => void }) {
  return <section className="migration"><Alert /><div><h2>Migration approval required</h2><p className="desktop-only">This deployment includes database migrations.<br />Database changes can affect existing data and may not be reversible.</p></div><div className="migration-warning"><strong>Application rollback never restores database backups</strong><p>Rolling back the application will restore the previous version of the code, but it will not undo database migrations or restore your data.</p></div><label><input type="checkbox" checked={checked} onChange={(event) => onChecked(event.target.checked)} /><span>I understand and approve these migrations</span></label><button disabled>Approve and deploy</button></section>;
}

function DeploymentReview({ state, onClose }: { state: ConsoleState; onClose: () => void }) {
  const [status, setStatus] = useState("Review version identity and run preflight before requesting deployment authorization.");
  const [busy, setBusy] = useState(false);
  async function preflight() {
    setBusy(true);
    try {
      const result = await runPreflight(state.projectId);
      setStatus(result.status === "READY" ? "Preflight passed. Request exact deployment authorization to continue." : "Deployment blocked. Resolve failed checks before continuing.");
    } catch (error) { setStatus(error instanceof Error ? error.message : "Preflight failed."); }
    finally { setBusy(false); }
  }
  return <div className="modal-backdrop" role="presentation" onMouseDown={onClose}><section className="deploy-modal" role="dialog" aria-modal="true" aria-labelledby="deploy-dialog-title" onMouseDown={(event) => event.stopPropagation()}><button className="modal-close" onClick={onClose} aria-label="Close"><X /></button><h2 id="deploy-dialog-title">Deploy version</h2><p>{status}</p><dl><div><dt>Project</dt><dd>{state.applicationName}</dd></div><div><dt>Environment</dt><dd>{state.environment}</dd></div><div><dt>Current version</dt><dd>{state.liveVersion}</dd></div><div><dt>Last known good</dt><dd>{state.lastKnownGood}</dd></div></dl><div className="modal-actions"><button className="secondary" onClick={onClose}>Cancel</button><button className="primary" onClick={preflight} disabled={busy}>{busy ? "Checking…" : "Run preflight"}</button></div></section></div>;
}

function RecoveryView({ state, onBack }: { state: ConsoleState; onBack: () => void }) {
  const [checked, setChecked] = useState(false);
  const liveVersion = state.liveVersion;
  const failedCandidateVersion = state.failedCandidateVersion;
  const recoveryVersion = state.lastKnownGood === "—" ? state.liveVersion : state.lastKnownGood;
  return <div className="recovery-page">
    <header className="recovery-nav"><button className="link-action" onClick={onBack}><Back /> Deployments</button><Menu /></header>
    <main>
      <h1>Deployment recovery</h1>
      <div className="recovery-status"><span className="failure-icon"><Alert /></span><div><strong>Deployment failed</strong><span>Live application unaffected</span></div></div>
      <dl className="recovery-versions"><div><dt>Current live version</dt><dd>{liveVersion}</dd><span className="health"><i />Healthy</span></div><div><dt>Failed candidate version</dt><dd>{failedCandidateVersion}</dd><span className="failed-dot"><i />Failed</span></div></dl>
      <section className="panel recovery-action"><h2>Rollback to previous version</h2><p>This will replace the failed candidate with the last known good version.</p><dl><div><dt>Previous version</dt><dd>{recoveryVersion}</dd></div><div><dt>Route impact</dt><dd>Application will return to version {recoveryVersion}.</dd></div></dl><div><button className="secondary">Cancel</button><button className="primary">Rollback to previous version</button></div></section>
      <section className="rollback-progress"><h2>Rollback progress</h2><ol><li className="active"><StatusMark state="active" /><div><strong>ROLLING BACK</strong><span>Reverting application to {recoveryVersion}...</span></div><time>9:41 AM</time></li><li><StatusMark state="PASS" /><div><strong>ROLLBACK SUCCEEDED</strong><span>Application has been rolled back to {recoveryVersion}.</span></div><time>9:43 AM</time></li><li><StatusMark state="PASS" /><div><strong>Previous release HEALTHY</strong><span>{recoveryVersion} is running and healthy.</span></div><time>9:43 AM</time></li></ol></section>
      <h2 className="standalone-title">Rollback log</h2><Logs state={state} recovery />
      <MigrationRisk checked={checked} onChecked={setChecked} />
      <section className="next-action"><Info /><div><strong>What happens next</strong><p>If the rollback fails, check the rollback log, confirm {recoveryVersion} is available, and contact your administrator for assistance.</p></div></section>
    </main>
  </div>;
}

function EmptyState({ error }: { error: string }) {
  return <main className="empty-state"><Info /><h1>No deployment project configured</h1><p>{error || "Configure one or more deployment manifests for the standalone API."}</p><code>AI_BUILDER_OS_DEPLOYMENT_MANIFESTS=/path/to/deployment.yaml</code></main>;
}

const unavailableProfiles = ["Embedding profile", "Reranking profile", "Alternate code profile"];

function profileName(profile: LocalIntelligenceProfile): string {
  return `${profile.model}${profile.quantisation ? ` · ${profile.quantisation}` : ""}`;
}

function LocalIntelligenceView({ mobileOpen, onMobileToggle }: { mobileOpen: boolean; onMobileToggle: () => void }) {
  const [profiles, setProfiles] = useState<LocalIntelligenceProfile[]>([]);
  const [selected, setSelected] = useState("");
  const [projectionError, setProjectionError] = useState("");
  useEffect(() => {
    loadLocalIntelligence()
      .then((payload) => {
        if (payload.authority !== "controller-read-only") throw new Error("The local intelligence projection is not controller-authoritative.");
        setProfiles(payload.profiles);
        setSelected(payload.profiles[0] ? profileName(payload.profiles[0]) : "");
        if (!payload.available) setProjectionError(payload.reason || "No compatible local runtime observation is available.");
      })
      .catch((reason: Error) => setProjectionError(reason.message));
  }, []);
  const selectedProfile = profiles.find((profile) => profileName(profile) === selected) ?? profiles[0];
  const rows = [
    ...profiles.map((profile) => ({ name: profileName(profile), runtime: `${profile.provider} ${profile.version}`, capabilities: profile.tool_support.length ? profile.tool_support.join(" · ") : "No governed tools", evidence: "Insufficient", resources: "Privacy-safe", drift: profile.state_reason || "Observed", eligibility: "Not eligible" })),
    ...unavailableProfiles.map((name) => ({ name, runtime: "Not detected", capabilities: "Unavailable", evidence: "Unavailable", resources: "Unavailable", drift: "Unavailable", eligibility: "Unavailable" })),
  ];
  return <div className="app-shell intelligence-shell">
    <ConsoleHeader mobileOpen={mobileOpen} onMobileToggle={onMobileToggle} section="operations" />
    <OperationsNavigation active="local-intelligence" />
    <main className="intelligence-page">
      <div className="intelligence-breadcrumb">Operations <ChevronRight /> Local intelligence</div>
      <div className="intelligence-heading"><div><h1>Local intelligence</h1><p>Inspect local runtime profiles and the evidence that controls governed routing eligibility.</p></div><div className="authority"><strong>Controller-authoritative</strong><span>Read-only projection</span></div></div>
      <div className="intelligence-filters"><label>Runtime<select><option>All runtimes</option></select></label><label>Capability<select><option>All capabilities</option></select></label><label>Eligibility<select><option>All states</option></select></label><label>Evidence<select><option>All evidence</option></select></label><label className="profile-search"><span>Search profiles</span><input aria-label="Search profiles" placeholder="Search profiles…" /></label></div>
      {projectionError && <div className="projection-notice" role="status"><strong>Local evidence unavailable</strong><span>{projectionError}</span></div>}
      <div className="intelligence-grid">
        <section className="matrix-panel"><header><div><h2>Capability matrix</h2><p>Observed on this machine · privacy-safe derived state</p></div><span>{rows.length} profile boundaries</span></header><div className="matrix-head"><span>Profile</span><span>Runtime</span><span>Capabilities</span><span>Evidence</span><span>Resources</span><span>Drift</span><span>Eligibility</span></div>{rows.map((profile) => <button key={profile.name} className={`matrix-row ${selected === profile.name ? "selected" : ""}`} onClick={() => setSelected(profile.name)}><strong>{profile.name}</strong><span>{profile.runtime}</span><span>{profile.capabilities}</span><span>{profile.evidence}</span><span>{profile.resources}</span><span>{profile.drift}</span><span>{profile.eligibility}</span></button>)}<footer>Installed profiles are discovered locally. No model download or licence action is available on this surface.</footer></section>
        <aside className="profile-panel"><header><div><small>PROFILE DETAIL</small><h2>{selected || "No detected profile"}</h2><p>{selectedProfile ? "Detected locally · not route-eligible" : "Controller evidence unavailable"}</p></div><span className="evidence-tag">Insufficient evidence</span></header><nav><button className="active">Overview</button><button>Capability evidence</button><button>Drift</button></nav><section><h3>Profile identity</h3><dl><div><dt>Provider / runtime</dt><dd>{selectedProfile ? `${selectedProfile.provider} ${selectedProfile.version}` : "Unavailable"}</dd></div><div><dt>Model / quantisation</dt><dd>{selectedProfile ? `${selectedProfile.model} · ${selectedProfile.quantisation}` : "Unavailable"}</dd></div><div><dt>Privacy boundary</dt><dd>{selectedProfile?.privacy_boundary || "Local loopback only"}</dd></div><div><dt>Host observation</dt><dd>Derived · private</dd></div></dl></section><div className="profile-split"><section><h3>Routing eligibility</h3><strong className="not-eligible">Not eligible</strong><p>Comparable successful-outcome evidence has not been collected. Technical availability alone cannot authorize routing.</p></section><section><h3>Current resources</h3><dl><div><dt>Runtime</dt><dd>{selectedProfile ? "Observed" : "Unavailable"}</dd></div><div><dt>Loaded</dt><dd>Not exposed</dd></div><div><dt>Memory pressure</dt><dd>Privacy-safe only</dd></div></dl></section></div><section><h3>Shadow evaluation</h3><dl><div><dt>Minimum successful outcomes</dt><dd>0 / threshold pending</dd></div><div><dt>Quality, guardrails and rework</dt><dd>Unavailable</dd></div><div><dt>Latency and memory</dt><dd>Unavailable</dd></div></dl></section><footer><strong>↪ Governed fallback</strong><p>Use deterministic work where eligible, otherwise the authorized Codex tier. Never route back to local during the same attempt chain.</p></footer></aside>
      </div>
    </main>
  </div>;
}

export default function App() {
  const [state, setState] = useState<ConsoleState | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [mobileOpen, setMobileOpen] = useState(false);
  const [deployOpen, setDeployOpen] = useState(false);
  const [recoveryOpen, setRecoveryOpen] = useState(false);
  const [migrationChecked, setMigrationChecked] = useState(false);
  const [route, setRoute] = useState(window.location.hash || "#deploy");
  const localIntelligence = route === "#local-intelligence";
  const executionGraphs = route === "#execution-graphs";
  const laboratory = route === "#laboratory" || route.startsWith("#laboratory/");

  useEffect(() => {
    const updateRoute = () => { setRoute(window.location.hash || "#deploy"); setMobileOpen(false); };
    window.addEventListener("hashchange", updateRoute);
    return () => window.removeEventListener("hashchange", updateRoute);
  }, []);

  useEffect(() => {
    if (executionGraphs || localIntelligence || laboratory) return;
    loadFirstProject().then(setState).catch((reason: Error) => setError(reason.message)).finally(() => setLoading(false));
  }, [executionGraphs, localIntelligence, laboratory]);
  const title = useMemo(() => laboratory ? "Laboratory" : executionGraphs ? "Execution graphs" : localIntelligence ? "Local intelligence" : state ? `Deploy ${state.applicationName}` : "Deployment Console", [executionGraphs, localIntelligence, laboratory, state]);
  useEffect(() => { document.title = `${title} · AI Builder OS`; }, [title]);

  if (laboratory) return <LaboratoryView />;
  if (localIntelligence) return <LocalIntelligenceView mobileOpen={mobileOpen} onMobileToggle={() => setMobileOpen((value) => !value)} />;
  if (executionGraphs) return <div className="app-shell execution-shell"><ConsoleHeader mobileOpen={mobileOpen} onMobileToggle={() => setMobileOpen((value) => !value)} section="operations" /><OperationsNavigation active="execution-graphs" /><ExecutionGraphsView /></div>;
  if (loading) return <div className="loading">Loading deployment state…</div>;
  if (!state) return <EmptyState error={error} />;
  if (recoveryOpen) return <RecoveryView state={state} onBack={() => setRecoveryOpen(false)} />;

  return <div className="app-shell">
    <ConsoleHeader mobileOpen={mobileOpen} onMobileToggle={() => setMobileOpen((value) => !value)} />
    <main className="deployment-page" id="deploy">
      <div className="page-heading"><div><h1>{title}</h1><p>Private Mac mini · {state.environment}</p></div><div className="heading-actions"><button className="primary" onClick={() => setDeployOpen(true)}>Deploy version <ArrowRight className="mobile-only" /></button><button className="icon-button desktop-only" aria-label="More deployment actions"><MoreVertical /></button></div></div>
      <div className="dashboard-grid">
        <Readiness state={state} />
        <CurrentDeployment state={state} />
        <Timeline state={state} />
        <History state={state} />
        <div className="middle-stack"><Failure state={state} /><RollbackPanel state={state} onOpen={() => setRecoveryOpen(true)} /></div>
        <Logs state={state} />
      </div>
      {state.migrationRisk && <MigrationRisk checked={migrationChecked} onChecked={setMigrationChecked} />}
    </main>
    {deployOpen && <DeploymentReview state={state} onClose={() => setDeployOpen(false)} />}
  </div>;
}
