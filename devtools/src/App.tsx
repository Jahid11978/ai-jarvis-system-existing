import { useEffect, useMemo, useState, type ReactNode } from 'react';
import rawFleet from './fleet.json';

type RegistryRecord = {
  id: string;
  name: string;
  category: string | null;
  owner: string | null;
  status: string;
  [key: string]: unknown;
};

type Counts = {
  agents_listed: number;
  agents_live: number;
  agents_planned: number;
  skills_live: number;
  tools_ready: number;
  skills_proposed: number;
  capabilities: number;
  protocols: number;
  system_parts: number;
};

type Fleet = {
  updated: string;
  agents: RegistryRecord[];
  skills: RegistryRecord[];
  tools: RegistryRecord[];
  counts: Counts;
  mcp: { server: string; transport: string; tools: string[] };
  backend: { url: string; checked: string; live_reported: number };
};

type Status = { counts: Counts; agents: number; skills: number; tools: number };

type AuditEntry = { ts: string; event: Record<string, unknown>; hash?: string; prev?: string };

type AuditResponse = { entries: AuditEntry[]; ok: boolean; message: string };

type PlanStep = {
  id: string;
  phase: string;
  action: string;
  agent: string;
  skill: string | null;
  tool: string | null;
  executor: string | null;
  input?: unknown;
  description?: string;
};

type Plan = {
  run_id: string;
  goal: string;
  created: string;
  risk: string;
  requires_yes: boolean;
  steps: PlanStep[];
};

type RunResult = { step_id: string; phase: string; action: string; status: string; detail: string };

type RunResponse = { goal: string; run_status: string; results: RunResult[] };

type Tab = 'dashboard' | 'registry' | 'audit' | 'plan' | 'run' | 'settings';

type Theme = 'system' | 'light' | 'dark';

type DesktopBridge = {
  startApi: () => Promise<{ ok: boolean; started: boolean; message: string }>;
  stopApi: () => Promise<{ ok: boolean; stopped: boolean; message?: string }>;
  getApiStatus: () => Promise<{ ok: boolean; managed: boolean }>;
};

type Tone = 'ok' | 'warn' | 'bad' | 'muted';

type ApiState = { state: 'checking' | 'ok' | 'error'; status?: Status; message?: string };

type RunPhase = 'idle' | 'preview' | 'running' | 'done' | 'error';

function desktopBridge(): DesktopBridge | undefined {
  return (window as Window & { devdesktop?: DesktopBridge }).devdesktop;
}

const fleet = rawFleet as unknown as Fleet;

const TABS: { id: Tab; label: string }[] = [
  { id: 'dashboard', label: 'Dashboard' },
  { id: 'registry', label: 'Registry' },
  { id: 'audit', label: 'Audit' },
  { id: 'plan', label: 'Plan' },
  { id: 'run', label: 'Run' },
  { id: 'settings', label: 'Settings' },
];

const COLLECTIONS: { id: 'agents' | 'skills' | 'tools'; label: string }[] = [
  { id: 'agents', label: 'Agents' },
  { id: 'skills', label: 'Skills' },
  { id: 'tools', label: 'Tools' },
];

class ApiError extends Error {
  status: number;
  body: unknown;

  constructor(status: number, body: unknown) {
    super(`API ${status}`);
    this.status = status;
    this.body = body;
  }
}

function errorText(error: unknown): string {
  if (error instanceof ApiError) {
    const body = error.body as { error?: string; run_status?: string; message?: string } | null;
    return body?.error ?? body?.run_status ?? body?.message ?? `API ${error.status}`;
  }
  return error instanceof Error ? error.message : String(error);
}

function text(value: unknown, fallback = '—'): string {
  if (value === null || value === undefined) return fallback;
  if (typeof value === 'string') return value;
  if (typeof value === 'number' || typeof value === 'boolean') return String(value);
  return fallback;
}

function toneFor(value: string): Tone {
  const v = value.toLowerCase();
  if (['ok', 'executed', 'live', 'read', 'verified', 'passed', 'connected'].includes(v)) return 'ok';
  if (['blocked', 'needs_yes', 'error', 'failed', 'consequential', 'unreachable'].includes(v)) {
    return 'bad';
  }
  if (['planned', 'dry_run', 'requires_yes', 'warning', 'checking'].includes(v)) return 'warn';
  return 'muted';
}

function Tag({ tone, children }: { tone: Tone; children: ReactNode }) {
  return <span className={`tag ${tone}`}>{children}</span>;
}

function Json({ value }: { value: unknown }) {
  return <pre className="json">{JSON.stringify(value, null, 2)}</pre>;
}

async function apiRequest<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`/api${path}`, {
    ...init,
    headers: {
      Accept: 'application/json',
      ...(init?.body ? { 'Content-Type': 'application/json' } : {}),
    },
  });
  const text = await response.text();
  let body: unknown = null;
  if (text) {
    try {
      body = JSON.parse(text);
    } catch {
      body = text;
    }
  }
  if (!response.ok) throw new ApiError(response.status, body);
  return body as T;
}

export default function App() {
  const [tab, setTab] = useState<Tab>('dashboard');
  const [api, setApi] = useState<ApiState>({ state: 'checking' });
  const [collection, setCollection] = useState<'agents' | 'skills' | 'tools'>('tools');
  const [query, setQuery] = useState('');
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [audit, setAudit] = useState<{
    loading: boolean;
    data: AuditResponse | null;
    error: string | null;
  }>({ loading: false, data: null, error: null });
  const [auditLimit, setAuditLimit] = useState(50);
  const [planGoal, setPlanGoal] = useState('check registry');
  const [plan, setPlan] = useState<Plan | null>(null);
  const [planLoading, setPlanLoading] = useState(false);
  const [planError, setPlanError] = useState<string | null>(null);
  const [runGoal, setRunGoal] = useState('check registry');
  const [runPlan, setRunPlan] = useState<Plan | null>(null);
  const [runPhase, setRunPhase] = useState<RunPhase>('idle');
  const [runResults, setRunResults] = useState<RunResult[] | null>(null);
  const [runStatus, setRunStatus] = useState<string | null>(null);
  const [runError, setRunError] = useState<string | null>(null);
  const [confirmChecked, setConfirmChecked] = useState(false);
  const [yesText, setYesText] = useState('');
  const [theme, setTheme] = useState<Theme>(() => {
    const stored = window.localStorage.getItem('devtools-theme');
    return stored === 'light' || stored === 'dark' ? stored : 'system';
  });
  const [apiManaged, setApiManaged] = useState(false);

  useEffect(() => {
    const media = window.matchMedia('(prefers-color-scheme: light)');
    const resolved = theme === 'system' ? (media.matches ? 'light' : 'dark') : theme;
    document.documentElement.dataset.theme = resolved;
    window.localStorage.setItem('devtools-theme', theme);
  }, [theme]);

  useEffect(() => {
    void checkApi();
    // The dependency is intentionally empty: the first load probes the API.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  async function checkApi() {
    setApi((current) => (current.state === 'ok' ? current : { state: 'checking' }));
    try {
      const status = await apiRequest<Status>('/status');
      let managed = false;
      const desktop = desktopBridge();
      if (desktop?.getApiStatus) {
        try {
          const info = await desktop.getApiStatus();
          managed = Boolean(info.managed) && info.ok;
        } catch {
          managed = false;
        }
      }
      setApi({ state: 'ok', status });
      setApiManaged(managed);
    } catch (error) {
      setApi({ state: 'error', message: errorText(error) });
      setApiManaged(false);
    }
  }

  async function startApi() {
    const desktop = desktopBridge();
    if (desktop) {
      try {
        const result = await desktop.startApi();
        await checkApi();
        if (!result.ok) setApi({ state: 'error', message: result.message });
        return;
      } catch (error) {
        setApi({ state: 'error', message: errorText(error) });
        return;
      }
    }
    setApi({ state: 'error', message: 'Start the API with: python -m system serve' });
  }

  async function stopApi() {
    const desktop = desktopBridge();
    if (!desktop?.stopApi) {
      setApi({ state: 'error', message: 'Stop is only available in the desktop app.' });
      return;
    }
    try {
      const result = await desktop.stopApi();
      await new Promise((resolve) => setTimeout(resolve, 400));
      await checkApi();
      if (!result.stopped) setApiManaged(false);
    } catch (error) {
      setApi({ state: 'error', message: errorText(error) });
    }
  }

  const items = useMemo(() => {
    const source =
      collection === 'agents' ? fleet.agents : collection === 'skills' ? fleet.skills : fleet.tools;
    const q = query.trim().toLowerCase();
    return source.filter((item) =>
      `${item.id} ${item.name} ${item.category ?? ''} ${item.owner ?? ''}`.toLowerCase().includes(q),
    );
  }, [collection, query]);

  const selected = useMemo(() => {
    const source =
      collection === 'agents' ? fleet.agents : collection === 'skills' ? fleet.skills : fleet.tools;
    return source.find((item) => item.id === selectedId) ?? null;
  }, [collection, selectedId]);

  async function loadAudit() {
    setAudit((current) => ({ ...current, loading: true, error: null }));
    try {
      const data = await apiRequest<AuditResponse>(`/audit?limit=${auditLimit}&verify=1`);
      setAudit({ loading: false, data, error: null });
    } catch (error) {
      setAudit({ loading: false, data: null, error: errorText(error) });
    }
  }

  async function previewPlan() {
    setPlanLoading(true);
    setPlanError(null);
    setPlan(null);
    try {
      const data = await apiRequest<Plan>('/plan', { method: 'POST', body: JSON.stringify({ goal: planGoal }) });
      setPlan(data);
    } catch (error) {
      setPlanError(errorText(error));
    } finally {
      setPlanLoading(false);
    }
  }

  async function previewRun() {
    setPlanLoading(true);
    setRunPlan(null);
    setRunPhase('idle');
    setRunResults(null);
    setRunStatus(null);
    setRunError(null);
    setConfirmChecked(false);
    setYesText('');
    try {
      const data = await apiRequest<Plan>('/plan', {
        method: 'POST',
        body: JSON.stringify({ goal: runGoal }),
      });
      setRunPlan(data);
      setRunPhase('preview');
    } catch (error) {
      setRunError(errorText(error));
      setRunPhase('error');
    } finally {
      setPlanLoading(false);
    }
  }

  function resetRun() {
    setRunPlan(null);
    setRunPhase('idle');
    setRunResults(null);
    setRunStatus(null);
    setRunError(null);
    setConfirmChecked(false);
    setYesText('');
  }

  async function sendRun(yes: boolean) {
    if (!runPlan) return;
    setRunPhase('running');
    setRunError(null);
    setRunResults(null);
    setRunStatus(null);
    try {
      const data = await apiRequest<RunResponse>('/run', {
        method: 'POST',
        body: JSON.stringify({ goal: runPlan.goal, execute: true, yes }),
      });
      setRunResults(data.results);
      setRunStatus(data.run_status);
      setRunPhase('done');
    } catch (error) {
      if (error instanceof ApiError && error.body && typeof error.body === 'object') {
        const body = error.body as Partial<RunResponse> & { error?: string };
        if (Array.isArray(body.results)) setRunResults(body.results);
        if (body.run_status) setRunStatus(body.run_status);
        setRunError(body.error ?? `Run ${body.run_status ?? `HTTP ${error.status}`}`);
      } else {
        setRunError(errorText(error));
      }
      setRunPhase('error');
    }
  }

  const apiPill =
    api.state === 'ok' ? (
      <span className="pill ok">API connected</span>
    ) : api.state === 'checking' ? (
      <span className="pill warn">Checking...</span>
    ) : (
      <span className="pill bad">API unreachable</span>
    );

  return (
    <div className="shell">
      <aside className="sidebar">
        <div className="brand">
          <span className="brand-mark">J</span>
          <div>
            <strong>DevTools</strong>
            <span>jahid11978 PC system</span>
          </div>
        </div>
        <nav>
          {TABS.map((entry) => (
            <button
              key={entry.id}
              type="button"
              className={tab === entry.id ? 'nav-link active' : 'nav-link'}
              aria-current={tab === entry.id ? 'page' : undefined}
              onClick={() => setTab(entry.id)}
            >
              {entry.label}
            </button>
          ))}
        </nav>
        <div className="sidebar-foot">
          <span className="dot" />
          <span>Read-only console</span>
          <small>No write executor installed</small>
        </div>
      </aside>

      <main className="main">
        <header className="topbar">
          <div>
            <p className="eyebrow">Local developer console</p>
            <h1>DevTools</h1>
          </div>
          <div className="topbar-right">
            {apiPill}
            <button type="button" onClick={() => void checkApi()}>
              {api.state === 'ok' ? 'Refresh' : 'Retry API'}
            </button>
            {api.state === 'error' && (
              <button type="button" className="secondary" onClick={() => void startApi()}>
                Start API
              </button>
            )}
            {api.state === 'ok' && apiManaged && (
              <button type="button" className="secondary" onClick={() => void stopApi()}>
                Stop desktop API
              </button>
            )}
          </div>
        </header>

        <div className="gate">
          <strong>Gate:</strong> this console never bypasses the executor policy. Read-only tools run;
          consequential steps need explicit YES and a write executor. With the current read-only
          executor, consequential runs are blocked.
        </div>

        {tab === 'dashboard' && (
          <section className="view">
            <div className="grid">
              <div className="stat">
                <span className="stat-value">{fleet.counts.agents_listed}</span>
                <span className="stat-label">Agents listed</span>
                <span className="stat-sub">
                  {fleet.counts.agents_live} live / {fleet.counts.agents_planned} planned
                </span>
              </div>
              <div className="stat">
                <span className="stat-value">{fleet.counts.skills_live}</span>
                <span className="stat-label">Skills live</span>
                <span className="stat-sub">{fleet.counts.skills_proposed} proposed</span>
              </div>
              <div className="stat">
                <span className="stat-value">{fleet.counts.tools_ready}</span>
                <span className="stat-label">Tools ready</span>
                <span className="stat-sub">read-only executors wired</span>
              </div>
              <div className="stat">
                <span className="stat-value">
                  {fleet.counts.capabilities}/{fleet.counts.protocols}/{fleet.counts.system_parts}
                </span>
                <span className="stat-label">Catalogs</span>
                <span className="stat-sub">capabilities / protocols / system parts</span>
              </div>
            </div>

            <div className="panel">
              <h2>Local API</h2>
              {api.state === 'ok' ? (
                <>
                  <p>
                    Connected on 127.0.0.1:8765. Counts: {api.status?.agents} agents,{' '}
                    {api.status?.skills} skills, {api.status?.tools} tools.
                  </p>
                  <div className="row">
                    <button type="button" onClick={() => void loadAudit()}>
                      Load audit
                    </button>
                    {apiManaged ? (
                      <button type="button" className="secondary" onClick={() => void stopApi()}>
                        Stop desktop API
                      </button>
                    ) : (
                      <span className="muted">External API — the desktop will not stop it.</span>
                    )}
                  </div>
                </>
              ) : (
                <>
                  <p className="error">{api.message ?? 'The local API is not running.'}</p>
                  <p className="muted">
                    Start it with <code>python -m system serve</code>, then refresh. The desktop app
                    can start it for you.
                  </p>
                  <button type="button" onClick={() => void startApi()}>
                    Start local API
                  </button>
                </>
              )}
            </div>

            <div className="panel">
              <h2>Fleet registry</h2>
              <p className="muted">
                {fleet.agents.length} agents, {fleet.skills.length} skills, {fleet.tools.length} tools.
                Updated {fleet.updated}.
              </p>
              <button type="button" onClick={() => setTab('registry')}>
                Open registry
              </button>
            </div>

            <div className="panel">
              <h2>MCP surface</h2>
              <ul className="chips">
                {fleet.mcp.tools.map((tool) => (
                  <li key={tool}>{tool}</li>
                ))}
              </ul>
              <p className="muted">
                MCP server {fleet.mcp.server} ({fleet.mcp.transport}). The MCP server is separate and
                read-only.
              </p>
            </div>
          </section>
        )}

        {tab === 'registry' && (
          <section className="view">
            <div className="toolbar">
              <div className="segmented">
                {COLLECTIONS.map((entry) => (
                  <button
                    key={entry.id}
                    type="button"
                    className={collection === entry.id ? 'segment active' : 'segment'}
                    onClick={() => {
                      setCollection(entry.id);
                      setSelectedId(null);
                    }}
                  >
                    {entry.label}
                  </button>
                ))}
              </div>
              <input
                type="search"
                value={query}
                placeholder="Search id, name, category, owner..."
                aria-label="Search registry"
                onChange={(event) => setQuery(event.target.value)}
              />
            </div>

            <div className="registry-layout">
              <div className="panel table-panel">
                <h2>{fleet.counts.agents_listed} records</h2>
                {items.length === 0 ? (
                  <p className="empty">No records match “{query}”.</p>
                ) : (
                  <table className="table">
                    <thead>
                      <tr>
                        <th>Name</th>
                        <th>ID</th>
                        <th>Category</th>
                        <th>Owner</th>
                        <th>Status</th>
                        <th>Gate</th>
                      </tr>
                    </thead>
                    <tbody>
                      {items.map((item) => (
                        <tr
                          key={item.id}
                          className={selectedId === item.id ? 'selected' : undefined}
                          onClick={() => setSelectedId(item.id)}
                          style={{ cursor: 'pointer' }}
                        >
                          <td>
                            <strong>{item.name}</strong>
                          </td>
                          <td>{item.id}</td>
                          <td>{text(item.category)}</td>
                          <td>{text(item.owner)}</td>
                          <td>
                            <Tag tone={toneFor(item.status)}>{item.status}</Tag>
                          </td>
                          <td>
                            {item.executor || item.read_only !== undefined ? (
                              <span className="mono">
                                {text(item.executor, 'agent/skill')}
                                {item.read_only === false ? ' · write-capable?' : ' · read-only'}
                              </span>
                            ) : (
                              <span className="muted">n/a</span>
                            )}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                )}
              </div>

              <aside className="panel detail-panel">
                <h2>Record detail</h2>
                {selected ? (
                  <>
                    <h3>{selected.name}</h3>
                    <p className="muted">{selected.id}</p>
                    <dl>
                      <dt>Category</dt>
                      <dd>{text(selected.category)}</dd>
                      <dt>Owner</dt>
                      <dd>{text(selected.owner)}</dd>
                      <dt>Status</dt>
                      <dd>
                        <Tag tone={toneFor(selected.status)}>{selected.status}</Tag>
                      </dd>
                      <dt>Executor</dt>
                      <dd>{text(selected.executor, 'n/a')}</dd>
                      <dt>Read-only</dt>
                      <dd>{text(selected.read_only, 'n/a')}</dd>
                      <dt>Requires YES</dt>
                      <dd>{text(selected.requires_yes, 'n/a')}</dd>
                    </dl>
                    <Json value={selected} />
                  </>
                ) : (
                  <p className="muted">Select a record to inspect its full registry entry.</p>
                )}
              </aside>
            </div>
          </section>
        )}

        {tab === 'audit' && (
          <section className="view">
            <div className="toolbar">
              <label className="inline-label">
                Limit
                <select
                  value={auditLimit}
                  onChange={(event) => setAuditLimit(Number(event.target.value))}
                >
                  <option value={20}>20</option>
                  <option value={50}>50</option>
                  <option value={100}>100</option>
                </select>
              </label>
              <button type="button" onClick={() => void loadAudit()} disabled={audit.loading}>
                {audit.loading ? 'Verifying...' : 'Verify and load'}
              </button>
              <span className="muted">The API verifies the hash chain before returning entries.</span>
            </div>

            {audit.error && <p className="error">{audit.error}</p>}
            {audit.data && (
              <>
                <div className={audit.data.ok ? 'panel ok-panel' : 'panel bad-panel'}>
                  <h2>Audit chain</h2>
                  <p>
                    <strong>{audit.data.ok ? 'Verified' : 'Verification failed'}</strong> —{' '}
                    {audit.data.message}
                  </p>
                  <p className="muted">{audit.data.entries.length} entries returned</p>
                </div>
                {audit.data.ok && (
                  <div className="panel table-panel">
                    <h2>Recent entries</h2>
                    <table className="table">
                      <thead>
                        <tr>
                          <th>Time</th>
                          <th>Mode</th>
                          <th>Status</th>
                          <th>Goal</th>
                          <th>Executor</th>
                          <th>Step</th>
                        </tr>
                      </thead>
                      <tbody>
                        {audit.data.entries.map((entry, index) => {
                          const event = entry.event ?? {};
                          return (
                            <tr key={`${entry.ts}-${index}`}>
                              <td className="mono">{text(entry.ts)}</td>
                              <td>{text(event.mode)}</td>
                              <td>
                                <Tag tone={toneFor(text(event.status))}>{text(event.status)}</Tag>
                              </td>
                              <td>{text(event.goal)}</td>
                              <td className="mono">{text(event.executor, '—')}</td>
                              <td className="mono">{text(event.step, '—')}</td>
                            </tr>
                          );
                        })}
                        {audit.data.entries.length === 0 && (
                          <tr>
                            <td colSpan={6} className="empty">
                              No entries.
                            </td>
                          </tr>
                        )}
                      </tbody>
                    </table>
                  </div>
                )}
              </>
            )}
            {!audit.data && !audit.error && (
              <div className="panel">
                <h2>Audit</h2>
                <p className="muted">
                  Load the recent entries and verify the SHA-256 hash chain. A corrupt or missing log
                  returns a failed verification instead of entries.
                </p>
                <button type="button" onClick={() => void loadAudit()}>
                  Verify and load
                </button>
              </div>
            )}
          </section>
        )}

        {tab === 'plan' && (
          <section className="view">
            <div className="panel">
              <h2>Preview a plan</h2>
              <p className="muted">
                Planning has no side effects. The plan shows the recon/act/verify steps, risk, and
                whether YES is required.
              </p>
              <div className="toolbar">
                <input
                  type="text"
                  value={planGoal}
                  aria-label="Goal to plan"
                  placeholder="e.g. check registry, preview plan for deploy the app"
                  onChange={(event) => setPlanGoal(event.target.value)}
                />
                <button type="button" onClick={() => void previewPlan()} disabled={planLoading}>
                  {planLoading ? 'Planning...' : 'Preview plan'}
                </button>
              </div>
              {planError && <p className="error">{planError}</p>}
            </div>

            {plan && (
              <div className="panel">
                <div className="panel-head">
                  <div>
                    <h2>{plan.goal}</h2>
                    <p className="muted">
                      run {plan.run_id} · {plan.risk} · YES required: {String(plan.requires_yes)} ·{' '}
                      {plan.steps.length} steps
                    </p>
                  </div>
                  <Tag tone={plan.requires_yes ? 'warn' : 'ok'}>
                    {plan.requires_yes ? 'consequential' : 'read'}
                  </Tag>
                </div>
                <table className="table">
                  <thead>
                    <tr>
                      <th>Step</th>
                      <th>Phase</th>
                      <th>Action</th>
                      <th>Agent</th>
                      <th>Skill</th>
                      <th>Tool</th>
                      <th>Executor</th>
                      <th>Description</th>
                    </tr>
                  </thead>
                  <tbody>
                    {plan.steps.map((step) => (
                      <tr key={step.id}>
                        <td className="mono">{step.id}</td>
                        <td>{text(step.phase)}</td>
                        <td>{text(step.action)}</td>
                        <td>{text(step.agent)}</td>
                        <td>{text(step.skill)}</td>
                        <td>{text(step.tool)}</td>
                        <td className="mono">{text(step.executor)}</td>
                        <td>{text(step.description)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
                <button type="button" className="secondary" onClick={() => setTab('run')}>
                  Open in Run
                </button>
              </div>
            )}
          </section>
        )}

        {tab === 'run' && (
          <section className="view">
            <div className="panel">
              <h2>Plan and run a goal</h2>
              <p className="muted">
                Preview first. Read-only steps execute immediately; consequential steps require the
                confirmation below and a write executor. The API and executor gate still decide the
                final result.
              </p>
              <div className="toolbar">
                <input
                  type="text"
                  value={runGoal}
                  aria-label="Goal to run"
                  placeholder="e.g. check registry or delete the activity log"
                  onChange={(event) => {
                    setRunGoal(event.target.value);
                    resetRun();
                  }}
                />
                <button
                  type="button"
                  onClick={() => void previewRun()}
                  disabled={planLoading}
                >
                  {planLoading ? 'Planning...' : 'Preview plan'}
                </button>
              </div>
              {runError && <p className="error">{runError}</p>}
            </div>

            {runPlan && (
              <>
                <div className="panel">
                  <div className="panel-head">
                    <div>
                      <h2>{runPlan.goal}</h2>
                      <p className="muted">
                        run {runPlan.run_id} · {runPlan.risk} · YES required:{' '}
                        {String(runPlan.requires_yes)} · {runPlan.steps.length} steps
                      </p>
                    </div>
                    <Tag tone={runPlan.requires_yes ? 'warn' : 'ok'}>
                      {runPlan.requires_yes ? 'consequential' : 'read'}
                    </Tag>
                  </div>
                  <table className="table">
                    <thead>
                      <tr>
                        <th>Step</th>
                        <th>Phase</th>
                        <th>Action</th>
                        <th>Executor</th>
                        <th>Description</th>
                      </tr>
                    </thead>
                    <tbody>
                      {runPlan.steps.map((step) => (
                        <tr key={step.id}>
                          <td className="mono">{step.id}</td>
                          <td>{text(step.phase)}</td>
                          <td>{text(step.action)}</td>
                          <td className="mono">{text(step.executor)}</td>
                          <td>{text(step.description)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>

                {runPlan.requires_yes ? (
                  <div className="panel warn-panel">
                    <h2>Consequential confirmation</h2>
                    <p>
                      This planner marked the goal consequential. A write executor must be approved
                      separately; with the current read-only executor this will be blocked. Type YES
                      and confirm to send the request.
                    </p>
                    <label>
                      <input
                        type="checkbox"
                        checked={confirmChecked}
                        onChange={(event) => setConfirmChecked(event.target.checked)}
                      />
                      I understand this may change state
                    </label>
                    <input
                      type="text"
                      value={yesText}
                      placeholder="Type YES"
                      aria-label="Type YES to confirm"
                      onChange={(event) => setYesText(event.target.value)}
                    />
                    <div className="row">
                      <button
                        type="button"
                        disabled={
                          !confirmChecked || yesText.trim().toUpperCase() !== 'YES' || runPhase === 'running'
                        }
                        onClick={() => void sendRun(true)}
                      >
                        {runPhase === 'running' ? 'Sending...' : 'Send consequential run'}
                      </button>
                      <button type="button" className="secondary" onClick={resetRun}>
                        Cancel
                      </button>
                    </div>
                  </div>
                ) : (
                  <div className="panel">
                    <h2>Read-only execution</h2>
                    <p className="muted">
                      This plan is classified as read. It will execute the registered read-only
                      executors and write a hash-changed audit entry.
                    </p>
                    <button
                      type="button"
                      onClick={() => void sendRun(false)}
                      disabled={runPhase === 'running'}
                    >
                      {runPhase === 'running' ? 'Running...' : 'Run read-only'}
                    </button>
                  </div>
                )}
              </>
            )}

            {runPhase === 'done' || runPhase === 'error' ? (
              <div className="panel">
                <h2>Result: {runStatus ?? runPhase}</h2>
                {runError && <p className="error">{runError}</p>}
                {runResults && (
                  <table className="table">
                    <thead>
                      <tr>
                        <th>Step</th>
                        <th>Phase</th>
                        <th>Action</th>
                        <th>Status</th>
                        <th>Detail</th>
                      </tr>
                    </thead>
                    <tbody>
                      {runResults.map((result) => (
                        <tr key={result.step_id}>
                          <td className="mono">{result.step_id}</td>
                          <td>{text(result.phase)}</td>
                          <td>{text(result.action)}</td>
                          <td>
                            <Tag tone={toneFor(result.status)}>{result.status}</Tag>
                          </td>
                          <td>{text(result.detail)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                )}
                {runStatus === 'blocked' && (
                  <p className="error">
                    Blocked by the executor gate. A consequential step needs a write-capable executor
                    and explicit approval; this console does not provide either.
                  </p>
                )}
                <button type="button" className="secondary" onClick={resetRun}>
                  Run another goal
                </button>
              </div>
            ) : (
              <div className="panel">
                <h2>Ready</h2>
                <p className="muted">
                  Preview a goal to see its plan. The Run tab does not execute until you choose an
                  action.
                </p>
              </div>
            )}
          </section>
        )}

    {tab === 'settings' && (
      <section className="view">
        <div className="panel">
          <h2>Customize</h2>
          <p className="muted">
            Theme and local API controls. Preferences are stored in this browser; the console stays
            read-only.
          </p>
          <div className="settings-grid">
            <label>
              Theme
              <select value={theme} onChange={(event) => setTheme(event.target.value as Theme)}>
                <option value="system">System</option>
                <option value="light">Light</option>
                <option value="dark">Dark</option>
              </select>
            </label>
            <div className="theme-preview" aria-hidden="true">
              <div className="theme-swatch" />
              <div>
                <strong>Preview</strong>
                <p className="muted">Accent, success, warning, and danger colors.</p>
              </div>
            </div>
          </div>
        </div>

        <div className="panel">
          <h2>Local API</h2>
          {api.state === 'ok' ? (
            <>
              <p>
                Connected on 127.0.0.1:8765. Counts: {api.status?.agents} agents,{' '}
                {api.status?.skills} skills, {api.status?.tools} tools.
              </p>
              <div className="row">
                <button type="button" onClick={() => void loadAudit()}>
                  Load audit
                </button>
                {apiManaged ? (
                  <button type="button" className="secondary" onClick={() => void stopApi()}>
                    Stop desktop API
                  </button>
                ) : (
                  <span className="muted">External API — the desktop will not stop it.</span>
                )}
              </div>
            </>
          ) : (
            <>
              <p className="error">{api.message ?? 'The local API is not running.'}</p>
              <div className="row">
                <button type="button" onClick={() => void startApi()}>
                  Start local API
                </button>
                <button type="button" className="secondary" onClick={() => void checkApi()}>
                  Refresh
                </button>
              </div>
            </>
          )}
        </div>

        <div className="panel">
          <h2>About / gate</h2>
          <dl className="kv">
            <dt>Agents</dt>
            <dd>
              {fleet.counts.agents_listed} listed · {fleet.counts.agents_live} live ·{' '}
              {fleet.counts.agents_planned} planned
            </dd>
            <dt>Skills / tools</dt>
            <dd>
              {fleet.counts.skills_live} live · {fleet.counts.skills_proposed} proposed ·{' '}
              {fleet.counts.tools_ready} ready
            </dd>
            <dt>Execution</dt>
            <dd>Read-only executors only; no write executor is installed.</dd>
            <dt>Deploy</dt>
            <dd>This console cannot deploy or change project state.</dd>
            <dt>Registry updated</dt>
            <dd>{fleet.updated}</dd>
          </dl>
        </div>
      </section>
    )}
      </main>

      <footer className="footer">
        <span>
          Constitution: one human authority Jahid · explicit YES · fail-closed · report-only. This
          console reads the registry and starts/stops the local API through the desktop; it cannot
          deploy or write project state.
        </span>
        <span className="mono">API /api · 127.0.0.1:8765 via local proxy</span>
      </footer>
    </div>
  );
}