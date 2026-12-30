#!/usr/bin/env python3
"""Generate index.html from registry/fleet.json.

The page is a single-file, self-contained dashboard: agents, skills by category,
tools, catalog counts, MCP/CI, and a read-only backend check. It is a build
artifact: never hand-edit it. Run this script, then run scripts/validate_fleet.py.
"""

from __future__ import annotations

import json
import pathlib
import sys
from typing import Any

ROOT = pathlib.Path(__file__).resolve().parent.parent
FLEET_PATH = ROOT / "registry" / "fleet.json"
OUT_PATH = ROOT / "index.html"


def inline(data):
    """Keep JSON safe inside a <script> block."""
    return json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")


TEMPLATE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>jahid11978 PC System v3 — Unified Control</title>
<style>
  :root {
    color-scheme: dark;
    --bg: #070912;
    --panel: #0f1424;
    --panel-2: #141a2e;
    --line: #243052;
    --text: #e8eaf6;
    --muted: #8fa0c7;
    --dim: #5d6b92;
    --accent: #00d4ff;
    --accent-2: #7c3aed;
    --green: #00ff88;
    --yellow: #ffd60a;
    --red: #ff3b5c;
    --orange: #ff7b35;
  }
  * { box-sizing: border-box; }
  html, body { margin: 0; min-height: 100%; }
  body {
    font: 14px/1.45 "Segoe UI", system-ui, Arial, sans-serif;
    color: var(--text);
    background:
      radial-gradient(1100px 600px at 10% -10%, rgba(0,212,255,.14), transparent 60%),
      radial-gradient(900px 500px at 100% 0%, rgba(124,58,237,.16), transparent 55%),
      var(--bg);
  }
  a { color: var(--accent); }
  .wrap { max-width: 1280px; margin: 0 auto; padding: 26px 18px 60px; }
  header { display: flex; justify-content: space-between; gap: 20px; align-items: flex-start; flex-wrap: wrap; margin-bottom: 20px; }
  .eyebrow { color: var(--accent); font-size: 11px; letter-spacing: .18em; text-transform: uppercase; font-weight: 700; }
  h1 { margin: 6px 0 4px; font-size: clamp(28px, 4vw, 46px); line-height: 1.05; letter-spacing: -.02em; }
  .sub { color: var(--muted); margin: 0; max-width: 760px; }
  .hero-status { display: flex; gap: 8px; flex-wrap: wrap; justify-content: flex-end; }
  .pill { border: 1px solid var(--line); background: rgba(15,20,36,.8); border-radius: 999px; padding: 7px 11px; color: var(--muted); font-size: 12px; }
  .pill strong { color: var(--text); }
  .pill.good { border-color: rgba(0,255,136,.45); color: var(--green); }
  .toolbar { display: flex; gap: 10px; flex-wrap: wrap; align-items: center; margin: 18px 0 14px; }
  input[type="search"] {
    flex: 1 1 320px; min-width: 220px; padding: 12px 14px; border-radius: 12px;
    border: 1px solid var(--line); background: var(--panel); color: var(--text); font: inherit;
  }
  input[type="search"]:focus { outline: 2px solid rgba(0,212,255,.5); border-color: var(--accent); }
  button {
    font: inherit; font-weight: 700; padding: 11px 15px; border-radius: 12px;
    border: 1px solid rgba(0,212,255,.45); background: linear-gradient(180deg, rgba(0,212,255,.18), rgba(0,212,255,.08));
    color: var(--text); cursor: pointer;
  }
  button:hover { border-color: var(--accent); }
  button.secondary { border-color: var(--line); background: var(--panel-2); color: var(--muted); }
  .filters { display: flex; gap: 7px; flex-wrap: wrap; }
  .filters button { padding: 8px 11px; border-radius: 999px; font-size: 12px; font-weight: 600; }
  .filters button.active { background: var(--accent); color: #041018; border-color: var(--accent); }
  .stats { display: grid; grid-template-columns: repeat(auto-fit, minmax(170px, 1fr)); gap: 12px; margin: 14px 0 20px; }
  .stat { background: linear-gradient(180deg, rgba(20,26,46,.95), rgba(15,20,36,.95)); border: 1px solid var(--line); border-radius: 16px; padding: 14px; }
  .stat .label { color: var(--muted); font-size: 11px; text-transform: uppercase; letter-spacing: .1em; }
  .stat .value { font-size: 24px; font-weight: 800; margin-top: 4px; }
  .stat .note { color: var(--dim); font-size: 12px; margin-top: 3px; }
  .layout { display: grid; grid-template-columns: minmax(0, 1.45fr) minmax(320px, .85fr); gap: 16px; align-items: start; }
  .card { background: linear-gradient(180deg, rgba(15,20,36,.96), rgba(11,15,28,.96)); border: 1px solid var(--line); border-radius: 20px; padding: 18px; box-shadow: 0 18px 50px rgba(0,0,0,.22); }
  .card h2 { margin: 0 0 12px; font-size: 18px; display: flex; justify-content: space-between; gap: 12px; align-items: baseline; }
  .card h2 span { color: var(--dim); font-size: 12px; font-weight: 500; }
  .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(230px, 1fr)); gap: 12px; }
  .agent, .tool { background: var(--panel-2); border: 1px solid var(--line); border-radius: 14px; padding: 13px; min-width: 0; }
  .agent .head, .tool .head { display: flex; justify-content: space-between; gap: 10px; align-items: flex-start; }
  .agent .name, .tool .name { font-weight: 800; }
  .agent .role, .tool .meta { color: var(--muted); font-size: 12px; margin-top: 2px; }
  .agent .specialty { color: var(--text); font-size: 12px; margin-top: 8px; }
  .agent .scope { color: var(--muted); font-size: 12px; margin-top: 4px; }
  .badge { display: inline-flex; align-items: center; gap: 5px; border-radius: 999px; padding: 3px 8px; font-size: 10px; text-transform: uppercase; letter-spacing: .06em; font-weight: 800; white-space: nowrap; }
  .badge.live { color: var(--green); background: rgba(0,255,136,.1); border: 1px solid rgba(0,255,136,.35); }
  .badge.working { color: var(--accent); background: rgba(0,212,255,.1); border: 1px solid rgba(0,212,255,.35); }
  .badge.idle { color: var(--yellow); background: rgba(255,214,10,.1); border: 1px solid rgba(255,214,10,.35); }
  .badge.online { color: var(--green); background: rgba(0,255,136,.1); border: 1px solid rgba(0,255,136,.35); }
  .badge.wired { color: var(--green); background: rgba(0,255,136,.1); border: 1px solid rgba(0,255,136,.35); }
  .badge.unwired { color: var(--yellow); background: rgba(255,214,10,.1); border: 1px solid rgba(255,214,10,.35); }
  .badge.neutral { color: var(--muted); background: rgba(143,160,199,.1); border: 1px solid rgba(143,160,199,.3); }
  .mono { font-family: ui-monospace, SFMono-Regular, Consolas, monospace; font-size: 11px; color: var(--muted); }
  .tags { display: flex; flex-wrap: wrap; gap: 5px; margin-top: 9px; }
  .tag { border: 1px solid var(--line); background: rgba(7,9,18,.5); color: var(--muted); border-radius: 7px; padding: 2px 6px; font-size: 10px; }
  .skills { display: grid; gap: 8px; }
  .skill { display: flex; justify-content: space-between; gap: 12px; align-items: flex-start; padding: 9px 10px; border: 1px solid rgba(36,48,82,.7); border-radius: 10px; background: rgba(20,26,46,.45); }
  .skill .left { min-width: 0; }
  .skill .id { color: var(--accent); font-family: ui-monospace, SFMono-Regular, Consolas, monospace; font-size: 11px; }
  .skill .name { font-weight: 700; }
  .skill .owner { color: var(--muted); font-size: 11px; }
  .skill .right { text-align: right; flex: 0 0 auto; }
  .tools { display: grid; grid-template-columns: repeat(auto-fit, minmax(190px, 1fr)); gap: 9px; }
  .tool .meta { color: var(--muted); font-size: 11px; margin-top: 3px; }
  .tool .tags { margin-top: 7px; }
  .catalog-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: 12px; }
  .catalog-box { background: var(--panel-2); border: 1px solid var(--line); border-radius: 14px; padding: 14px; }
  .catalog-box .big { font-size: 26px; font-weight: 800; }
  .catalog-box .label { color: var(--muted); font-size: 12px; }
  .rows { display: grid; gap: 7px; margin-top: 12px; }
  .row { display: flex; justify-content: space-between; gap: 12px; padding: 7px 0; border-top: 1px solid rgba(36,48,82,.7); font-size: 13px; }
  .row:first-child { border-top: 0; }
  .row .k { color: var(--muted); }
  .row .v { text-align: right; }
  pre { white-space: pre-wrap; word-break: break-word; background: #080b14; border: 1px solid var(--line); border-radius: 14px; padding: 14px; color: #b9c6e8; font-size: 12px; }
  #out { min-height: 70px; margin-top: 16px; }
  footer { margin-top: 24px; color: var(--dim); font-size: 12px; display: flex; justify-content: space-between; gap: 16px; flex-wrap: wrap; }
  .hidden { display: none !important; }
  .empty { color: var(--dim); padding: 14px; border: 1px dashed var(--line); border-radius: 12px; text-align: center; }
  @media (max-width: 860px) { .layout { grid-template-columns: 1fr; } header { align-items: flex-start; } .hero-status { justify-content: flex-start; } }
</style>
</head>
<body>
<div class="wrap">
  <header>
    <div>
      <div class="eyebrow">jahid11978 · PC System v3 · Unified Control</div>
      <h1>One system. Every agent, assistant, worker, and bot.</h1>
      <p class="sub">Registry-driven dashboard for 20 live agents, 27 skills across four categories, 28 tools, catalog slots, and the read-only local core. Build by Jahid · Email hidden · Free forever · No payment · No card.</p>
    </div>
    <div class="hero-status">
      <span class="pill good"><strong>20/20</strong> agents live</span>
      <span class="pill"><strong>27</strong> skills · 7/7/7/6</span>
      <span class="pill"><strong>14/28</strong> tools wired</span>
      <span class="pill"><strong>198</strong> cataloged</span>
    </div>
  </header>

  <div class="toolbar">
    <input id="q" type="search" placeholder="Search agents, skills, tools, owners, categories, statuses...">
    <div id="filters" class="filters" aria-label="Filter"></div>
    <button id="check" class="secondary" type="button">Check live backend</button>
  </div>

  <section class="stats" id="stats" aria-label="Summary"></section>

  <div class="layout">
    <section class="card" id="agentsCard">
      <h2>Agents <span id="agentsCount"></span></h2>
      <div id="agents" class="grid"></div>
    </section>

    <aside>
      <section class="card" id="skillsCard">
        <h2>Skills <span id="skillsCount"></span></h2>
        <div id="skills" class="skills"></div>
      </section>
      <section class="card" id="toolsCard" style="margin-top:16px">
        <h2>Tools <span id="toolsCount"></span></h2>
        <div id="tools" class="tools"></div>
      </section>
    </aside>
  </div>

  <section class="card" id="catalogsCard" style="margin-top:16px">
    <h2>Catalogs &amp; proposed <span id="catalogsCount"></span></h2>
    <div id="catalogs"></div>
  </section>

  <section class="card" id="slotsCard" style="margin-top:16px">
    <h2>Catalog &amp; proposed slots <span id="slotsCount"></span></h2>
    <div id="slots"></div>
  </section>

  <section class="card" id="systemCard" style="margin-top:16px">
    <h2>System · MCP · CI</h2>
    <div id="system"></div>
  </section>

  <pre id="out">Read-only dashboard. No execute/deploy action is available here. Press “Check live backend” for a read-only backend status.</pre>

  <footer>
    <span>Constitution: one human authority Jahid · explicit YES · fail-closed · report-only PC check.</span>
    <span>Generated from <span class="mono">registry/fleet.json</span> · __UPDATED__</span>
  </footer>
</div>

<script>
const FLEET = __DATA__;
const $ = (id) => document.getElementById(id);
const CATEGORIES = ["Agents", "Assistants", "Workers", "Bots"];
const state = { query: "", filter: "All" };

function el(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

function badge(text, cls) {
  return el("span", "badge " + cls, text);
}

function tags(values) {
  const wrap = el("div", "tags");
  (values || []).forEach(value => wrap.appendChild(el("span", "tag", String(value))));
  return wrap;
}

function row(label, value) {
  const line = el("div", "row");
  line.appendChild(el("span", "k", label));
  line.appendChild(el("span", "v", value));
  return line;
}

function haystack(...parts) {
  return parts.filter(Boolean).join(" ").toLowerCase();
}

function matches(item) {
  const q = state.query.trim().toLowerCase();
  if (!q) return true;
  return haystack(
    item.id, item.name, item.owner, item.category, item.role,
    item.status, item.live_status, item.specialty, item.scope,
    item.permissions, item.tools, item.executor, item.description
  ).toLowerCase().includes(q);
}

function setVisible(card, visible) {
  if (card) card.classList.toggle("hidden", !visible);
}

function renderFilters() {
  const wrap = $("filters");
  wrap.replaceChildren();
  ["All", "Agents", "Assistants", "Workers", "Bots", "Tools", "Catalogs", "Proposed"].forEach(name => {
    const button = el("button", name === state.filter ? "active" : "", name);
    button.type = "button";
    button.addEventListener("click", () => {
      state.filter = name;
      renderFilters();
      render();
    });
    wrap.appendChild(button);
  });
}

function renderStats() {
  const c = FLEET.counts || {};
  const wired = FLEET.tools.filter(t => t.executor || t.read_only).length;
  const unwired = FLEET.tools.length - wired;
  const skills = FLEET.skills || [];
  const byCategory = {};
  CATEGORIES.forEach(name => { byCategory[name] = skills.filter(s => s.category === name).length; });

  const boxes = [
    ["Agents", c.agents_listed ?? FLEET.agents.length, `${c.agents_live ?? 0} live / ${c.agents_planned ?? 0} planned`],
    ["Skills", skills.length, `Agents ${byCategory.Agents} · Assistants ${byCategory.Assistants} · Workers ${byCategory.Workers} · Bots ${byCategory.Bots}`],
    ["Tools", FLEET.tools.length, `${wired} wired / ${unwired} unwired`],
    ["Catalog slots", (FLEET.unitemized_catalogs && FLEET.unitemized_catalogs.total) || 198, "198 cataloged · 0 live"],
    ["Proposed skills", c.skills_proposed ?? 120, "120 proposed · 0 live"],
  ];
  const wrap = $("stats");
  wrap.replaceChildren();
  boxes.forEach(([label, value, note]) => {
    const box = el("div", "stat");
    box.appendChild(el("div", "label", label));
    box.appendChild(el("div", "value", String(value)));
    box.appendChild(el("div", "note", note));
    wrap.appendChild(box);
  });
}

function renderAgents() {
  const wrap = $("agents");
  wrap.replaceChildren();
  const agents = (FLEET.agents || []).filter(a => state.filter === "All" || state.filter === "Agents");
  $("agentsCount").textContent = `${agents.filter(a => a.status === "live").length}/${agents.length} live`;
  agents.filter(matches).forEach(agent => {
    const card = el("div", "agent");
    const head = el("div", "head");
    const left = el("div");
    left.appendChild(el("div", "name", agent.name || agent.id));
    left.appendChild(el("div", "role", `${agent.role || "Agent"} · ${agent.id}`));
    head.appendChild(left);
    const status = agent.status === "live" ? (agent.live_status || "online") : "planned";
    head.appendChild(badge(status, agent.status === "live" ? (agent.live_status || "online") : "neutral"));
    card.appendChild(head);
    if (agent.specialty) card.appendChild(el("div", "specialty", agent.specialty));
    if (agent.scope) card.appendChild(el("div", "scope", agent.scope));
    const meta = [];
    if (agent.permissions) meta.push(...agent.permissions);
    if (agent.tools) meta.push(...agent.tools.map(t => "tool:" + t));
    card.appendChild(tags(meta));
    wrap.appendChild(card);
  });
  if (!wrap.children.length) wrap.appendChild(el("div", "empty", "No agents match this filter."));
}

function renderSkills() {
  const wrap = $("skills");
  wrap.replaceChildren();
  const skills = (FLEET.skills || []).slice().sort((a, b) => {
    const ca = CATEGORIES.indexOf(a.category);
    const cb = CATEGORIES.indexOf(b.category);
    return (ca < 0 ? 99 : ca) - (cb < 0 ? 99 : cb) || a.id.localeCompare(b.id);
  });
  const categoryFilter = CATEGORIES.includes(state.filter) ? state.filter : null;
  const visible = skills.filter(skill =>
    (!categoryFilter || skill.category === categoryFilter) && matches(skill)
  );
  CATEGORIES.forEach(category => {
    const items = visible.filter(s => s.category === category);
    if (!items.length && state.query) return;
    if (!items.length) return;
    wrap.appendChild(el("div", "mono", `${category} · ${items.length}`));
    items.forEach(skill => {
      const line = el("div", "skill");
      const left = el("div", "left");
      left.appendChild(el("div", null, `${skill.id} · `));
      left.appendChild(el("span", "name", skill.name || skill.id));
      left.appendChild(el("div", "owner", skill.owner || "—"));
      const right = el("div", "right");
      right.appendChild(badge(skill.status || "ready", "live"));
      right.appendChild(el("div", "mono", skill.spec || ""));
      line.appendChild(left);
      line.appendChild(right);
      wrap.appendChild(line);
    });
  });
  if (!wrap.children.length) wrap.appendChild(el("div", "empty", "No skills match this filter."));
  $("skillsCount").textContent = `${(FLEET.skills || []).length} total`;
}

function renderTools() {
  const wrap = $("tools");
  wrap.replaceChildren();
  const tools = (FLEET.tools || []).slice().sort((a, b) => a.id.localeCompare(b.id));
  const visible = tools.filter(tool => (state.filter === "All" || state.filter === "Tools") && matches(tool));
  visible.forEach(tool => {
    const wired = Boolean(tool.executor || tool.read_only);
    const card = el("div", "tool");
    const head = el("div", "head");
    const left = el("div");
    left.appendChild(el("div", "name", tool.name || tool.id));
    left.appendChild(el("div", "meta", `${tool.id} · ${tool.category || "Tool"}`));
    head.appendChild(left);
    head.appendChild(badge(wired ? "wired" : "unwired", wired ? "wired" : "unwired"));
    card.appendChild(head);
    if (tool.description) card.appendChild(el("div", "meta", tool.description));
    card.appendChild(tags(wired ? [tool.executor || "read-only", "read-only"] : ["needs credentials", "approval", "not wired"]));
    wrap.appendChild(card);
  });
  if (!wrap.children.length) wrap.appendChild(el("div", "empty", "No tools match this filter."));
  $("toolsCount").textContent = `${FLEET.tools.filter(t => t.executor || t.read_only).length}/${FLEET.tools.length} wired`;
}

function renderSlots() {
  const wrap = $("slots");
  wrap.replaceChildren();

  const u = FLEET.unitemized_catalogs || {};
  const c = u.counts || u;
  const catalogEntries = (FLEET.catalog_entries || []).reduce((map, entry) => {
    map[entry.id] = entry;
    return map;
  }, {});
  const groups = [
    ["Capabilities", "CAP", c.capabilities ?? 90],
    ["Protocols", "PRT", c.protocols ?? 48],
    ["System parts", "SYS", c.system_parts ?? 60],
  ];
  groups.forEach(([label, prefix, count]) => {
    const details = el("details");
    const last = String(count).padStart(3, "0");
    details.appendChild(el("summary", null, `${label} · ${prefix}-001…${prefix}-${last} · ${count} cataloged`));
    const box = el("div", "rows");
    for (let i = 1; i <= count; i += 1) {
      const id = `${prefix}-${String(i).padStart(3, "0")}`;
      const entry = catalogEntries[id];
      box.appendChild(row(id, entry ? `${entry.name} · cataloged` : "source-required"));
    }
    details.appendChild(box);
    wrap.appendChild(details);
  });

  const proposedEntries = (FLEET.proposed_entries || []).reduce((map, entry) => {
    map[entry.id] = entry;
    return map;
  }, {});
  const p = FLEET.proposed_index?.counts || FLEET.proposed?.counts || {};
  const total = p.total ?? 120;
  const categoryCount = p.categories ?? 12;
  const per = p.per_category ?? 10;
  for (let category = 1; category <= categoryCount; category += 1) {
    const first = (category - 1) * per + 1;
    const last = category * per;
    const details = el("details");
    details.appendChild(el("summary", null, `Proposed ${String(category).padStart(2, "0")} · ${first}…${last} · ${per} proposals`));
    const box = el("div", "rows");
    for (let index = first; index <= last; index += 1) {
      const id = `JAHID11978-${String(index).padStart(3, "0")}`;
      const entry = proposedEntries[id];
      box.appendChild(row(id, entry ? `${entry.name} · proposed — not live` : "proposed — not live"));
    }
    details.appendChild(box);
    wrap.appendChild(details);
  }
  const catalogTotal = (c.capabilities ?? 90) + (c.protocols ?? 48) + (c.system_parts ?? 60);
  $("slotsCount").textContent = `${total + catalogTotal} total slots · ${total} proposed · ${catalogTotal} cataloged`;
}

function renderCatalogs() {
  const wrap = $("catalogs");
  wrap.replaceChildren();
  const c = FLEET.unitemized_catalogs || {};
  const counts = c.counts || {};
  const catalogCounts = (FLEET.catalog_index?.counts || counts);
  const boxes = [
    ["Capabilities", catalogCounts.capabilities ?? 90, "cataloged"],
    ["Protocols", catalogCounts.protocols ?? 48, "cataloged"],
    ["System parts", catalogCounts.system_parts ?? 60, "cataloged"],
    ["Cataloged", catalogCounts.named ?? 198, "not live"],
    ["Live", catalogCounts.live ?? 0, "none live"],
  ];
  const grid = el("div", "catalog-grid");
  boxes.forEach(([label, value, note]) => {
    const box = el("div", "catalog-box");
    box.appendChild(el("div", "big", String(value)));
    box.appendChild(el("div", "label", label));
    box.appendChild(el("div", "note", note));
    grid.appendChild(box);
  });
  wrap.appendChild(grid);
  const rows = el("div", "rows");
  rows.appendChild(row("Proposed skills (not live)", FLEET.counts?.skills_proposed ?? 120));
  const proposed = FLEET.proposed_index || FLEET.proposed || {counts: {}};
  rows.appendChild(row("Proposed slots", `${proposed.counts?.named ?? 0}/120 proposed · ${proposed.counts?.live ?? 0} live`));
  rows.appendChild(row("Catalog note", c.note || "Catalog entries come from catalogs/source.json; none are live."));
  rows.appendChild(row("Registry counts", JSON.stringify(FLEET.counts || {})));
  wrap.appendChild(rows);
  $("catalogsCount").textContent = `${catalogCounts.named ?? 198} cataloged · ${catalogCounts.live ?? 0} live`;
}

function renderSystem() {
  const wrap = $("system");
  wrap.replaceChildren();
  const backend = FLEET.backend || {};
  const mcp = FLEET.mcp || {};
  const ci = FLEET.ci || {};
  const rowsBox = el("div", "rows");
  rowsBox.appendChild(row("Backend", backend.url || "—"));
  rowsBox.appendChild(row("Last checked", `${backend.checked || "—"} · ${backend.live_reported ?? "—"} agents reported`));
  rowsBox.appendChild(row("MCP", `${mcp.server || "—"} · ${mcp.transport || "—"}`));
  rowsBox.appendChild(row("MCP tools", (mcp.tools || []).join(", ") || "—"));
  rowsBox.appendChild(row("CI", `${ci.validator || "—"} · deploy: ${ci.deploy || "—"}`));
  rowsBox.appendChild(row("Deploy guard", "target/environment/rollback + owner YES; no deploy bundled"));
  wrap.appendChild(rowsBox);
  wrap.appendChild(el("p", "mono", "This page is read-only. It does not execute tools, deploy, push, or change system state."));
}

function render() {
  renderStats();
  renderAgents();
  renderSkills();
  renderTools();
  renderCatalogs();
  renderSlots();
  renderSystem();

  const filter = state.filter;
  const showAgents = filter === "All" || filter === "Agents";
  const showSkills = filter === "All" || filter === "Agents" || CATEGORIES.includes(filter);
  const showTools = filter === "All" || filter === "Tools";
  const showCatalogs = filter === "All" || filter === "Catalogs" || filter === "Proposed";
  setVisible($("agentsCard"), showAgents);
  setVisible($("skillsCard"), showSkills);
  setVisible($("toolsCard"), showTools);
  setVisible($("catalogsCard"), showCatalogs);
  setVisible($("slotsCard"), filter === "All" || filter === "Catalogs" || filter === "Proposed");
  setVisible($("systemCard"), filter === "All" || filter === "Catalogs");
}

$("q").addEventListener("input", (event) => {
  state.query = event.target.value;
  render();
});

$("check").addEventListener("click", async () => {
  const out = $("out");
  out.textContent = "Checking live backend...";
  try {
    const response = await fetch(FLEET.backend.url, { cache: "no-store" });
    const body = await response.json();
    out.textContent = JSON.stringify(body, null, 2);
  } catch (error) {
    out.textContent = "Backend check failed: " + error;
  }
});

renderFilters();
render();
</script>
</body>
</html>
"""


def _catalog_entries() -> list[dict[str, Any]]:
    entries: list[dict[str, Any]] = []
    for folder, prefix, count in (
        ("capabilities", "CAP", 90),
        ("protocols", "PRT", 48),
        ("system_parts", "SYS", 60),
    ):
        for index in range(1, count + 1):
            path = ROOT / "catalogs" / folder / f"{index:03d}.json"
            if path.exists():
                entry = json.loads(path.read_text(encoding="utf-8"))
                entries.append({
                    "id": entry.get("id", f"{prefix}-{index:03d}"),
                    "name": entry.get("name"),
                    "status": entry.get("status"),
                    "group": entry.get("group"),
                    "description": entry.get("description"),
                })
    return entries


def _proposed_entries() -> list[dict[str, Any]]:
    entries: list[dict[str, Any]] = []
    for path in sorted((ROOT / "proposed").glob("JAHID11978-*.json")):
        entry = json.loads(path.read_text(encoding="utf-8"))
        entries.append({
            "id": entry.get("id"),
            "name": entry.get("name"),
            "status": entry.get("status"),
            "category": entry.get("category"),
            "description": entry.get("description"),
        })
    return entries


def build(fleet: dict[str, Any]) -> str:
    catalog_index_path = ROOT / "catalogs" / "index.json"
    proposed_index_path = ROOT / "proposed" / "index.json"
    data = {
        "updated": fleet["updated"],
        "agents": fleet["agents"],
        "skills": fleet["skills"],
        "tools": fleet["tools"],
        "counts": fleet["counts"],
        "unitemized_catalogs": fleet["unitemized_catalogs"],
        "catalog_index": (lambda path: json.loads(path.read_text(encoding="utf-8")) if path.exists() else {"counts": {}})(catalog_index_path),
        "proposed_index": (lambda path: json.loads(path.read_text(encoding="utf-8")) if path.exists() else {"counts": {}})(proposed_index_path),
        "catalog_entries": _catalog_entries(),
        "proposed_entries": _proposed_entries(),
        "mcp": fleet["mcp"],
        "ci": fleet["ci"],
        "backend": fleet["backend"],
        "proposed": (lambda path: json.loads(path.read_text(encoding="utf-8")) if path.exists() else {"counts": {}})(ROOT / "proposed" / "index.json"),
    }
    return (
        TEMPLATE.replace("__DATA__", inline(data))
        .replace("__UPDATED__", fleet["updated"])
    )


def main() -> int:
    fleet = json.loads(FLEET_PATH.read_text(encoding="utf-8"))
    html = build(fleet)
    OUT_PATH.write_text(html, encoding="utf-8")
    print(f"wrote {OUT_PATH.relative_to(ROOT)} ({len(html)} bytes) from {FLEET_PATH.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())