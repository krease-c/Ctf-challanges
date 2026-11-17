/*
 * Kanzu Workspace - team collaboration app (Web challenge: Prototype Pollution, Hard)
 *
 * Presented as an ordinary team workspace. Members can save UI preferences, which
 * the server deep-merges into their stored settings with a hand-rolled merge that
 * recurses through __proto__ (CWE-1321). Sending
 *     {"__proto__": {"isAdmin": true}}
 * pollutes the prototype of the member's settings object, so an object created
 * from that prototype inherits isAdmin === true. The admin console checks exactly
 * that, and returns the flag.
 *
 * HARDENED FOR MULTIPLAYER HOSTING: the pollution is scoped to a *per-session*
 * base object instead of the global Object.prototype. Each session's settings are
 * Object.create(sessionBase), so the payload pollutes only that session's base,
 * and deepMerge refuses to write into the built-in prototypes (Object/Array/
 * Function.prototype). This keeps the exploit and its payload identical, but:
 *   - one player's pollution never affects another player (no free riders),
 *   - a nested __proto__ cannot escalate to the real Object.prototype (the merge
 *     stops at the built-in prototype), so no global/ cross-player DoS,
 *   - it disappears when the session is pruned - no janitor, no restarts needed.
 */
const express = require("express");
const crypto = require("crypto");

const FLAG = process.env.FLAG || "flag{test_flag_set_FLAG_env_var}";
const PORT = process.env.PORT || 8007;

const app = express();
app.use(express.json());

// ---- tiny cookie-based sessions (no external dep) --------------------------
const sessions = {};                       // sid -> { name, base, prefs, seen }
const SESSION_TTL_MS = 60 * 60 * 1000;     // prune idle sessions after 1h
const MAX_SESSIONS = 5000;                 // bound memory

function parseCookies(req) {
  const out = {};
  (req.headers.cookie || "").split(";").forEach((c) => {
    const i = c.indexOf("=");
    if (i > -1) out[c.slice(0, i).trim()] = decodeURIComponent(c.slice(i + 1).trim());
  });
  return out;
}

function pruneSessions() {
  const now = Date.now();
  const ids = Object.keys(sessions);
  for (const id of ids) if (now - sessions[id].seen > SESSION_TTL_MS) delete sessions[id];
  if (Object.keys(sessions).length > MAX_SESSIONS) {
    Object.keys(sessions)
      .sort((a, b) => sessions[a].seen - sessions[b].seen)
      .slice(0, Object.keys(sessions).length - MAX_SESSIONS)
      .forEach((id) => delete sessions[id]);
  }
}

function session(req, res) {
  let sid = parseCookies(req).sid;
  if (!sid || !sessions[sid]) {
    pruneSessions();
    sid = crypto.randomBytes(16).toString("hex");
    // Per-session base. settings inherit from it, so the __proto__ payload lands
    // on THIS session's base (not the global prototype, which deepMerge refuses
    // to touch). base is a normal object so the __proto__ traversal still works.
    const base = {};
    const prefs = Object.create(base);
    prefs.theme = "light";
    prefs.density = "comfortable";
    sessions[sid] = { name: "you", base, prefs, seen: Date.now() };
    res.setHeader("Set-Cookie", `sid=${sid}; HttpOnly; SameSite=Lax; Path=/`);
  }
  sessions[sid].seen = Date.now();
  return sessions[sid];
}

// ---- the vulnerable deep-merge (realistic preference merge) ----------------
function isObject(v) { return v && typeof v === "object" && !Array.isArray(v); }

// The __proto__ traversal is still the vuln, but we never write into the shared
// built-in prototypes, so pollution can't escape the per-session base object.
const BUILTIN_PROTOS = new Set([Object.prototype, Array.prototype, Function.prototype]);

function deepMerge(target, source) {
  if (!isObject(target) || BUILTIN_PROTOS.has(target)) return target;
  for (const key of Object.keys(source)) {
    if (isObject(source[key])) {
      if (!isObject(target[key])) target[key] = {};
      deepMerge(target[key], source[key]);         // recurses through __proto__
    } else {
      target[key] = source[key];
    }
  }
  return target;
}

// ---- pages -----------------------------------------------------------------
app.get("/", (req, res) => {
  const s = session(req, res);
  res.type("html").send(page(s));
});

app.patch("/api/preferences", (req, res) => {
  const s = session(req, res);
  deepMerge(s.prefs, req.body || {});
  res.json({ ok: true, prefs: s.prefs });
});

app.get("/admin", (req, res) => {
  const s = session(req, res);
  const gate = Object.create(s.base);              // inherits this session's base
  if (gate.isAdmin === true) {
    return res.type("html").send(adminPage(FLAG));
  }
  res.status(403).type("html").send(adminPage(null));
});

app.listen(PORT, "0.0.0.0", () => console.log(`Kanzu on :${PORT}`));

// ---- views -----------------------------------------------------------------
function page(s) {
  return `<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>Kanzu Workspace</title>
<style>
 :root{--bg:#f6f7fb;--ink:#1d2433;--line:#e6e8f0;--brand:#5b4bdb;--brand2:#8b7bff;--sub:#6b7488;--ok:#15a06b}
 *{box-sizing:border-box}body{margin:0;font-family:"Segoe UI",system-ui,Roboto,sans-serif;color:var(--ink);background:var(--bg)}
 .top{background:#fff;border-bottom:1px solid var(--line);padding:12px 22px;display:flex;align-items:center;gap:12px}
 .top b{font-size:17px}.top b span{color:var(--brand)}
 .top .nav{margin-left:24px;display:flex;gap:18px}.top .nav a{color:var(--sub);text-decoration:none;font-size:14px}
 .top .me{margin-left:auto;display:flex;align-items:center;gap:9px;color:var(--sub);font-size:14px}
 .av{width:30px;height:30px;border-radius:50%;background:linear-gradient(135deg,var(--brand),var(--brand2));color:#fff;display:grid;place-items:center;font-weight:700}
 main{max-width:900px;margin:26px auto;padding:0 18px;display:grid;grid-template-columns:1fr 300px;gap:20px}
 @media(max-width:760px){main{grid-template-columns:1fr}}
 .card{background:#fff;border:1px solid var(--line);border-radius:14px;padding:20px}
 h1{font-size:20px;margin:0 0 4px}.sub{color:var(--sub);margin:0 0 18px;font-size:14px}
 .board{display:grid;grid-template-columns:repeat(3,1fr);gap:12px}
 .col{background:#f3f4f9;border:1px solid var(--line);border-radius:10px;padding:10px;min-height:120px}
 .col h4{margin:4px 6px 10px;font-size:12px;letter-spacing:.5px;text-transform:uppercase;color:var(--sub)}
 .tk{background:#fff;border:1px solid var(--line);border-radius:8px;padding:9px 10px;font-size:13px;margin-bottom:8px}
 h3{font-size:14px;margin:0 0 12px}
 label{display:block;font-size:13px;color:var(--sub);margin:10px 0 5px}
 select,input{width:100%;padding:9px;border:1px solid var(--line);border-radius:8px;font-size:14px}
 button{margin-top:14px;width:100%;padding:10px;border:0;border-radius:8px;background:var(--brand);color:#fff;font-weight:700;cursor:pointer}
 .note{margin-top:10px;font-size:13px;color:var(--ok);min-height:18px}
</style></head><body>
<div class="top"><b>Kan<span>zu</span></b>
  <div class="nav"><a href="/">Board</a><a href="/admin">Admin</a></div>
  <div class="me"><span>${s.name}</span><span class="av">Y</span></div>
</div>
<main>
  <div class="card">
    <h1>Product Launch</h1><p class="sub">Your team's board · 3 lists</p>
    <div class="board">
      <div class="col"><h4>To do</h4><div class="tk">Draft release notes</div><div class="tk">QA sign-off</div></div>
      <div class="col"><h4>Doing</h4><div class="tk">Landing page copy</div></div>
      <div class="col"><h4>Done</h4><div class="tk">Pricing review</div><div class="tk">Beta invites</div></div>
    </div>
  </div>
  <div class="card">
    <h3>Workspace preferences</h3>
    <label>Theme</label>
    <select id="theme"><option>light</option><option>dark</option><option>system</option></select>
    <label>Density</label>
    <select id="density"><option>comfortable</option><option>compact</option></select>
    <button onclick="save()">Save preferences</button>
    <div class="note" id="note"></div>
  </div>
</main>
<script>
  async function save(){
    const body={theme:document.getElementById('theme').value,density:document.getElementById('density').value};
    const r=await fetch('/api/preferences',{method:'PATCH',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});
    document.getElementById('note').textContent = (await r.json()).ok ? 'Preferences saved.' : 'Could not save.';
  }
</script>
</body></html>`;
}

function adminPage(flag) {
  return `<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>Admin · Kanzu</title>
<style>body{margin:0;font-family:"Segoe UI",system-ui,Roboto,sans-serif;background:#f6f7fb;color:#1d2433}
 .top{background:#fff;border-bottom:1px solid #e6e8f0;padding:12px 22px}.top b span{color:#5b4bdb}
 main{max-width:620px;margin:40px auto;padding:0 18px}
 .card{background:#fff;border:1px solid #e6e8f0;border-radius:14px;padding:24px}
 code{display:block;background:#0b1220;color:#6fe3a0;padding:12px 14px;border-radius:9px;margin-top:10px;
   font-family:ui-monospace,Menlo,Consolas,monospace;word-break:break-all}
 .deny{color:#b23b3b}a{color:#5b4bdb;text-decoration:none}</style></head><body>
<div class="top"><b>Kan<span>zu</span> · Admin console</b></div>
<main><div class="card">
 ${flag
    ? `<h2>Workspace administration</h2><p>Billing &amp; security settings for all members.</p>
       <p>Master workspace key:</p><code>${flag}</code>`
    : `<h2 class="deny">403 — Administrators only</h2>
       <p>Your account doesn't have workspace admin privileges.</p><p><a href="/">← Back to board</a></p>`}
</div></main></body></html>`;
}
