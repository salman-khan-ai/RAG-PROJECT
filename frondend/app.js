const cfg = window.APP_CONFIG || {};
const API = (cfg.API_BASE_URL || "/api/v1").replace(/\/+$/, "");
const TIMEOUT = cfg.REQUEST_TIMEOUT_MS || 120000;
const MAX_BYTES = 10 * 1024 * 1024;
const PAGE = 20;
const $ = (id) => document.getElementById(id);

const storage = {
  get: (k) => { try { return localStorage.getItem(k); } catch { return null; } },
  set: (k, v) => { try { localStorage.setItem(k, v); } catch {} },
  del: (k) => { try { localStorage.removeItem(k); } catch {} },
};

const state = {
  token: storage.get("docask.token"),
  mode: "login",
  docs: [], total: 0, offset: 0,
  selected: null,
  turns: [], activeId: null,
  poll: null,
};

/* ---------- API ---------- */
class ApiError extends Error { constructor(msg, status) { super(msg); this.status = status; } }

async function request(path, { method = "GET", json, body, auth = true } = {}) {
  const headers = {};
  if (auth && state.token) headers.Authorization = `Bearer ${state.token}`;
  if (json !== undefined) { headers["Content-Type"] = "application/json"; body = JSON.stringify(json); }
  const ctrl = new AbortController();
  const timer = setTimeout(() => ctrl.abort(), TIMEOUT);
  let res;
  try {
    res = await fetch(API + path, { method, headers, body, signal: ctrl.signal });
  } catch (e) {
    throw new ApiError(e.name === "AbortError" ? "The request timed out. Try again." : "Cannot reach the server. Check your connection.", 0);
  } finally { clearTimeout(timer); }
  let data = null;
  try { data = await res.json(); } catch {}
  if (!res.ok) {
    if (res.status === 401 && auth) { signOut(); throw new ApiError("Your session expired. Sign in again.", 401); }
    let d = data && data.detail;
    if (Array.isArray(d)) d = d.map((x) => x.msg).join(". ");
    throw new ApiError(d || `Request failed (${res.status}).`, res.status);
  }
  return data;
}

/* ---------- helpers ---------- */
const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const status = (s) => String(s || "").toLowerCase();
const isBusy = (d) => ["pending", "processing"].includes(status(d.status));

function show(view) {
  $("auth").classList.toggle("hidden", view !== "auth");
  $("app").classList.toggle("hidden", view !== "app");
}
function closePanels() {
  $("library").classList.remove("open"); $("evidence").classList.remove("open"); $("scrim").classList.add("hidden");
}
function openPanel(id) { $(id).classList.add("open"); $("scrim").classList.remove("hidden"); }
function note(text, err = false) { const n = $("libNote"); n.textContent = text; n.classList.toggle("err", err); }

/* ---------- auth ---------- */
function setMode(mode) {
  state.mode = mode;
  const signup = mode === "signup";
  $("nameField").classList.toggle("hidden", !signup);
  $("authSubmit").textContent = signup ? "Create account" : "Sign in";
  $("authSwitch").textContent = signup ? "I already have an account" : "Create an account";
  $("authLead").textContent = signup ? "Create an account to upload documents." : "Sign in to question your documents.";
  $("password").autocomplete = signup ? "new-password" : "current-password";
  $("authError").textContent = "";
}
$("authSwitch").onclick = () => setMode(state.mode === "login" ? "signup" : "login");

$("authForm").onsubmit = async (e) => {
  e.preventDefault();
  const email = $("email").value.trim(), password = $("password").value, name = $("name").value.trim();
  const err = $("authError"); err.textContent = "";
  if (!email || !password || (state.mode === "signup" && !name)) { err.textContent = "Fill in all fields."; return; }
  const btn = $("authSubmit"); btn.disabled = true;
  try {
    if (state.mode === "signup") await request("/signup", { method: "POST", json: { name, email, password }, auth: false });
    const r = await request("/login", { method: "POST", json: { email, password }, auth: false });
    state.token = r.token; storage.set("docask.token", r.token);
    $("password").value = "";
    start();
  } catch (e2) {
    err.textContent = e2.status === 409 ? "That email is already registered. Sign in instead."
      : e2.status === 401 ? "Email or password is incorrect." : e2.message;
  } finally { btn.disabled = false; }
};

function signOut() {
  state.token = null; storage.del("docask.token");
  clearTimeout(state.poll);
  Object.assign(state, { docs: [], total: 0, offset: 0, selected: null, turns: [], activeId: null });
  closePanels(); setMode("login"); show("auth");
}
$("logout").onclick = signOut;

/* ---------- documents ---------- */
async function loadDocs() {
  clearTimeout(state.poll);
  try {
    const r = await request(`/documents?limit=${PAGE}&offset=${state.offset}`);
    state.docs = r.items; state.total = r.total;
    if (state.selected) {
      const fresh = r.items.find((d) => d.id === state.selected.id);
      if (fresh) state.selected = fresh;
    }
    renderDocs();
    if (state.docs.some(isBusy)) state.poll = setTimeout(loadDocs, 3000);
  } catch (e) { if (e.status !== 401) note(e.message, true); }
}

function renderDocs() {
  const ul = $("docList");
  if (!state.docs.length) {
    ul.innerHTML = '<li class="empty-list">No documents yet. Upload a PDF or text file to begin.</li>';
  } else {
    ul.innerHTML = state.docs.map((d) => `
      <li class="doc" role="option" tabindex="0" data-id="${d.id}" aria-selected="${state.selected?.id === d.id}">
        <div class="n" title="${esc(d.filename)}">${esc(d.filename)}</div>
        <div class="m"><span class="st ${status(d.status)}">${esc(status(d.status))}</span>
        <span>${new Date(d.created_at).toLocaleDateString()}</span></div>
      </li>`).join("");
  }
  const pages = Math.max(1, Math.ceil(state.total / PAGE));
  $("pageInfo").textContent = `${Math.floor(state.offset / PAGE) + 1} of ${pages}`;
  $("prev").disabled = state.offset === 0;
  $("next").disabled = state.offset + PAGE >= state.total;
  renderScope();
}

function selectDoc(id) {
  const d = state.docs.find((x) => x.id === id); if (!d) return;
  if (status(d.status) === "failed") { note("Processing failed for this document. Upload it again.", true); return; }
  if (status(d.status) !== "completed") { note("This document is still processing.", true); return; }
  state.selected = state.selected?.id === id ? null : d;
  note(""); renderDocs(); closePanels();
}
$("docList").addEventListener("click", (e) => { const li = e.target.closest(".doc"); if (li) selectDoc(+li.dataset.id); });
$("docList").addEventListener("keydown", (e) => {
  const li = e.target.closest(".doc");
  if (li && (e.key === "Enter" || e.key === " ")) { e.preventDefault(); selectDoc(+li.dataset.id); }
});
$("prev").onclick = () => { state.offset = Math.max(0, state.offset - PAGE); loadDocs(); };
$("next").onclick = () => { state.offset += PAGE; loadDocs(); };

function renderScope() {
  $("scopeName").textContent = state.selected ? state.selected.filename : "all documents";
  $("clearScope").classList.toggle("hidden", !state.selected);
}
$("clearScope").onclick = () => { state.selected = null; renderDocs(); };

$("pick").onclick = () => $("file").click();
$("file").onchange = async (e) => {
  const file = e.target.files[0]; e.target.value = ""; if (!file) return;
  const ext = file.name.split(".").pop().toLowerCase();
  if (!["pdf", "txt"].includes(ext)) { note("Only PDF and TXT files are supported.", true); return; }
  if (file.size > MAX_BYTES) { note("That file is over the 10 MB limit.", true); return; }
  const btn = $("pick"); btn.disabled = true; note(`Uploading ${file.name}…`);
  try {
    const fd = new FormData(); fd.append("file", file);
    await request("/documents", { method: "POST", body: fd });
    note("Uploaded. Processing can take a minute.");
    state.offset = 0; await loadDocs();
  } catch (err) { if (err.status !== 401) note(err.message, true); }
  finally { btn.disabled = false; }
};

/* ---------- conversation ---------- */
function formatAnswer(text, turnId) {
  const inline = (s) => esc(s)
    .replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>")
    .replace(/\[(S\d+)\]/g, `<button class="cite" data-turn="${turnId}" data-src="$1">$1</button>`);
  return text.trim().split(/\n{2,}/).map((block) => {
    const lines = block.split("\n");
    if (lines.every((l) => /^\s*[-*]\s+/.test(l)))
      return "<ul>" + lines.map((l) => `<li>${inline(l.replace(/^\s*[-*]\s+/, ""))}</li>`).join("") + "</ul>";
    return "<p>" + lines.map(inline).join("<br>") + "</p>";
  }).join("");
}

function renderThread() {
  const el = $("thread");
  if (!state.turns.length) {
    el.innerHTML = `<div class="empty"><h2>Ask your documents</h2>
      <p>Upload a file, wait until it shows as completed, then ask a question. Every answer links back to the passages it came from. Select a document on the left to limit the search to that file.</p></div>`;
    return;
  }
  el.innerHTML = state.turns.map((t) => {
    let body;
    if (t.state === "wait") body = '<div class="ans wait">Searching your documents…</div>';
    else if (t.state === "error") body = `<div class="ans err">${esc(t.error)}</div>`;
    else body = `<div class="ans">${formatAnswer(t.answer, t.id)}</div>
      <div class="tools">${t.sources.length ? `<button class="linkish" data-open="${t.id}">View ${t.sources.length} source${t.sources.length > 1 ? "s" : ""}</button>` : ""}
      <button class="linkish" data-copy="${t.id}">Copy answer</button></div>`;
    return `<article class="turn ${t.id === state.activeId ? "active" : ""}" data-id="${t.id}">
      <h3 class="q">${esc(t.question)}</h3><p class="q-scope">Searched ${esc(t.scope)}</p>${body}</article>`;
  }).join("");
}

function renderEvidence(hit) {
  const t = state.turns.find((x) => x.id === state.activeId);
  const body = $("evBody");
  if (!t || !t.sources?.length) { body.innerHTML = '<p class="ev-empty">Sources for the selected answer appear here.</p>'; return; }
  body.innerHTML = t.sources.map((s) => `
    <div class="src ${s.source_id === hit ? "hit" : ""}" id="src-${s.source_id}">
      <div class="t"><span>${s.source_id}: ${esc(s.filename)}${s.page_number != null ? `, page ${s.page_number}` : ""}</span>
      <span>${Math.round(s.relevance_score * 100)}% match</span></div>
      <p class="p">${esc(s.excerpt)}</p></div>`).join("");
  if (hit) document.getElementById(`src-${hit}`)?.scrollIntoView({ block: "nearest", behavior: "smooth" });
}

function activate(id, hit) {
  state.activeId = id; renderThread(); renderEvidence(hit);
}

$("thread").addEventListener("click", (e) => {
  const cite = e.target.closest(".cite");
  if (cite) { activate(+cite.dataset.turn, cite.dataset.src); openPanel("evidence"); return; }
  const open = e.target.closest("[data-open]");
  if (open) { activate(+open.dataset.open); openPanel("evidence"); return; }
  const copy = e.target.closest("[data-copy]");
  if (copy) {
    const t = state.turns.find((x) => x.id === +copy.dataset.copy);
    navigator.clipboard?.writeText(t.answer).then(() => { copy.textContent = "Copied"; setTimeout(() => (copy.textContent = "Copy answer"), 1500); });
  }
});

let seq = 0;
$("askForm").onsubmit = async (e) => {
  e.preventDefault();
  const q = $("question"), question = q.value.trim(); if (!question) return;
  const turn = { id: ++seq, question, scope: state.selected ? state.selected.filename : "all documents", state: "wait", sources: [] };
  state.turns.push(turn); state.activeId = turn.id;
  q.value = ""; q.style.height = "auto"; $("askBtn").disabled = true;
  renderThread(); renderEvidence();
  $("thread").scrollTop = $("thread").scrollHeight;
  try {
    const path = state.selected ? `/documents/${state.selected.id}/ask` : "/documents/ask";
    const r = await request(path, { method: "POST", json: { question } });
    Object.assign(turn, { state: "done", answer: r.answer, sources: r.sources || [] });
  } catch (err) {
    Object.assign(turn, { state: "error", error: err.status === 502 ? "The answer service is unavailable. Try again shortly." : err.message });
  }
  $("askBtn").disabled = false;
  renderThread(); renderEvidence();
  $("thread").scrollTop = $("thread").scrollHeight;
};

const qEl = $("question");
qEl.addEventListener("input", () => { qEl.style.height = "auto"; qEl.style.height = qEl.scrollHeight + "px"; });
qEl.addEventListener("keydown", (e) => {
  if (e.key === "Enter" && !e.shiftKey && !e.isComposing) { e.preventDefault(); $("askForm").requestSubmit(); }
});

/* ---------- shell ---------- */
$("openLib").onclick = () => openPanel("library");
$("openEvidence").onclick = () => openPanel("evidence");
$("closeEvidence").onclick = closePanels;
$("scrim").onclick = closePanels;
document.addEventListener("keydown", (e) => { if (e.key === "Escape") closePanels(); });

function start() { show("app"); renderThread(); renderEvidence(); renderDocs(); loadDocs(); }
if (state.token) start(); else { setMode("login"); show("auth"); }
