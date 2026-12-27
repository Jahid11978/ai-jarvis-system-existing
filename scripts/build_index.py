#!/usr/bin/env python3
"""Generate index.html from registry/fleet.json.

The page is a build artifact: never hand-edit it. Run this script, then run
scripts/validate_fleet.py, which fails if index.html differs from this output.
"""

import json
import pathlib
import sys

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
<title>jahid11978 PC System v3 — Build by Jahid</title>
<style>
body{margin:0;font-family:Segoe UI,Arial,sans-serif;background:#120b02;color:#fff7e6}
main{max-width:1180px;margin:auto;padding:36px 20px}
h1{color:#ffb52e;font-size:40px;margin:0}
.sub{color:#ffd98a}
input{width:100%;box-sizing:border-box;padding:14px;border-radius:12px;border:1px solid #8a5a00;background:#241603;color:#fff7e6;font-size:16px;margin:20px 0}
button{background:#ffb52e;border:0;border-radius:12px;padding:12px 18px;font-weight:700;cursor:pointer;color:#241603}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:16px}
.card{background:#241603;border:1px solid #8a5a00;border-radius:16px;padding:18px}
.card h2{margin:0 0 10px;font-size:18px;color:#ffb52e}
.ok{color:#7dff9a;font-weight:700}
.warn{color:#ffd166;font-weight:700}
.muted{color:#c9b48a}
pre{white-space:pre-wrap;background:#1a1002;padding:14px;border-radius:12px;overflow:auto}
.row{display:flex;justify-content:space-between;gap:10px;padding:5px 0;border-top:1px solid #3a2608;font-size:14px}
.row:first-child{border-top:0}
.tag{font-size:11px;text-transform:uppercase;letter-spacing:.04em;white-space:nowrap}
footer{margin-top:30px;color:#ffd98a}
</style>
</head>
<body>
<main>
  <h1>⚡ jahid11978 PC System v3</h1>
  <p class="sub">My own PC system · Founder Jahid · Build by Jahid · Email hidden · Free forever · No payment · No card</p>
  <input id="q" placeholder="Search agents, skills, tools, counts, protocols...">
  <button id="check" type="button">Check live backend</button>
  <pre id="out">Generated from registry/fleet.json (__UPDATED__). __TOTAL_AGENTS__ agents (__LIVE_AGENTS__ live, __PLANNED_AGENTS__ planned), 27 skills, 28 tools. Press the button for a live backend read.</pre>
  <div class="grid" id="grid"></div>
  <footer>Constitution: one human authority Jahid · explicit YES · fail-closed · report-only PC check</footer>
</main>
<script>
const FLEET = __DATA__;

const grid = document.getElementById("grid");
const out = document.getElementById("out");
const liveNodes = new Map();

function el(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

function row(label, valueNode) {
  const line = el("div", "row");
  line.appendChild(el("span", null, label));
  if (valueNode) line.appendChild(valueNode);
  return line;
}

function tag(text, cls) {
  return el("span", "tag " + cls, text);
}

function agentRows() {
  const wrap = el("div");
  FLEET.agents.forEach(a => {
    let state;
    if (a.status === "live") {
      state = tag(a.live_status || "offline", a.live_status === "idle" ? "warn" : "ok");
      liveNodes.set(a.id, state);
    } else {
      state = tag("planned", "warn");
    }
    wrap.appendChild(row(a.name + " · " + a.role + " · " + (a.scope || a.focus || ""), state));
  });
  return wrap;
}

function listRows(items, withOwner) {
  const wrap = el("div");
  items.forEach(item => {
    const label = withOwner
      ? item.name + " · " + item.category + (item.owner ? " · " + item.owner : "")
      : item.name + " · " + item.category;
    wrap.appendChild(row(label, tag(item.status || "ready", "ok")));
  });
  return wrap;
}

function card(title, body) {
  const section = el("section", "card");
  section.appendChild(el("h2", null, title));
  section.appendChild(body);
  return section;
}

function buildCards() {
  // All dynamic text is set with textContent; no HTML is parsed from data.
  grid.replaceChildren();

  grid.appendChild(card("Agents — __LIVE_AGENTS__ live / __PLANNED_AGENTS__ planned", agentRows()));
  grid.appendChild(card("Skills — 27 live", listRows(FLEET.skills, true)));
  grid.appendChild(card("Tools — 28 ready", listRows(FLEET.tools, false)));

  const countsBody = el("div");
  const c = FLEET.counts;
  countsBody.appendChild(row("Agents listed", el("span", "ok", String(c.agents_listed))));
  countsBody.appendChild(row("Agents live / planned", el("span", null, c.agents_live + " / " + c.agents_planned)));
  countsBody.appendChild(row("Skills live", el("span", "ok", String(c.skills_live))));
  countsBody.appendChild(row("Tools ready", el("span", "ok", String(c.tools_ready))));
  countsBody.appendChild(row("Proposed skills (not live)", el("span", "warn", String(c.skills_proposed))));
  countsBody.appendChild(row("Capabilities / protocols / system parts", el("span", "warn", c.capabilities + " / " + c.protocols + " / " + c.system_parts)));
  countsBody.appendChild(el("p", "muted", FLEET.unitemized_catalogs.note));
  grid.appendChild(card("Counts", countsBody));

  const systemBody = el("div");
  systemBody.appendChild(row("MCP server", el("span", null, FLEET.mcp.server + " (" + FLEET.mcp.transport + ")")));
  systemBody.appendChild(row("MCP tools", el("span", null, FLEET.mcp.tools.join(", "))));
  systemBody.appendChild(row("CI", el("span", null, FLEET.ci.validator + " · deploy: " + FLEET.ci.deploy)));
  systemBody.appendChild(row("Backend", el("span", null, FLEET.backend.url)));
  systemBody.appendChild(row("Last checked", el("span", null, FLEET.backend.checked + " · " + FLEET.backend.live_reported + " agents reported")));
  grid.appendChild(card("System + MCP + CI", systemBody));

  const pcBody = el("div");
  pcBody.appendChild(row("PC jahid", tag("online", "ok")));
  pcBody.appendChild(row("Teams / OneDrive", tag("syncing", "ok")));
  pcBody.appendChild(row("PC check", tag("report-only", "warn")));
  pcBody.appendChild(row("Rule", el("span", "muted", "Explicit Jahid YES before execution; stop nothing without it.")));
  grid.appendChild(card("PC + rules", pcBody));
}

function applyStatus(pairs) {
  pairs.forEach(pair => {
    const node = liveNodes.get(pair[0]);
    if (node) node.textContent = pair[1] || "offline";
  });
}

document.getElementById("q").oninput = event => {
  const f = event.target.value.toLowerCase();
  [...grid.children].forEach(section => {
    section.style.display = section.textContent.toLowerCase().includes(f) ? "" : "none";
  });
};

document.getElementById("check").onclick = async () => {
  out.textContent = "Checking...";
  try {
    const res = await fetch(FLEET.backend.url);
    const data = await res.json();
    const pairs = (data.agents || []).map(agent => {
      const match = FLEET.agents.find(a =>
        a.name.toLowerCase() === agent.name.toLowerCase() || a.id === agent.name.toLowerCase());
      return [match ? match.id : agent.name, agent.status];
    });
    applyStatus(pairs);
    out.textContent = JSON.stringify(data, null, 2);
  } catch (err) {
    out.textContent = "Backend check failed from browser: " + err;
  }
};

buildCards();
</script>
</body>
</html>
"""


def build(fleet):
    data = {
        "updated": fleet["updated"],
        "agents": fleet["agents"],
        "skills": fleet["skills"],
        "tools": fleet["tools"],
        "counts": fleet["counts"],
        "unitemized_catalogs": fleet["unitemized_catalogs"],
        "mcp": fleet["mcp"],
        "ci": fleet["ci"],
        "backend": fleet["backend"],
    }
    live = sum(1 for agent in fleet.get("agents", []) if agent.get("status") == "live")
    planned = len(fleet.get("agents", [])) - live
    return (
        TEMPLATE.replace("__DATA__", inline(data))
        .replace("__UPDATED__", fleet["updated"])
        .replace("__TOTAL_AGENTS__", str(len(fleet.get("agents", []))))
        .replace("__LIVE_AGENTS__", str(live))
        .replace("__PLANNED_AGENTS__", str(planned))
    )


def main():
    fleet = json.loads(FLEET_PATH.read_text(encoding="utf-8"))
    html = build(fleet)
    OUT_PATH.write_text(html, encoding="utf-8")
    print(f"wrote {OUT_PATH.relative_to(ROOT)} ({len(html)} bytes) from {FLEET_PATH.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())