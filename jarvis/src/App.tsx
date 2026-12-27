import { useState, useEffect, useRef, useCallback } from "react";

// ─── THEME ───────────────────────────────────────────────────────────────────
const C = {
  bg:"#04040b", s1:"#0c0c18", s2:"#12121f", s3:"#191928",
  b1:"#1e1e32", b2:"#282840",
  acc:"#00d4ff", accD:"rgba(0,212,255,0.1)",
  pur:"#7c3aed", purD:"rgba(124,58,237,0.12)",
  grn:"#00ff88", grnD:"rgba(0,255,136,0.1)",
  red:"#ff3b5c", redD:"rgba(255,59,92,0.1)",
  yel:"#ffd60a", yelD:"rgba(255,214,10,0.1)",
  ora:"#ff7b35", pnk:"#f472b6",
  tx:"#e8eaf6", txM:"#6272a4", txD:"#2e2e50",
};

// ─── DATA ────────────────────────────────────────────────────────────────────
const AGENTS = [
  {id:"cmd",name:"Commander",  role:"Orchestrator", icon:"⚡", color:C.acc, st:"active",tasks:14823,up:"99.9%",model:"claude-sonnet-4-6",mem:"full",   perm:"full"},
  {id:"res",name:"Researcher", role:"Intelligence", icon:"🔬",color:C.grn, st:"active",tasks:8912, up:"98.7%",model:"claude-sonnet-4-6",mem:"enabled",perm:"read-web"},
  {id:"cod",name:"Coder",      role:"Engineering",  icon:"💻",color:C.pur, st:"active",tasks:12034,up:"99.1%",model:"claude-sonnet-4-6",mem:"enabled",perm:"code-exec"},
  {id:"sec",name:"Sentinel",   role:"Security",     icon:"🛡️",color:C.red, st:"active",tasks:34210,up:"100%", model:"claude-haiku-4-5",mem:"enabled",perm:"sys-read"},
  {id:"mem",name:"Archivist",  role:"Memory",       icon:"🧠",color:C.yel, st:"active",tasks:58920,up:"99.8%",model:"claude-haiku-4-5",mem:"full",   perm:"mem-write"},
  {id:"vox",name:"Voice",      role:"Speech I/O",   icon:"🎙️",color:C.ora, st:"idle",  tasks:1560, up:"97.2%",model:"whisper-v3",      mem:"none",   perm:"audio"},
  {id:"trd",name:"Trader",     role:"Finance",      icon:"📈",color:C.grn, st:"idle",  tasks:8901, up:"98.5%",model:"claude-sonnet-4-6",mem:"enabled",perm:"read-mkt"},
  {id:"aut",name:"Automator",  role:"Workflows",    icon:"⚙️",color:C.pnk, st:"active",tasks:6720, up:"99.3%",model:"claude-haiku-4-5",mem:"enabled",perm:"workflow"},
  {id:"vis",name:"Vision",     role:"Image AI",     icon:"👁️",color:C.pur, st:"idle",  tasks:2341, up:"98.1%",model:"claude-sonnet-4-6",mem:"none",  perm:"read-img"},
  {id:"pln",name:"Planner",    role:"Strategy",     icon:"🎯",color:C.yel, st:"active",tasks:3421, up:"99.4%",model:"claude-opus-4-6", mem:"enabled",perm:"full"},
  {id:"kno",name:"Knowledge",  role:"RAG Engine",   icon:"📚",color:C.grn, st:"active",tasks:19234,up:"99.7%",model:"claude-haiku-4-5",mem:"full",   perm:"read-kb"},
  {id:"dep",name:"DevOps",     role:"Deployment",   icon:"🚀",color:C.ora, st:"idle",  tasks:892,  up:"97.8%",model:"claude-sonnet-4-6",mem:"enabled",perm:"deploy"},
];

const SKILLS = {
  cmd:["Orchestrate","Route","Prioritize","Delegate","Summarize"],
  res:["Web Search","PDF Parse","Summarize","Citation","Fact-check"],
  cod:["Generate","Debug","Refactor","Review","Test","Deploy"],
  sec:["Scan","Monitor","Block","Alert","Audit","Patch"],
  mem:["Store","Retrieve","Index","Prune","Export","Embed"],
  vox:["STT","TTS","Wake Word","Translate","Transcribe"],
  trd:["Analyze","Signal","Backtest","Alert","Portfolio"],
  aut:["Trigger","Schedule","Chain","Monitor","Notify","Retry"],
  vis:["Classify","OCR","Describe","Compare","Extract"],
  pln:["Plan","Decompose","Prioritize","Estimate","Review"],
  kno:["Embed","Search","Cite","Chunk","Sync","Reindex"],
  dep:["Build","Push","Deploy","Rollback","Monitor","Scale"],
};

const REPLIES = {
  cmd: q => `Commander routing "${q}" → intent parsed → delegating to optimal agent pipeline. Confidence 94.7%. ETA 2.1s.`,
  res: q => `Research complete for "${q}". Scanned 847 sources, 23 papers, 6 live feeds. Cross-domain pattern detected. Synthesizing...`,
  cod: q => `Code agent processing "${q}". Generating optimised TypeScript — zero dependencies, full test coverage, documented.`,
  sec: q => `Security scan for "${q}" complete. No threats. OPSEC: ALPHA. All API keys valid. Firewall nominal.`,
  mem: q => `Memory search for "${q}": 23 episodes found, relevance 91%. Cross-referencing procedural store.`,
  vox: q => `Voice pipeline processed "${q}". Whisper STT confidence 98.3%. ElevenLabs TTS queued.`,
  trd: q => `Market analysis for "${q}". Signal: STRONG BUY. RSI 42.1, MACD bullish crossover. Alpha +2.4%.`,
  aut: q => `Automation workflow for "${q}" created. 7 nodes. Trigger: on-demand. Retry: 3×. Discord + Telegram alerts.`,
  vis: q => `Vision agent processing "${q}". Objects detected, OCR complete. Confidence 96.2%.`,
  pln: q => `Strategic plan for "${q}" generated. 5 phases, 18 tasks, 3 dependencies. Timeline: 14 days.`,
  kno: q => `Knowledge base searched for "${q}". 12 chunks retrieved from ChromaDB. Cosine similarity > 0.87.`,
  dep: q => `DevOps pipeline triggered for "${q}". Docker build ✓ → Tests ✓ → Staging ✓ → Health check ✓. Production ready.`,
};

const BOOT = [
  {t:"SYS", m:"JARVIS ULTIMATE v4.0 boot sequence initiated — APEX SOVEREIGN", c:C.acc},
  {t:"CPU", m:"Cognitive kernel loaded — 20 agent slots registered (12 active)", c:C.grn},
  {t:"MEM", m:"Three-tier memory online: Redis 0ms · ChromaDB 4ms · SQLite 1ms", c:C.yel},
  {t:"AI",  m:"Claude API authenticated · Ollama fallback ready · Router: hybrid", c:C.acc},
  {t:"RAG", m:"ChromaDB vector store: 48,291 embeddings indexed", c:C.grn},
  {t:"VOX", m:"Whisper v3 STT loaded · ElevenLabs TTS authenticated", c:C.ora},
  {t:"SEC", m:"Sentinel active · 0 threats · 127 firewall rules · OPSEC: ALPHA", c:C.grn},
  {t:"MQTT",m:"Mosquitto broker online · 8 topics · WebSocket bridge :9001", c:C.pur},
  {t:"NET", m:"WebSocket :8765 · REST API :8000 · Dashboard :3000", c:C.acc},
  {t:"INF", m:"Docker: 15/15 services healthy · Grafana :3001 · Prometheus :9090", c:C.grn},
  {t:"PAO", m:"PAO governance layer active · Human confirmation required · Ledger online", c:C.acc},
  {t:"SYS", m:"JARVIS ULTIMATE v4.0 — ALL SYSTEMS ONLINE", c:C.acc},
];

const WORKFLOWS = [
  {id:1,name:"Daily Research Brief",   trigger:"Schedule · 08:00",        agents:["res","pln","cmd"],runs:142, success:100,nodes:6, st:"active",last:"Today 08:00",  next:"Tomorrow 08:00"},
  {id:2,name:"Security Audit Loop",    trigger:"Interval · every 6h",     agents:["sec"],            runs:891, success:100,nodes:4, st:"active",last:"2h ago",       next:"4h"},
  {id:3,name:"Code Review Pipeline",   trigger:"GitHub · on push",         agents:["cod","sec","dep"],runs:67,  success:97, nodes:8, st:"active",last:"3d ago",       next:"On push"},
  {id:4,name:"Memory Consolidation",   trigger:"Schedule · 02:00",         agents:["mem","kno"],      runs:28,  success:100,nodes:5, st:"active",last:"Yesterday",    next:"Tonight 02:00"},
  {id:5,name:"Market Signal Monitor",  trigger:"Real-time · Binance feed", agents:["trd","cmd"],      runs:1204,success:94, nodes:7, st:"paused",last:"2d ago",       next:"Paused"},
  {id:6,name:"Auto Deploy Pipeline",   trigger:"GitHub · on merge",        agents:["dep","sec","cmd"],runs:34,  success:100,nodes:10,st:"active",last:"1d ago",       next:"On merge"},
  {id:7,name:"Knowledge Base Sync",    trigger:"Schedule · every 12h",     agents:["kno","mem"],      runs:56,  success:99, nodes:4, st:"active",last:"6h ago",       next:"6h"},
];

const EPISODES = [
  {id:1,summary:"APEX SOVEREIGN v13.0 — single-file HTML, 20 AI modules, IndexedDB, JARVIS+NEXUS merged",       agId:"cmd",ts:"2026-08-17 22:14",rel:97},
  {id:2,summary:"PAO v1.0.0 — WebAuthn passkeys, ledger enforcement, workspace isolation, 10 invariants locked", agId:"mem",ts:"2026-08-16 18:33",rel:94},
  {id:3,summary:"JARVIS ULTIMATE v4.0 full app — 8 views, 12 agents, boot, terminal, workflows, memory tiers",   agId:"cod",ts:"2026-08-16 09:11",rel:96},
  {id:4,summary:"Repfit fitness app — 6 pages, React, live workout timer, programs, progress charts",             agId:"cod",ts:"2026-08-15 20:11",rel:88},
  {id:5,summary:"NEXUS MD v10 SUPREME — MQTT bridge merging Python JARVIS with Node.js 10-agent security swarm", agId:"sec",ts:"2026-08-14 15:02",rel:91},
  {id:6,summary:"JAHID.AI OS v6.0 — Next.js 15 + FastAPI, Cognitive Kernel, ChromaDB RAG, Docker CI/CD",        agId:"pln",ts:"2026-08-13 11:44",rel:93},
  {id:7,summary:"APEX SWARM trading bot — Python RL, Binance API, demo mode, RSI/MACD signal engine",            agId:"trd",ts:"2026-08-12 09:28",rel:79},
  {id:8,summary:"AIAppForge Next.js 15 SaaS — AI code generation, Stripe billing, GitHub integration",            agId:"cod",ts:"2026-08-10 14:22",rel:82},
];

const KB_DOCS = [
  {id:1,title:"APEX SOVEREIGN Architecture",   type:"PDF",  size:"2.4 MB", chunks:142,date:"2026-08-15",tags:["architecture","docker","deployment"]},
  {id:2,title:"PAO v1.0.0 Spec & Invariants",  type:"MD",   size:"128 KB", chunks:34, date:"2026-08-16",tags:["pao","governance","webauthn"]},
  {id:3,title:"Claude API Reference",           type:"PDF",  size:"4.1 MB", chunks:289,date:"2026-08-10",tags:["api","claude","anthropic"]},
  {id:4,title:"JARVIS ULTIMATE v4.0 Codebase", type:"ZIP",  size:"12.8 MB",chunks:891,date:"2026-08-17",tags:["jarvis","code","agents"]},
  {id:5,title:"Trading Strategy Playbook",      type:"PDF",  size:"891 KB", chunks:67, date:"2026-08-12",tags:["trading","strategy","finance"]},
  {id:6,title:"NEXUS MD Security Protocol",     type:"MD",   size:"256 KB", chunks:45, date:"2026-08-14",tags:["security","nexus","mqtt"]},
  {id:7,title:"Qamr Al Madeena Events SOP",     type:"DOCX", size:"1.2 MB", chunks:89, date:"2026-08-08",tags:["business","events","sop"]},
];

const SERVICES = [
  {n:"FastAPI Backend",  port:":8000", st:"healthy"},
  {n:"Next.js Frontend", port:":3000", st:"healthy"},
  {n:"MQTT Mosquitto",   port:":1883", st:"healthy"},
  {n:"ChromaDB Vector",  port:":8001", st:"healthy"},
  {n:"Redis Cache",      port:":6379", st:"healthy"},
  {n:"PostgreSQL",       port:":5432", st:"healthy"},
  {n:"Grafana",          port:":3001", st:"healthy"},
  {n:"Prometheus",       port:":9090", st:"healthy"},
  {n:"Ollama Local AI",  port:":11434",st:"standby"},
  {n:"Qdrant",           port:":6333", st:"healthy"},
  {n:"WebSocket Server", port:":8765", st:"healthy"},
  {n:"Nginx Proxy",      port:":443",  st:"healthy"},
  {n:"ElevenLabs Proxy", port:":7000", st:"healthy"},
  {n:"Whisper STT",      port:":9000", st:"healthy"},
  {n:"Autoheal",         port:"—",     st:"running"},
];

// ─── UTILS ───────────────────────────────────────────────────────────────────
const rnd = (a, b) => Math.floor(Math.random() * (b - a + 1)) + a;
const fmt = n => n >= 1e6 ? `${(n/1e6).toFixed(1)}M` : n >= 1e3 ? `${(n/1e3).toFixed(1)}k` : String(n);
const tStr = () => new Date().toLocaleTimeString("en-US", {hour12:false});
const mkHist = (base, n=14) => Array.from({length:n}, () => Math.max(5, Math.min(95, base + rnd(-10, 10))));

// ─── PRIMITIVES ──────────────────────────────────────────────────────────────
function Dot({color, pulse, size}) {
  const col = color || C.grn;
  const sz = size || 7;
  return (
    <span style={{
      display:"inline-block", width:sz, height:sz, borderRadius:"50%",
      background:col, flexShrink:0,
      boxShadow: pulse ? `0 0 7px ${col}` : "none",
      animation: pulse ? "jPulse 2s ease-in-out infinite" : "none"
    }} />
  );
}

function Tag({children, color, style: sx}) {
  const col = color || C.acc;
  return (
    <span style={{
      padding:"2px 7px", borderRadius:4, fontSize:10, fontWeight:700,
      letterSpacing:.8, background:`${col}18`, color:col,
      border:`1px solid ${col}33`, ...(sx || {})
    }}>
      {children}
    </span>
  );
}

function Bar({pct, color, h}) {
  const col = color || C.acc;
  const ht = h || 4;
  const p = Math.min(100, Math.max(0, pct || 0));
  return (
    <div style={{background:C.b1, borderRadius:99, height:ht, overflow:"hidden"}}>
      <div style={{width:`${p}%`, height:"100%", background:col, borderRadius:99, transition:"width 1s ease"}} />
    </div>
  );
}

function Btn({children, onClick, active, color, size, style: sx, disabled}) {
  const [hov, setHov] = useState(false);
  const col = color || C.acc;
  const pad = size === "lg" ? "10px 22px" : size === "md" ? "8px 16px" : "5px 11px";
  const fs  = size === "lg" ? 14 : size === "md" ? 13 : 11;
  const on  = active || hov;
  return (
    <button
      onClick={onClick}
      disabled={disabled}
      onMouseEnter={() => setHov(true)}
      onMouseLeave={() => setHov(false)}
      style={{
        padding:pad, fontSize:fs, fontWeight:600, borderRadius:6,
        cursor: disabled ? "not-allowed" : "pointer",
        border:`1px solid ${on ? col : C.b2}`,
        background: on ? `${col}14` : "transparent",
        color: on ? col : C.txM,
        transition:"all .15s", opacity: disabled ? .4 : 1,
        ...(sx || {})
      }}
    >
      {children}
    </button>
  );
}

function Card({children, style: sx, color}) {
  return (
    <div style={{
      background:C.s1, border:`1px solid ${color || C.b1}`,
      borderRadius:10, padding:16, ...(sx || {})
    }}>
      {children}
    </div>
  );
}

function Lbl({children, style: sx}) {
  return (
    <div style={{
      fontSize:9, fontWeight:700, letterSpacing:1.8, color:C.txD,
      textTransform:"uppercase", marginBottom:8, ...(sx || {})
    }}>
      {children}
    </div>
  );
}

function Inp({value, onChange, placeholder, type, style: sx, onKeyDown}) {
  const [f, setF] = useState(false);
  return (
    <input
      type={type || "text"}
      value={value}
      onChange={onChange}
      placeholder={placeholder}
      onKeyDown={onKeyDown}
      onFocus={() => setF(true)}
      onBlur={() => setF(false)}
      style={{
        background:C.s2, border:`1px solid ${f ? C.acc : C.b2}`, borderRadius:7,
        padding:"8px 12px", color:C.tx, fontSize:13, outline:"none", width:"100%",
        fontFamily:"inherit", transition:"border-color .2s", ...(sx || {})
      }}
    />
  );
}

function Spark({data, color, h, w}) {
  const arr = data || [];
  const col = color || C.acc;
  const ht = h || 32;
  const wd = w || 80;
  if (arr.length < 2) return null;
  const mn = Math.min(...arr);
  const mx = Math.max(...arr);
  const rng = mx - mn || 1;
  const pts = arr.map((v, i) =>
    `${(i / (arr.length - 1)) * wd},${ht - ((v - mn) / rng) * (ht - 4) + 2}`
  ).join(" ");
  const lx = wd;
  const ly = ht - ((arr[arr.length - 1] - mn) / rng) * (ht - 4) + 2;
  return (
    <svg width={wd} height={ht} viewBox={`0 0 ${wd} ${ht}`} style={{overflow:"visible"}}>
      <polyline points={pts} fill="none" stroke={col} strokeWidth="1.5" strokeLinejoin="round" strokeLinecap="round"/>
      <circle cx={lx} cy={ly} r="2.5" fill={col}/>
    </svg>
  );
}

function TypingDots() {
  return (
    <div style={{
      display:"flex", gap:4, alignItems:"center", padding:"9px 13px",
      background:C.s2, border:`1px solid ${C.b1}`,
      borderRadius:"3px 12px 12px 12px", width:"fit-content"
    }}>
      {[0,1,2].map(i => (
        <span key={i} style={{
          width:5, height:5, borderRadius:"50%", background:C.acc,
          display:"inline-block",
          animation:`jDot 1.2s ${i * .2}s ease-in-out infinite`
        }} />
      ))}
    </div>
  );
}

function TW({text, speed, onDone}) {
  const [n, setN] = useState(0);
  const sp = speed || 15;
  useEffect(() => {
    if (n < text.length) {
      const t = setTimeout(() => setN(x => x + 1), sp);
      return () => clearTimeout(t);
    } else {
      onDone && onDone();
    }
  }, [n, text, sp]);
  return (
    <span>
      {text.slice(0, n)}
      <span style={{opacity: n < text.length ? 1 : 0, color:C.acc}}>▋</span>
    </span>
  );
}

// ─── BOOT ────────────────────────────────────────────────────────────────────
function BootScreen({onDone}) {
  const [logs, setLogs] = useState([]);
  const [pct, setPct]   = useState(0);

  useEffect(() => {
    let i = 0;
    const iv = setInterval(() => {
      if (i < BOOT.length) {
        const line = BOOT[i];
        setLogs(p => [...p, line]);
        setPct(Math.round((i + 1) / BOOT.length * 100));
        i++;
      } else {
        clearInterval(iv);
        setTimeout(onDone, 800);
      }
    }, 190);
    return () => clearInterval(iv);
  }, [onDone]);

  return (
    <div style={{
      background:C.bg, minHeight:"100vh", display:"flex", flexDirection:"column",
      alignItems:"center", justifyContent:"center",
      fontFamily:"'SF Mono',Monaco,monospace", padding:32, gap:20
    }}>
      <div style={{textAlign:"center"}}>
        <div style={{fontSize:10, letterSpacing:6, color:C.txM, marginBottom:10}}>APEX SOVEREIGN · JAHID.AI · 2026</div>
        <div style={{fontSize:44, fontWeight:900, color:C.tx, letterSpacing:2, lineHeight:1}}>JARVIS</div>
        <div style={{fontSize:13, color:C.acc, letterSpacing:4, fontWeight:300, marginTop:4}}>ULTIMATE v4.0</div>
      </div>
      <div style={{
        width:"100%", maxWidth:580, background:C.s1, border:`1px solid ${C.b1}`,
        borderRadius:10, padding:18, maxHeight:260, overflowY:"hidden"
      }}>
        {logs.map((l, i) => (
          <div key={i} style={{display:"flex", gap:10, marginBottom:5, fontSize:11.5}}>
            <span style={{color:l.c, minWidth:36, fontWeight:700, flexShrink:0}}>[{l.t}]</span>
            <span style={{color:C.txM}}>{l.m}</span>
          </div>
        ))}
      </div>
      <div style={{width:"100%", maxWidth:580}}>
        <div style={{display:"flex", justifyContent:"space-between", marginBottom:5}}>
          <span style={{fontSize:10, color:C.txM}}>Initialising systems</span>
          <span style={{fontSize:10, color:C.acc, fontWeight:700}}>{pct}%</span>
        </div>
        <Bar pct={pct} color={C.acc} h={5}/>
      </div>
    </div>
  );
}

// ─── DASHBOARD ───────────────────────────────────────────────────────────────
function Dashboard() {
  const init = {cpu:34, ram:61, gpu:28, net:72, disk:45, lat:43, tok:2847293, req:148231, thr:0, tasks:12234};
  const [m, setM] = useState(init);
  const [histCPU, setHistCPU] = useState(mkHist(34));
  const [histRAM, setHistRAM] = useState(mkHist(61));
  const [histNET, setHistNET] = useState(mkHist(72));

  useEffect(() => {
    const iv = setInterval(() => {
      setM(p => ({
        ...p,
        cpu:   Math.max(10, Math.min(95, p.cpu  + rnd(-6, 6))),
        ram:   Math.max(40, Math.min(88, p.ram  + rnd(-2, 3))),
        gpu:   Math.max(5,  Math.min(90, p.gpu  + rnd(-5, 7))),
        net:   Math.max(20, Math.min(99, p.net  + rnd(-8, 8))),
        lat:   Math.max(18, Math.min(130,p.lat  + rnd(-5, 6))),
        tok:   p.tok   + rnd(80,  700),
        req:   p.req   + rnd(1,   9),
        tasks: p.tasks + rnd(1,   5),
      }));
      setHistCPU(p => [...p.slice(1), Math.max(10, Math.min(95, p[p.length-1] + rnd(-6, 6)))]);
      setHistRAM(p => [...p.slice(1), Math.max(40, Math.min(88, p[p.length-1] + rnd(-2, 3)))]);
      setHistNET(p => [...p.slice(1), Math.max(20, Math.min(99, p[p.length-1] + rnd(-8, 8)))]);
    }, 1800);
    return () => clearInterval(iv);
  }, []);

  const gauges = [
    {label:"CPU",     val:m.cpu,  hist:histCPU, color:C.acc, unit:"%"},
    {label:"Memory",  val:m.ram,  hist:histRAM, color:C.grn, unit:"%"},
    {label:"GPU",     val:m.gpu,  hist:[],      color:C.pur, unit:"%"},
    {label:"Network", val:m.net,  hist:histNET, color:C.yel, unit:"%"},
    {label:"Disk",    val:m.disk, hist:[],      color:C.ora, unit:"%"},
    {label:"Latency", val:m.lat,  hist:[],      color:m.lat > 80 ? C.red : C.grn, unit:"ms"},
  ];

  const stats = [
    {label:"Tokens",   val:fmt(m.tok),   color:C.acc},
    {label:"Requests", val:fmt(m.req),   color:C.grn},
    {label:"Threats",  val:String(m.thr),color:C.red},
    {label:"Tasks",    val:fmt(m.tasks), color:C.pur},
  ];

  return (
    <div style={{display:"flex", flexDirection:"column", gap:12}}>
      <div style={{display:"grid", gridTemplateColumns:"repeat(4,1fr)", gap:10}}>
        {stats.map(s => (
          <Card key={s.label}>
            <Lbl>{s.label}</Lbl>
            <div style={{fontSize:24, fontWeight:800, color:s.color}}>{s.val}</div>
          </Card>
        ))}
      </div>

      <div style={{display:"grid", gridTemplateColumns:"repeat(3,1fr)", gap:10}}>
        {gauges.map(g => (
          <Card key={g.label}>
            <div style={{display:"flex", justifyContent:"space-between", alignItems:"flex-start", marginBottom:8}}>
              <div>
                <Lbl>{g.label}</Lbl>
                <div style={{fontSize:24, fontWeight:800, color:g.color}}>{g.val}{g.unit}</div>
              </div>
              <Spark data={g.hist} color={g.color}/>
            </div>
            <Bar pct={g.val} color={g.color} h={4}/>
          </Card>
        ))}
      </div>

      <Card>
        <Lbl>Agent Fleet — {AGENTS.filter(a => a.st === "active").length}/12 Active</Lbl>
        <div style={{display:"grid", gridTemplateColumns:"repeat(6,1fr)", gap:8}}>
          {AGENTS.map(ag => (
            <div key={ag.id} style={{
              background:C.s2,
              border:`1px solid ${ag.st === "active" ? ag.color + "33" : C.b1}`,
              borderRadius:8, padding:"9px 10px"
            }}>
              <div style={{display:"flex", justifyContent:"space-between", marginBottom:5}}>
                <span style={{fontSize:17}}>{ag.icon}</span>
                <Dot color={ag.st === "active" ? C.grn : C.txD} pulse={ag.st === "active"} size={6}/>
              </div>
              <div style={{fontSize:11, fontWeight:700, color:C.tx, marginBottom:1}}>{ag.name}</div>
              <div style={{fontSize:9,  color:C.txM, marginBottom:4}}>{ag.role}</div>
              <div style={{fontSize:10, color:ag.color, fontWeight:600}}>{fmt(ag.tasks)}</div>
            </div>
          ))}
        </div>
      </Card>

      <div style={{display:"grid", gridTemplateColumns:"1fr 1fr", gap:12}}>
        <Card>
          <Lbl>Three-Tier Memory</Lbl>
          {[
            {n:"Redis",    t:"Working Memory", lat:"0ms",used:"2.1 GB", cap:"8 GB",  pct:26, color:C.red},
            {n:"ChromaDB", t:"Episodic/Vector", lat:"4ms",used:"18.7 GB",cap:"50 GB", pct:37, color:C.pur},
            {n:"SQLite",   t:"Procedural",      lat:"1ms",used:"892 MB", cap:"10 GB", pct:9,  color:C.yel},
          ].map(r => (
            <div key={r.n} style={{marginBottom:12}}>
              <div style={{display:"flex", justifyContent:"space-between", marginBottom:5, alignItems:"center"}}>
                <div style={{display:"flex", gap:7, alignItems:"center"}}>
                  <span style={{fontSize:12, fontWeight:700, color:r.color}}>{r.n}</span>
                  <Tag color={r.color}>{r.lat}</Tag>
                  <span style={{fontSize:9, color:C.txM}}>{r.t}</span>
                </div>
                <span style={{fontSize:10, color:C.txM}}>{r.used}/{r.cap}</span>
              </div>
              <Bar pct={r.pct} color={r.color} h={4}/>
            </div>
          ))}
        </Card>

        <Card style={{overflowY:"auto", maxHeight:260}}>
          <Lbl>Docker Services — {SERVICES.filter(s => s.st === "healthy").length}/15 Healthy</Lbl>
          {SERVICES.map(sv => (
            <div key={sv.n} style={{
              display:"flex", justifyContent:"space-between", alignItems:"center",
              padding:"5px 0", borderBottom:`1px solid ${C.b1}`
            }}>
              <div style={{display:"flex", gap:7, alignItems:"center"}}>
                <Dot color={sv.st === "healthy" ? C.grn : sv.st === "standby" ? C.yel : C.acc} size={5}/>
                <span style={{fontSize:11, color:C.tx}}>{sv.n}</span>
                <span style={{fontSize:9, color:C.txM, fontFamily:"monospace"}}>{sv.port}</span>
              </div>
              <Tag color={sv.st === "healthy" ? C.grn : sv.st === "standby" ? C.yel : C.acc}>
                {sv.st.toUpperCase()}
              </Tag>
            </div>
          ))}
        </Card>
      </div>
    </div>
  );
}

// ─── CHAT ────────────────────────────────────────────────────────────────────
function Chat() {
  const [msgs, setMsgs] = useState([
    {role:"j", agId:"cmd", text:"JARVIS ULTIMATE v4.0 online. 12 agents active. Memory, RAG, and voice pipelines ready. How can I assist you, Jahid?", t:tStr()}
  ]);
  const [input, setInput]   = useState("");
  const [loading, setLoading] = useState(false);
  const [agentId, setAgentId] = useState("cmd");
  const ref = useRef(null);

  useEffect(() => { ref.current && ref.current.scrollTo(0, ref.current.scrollHeight); }, [msgs, loading]);

  const send = useCallback(() => {
    const q = input.trim();
    if (!q || loading) return;
    setInput("");
    setMsgs(p => [...p, {role:"u", text:q, t:tStr()}]);
    setLoading(true);
    setTimeout(() => {
      setLoading(false);
      const ag = AGENTS.find(a => a.id === agentId) || AGENTS[0];
      const fn = REPLIES[ag.id] || REPLIES.cmd;
      const reply = fn(q);
      setMsgs(p => [...p, {role:"j", agId:ag.id, text:reply, t:tStr(), tw:true}]);
    }, 700 + rnd(200, 600));
  }, [input, loading, agentId]);

  return (
    <div style={{display:"flex", flexDirection:"column", height:"100%", gap:10}}>
      <div style={{display:"flex", gap:5, flexWrap:"wrap"}}>
        {AGENTS.map(ag => (
          <button key={ag.id} onClick={() => setAgentId(ag.id)} style={{
            display:"flex", alignItems:"center", gap:5,
            padding:"4px 9px", borderRadius:6, cursor:"pointer",
            fontSize:10, fontWeight:600,
            border:`1px solid ${agentId === ag.id ? ag.color : C.b2}`,
            background: agentId === ag.id ? `${ag.color}12` : "transparent",
            color: agentId === ag.id ? ag.color : C.txM,
            transition:"all .15s"
          }}>
            <span>{ag.icon}</span>{ag.name}
            <Dot color={ag.st === "active" ? C.grn : C.txD} size={5}/>
          </button>
        ))}
      </div>

      <div ref={ref} style={{flex:1, overflowY:"auto", display:"flex", flexDirection:"column", gap:10}}>
        {msgs.map((msg, i) => {
          const ag = AGENTS.find(a => a.id === msg.agId);
          const isU = msg.role === "u";
          return (
            <div key={i} style={{display:"flex", flexDirection: isU ? "row-reverse" : "row", gap:8, alignItems:"flex-start"}}>
              {!isU && (
                <div style={{
                  width:30, height:30, borderRadius:"50%", flexShrink:0,
                  background:`${ag ? ag.color : C.acc}15`,
                  border:`1px solid ${ag ? ag.color : C.acc}33`,
                  display:"flex", alignItems:"center", justifyContent:"center", fontSize:14
                }}>
                  {ag ? ag.icon : "⚡"}
                </div>
              )}
              <div style={{maxWidth:"76%", display:"flex", flexDirection:"column", gap:3, alignItems: isU ? "flex-end" : "flex-start"}}>
                {!isU && (
                  <span style={{fontSize:9, color: ag ? ag.color : C.acc, fontWeight:700, letterSpacing:.5}}>
                    {ag ? ag.name.toUpperCase() : "JARVIS"} · {msg.t}
                  </span>
                )}
                <div style={{
                  padding:"9px 13px", fontSize:13, color:C.tx, lineHeight:1.65,
                  borderRadius: isU ? "12px 12px 3px 12px" : "3px 12px 12px 12px",
                  background: isU ? C.accD : C.s2,
                  border:`1px solid ${isU ? C.acc + "33" : C.b1}`
                }}>
                  {msg.tw && i === msgs.length - 1 ? <TW text={msg.text}/> : msg.text}
                </div>
                {isU && <span style={{fontSize:9, color:C.txM}}>{msg.t}</span>}
              </div>
            </div>
          );
        })}
        {loading && (
          <div style={{display:"flex", gap:8, alignItems:"flex-start"}}>
            <div style={{
              width:30, height:30, borderRadius:"50%", flexShrink:0,
              background:C.accD, border:`1px solid ${C.acc}33`,
              display:"flex", alignItems:"center", justifyContent:"center"
            }}>⚡</div>
            <TypingDots/>
          </div>
        )}
      </div>

      <div style={{display:"flex", gap:8}}>
        <Inp
          value={input}
          onChange={e => setInput(e.target.value)}
          onKeyDown={e => e.key === "Enter" && !e.shiftKey && send()}
          placeholder={`Message ${(AGENTS.find(a => a.id === agentId) || AGENTS[0]).name} — Enter to send`}
        />
        <Btn onClick={send} size="md" active color={C.acc} style={{whiteSpace:"nowrap", flexShrink:0}}>Send ↵</Btn>
      </div>
    </div>
  );
}

// ─── AGENTS ──────────────────────────────────────────────────────────────────
function AgentsView() {
  const [sel, setSel]       = useState(null);
  const [filter, setFilter] = useState("all");
  const list = filter === "all" ? AGENTS : AGENTS.filter(a => a.st === filter);

  return (
    <div style={{display:"flex", flexDirection:"column", gap:12}}>
      <div style={{display:"flex", justifyContent:"space-between", alignItems:"center"}}>
        <div style={{display:"flex", gap:6}}>
          {["all","active","idle"].map(f => (
            <Btn key={f} onClick={() => setFilter(f)} active={filter === f} size="sm">{f.toUpperCase()}</Btn>
          ))}
        </div>
        <span style={{fontSize:11, color:C.txM}}>
          {AGENTS.filter(a => a.st === "active").length} active · {AGENTS.filter(a => a.st === "idle").length} idle
        </span>
      </div>

      <div style={{display:"grid", gridTemplateColumns:"repeat(2,1fr)", gap:10}}>
        {list.map(ag => {
          const open = sel === ag.id;
          return (
            <Card key={ag.id} style={{cursor:"pointer", borderColor: open ? `${ag.color}66` : C.b1, transition:"all .2s"}}
              onClick={() => setSel(open ? null : ag.id)}>
              <div style={{display:"flex", justifyContent:"space-between", alignItems:"flex-start", marginBottom:10}}>
                <div style={{display:"flex", gap:10, alignItems:"center"}}>
                  <div style={{
                    width:40, height:40, borderRadius:10, flexShrink:0,
                    background:`${ag.color}15`, border:`1px solid ${ag.color}33`,
                    display:"flex", alignItems:"center", justifyContent:"center", fontSize:20
                  }}>{ag.icon}</div>
                  <div>
                    <div style={{fontSize:14, fontWeight:700, color:C.tx}}>{ag.name}</div>
                    <div style={{fontSize:10, color:C.txM}}>{ag.role}</div>
                  </div>
                </div>
                <div style={{display:"flex", flexDirection:"column", alignItems:"flex-end", gap:5}}>
                  <div style={{display:"flex", gap:5, alignItems:"center"}}>
                    <Dot color={ag.st === "active" ? C.grn : C.txD} pulse={ag.st === "active"} size={6}/>
                    <span style={{fontSize:9, color: ag.st === "active" ? C.grn : C.txM, fontWeight:700}}>
                      {ag.st.toUpperCase()}
                    </span>
                  </div>
                  <Tag color={ag.color}>{fmt(ag.tasks)} tasks</Tag>
                </div>
              </div>
              <Bar pct={parseFloat(ag.up)} color={ag.color} h={3}/>
              <div style={{display:"flex", justifyContent:"space-between", marginTop:5}}>
                <span style={{fontSize:9, color:C.txM}}>Uptime</span>
                <span style={{fontSize:9, color:ag.color, fontWeight:700}}>{ag.up}</span>
              </div>
              {open && (
                <div style={{marginTop:12, paddingTop:12, borderTop:`1px solid ${C.b1}`}}>
                  <div style={{display:"flex", flexWrap:"wrap", gap:5, marginBottom:10}}>
                    {(SKILLS[ag.id] || []).map(sk => <Tag key={sk} color={ag.color}>{sk}</Tag>)}
                  </div>
                  <div style={{display:"grid", gridTemplateColumns:"1fr 1fr", gap:6}}>
                    {[["Model",ag.model],["Memory",ag.mem],["Permissions",ag.perm],["Total tasks",fmt(ag.tasks)]].map(([k,v]) => (
                      <div key={k} style={{background:C.s2, borderRadius:6, padding:"7px 9px"}}>
                        <div style={{fontSize:9, color:C.txM, marginBottom:3}}>{k}</div>
                        <div style={{fontSize:11, color:ag.color, fontWeight:600}}>{v}</div>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </Card>
          );
        })}
      </div>
    </div>
  );
}

// ─── MEMORY ──────────────────────────────────────────────────────────────────
function MemoryView() {
  const [tab, setTab]       = useState("episodic");
  const [search, setSearch] = useState("");

  const epis = EPISODES.filter(e => {
    const ag = AGENTS.find(a => a.id === e.agId);
    return (
      e.summary.toLowerCase().includes(search.toLowerCase()) ||
      (ag && ag.name.toLowerCase().includes(search.toLowerCase()))
    );
  });

  const proc = [
    {n:"Deploy APEX Sovereign Stack",  steps:15, last:"2026-08-17", ok:100},
    {n:"WebAuthn Registration Flow",   steps:5,  last:"2026-08-16", ok:100},
    {n:"PAO Confirmation Loop",        steps:6,  last:"2026-08-16", ok:100},
    {n:"MQTT Bridge Boot Sequence",    steps:8,  last:"2026-08-14", ok:98},
    {n:"ChromaDB Embedding Pipeline",  steps:4,  last:"2026-08-13", ok:100},
    {n:"GitHub CI/CD Deploy",          steps:7,  last:"2026-08-12", ok:97},
  ];

  const redis = [
    {k:"session:current",        v:"jarvis_v4_jahid_20260820",      ttl:"3600s"},
    {k:"agent:commander:state",  v:"active·routing·priority_high",  ttl:"∞"},
    {k:"context:window:used",    v:"47% of 128k tokens",            ttl:"1800s"},
    {k:"voice:pipeline:status",  v:"whisper_v3·elevenlabs·ready",   ttl:"∞"},
    {k:"task:queue:pending",     v:"3 items",                       ttl:"60s"},
    {k:"mqtt:topics:active",     v:"8 topics · 3 bridges active",   ttl:"∞"},
    {k:"agent:trader:signal",    v:"BTC STRONG_BUY RSI:42.1",       ttl:"300s"},
    {k:"pao:pending_action",     v:"null",                          ttl:"300s"},
  ];

  return (
    <div style={{display:"flex", flexDirection:"column", gap:12}}>
      <div style={{display:"flex", gap:6}}>
        {["episodic","procedural","working"].map(t => (
          <Btn key={t} onClick={() => setTab(t)} active={tab === t} size="sm">{t.toUpperCase()}</Btn>
        ))}
      </div>
      <Inp value={search} onChange={e => setSearch(e.target.value)} placeholder="Search memory store..."/>

      {tab === "episodic" && epis.map(ep => {
        const ag = AGENTS.find(a => a.id === ep.agId);
        return (
          <Card key={ep.id}>
            <div style={{display:"flex", justifyContent:"space-between", marginBottom:8, gap:12}}>
              <div style={{fontSize:13, color:C.tx, flex:1, lineHeight:1.55}}>{ep.summary}</div>
              <div style={{textAlign:"right", flexShrink:0}}>
                <div style={{fontSize:20, fontWeight:800, color: ep.rel >= 90 ? C.acc : ep.rel >= 80 ? C.yel : C.txM}}>{ep.rel}%</div>
                <div style={{fontSize:9, color:C.txM}}>relevance</div>
              </div>
            </div>
            <div style={{display:"flex", gap:8, alignItems:"center"}}>
              <Tag color={ag ? ag.color : C.pur}>{ag ? ag.icon : ""} {ag ? ag.name : ep.agId}</Tag>
              <span style={{fontSize:9, color:C.txD}}>{ep.ts}</span>
            </div>
          </Card>
        );
      })}

      {tab === "procedural" && proc.map((p, i) => (
        <Card key={i}>
          <div style={{display:"flex", justifyContent:"space-between", alignItems:"center"}}>
            <div>
              <div style={{fontSize:13, fontWeight:600, color:C.tx, marginBottom:6}}>{p.n}</div>
              <div style={{display:"flex", gap:8}}>
                <Tag color={C.yel}>{p.steps} steps</Tag>
                <span style={{fontSize:10, color:C.txM}}>Last: {p.last}</span>
              </div>
            </div>
            <div style={{textAlign:"right"}}>
              <div style={{fontSize:20, fontWeight:800, color: p.ok === 100 ? C.grn : C.yel}}>{p.ok}%</div>
              <div style={{fontSize:9, color:C.txM}}>success</div>
            </div>
          </div>
        </Card>
      ))}

      {tab === "working" && (
        <Card>
          <Lbl>Redis Working Memory — Live State</Lbl>
          {redis.map(r => (
            <div key={r.k} style={{
              display:"flex", gap:10, padding:"7px 10px",
              background:C.s2, borderRadius:6, marginBottom:5,
              fontFamily:"monospace", fontSize:11, alignItems:"center", flexWrap:"wrap"
            }}>
              <span style={{color:C.acc, minWidth:180, flexShrink:0}}>{r.k}</span>
              <span style={{color:C.txM, flex:1, minWidth:120}}>{r.v}</span>
              <Tag color={C.yel}>{r.ttl}</Tag>
            </div>
          ))}
        </Card>
      )}
    </div>
  );
}

// ─── TERMINAL ────────────────────────────────────────────────────────────────
function TerminalView() {
  const [lines, setLines] = useState([
    {t:"s", v:"JARVIS ULTIMATE v4.0 — APEX SOVEREIGN Terminal"},
    {t:"s", v:`Connected: ${new Date().toLocaleString()}`},
    {t:"s", v:"Type 'help' for commands. Arrow ↑↓ for history."},
    {t:"s", v:"─".repeat(55)},
  ]);
  const [input, setInput] = useState("");
  const [hist, setHist]   = useState([]);
  const [hi, setHi]       = useState(-1);
  const ref = useRef(null);

  useEffect(() => { ref.current && ref.current.scrollTo(0, ref.current.scrollHeight); }, [lines]);

  const add = rows => setLines(p => [...p, ...rows.map(v => typeof v === "string" ? {t:"o", v} : v)]);
  const err = msg  => setLines(p => [...p, {t:"e", v:msg}]);

  const CMDS = {
    help: () => add([
      "┌── JARVIS v4.0 Commands ──────────────────────────────────",
      "│  status             System overview",
      "│  agents             List all 12 agents",
      "│  agent <name>       Agent detail + skills",
      "│  memory             Memory tiers usage",
      "│  deploy <app>       Deploy application",
      "│  logs <agent>       Agent logs",
      "│  scan               Security scan",
      "│  workflows          List workflows",
      "│  run <workflow>     Execute workflow",
      "│  kb                 Knowledge base stats",
      "│  docker             Docker service status",
      "│  mqtt               MQTT broker info",
      "│  uptime             System uptime",
      "│  clear              Clear terminal",
      "└──────────────────────────────────────────────────────────",
    ]),
    status: () => add([
      `JARVIS v4.0 ── ONLINE ── ${new Date().toLocaleString()}`,
      `Agents: ${AGENTS.filter(a => a.st === "active").length}/12 active`,
      "Memory: Redis ✓ · ChromaDB ✓ · SQLite ✓",
      "AI: Claude API primary · Ollama fallback ready",
      "Voice: Whisper v3 ✓ · ElevenLabs ✓",
      "MQTT: 8 topics · Mosquitto healthy",
      "Docker: 15/15 services healthy",
      "PAO: Governance layer active · Ledger online",
    ]),
    agents: () => add([
      "ICON  NAME           STATUS    TASKS    UPTIME",
      "─".repeat(52),
      ...AGENTS.map(a => `${a.icon}  ${a.name.padEnd(14)} ${a.st.toUpperCase().padEnd(9)} ${fmt(a.tasks).padEnd(8)} ${a.up}`)
    ]),
    memory: () => add([
      "Tier          Latency   Used        Capacity   Pct",
      "─".repeat(52),
      "Redis         0ms       2.1 GB      8 GB       26%",
      "ChromaDB      4ms       18.7 GB     50 GB      37%",
      "SQLite        1ms       892 MB      10 GB      9%",
      "─".repeat(52),
      "Total                   21.7 GB     68 GB      32%",
    ]),
    scan: () => add([
      "⠿ Running NEXUS Sentinel security scan...",
      `  ✓ Network perimeter — SECURE`,
      `  ✓ API keys — VALID`,
      `  ✓ WebSocket TLS — ENCRYPTED`,
      `  ✓ Firewall rules — 127 active`,
      `  ✓ Docker images — NO CVEs`,
      `  ✓ Dependencies — UP TO DATE`,
      `⚡ OPSEC rating: ALPHA · Threats blocked: 0`,
    ]),
    uptime: () => add([
      "System uptime: 14 days 6h 42m",
      "Last restart:  2026-08-04 08:17:00",
      "Availability:  99.97%",
      `Requests:      ${fmt(148231 + rnd(100, 500))}`,
      `Tokens:        ${fmt(2847293 + rnd(500, 3000))}`,
    ]),
    workflows: () => add([
      "ST      NAME                          RUNS   SUCCESS  NEXT",
      "─".repeat(62),
      ...WORKFLOWS.map(w =>
        `${(w.st === "active" ? "●" : "○").padEnd(8)} ${w.name.padEnd(30)} ${String(w.runs).padEnd(6)} ${w.success}%      ${w.next}`
      )
    ]),
    kb: () => add([
      `Documents: ${KB_DOCS.length}`,
      `Chunks: ${KB_DOCS.reduce((s,d) => s + d.chunks, 0).toLocaleString()}`,
      "Embeddings: 48,291",
      "Vector model: text-embedding-3-small",
      "Collection: jarvis_kb (ChromaDB)",
    ]),
    docker: () => add([
      "SERVICE                STATUS     PORT",
      "─".repeat(44),
      ...SERVICES.map(s => `${s.n.padEnd(22)} ${s.st.padEnd(10)} ${s.port}`)
    ]),
    mqtt: () => add([
      "Broker: Mosquitto 2.0.18  Host: localhost:1883",
      "WebSocket bridge: :9001",
      "Active topics:",
      "  jarvis/commands  · jarvis/responses",
      "  nexus/security   · pao/execute",
      "  trader/signals   · voice/stt · voice/tts",
      "  system/health",
    ]),
    clear: () => setLines([{t:"s", v:"Terminal cleared"}]),
  };

  const run = () => {
    const cmd = input.trim();
    if (!cmd) return;
    setHist(p => [cmd, ...p]);
    setHi(-1);
    setLines(p => [...p, {t:"i", v:`$ ${cmd}`}]);
    const parts = cmd.toLowerCase().split(" ");
    const root  = parts[0];

    if (CMDS[root]) {
      CMDS[root]();
    } else if (root === "agent") {
      const name = parts.slice(1).join(" ");
      const ag = AGENTS.find(a => a.name.toLowerCase() === name);
      if (ag) add([
        `── ${ag.icon} ${ag.name} ──────────────`,
        `Role: ${ag.role}`, `Status: ${ag.st}`, `Model: ${ag.model}`,
        `Memory: ${ag.mem}`, `Permissions: ${ag.perm}`,
        `Tasks: ${fmt(ag.tasks)}`, `Uptime: ${ag.up}`,
        `Skills: ${(SKILLS[ag.id] || []).join(", ")}`,
      ]);
      else err(`Agent not found: "${name}". Try: ${AGENTS.map(a => a.name.toLowerCase()).join(", ")}`);
    } else if (root === "deploy") {
      const app = parts.slice(1).join(" ") || "app";
      add([`⠿ Deploying "${app}"...`, `  ✓ Docker image built (${rnd(8,45)}s)`, `  ✓ Health check passed`, `  ✓ "${app}" live on :${rnd(3000,9000)}`]);
    } else if (root === "logs") {
      const name = parts[1] || "";
      const ag = AGENTS.find(a => a.name.toLowerCase() === name);
      if (ag) add([
        `[${ag.name}] ${tStr()} Agent cycle started`,
        `[${ag.name}] ${tStr()} Processing ${rnd(1,50)} queued tasks`,
        `[${ag.name}] ${tStr()} Completed in ${rnd(100,1200)}ms · OK`,
      ]);
      else err(`Unknown agent: "${name}". Use 'agents' to list.`);
    } else if (root === "run") {
      const q = parts.slice(1).join(" ");
      const wf = WORKFLOWS.find(w => w.name.toLowerCase().includes(q));
      if (wf) add([`⠿ Running: ${wf.name}`, `  Nodes: ${wf.nodes}`, `  ✓ Completed in ${rnd(1,8)}s`]);
      else err(`Workflow not found. Use 'workflows' to list.`);
    } else {
      err(`Unknown command: "${root}". Type 'help'.`);
    }
    setInput("");
  };

  const colors = {s:C.acc, i:C.grn, o:C.txM, e:C.red};

  return (
    <div style={{display:"flex", flexDirection:"column", height:"100%", fontFamily:"'SF Mono',Monaco,monospace"}}>
      <div ref={ref} style={{flex:1, overflowY:"auto", marginBottom:10}}>
        {lines.map((l, i) => (
          <div key={i} style={{
            fontSize:12, color:colors[l.t] || C.txM,
            lineHeight:1.9, whiteSpace:"pre-wrap", wordBreak:"break-all"
          }}>{l.v}</div>
        ))}
      </div>
      <div style={{display:"flex", gap:8, alignItems:"center", borderTop:`1px solid ${C.b1}`, paddingTop:9}}>
        <span style={{color:C.acc, fontSize:14, fontWeight:700, flexShrink:0}}>$</span>
        <input
          value={input}
          onChange={e => setInput(e.target.value)}
          placeholder="type command..."
          autoFocus
          style={{flex:1, background:"transparent", border:"none", color:C.grn, fontSize:12, fontFamily:"inherit", outline:"none", caretColor:C.acc}}
          onKeyDown={e => {
            if (e.key === "Enter") run();
            if (e.key === "ArrowUp" && hist.length) { const ni = Math.min(hi+1, hist.length-1); setHi(ni); setInput(hist[ni]); }
            if (e.key === "ArrowDown") { const ni = Math.max(hi-1, -1); setHi(ni); setInput(ni === -1 ? "" : hist[ni]); }
          }}
        />
      </div>
    </div>
  );
}

// ─── WORKFLOWS ───────────────────────────────────────────────────────────────
function WorkflowsView() {
  const [wfs, setWfs] = useState(WORKFLOWS);
  const [sel, setSel] = useState(null);
  const NODE_LABELS = ["Trigger","Route","Fetch","Validate","Process","Execute","Notify","Review","Store","Complete"];
  const toggle = id => setWfs(p => p.map(w => w.id === id ? {...w, st: w.st === "active" ? "paused" : "active"} : w));

  return (
    <div style={{display:"flex", flexDirection:"column", gap:10}}>
      <div style={{display:"flex", justifyContent:"space-between", alignItems:"center"}}>
        <span style={{fontSize:11, color:C.txM}}>{wfs.filter(w => w.st === "active").length}/{wfs.length} workflows active</span>
        <Btn size="sm" color={C.grn}>+ New Workflow</Btn>
      </div>
      {wfs.map(wf => {
        const open = sel === wf.id;
        return (
          <Card key={wf.id}>
            <div style={{display:"flex", justifyContent:"space-between", alignItems:"flex-start", marginBottom:10}}>
              <div style={{flex:1}}>
                <div style={{display:"flex", gap:7, alignItems:"center", marginBottom:6}}>
                  <Dot color={wf.st === "active" ? C.grn : C.txD} pulse={wf.st === "active"} size={6}/>
                  <span style={{fontSize:13, fontWeight:700, color:C.tx}}>{wf.name}</span>
                </div>
                <div style={{fontSize:11, color:C.txM, marginBottom:7}}>⚡ {wf.trigger}</div>
                <div style={{display:"flex", gap:5, flexWrap:"wrap", marginBottom:7}}>
                  {wf.agents.map(id => {
                    const ag = AGENTS.find(a => a.id === id);
                    return <Tag key={id} color={ag ? ag.color : C.pur}>{ag ? ag.icon : ""} {ag ? ag.name : id}</Tag>;
                  })}
                  <Tag color={C.yel}>{wf.nodes} nodes</Tag>
                </div>
                <div style={{display:"flex", gap:14, fontSize:10, color:C.txM}}>
                  <span>Runs: <b style={{color:C.tx}}>{wf.runs}</b></span>
                  <span>Success: <b style={{color: wf.success === 100 ? C.grn : C.yel}}>{wf.success}%</b></span>
                  <span>Last: <b style={{color:C.tx}}>{wf.last}</b></span>
                  <span>Next: <b style={{color: wf.st === "active" ? C.acc : C.txM}}>{wf.next}</b></span>
                </div>
              </div>
              <div style={{display:"flex", flexDirection:"column", gap:5, marginLeft:10}}>
                <Btn onClick={() => toggle(wf.id)} active={wf.st === "active"} color={wf.st === "active" ? C.grn : C.txM} size="sm">
                  {wf.st === "active" ? "⏸ Pause" : "▶ Resume"}
                </Btn>
                <Btn onClick={() => setSel(open ? null : wf.id)} size="sm">{open ? "Close" : "Detail"}</Btn>
              </div>
            </div>
            <Bar pct={wf.success} color={wf.success === 100 ? C.grn : C.yel} h={3}/>
            {open && (
              <div style={{marginTop:12, paddingTop:12, borderTop:`1px solid ${C.b1}`}}>
                <Lbl>Node Pipeline</Lbl>
                <div style={{display:"flex", gap:6, flexWrap:"wrap"}}>
                  {Array.from({length:wf.nodes}, (_, i) => (
                    <div key={i} style={{display:"flex", gap:5, alignItems:"center", padding:"5px 9px", background:C.s2, border:`1px solid ${C.b2}`, borderRadius:6, fontSize:10}}>
                      <span style={{color:C.acc, fontWeight:700}}>{i+1}</span>
                      <span style={{color:C.txM}}>{NODE_LABELS[i] || `Node ${i+1}`}</span>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </Card>
        );
      })}
    </div>
  );
}

// ─── KNOWLEDGE ───────────────────────────────────────────────────────────────
function KnowledgeView() {
  const [search, setSearch]   = useState("");
  const [results, setResults] = useState(null);
  const [busy, setBusy]       = useState(false);

  const TYPE_COLORS = {PDF:C.red, MD:C.acc, ZIP:C.yel, DOCX:C.grn};

  const filtered = KB_DOCS.filter(d =>
    d.title.toLowerCase().includes(search.toLowerCase()) ||
    d.tags.some(t => t.includes(search.toLowerCase()))
  );

  const doSearch = () => {
    if (!search.trim()) return;
    setBusy(true);
    setResults(null);
    setTimeout(() => {
      setResults([
        {doc:KB_DOCS[0].title, excerpt:`Architecture section references "${search}" in the Docker Compose deployment pattern.`, score:94},
        {doc:KB_DOCS[3].title, excerpt:`Code implementation for "${search}" — FastAPI + WebSocket + TypeScript client.`, score:88},
        {doc:KB_DOCS[1].title, excerpt:`PAO specification mentions "${search}" in the governance and execution model.`, score:81},
      ]);
      setBusy(false);
    }, 800);
  };

  return (
    <div style={{display:"flex", flexDirection:"column", gap:12}}>
      <div style={{display:"flex", gap:8}}>
        <Inp value={search} onChange={e => setSearch(e.target.value)}
          placeholder="RAG search knowledge base..."
          onKeyDown={e => e.key === "Enter" && doSearch()}
          style={{flex:1}}/>
        <Btn onClick={doSearch} size="md" active={!!search} color={C.acc} disabled={busy}>
          {busy ? "Searching..." : "Search"}
        </Btn>
        <Btn size="md" color={C.grn}>+ Upload</Btn>
      </div>

      <div style={{display:"grid", gridTemplateColumns:"repeat(4,1fr)", gap:10}}>
        {[
          {label:"Documents",  val:String(KB_DOCS.length), color:C.acc},
          {label:"Chunks",     val:fmt(KB_DOCS.reduce((s,d)=>s+d.chunks,0)), color:C.grn},
          {label:"Embeddings", val:"48,291", color:C.pur},
          {label:"Vector DB",  val:"ChromaDB", color:C.yel},
        ].map(s => (
          <Card key={s.label}><Lbl>{s.label}</Lbl><div style={{fontSize:18, fontWeight:800, color:s.color}}>{s.val}</div></Card>
        ))}
      </div>

      {results && (
        <Card style={{borderColor:`${C.acc}44`}}>
          <Lbl>RAG Results — "{search}"</Lbl>
          {results.map((r, i) => (
            <div key={i} style={{marginBottom:10, padding:10, background:C.s2, borderRadius:8, borderLeft:`3px solid ${r.score>=90?C.grn:r.score>=80?C.yel:C.acc}`}}>
              <div style={{display:"flex", justifyContent:"space-between", marginBottom:4}}>
                <span style={{fontSize:11, fontWeight:700, color:C.acc}}>{r.doc}</span>
                <Tag color={r.score>=90?C.grn:r.score>=80?C.yel:C.acc}>{r.score}% match</Tag>
              </div>
              <div style={{fontSize:12, color:C.txM, lineHeight:1.5}}>{r.excerpt}</div>
            </div>
          ))}
        </Card>
      )}

      {filtered.map(doc => (
        <Card key={doc.id}>
          <div style={{display:"flex", justifyContent:"space-between", alignItems:"flex-start"}}>
            <div style={{flex:1}}>
              <div style={{display:"flex", gap:7, alignItems:"center", marginBottom:6}}>
                <Tag color={TYPE_COLORS[doc.type] || C.acc}>{doc.type}</Tag>
                <span style={{fontSize:13, fontWeight:600, color:C.tx}}>{doc.title}</span>
              </div>
              <div style={{display:"flex", gap:12, fontSize:10, color:C.txM, marginBottom:7}}>
                <span>{doc.size}</span>
                <span>{doc.chunks} chunks</span>
                <span>{doc.date}</span>
              </div>
              <div style={{display:"flex", gap:5, flexWrap:"wrap"}}>
                {doc.tags.map(t => <Tag key={t} color={C.txM} style={{fontSize:9}}>{t}</Tag>)}
              </div>
            </div>
            <div style={{display:"flex", gap:6, marginLeft:10}}>
              <Btn size="sm">Search</Btn>
              <Btn size="sm" color={C.red}>Remove</Btn>
            </div>
          </div>
        </Card>
      ))}
    </div>
  );
}

// ─── SETTINGS ────────────────────────────────────────────────────────────────
function SettingsView() {
  const [cfg, setCfg] = useState({
    model:"claude-sonnet-4-6", ollama:true, voice:true, rag:true,
    wakeWord:"Hey JARVIS", ttsVoice:"ElevenLabs - Jahid",
    autoApprove:false, pao:true, discord:true, telegram:true,
    grafana:true, prometheus:true, notifications:true,
    mqttHost:"localhost:1883", wsPort:"8765", apiPort:"8000",
  });
  const set = (k, v) => setCfg(p => ({...p, [k]:v}));

  function Toggle({k, label, desc}) {
    return (
      <div style={{display:"flex", justifyContent:"space-between", alignItems:"center", padding:"9px 0", borderBottom:`1px solid ${C.b1}`}}>
        <div>
          <div style={{fontSize:13, color:C.tx}}>{label}</div>
          {desc && <div style={{fontSize:9, color:C.txM, marginTop:2}}>{desc}</div>}
        </div>
        <div onClick={() => set(k, !cfg[k])} style={{
          width:38, height:20, borderRadius:10, flexShrink:0,
          background: cfg[k] ? C.acc : C.b2,
          cursor:"pointer", position:"relative", transition:"background .2s"
        }}>
          <div style={{width:14, height:14, borderRadius:"50%", background:C.tx, position:"absolute", top:3, left: cfg[k] ? 21 : 3, transition:"left .2s"}}/>
        </div>
      </div>
    );
  }

  const sections = [
    {title:"AI Engine", body:(
      <>
        <div style={{marginBottom:10}}>
          <div style={{fontSize:10, color:C.txM, marginBottom:5}}>Primary Model</div>
          <select value={cfg.model} onChange={e => set("model", e.target.value)} style={{background:C.s2, border:`1px solid ${C.b2}`, borderRadius:6, padding:"8px 12px", color:C.tx, fontSize:13, width:"100%", outline:"none"}}>
            {["claude-opus-4-6","claude-sonnet-4-6","claude-haiku-4-5"].map(m => <option key={m}>{m}</option>)}
          </select>
        </div>
        <Toggle k="ollama"      label="Ollama Local Fallback"      desc="llama3/mistral when Claude API unavailable"/>
        <Toggle k="rag"         label="RAG Pipeline"               desc="ChromaDB semantic search for all queries"/>
        <Toggle k="autoApprove" label="Auto-approve Read-only Ops" desc="Skip confirmation for non-destructive tasks"/>
      </>
    )},
    {title:"Voice Pipeline", body:(
      <>
        <Toggle k="voice" label="Voice Mode" desc="Whisper v3 STT + ElevenLabs TTS"/>
        <div style={{opacity: cfg.voice ? 1 : .4, marginTop:10, display:"flex", flexDirection:"column", gap:10}}>
          {[["Wake Word","wakeWord"],["TTS Voice Profile","ttsVoice"]].map(([l,k]) => (
            <div key={k}>
              <div style={{fontSize:10, color:C.txM, marginBottom:4}}>{l}</div>
              <Inp value={cfg[k]} onChange={e => set(k, e.target.value)}/>
            </div>
          ))}
        </div>
      </>
    )},
    {title:"Infrastructure", body:(
      <>
        {[["MQTT Broker Host","mqttHost"],["WebSocket Port","wsPort"],["FastAPI Port","apiPort"]].map(([l,k]) => (
          <div key={k} style={{marginBottom:10}}>
            <div style={{fontSize:10, color:C.txM, marginBottom:4}}>{l}</div>
            <Inp value={cfg[k]} onChange={e => set(k, e.target.value)} style={{fontFamily:"monospace"}}/>
          </div>
        ))}
        <Toggle k="grafana"    label="Grafana Dashboard"    desc="Metrics visualisation on :3001"/>
        <Toggle k="prometheus" label="Prometheus Monitoring" desc="Metrics scraping on :9090"/>
      </>
    )},
    {title:"Integrations & Governance", body:(
      <>
        <Toggle k="discord"       label="Discord Bot"          desc="Owner-only commands, agent alerts"/>
        <Toggle k="telegram"      label="Telegram Bot"         desc="Mobile access to JARVIS"/>
        <Toggle k="pao"           label="PAO Governance Mode"  desc="Human confirmation required for all executions"/>
        <Toggle k="notifications" label="System Notifications" desc="Alerts for threats, failures, deploys"/>
      </>
    )},
  ];

  return (
    <div style={{display:"flex", flexDirection:"column", gap:12}}>
      {sections.map(sec => (
        <Card key={sec.title}>
          <Lbl>{sec.title}</Lbl>
          {sec.body}
        </Card>
      ))}
      <div style={{display:"flex", gap:10, paddingBottom:8}}>
        <Btn size="md" active color={C.grn}>Save Config</Btn>
        <Btn size="md" color={C.yel}>Export JSON</Btn>
        <Btn size="md" color={C.red}>Reset Defaults</Btn>
      </div>
    </div>
  );
}

// ─── APP SHELL ───────────────────────────────────────────────────────────────
const VIEWS = [
  {id:"dashboard", label:"Dashboard", icon:"⚡"},
  {id:"chat",      label:"Chat",      icon:"💬"},
  {id:"agents",    label:"Agents",    icon:"🤖"},
  {id:"memory",    label:"Memory",    icon:"🧠"},
  {id:"terminal",  label:"Terminal",  icon:"⬛"},
  {id:"workflows", label:"Workflows", icon:"⚙️"},
  {id:"knowledge", label:"Knowledge", icon:"📚"},
  {id:"settings",  label:"Settings",  icon:"🔧"},
];

export default function App() {
  const [booted, setBooted] = useState(false);
  const [view, setView]     = useState("dashboard");
  const [tick, setTick]     = useState(0);
  const boot = useCallback(() => setBooted(true), []);

  useEffect(() => {
    if (!booted) return;
    const iv = setInterval(() => setTick(t => t + 1), 1000);
    return () => clearInterval(iv);
  }, [booted]);

  if (!booted) return <BootScreen onDone={boot}/>;

  const pages = {
    dashboard: <Dashboard/>,
    chat:      <Chat/>,
    agents:    <AgentsView/>,
    memory:    <MemoryView/>,
    terminal:  <TerminalView/>,
    workflows: <WorkflowsView/>,
    knowledge: <KnowledgeView/>,
    settings:  <SettingsView/>,
  };

  return (
    <div style={{background:C.bg, minHeight:"100vh", color:C.tx, fontFamily:"-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif", display:"flex", flexDirection:"column"}}>
      <style>{`
        @keyframes jPulse { 0%,100%{opacity:.5;transform:scale(1)} 50%{opacity:1;transform:scale(1.3)} }
        @keyframes jDot   { 0%,80%,100%{transform:scale(.6);opacity:.4} 40%{transform:scale(1);opacity:1} }
        ::-webkit-scrollbar{width:3px} ::-webkit-scrollbar-track{background:transparent} ::-webkit-scrollbar-thumb{background:${C.b2};border-radius:2px}
        input::placeholder{color:${C.txD}} select option{background:${C.s2};color:${C.tx}} *{box-sizing:border-box;-webkit-font-smoothing:antialiased}
      `}</style>

      {/* TOP BAR */}
      <div style={{height:48, background:C.s1, borderBottom:`1px solid ${C.b1}`, display:"flex", alignItems:"center", justifyContent:"space-between", padding:"0 14px", flexShrink:0, zIndex:100}}>
        <div style={{display:"flex", alignItems:"center", gap:9}}>
          <div style={{width:26, height:26, borderRadius:6, background:C.accD, border:`1px solid ${C.acc}44`, display:"flex", alignItems:"center", justifyContent:"center", fontSize:13}}>⚡</div>
          <span style={{fontSize:14, fontWeight:900, color:C.acc, letterSpacing:1.5}}>JARVIS</span>
          <Tag color={C.acc}>v4.0</Tag>
          <Tag color={C.grn}>ONLINE</Tag>
          <Tag color={C.pur}>APEX SOVEREIGN</Tag>
        </div>

        <div style={{display:"flex", gap:2}}>
          {VIEWS.map(v => (
            <button key={v.id} onClick={() => setView(v.id)} style={{
              display:"flex", alignItems:"center", gap:5, padding:"5px 9px", borderRadius:6, cursor:"pointer",
              fontSize:11, fontWeight:600,
              border:`1px solid ${view === v.id ? `${C.acc}55` : "transparent"}`,
              background: view === v.id ? C.accD : "transparent",
              color: view === v.id ? C.acc : C.txM, transition:"all .15s"
            }}>
              <span>{v.icon}</span><span>{v.label}</span>
            </button>
          ))}
        </div>

        <div style={{display:"flex", gap:9, alignItems:"center"}}>
          <div style={{display:"flex", gap:4}}>
            {[C.grn, C.acc, C.pur, C.yel].map((col, i) => <Dot key={i} color={col} pulse size={6}/>)}
          </div>
          <span style={{fontSize:10, color:C.txM, fontFamily:"monospace", fontVariantNumeric:"tabular-nums"}}>
            {new Date().toLocaleTimeString("en-US", {hour12:false})}
          </span>
        </div>
      </div>

      {/* CONTENT */}
      <div style={{flex:1, overflowY:"auto", padding:14, maxWidth:1400, margin:"0 auto", width:"100%", display:"flex", flexDirection:"column"}}>
        {pages[view]}
      </div>

      {/* STATUS BAR */}
      <div style={{height:23, background:C.s1, borderTop:`1px solid ${C.b1}`, display:"flex", alignItems:"center", padding:"0 14px", gap:18, flexShrink:0, overflow:"hidden"}}>
        {[
          {label:"Agents",  val:`${AGENTS.filter(a=>a.st==="active").length}/12`, color:C.grn},
          {label:"API",     val:"Claude OK",  color:C.grn},
          {label:"Memory",  val:"3 tiers OK", color:C.yel},
          {label:"MQTT",    val:"8 topics",   color:C.pur},
          {label:"Voice",   val:"Ready",      color:C.ora},
          {label:"Docker",  val:"15/15",      color:C.grn},
          {label:"PAO",     val:"GOV ON",     color:C.acc},
          {label:"Tasks",   val:(12234+tick).toLocaleString(), color:C.txM},
        ].map(s => (
          <div key={s.label} style={{display:"flex", gap:4, alignItems:"center", flexShrink:0}}>
            <span style={{fontSize:9, color:C.txD}}>{s.label}:</span>
            <span style={{fontSize:9, color:s.color, fontWeight:700}}>{s.val}</span>
          </div>
        ))}
      </div>
    </div>
  );
}
