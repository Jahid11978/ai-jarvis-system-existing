import { useMemo, useState } from 'react';
import type { ReactNode } from 'react';
import raw from './fleet.json';

type Agent = {
  id: string;
  name: string;
  role: string;
  status: 'live' | 'planned';
  live_status?: string;
  focus?: string;
  requires_yes: boolean;
};

type Item = {
  id: string;
  name: string;
  category: string | null;
  owner: string | null;
  status: string;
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

type BackendAgent = { name: string; status: string };
type BackendResponse = { ok: boolean; agents: BackendAgent[]; reply?: string };

type BackendState =
  | { state: 'idle' }
  | { state: 'loading' }
  | { state: 'ok'; data: BackendResponse }
  | { state: 'error'; message: string };

interface Fleet {
  updated: string;
  agents: Agent[];
  skills: Item[];
  tools: Item[];
  counts: Counts;
  unitemized_catalogs: {
    note: string;
    capabilities: number;
    protocols: number;
    system_parts: number;
    proposed_skills: number;
  };
  mcp: { server: string; transport: string; tools: string[] };
  ci: { validator: string; build: string; deploy: boolean };
  backend: { url: string; checked: string; live_reported: number };
}

const fleet = raw as unknown as Fleet;

type Tab = 'agents' | 'skills' | 'tools' | 'counts' | 'system';

const TABS: { id: Tab; label: string }[] = [
  { id: 'agents', label: 'Agents' },
  { id: 'skills', label: 'Skills' },
  { id: 'tools', label: 'Tools' },
  { id: 'counts', label: 'Counts' },
  { id: 'system', label: 'System' },
];

function Tag({ tone, children }: { tone: 'ok' | 'warn' | 'muted' | 'bad'; children: ReactNode }) {
  return <span className={`tag ${tone}`}>{children}</span>;
}

export default function App() {
  const [tab, setTab] = useState<Tab>('agents');
  const [query, setQuery] = useState('');
  const [backend, setBackend] = useState<BackendState>({ state: 'idle' });

  const filteredAgents = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q) return fleet.agents;
    return fleet.agents.filter((a) =>
      `${a.name} ${a.role} ${a.focus ?? ''}`.toLowerCase().includes(q),
    );
  }, [query]);

  const filteredSkills = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q) return fleet.skills;
    return fleet.skills.filter((s) =>
      `${s.name} ${s.category ?? ''} ${s.owner ?? ''}`.toLowerCase().includes(q),
    );
  }, [query]);

  const filteredTools = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q) return fleet.tools;
    return fleet.tools.filter((t) =>
      `${t.name} ${t.category ?? ''} ${t.owner ?? ''}`.toLowerCase().includes(q),
    );
  }, [query]);

  const overrides = useMemo(() => {
    const map = new Map<string, string>();
    if (backend.state !== 'ok') return map;
    for (const entry of backend.data.agents) {
      const match = fleet.agents.find(
        (a) => a.name.toLowerCase() === entry.name.toLowerCase() || a.id === entry.name.toLowerCase(),
      );
      if (match) map.set(match.id, entry.status);
    }
    return map;
  }, [backend]);

  async function checkBackend() {
    setBackend({ state: 'loading' });
    try {
      const res = await fetch(fleet.backend.url, { headers: { Accept: 'application/json' } });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data = (await res.json()) as BackendResponse;
      setBackend({ state: 'ok', data });
    } catch (error) {
      setBackend({ state: 'error', message: error instanceof Error ? error.message : String(error) });
    }
  }

  const pill =
    backend.state === 'ok' ? (
      <span className="pill ok">{backend.data.agents.length} agents reported</span>
    ) : backend.state === 'loading' ? (
      <span className="pill">Checking...</span>
    ) : backend.state === 'error' ? (
      <span className="pill warn">Backend unreachable</span>
    ) : (
      <span className="pill">Backend not checked</span>
    );

  const showSearch = tab === 'agents' || tab === 'skills' || tab === 'tools';

  return (
    <div className="app">
      <header className="hero">
        <p className="eyebrow">JAHIDS.AI · Founder Jahid · Build by Jahid · Email hidden · Free</p>
        <h1>Fleet Control</h1>
        <p className="sub">
          {fleet.agents.length} agents ({fleet.counts.agents_live} live / {fleet.counts.agents_planned}{' '}
          planned) · {fleet.skills.length} skills · {fleet.tools.length} tools · updated {fleet.updated}
        </p>
        <div className="bar">
          <input
            type="search"
            value={query}
            placeholder={showSearch ? 'Search agents, skills, tools...' : 'Nothing to search in this view'}
            onChange={(event) => setQuery(event.target.value)}
            disabled={!showSearch}
            aria-label="Search fleet"
          />
          <button type="button" onClick={checkBackend}>
            {backend.state === 'loading' ? 'Checking...' : 'Check live backend'}
          </button>
        </div>
        <div className="meta">
          {pill}
          <span className="muted">{fleet.backend.url}</span>
        </div>
      </header>

      <nav className="tabs" aria-label="Fleet sections">
        {TABS.map((t) => (
          <button
            key={t.id}
            type="button"
            className="tab"
            aria-pressed={tab === t.id}
            onClick={() => setTab(t.id)}
          >
            {t.label}
          </button>
        ))}
      </nav>

      <main>
        {tab === 'agents' && (
          <ul className="list">
            {filteredAgents.map((agent) => (
              <li className="row" key={agent.id}>
                <span className="row-main">
                  <strong>{agent.name}</strong>
                  <span className="muted"> · {agent.role}</span>
                  {agent.status === 'live' && agent.focus ? (
                    <span className="focus"> {agent.focus}</span>
                  ) : null}
                </span>
                {agent.status === 'live' ? (
                  <Tag tone={agent.live_status === 'idle' ? 'warn' : 'ok'}>
                    {overrides.get(agent.id) ?? agent.live_status ?? 'offline'}
                  </Tag>
                ) : (
                  <Tag tone="warn">planned</Tag>
                )}
              </li>
            ))}
            {filteredAgents.length === 0 && <li className="empty">No agents match “{query}”.</li>}
          </ul>
        )}

        {tab === 'skills' && (
          <ul className="list">
            {filteredSkills.map((item) => (
              <li className="row" key={item.id}>
                <span className="row-main">
                  <strong>{item.name}</strong>
                  <span className="muted"> · {item.category ?? 'uncategorized'}</span>
                  {item.owner ? <span className="muted"> · {item.owner}</span> : null}
                </span>
                <Tag tone="ok">{item.status}</Tag>
              </li>
            ))}
            {filteredSkills.length === 0 && (
              <li className="empty">No skills match “{query}”.</li>
            )}
          </ul>
        )}

        {tab === 'tools' && (
          <ul className="list">
            {filteredTools.map((item) => (
              <li className="row" key={item.id}>
                <span className="row-main">
                  <strong>{item.name}</strong>
                  <span className="muted"> · {item.category ?? 'uncategorized'}</span>
                  {item.owner ? <span className="muted"> · {item.owner}</span> : null}
                </span>
                <Tag tone="ok">{item.status}</Tag>
              </li>
            ))}
            {filteredTools.length === 0 && <li className="empty">No tools match “{query}”.</li>}
          </ul>
        )}

        {tab === 'counts' && (
          <>
            <div className="grid">
              <div className="stat">
                <span className="stat-value">{fleet.counts.agents_listed}</span>
                <span className="stat-label">Agents listed</span>
              </div>
              <div className="stat">
                <span className="stat-value">
                  {fleet.counts.agents_live} / {fleet.counts.agents_planned}
                </span>
                <span className="stat-label">Live / planned</span>
              </div>
              <div className="stat">
                <span className="stat-value">{fleet.counts.skills_live}</span>
                <span className="stat-label">Skills live</span>
              </div>
              <div className="stat">
                <span className="stat-value">{fleet.counts.tools_ready}</span>
                <span className="stat-label">Tools ready</span>
              </div>
              <div className="stat">
                <span className="stat-value warn">{fleet.counts.skills_proposed}</span>
                <span className="stat-label">Proposed (not live)</span>
              </div>
              <div className="stat">
                <span className="stat-value warn">
                  {fleet.counts.capabilities} / {fleet.counts.protocols} / {fleet.counts.system_parts}
                </span>
                <span className="stat-label">Capabilities / protocols / system</span>
              </div>
            </div>
            <p className="muted">{fleet.unitemized_catalogs.note}</p>
          </>
        )}

        {tab === 'system' && (
          <>
            <dl className="kv">
              <dt>MCP server</dt>
              <dd>
                {fleet.mcp.server} ({fleet.mcp.transport})
              </dd>
              <dt>CI validator</dt>
              <dd>{fleet.ci.validator}</dd>
              <dt>CI build</dt>
              <dd>{fleet.ci.build}</dd>
              <dt>Deploy</dt>
              <dd>{fleet.ci.deploy ? 'enabled' : 'disabled'}</dd>
              <dt>Last backend check</dt>
              <dd>
                {fleet.backend.checked} · {fleet.backend.live_reported} agents reported
              </dd>
            </dl>

            <h3>MCP tools (read-only)</h3>
            <ul className="chips">
              {fleet.mcp.tools.map((tool) => (
                <li key={tool}>{tool}</li>
              ))}
            </ul>

            <button type="button" onClick={checkBackend}>
              Check live backend
            </button>

            {backend.state === 'ok' && <pre className="json">{JSON.stringify(backend.data, null, 2)}</pre>}
            {backend.state === 'error' && <p className="error">{backend.message}</p>}
          </>
        )}
      </main>

      <footer>
        <p>
          Constitution: one human authority Jahid · explicit YES · fail-closed · report-only. This UI
          reads the registry and never starts, stops, or deploys anything.
        </p>
      </footer>
    </div>
  );
}