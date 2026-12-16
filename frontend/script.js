// MathProof AI — Interactive Frontend Controller

let activeDifficulty = "Basic";
let libDifficulty = "Basic";
let libOffset = 0;
const LIB_PAGE_SIZE = 24;
let libTotal = 0;
let lastProofData = null;
let chartInstances = {};
let isProving = false;

function escapeHtml(str) {
  return String(str ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function showToast(message) {
  const container = document.getElementById("toast-container");
  const toast = document.createElement("div");
  toast.className = "toast";
  toast.textContent = message;
  container.appendChild(toast);
  setTimeout(() => toast.remove(), 2600);
}

function statusBadgeHtml(status) {
  if (status === "VERIFIED") return `<span class="status-badge badge-verified">VERIFIED</span>`;
  if (["UNSUPPORTED", "NEEDS CLARIFICATION", "TIMEOUT", "UNSUPPORTED ENVIRONMENT"].includes(status)) {
    return `<span class="status-badge badge-warn">${escapeHtml(status)}</span>`;
  }
  return `<span class="status-badge badge-failed">${escapeHtml(status)}</span>`;
}

// ==================== THEME (DARK / LIGHT) ====================
const themeBtn = document.getElementById("theme-toggle-btn");
function applyTheme(theme) {
  document.documentElement.setAttribute("data-theme", theme);
  localStorage.setItem("mathproof_theme", theme);
  document.getElementById("theme-icon").textContent = theme === "dark" ? "☀️" : "🌙";
  document.getElementById("theme-label").textContent = theme === "dark" ? "Light Mode" : "Dark Mode";
  if (document.getElementById("section-performance").classList.contains("active")) {
    loadPerformance();
  }
}
applyTheme(localStorage.getItem("mathproof_theme") || "light");
themeBtn.addEventListener("click", () => {
  const cur = document.documentElement.getAttribute("data-theme") || "light";
  applyTheme(cur === "dark" ? "light" : "dark");
});

// ==================== SIDEBAR & NAVIGATION ====================
const sidebar = document.getElementById("sidebar");
const backdrop = document.getElementById("sidebar-backdrop");

document.getElementById("sidebar-collapse-btn").addEventListener("click", () => {
  sidebar.classList.toggle("collapsed");
});

document.getElementById("mobile-menu-btn").addEventListener("click", () => {
  sidebar.classList.add("mobile-open");
  backdrop.classList.remove("hidden");
  backdrop.classList.add("active");
});

backdrop.addEventListener("click", () => {
  sidebar.classList.remove("mobile-open");
  backdrop.classList.add("hidden");
  backdrop.classList.remove("active");
});

function switchSection(name) {
  document.querySelectorAll(".nav-item").forEach((b) => b.classList.toggle("active", b.dataset.section === name));
  document.querySelectorAll(".page-section").forEach((s) => s.classList.toggle("active", s.id === `section-${name}`));
  sidebar.classList.remove("mobile-open");
  backdrop.classList.add("hidden");
  backdrop.classList.remove("active");

  if (name === "home") loadHomeStats();
  if (name === "library") loadLibrary();
  if (name === "history") loadHistory();
  if (name === "performance") loadPerformance();
}

document.querySelectorAll(".nav-item").forEach((btn) => {
  btn.addEventListener("click", () => switchSection(btn.dataset.section));
});

// ==================== MODAL ====================
const modal = document.getElementById("detail-modal");
document.getElementById("modal-close-btn").addEventListener("click", () => modal.classList.add("hidden"));
modal.addEventListener("click", (e) => {
  if (e.target === modal) modal.classList.add("hidden");
});
document.addEventListener("keydown", (e) => {
  if (e.key === "Escape" && !modal.classList.contains("hidden")) {
    modal.classList.add("hidden");
  }
});
function openModal(title, html) {
  document.getElementById("modal-title").textContent = title;
  document.getElementById("modal-body").innerHTML = html;
  modal.classList.remove("hidden");
}

// ==================== HOME STATS & SIDEBAR ENV ====================
function animateValue(el, target, suffix = "") {
  if (target == null || Number.isNaN(Number(target))) {
    el.textContent = "Not Available";
    return;
  }
  const end = Number(target);
  const isFloat = !Number.isInteger(end);
  const duration = 450;
  const start = performance.now();
  function tick(now) {
    const p = Math.min(1, (now - start) / duration);
    const val = end * p;
    el.textContent = (isFloat ? val.toFixed(2) : Math.round(val)) + suffix;
    if (p < 1) requestAnimationFrame(tick);
  }
  requestAnimationFrame(tick);
}

async function loadHomeStats() {
  try {
    const res = await fetch("/api/stats");
    const d = await res.json();
    animateValue(document.getElementById("kpi-dataset"), d.dataset_records);
    animateValue(document.getElementById("kpi-verified"), d.verified_theorems);
    animateValue(document.getElementById("kpi-rate"), d.success_rate, "%");
    animateValue(document.getElementById("kpi-time"), d.avg_verification_time, "s");

    const leanEl = document.getElementById("sidebar-lean-status");
    leanEl.querySelector(".dot").className = d.lean_available ? "dot" : "dot dot-warn";
    leanEl.querySelector(".env-text").textContent = d.lean_available ? `Lean: ${d.lean_mode}` : "Lean: Unavailable";

    const aiEl = document.getElementById("sidebar-ai-status");
    aiEl.querySelector(".env-text").textContent = d.ai_mode || "Offline Mode";
  } catch (err) {
    console.error("Stats load error:", err);
  }
}

// ==================== HOME GENERATOR & EXAMPLES ====================
document.querySelectorAll(".diff-pill").forEach((btn) => {
  btn.addEventListener("click", () => {
    document.querySelectorAll(".diff-pill").forEach((b) => b.classList.remove("active"));
    btn.classList.add("active");
    activeDifficulty = btn.dataset.difficulty;
    document.getElementById("examples-diff-label").textContent = activeDifficulty;
    loadExamples(activeDifficulty);
  });
});

const theoremInput = document.getElementById("theorem-input");
const charCounter = document.getElementById("char-counter");
theoremInput.addEventListener("input", () => {
  charCounter.textContent = `${theoremInput.value.length} / 2000`;
});
theoremInput.addEventListener("keydown", (e) => {
  if ((e.ctrlKey || e.metaKey) && e.key === "Enter") {
    e.preventDefault();
    document.getElementById("generate-proof-btn").click();
  }
});

async function loadExamples(difficulty) {
  try {
    const res = await fetch(`/api/examples?difficulty=${encodeURIComponent(difficulty)}`);
    const data = await res.json();
    const grid = document.getElementById("examples-grid");
    grid.innerHTML = (data.examples || [])
      .map(
        (ex, idx) => `
        <button class="example-card" data-idx="${idx}">
          <div class="ex-top">
            <span class="ex-symbol">${escapeHtml(ex.symbol || "∀")}</span>
            <span class="tag tag-indigo">${escapeHtml(ex.domain)}</span>
          </div>
          <div>
            <strong>${escapeHtml(ex.title)}</strong>
            <p class="small-muted" style="margin-top:0.2rem;">${escapeHtml(ex.statement)}</p>
          </div>
          <div class="ex-foot">
            <span>${escapeHtml(ex.difficulty)}</span>
            <span>Try Theorem →</span>
          </div>
        </button>`
      )
      .join("");

    grid.querySelectorAll(".example-card").forEach((card, i) => {
      card.addEventListener("click", () => {
        const ex = data.examples[i];
        theoremInput.value = ex.statement;
        charCounter.textContent = `${ex.statement.length} / 2000`;
        document.getElementById("input-mode-select").value = ex.input_mode || "auto";
        document.getElementById("domain-select").value = ex.domain || "Auto";
        theoremInput.focus();
        window.scrollTo({ top: 180, behavior: "smooth" });
      });
    });
  } catch (err) {
    console.error("Examples load error:", err);
  }
}

document.getElementById("generate-proof-btn").addEventListener("click", async () => {
  if (isProving) return;
  const statement = theoremInput.value.trim();
  const errorBanner = document.getElementById("error-banner");
  errorBanner.classList.add("hidden");

  if (!statement) {
    errorBanner.textContent = "Please enter a mathematical theorem or select an example below.";
    errorBanner.classList.remove("hidden");
    return;
  }

  const input_mode = document.getElementById("input-mode-select").value;
  const domain = document.getElementById("domain-select").value;
  const max_attempts = parseInt(document.getElementById("attempts-input").value, 10) || 3;

  isProving = true;
  const genBtn = document.getElementById("generate-proof-btn");
  genBtn.disabled = true;
  document.getElementById("result-empty-state").classList.add("hidden");
  document.getElementById("proof-result-panel").classList.add("hidden");
  document.getElementById("loading-panel").classList.remove("hidden");

  const t0 = performance.now();
  const timerEl = document.getElementById("elapsed-timer");
  const timerId = setInterval(() => {
    timerEl.textContent = `${((performance.now() - t0) / 1000).toFixed(1)}s`;
  }, 100);

  try {
    const res = await fetch("/api/prove", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        statement,
        input_mode,
        domain,
        difficulty: activeDifficulty,
        max_attempts,
        use_ai: true,
      }),
    });
    const data = await res.json();
    if (!res.ok) {
      throw new Error(data.detail || "Unable to verify theorem.");
    }
    lastProofData = data;
    renderProofResult(data);
    document.getElementById("proof-result-panel").classList.remove("hidden");
    loadHomeStats();
  } catch (err) {
    errorBanner.textContent = `Could not complete verification: ${err.message || "Please check server connection."}`;
    errorBanner.classList.remove("hidden");
  } finally {
    clearInterval(timerId);
    document.getElementById("loading-panel").classList.add("hidden");
    genBtn.disabled = false;
    isProving = false;
  }
});

document.getElementById("clear-btn").addEventListener("click", () => {
  theoremInput.value = "";
  charCounter.textContent = "0 / 2000";
  document.getElementById("error-banner").classList.add("hidden");
  document.getElementById("proof-result-panel").classList.add("hidden");
  document.getElementById("result-empty-state").classList.remove("hidden");
});

document.getElementById("try-another-btn").addEventListener("click", () => {
  document.getElementById("clear-btn").click();
  theoremInput.focus();
  window.scrollTo({ top: 180, behavior: "smooth" });
});

document.getElementById("jump-lean-btn").addEventListener("click", () => {
  const acc = document.getElementById("acc-lean-proof");
  acc.open = true;
  acc.scrollIntoView({ behavior: "smooth" });
});

document.getElementById("copy-proof-btn").addEventListener("click", () => {
  if (!lastProofData) return;
  const expl = lastProofData.structured_explanation || {};
  const txt = [
    `Theorem: ${expl.theorem || lastProofData.original_statement}`,
    `Given: ${expl.given || ""}`,
    `To Prove: ${expl.to_prove || ""}`,
    `Proof:\n` + (expl.steps || []).map((s, i) => `Step ${i + 1}: ${s}`).join("\n"),
    `Conclusion: ${expl.conclusion || ""}`,
    `Formal Verification: ${lastProofData.final_status}`,
  ].join("\n\n");
  navigator.clipboard.writeText(txt);
  showToast("Proof copied to clipboard!");
});

document.getElementById("copy-lean-btn").addEventListener("click", () => {
  const code = document.getElementById("res-lean-code").textContent;
  navigator.clipboard.writeText(code);
  showToast("Lean 4 code copied!");
});

document.getElementById("download-proof-btn").addEventListener("click", () => {
  if (!lastProofData) return;
  const expl = lastProofData.structured_explanation || {};
  const md = [
    `# ${expl.theorem || lastProofData.original_statement}`,
    `**Category:** ${lastProofData.domain} | **Difficulty:** ${lastProofData.difficulty} | **Verification:** ${lastProofData.final_status}`,
    `## Given\n${expl.given || ""}`,
    `## To Prove\n${expl.to_prove || ""}`,
    `## Proof\n` + (expl.steps || []).map((s, i) => `${i + 1}. ${s}`).join("\n"),
    `## Conclusion\n${expl.conclusion || ""}`,
    `## Lean 4 Formal Code\n\`\`\`lean\n${lastProofData.verified_lean_code || ""}\n\`\`\``,
  ].join("\n\n");
  const blob = new Blob([md], { type: "text/markdown" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = "mathproof_result.md";
  a.click();
  URL.revokeObjectURL(url);
  showToast("Downloaded mathproof_result.md");
});

function renderProofResult(data) {
  const expl = data.structured_explanation || {};
  document.getElementById("res-category").textContent = data.domain || "General";
  document.getElementById("res-difficulty").textContent = data.difficulty || "Basic";
  document.getElementById("res-time-badge").textContent = `${data.execution_time ?? 0}s`;
  document.getElementById("res-status-badge").outerHTML = `<span id="res-status-badge">${statusBadgeHtml(data.final_status)}</span>`;

  document.getElementById("res-theorem-title").textContent = expl.theorem || data.original_statement;
  document.getElementById("res-given").textContent = expl.given || "—";
  document.getElementById("res-to-prove").textContent = expl.to_prove || "—";
  document.getElementById("res-approach").textContent = expl.approach || data.strategy || "—";

  const steps = expl.steps || data.explanation || [];
  document.getElementById("res-steps").innerHTML = steps
    .map(
      (s, idx) => `
      <div class="timeline-step">
        <div class="step-marker">${idx + 1}</div>
        <div class="step-heading">Step ${idx + 1}</div>
        <div class="step-body">${escapeHtml(s)}</div>
      </div>`
    )
    .join("");

  document.getElementById("res-conclusion").textContent = expl.conclusion || "—";

  // Technical Accordions
  document.getElementById("res-formal-note").textContent = data.formalization_note || "";
  document.getElementById("res-formal").textContent = data.formal_statement || "(Not formalized)";
  document.getElementById("res-lean-code").textContent = data.verified_lean_code || "(No Lean code)";

  document.getElementById("res-retriever-method").textContent = data.retrieval?.method || "—";
  document.getElementById("res-retrieval-list").innerHTML = (data.retrieval?.results || [])
    .map((r) => {
      const pct = Math.max(0, Math.min(100, Math.round((r.similarity_score || 0) * 100)));
      return `
        <div class="retrieval-item">
          <div class="ret-top">
            <strong>${escapeHtml(r.title)}</strong>
            <span class="tag tag-neutral">${escapeHtml(r.domain)} · ${escapeHtml(r.source)}</span>
          </div>
          <div class="sim-bar-wrap">
            <div class="sim-bar"><div class="sim-fill" style="width:${pct}%"></div></div>
            <span class="small-muted">${(r.similarity_score || 0).toFixed(3)}</span>
          </div>
        </div>`;
    })
    .join("");

  document.getElementById("res-mode").textContent = data.mode || "—";
  document.getElementById("res-domain-method").textContent = data.domain_method || "—";
  document.getElementById("res-strategy-text").textContent = data.strategy || "—";

  const atts = data.attempts || [];
  document.getElementById("res-attempt-count").textContent = atts.length;
  document.getElementById("res-attempts-timeline").innerHTML = atts
    .map(
      (a) => `
      <div class="attempt-card">
        <div style="display:flex;justify-content:space-between;align-items:center;gap:0.5rem;">
          <strong>Attempt ${a.attempt_number}: ${escapeHtml(a.strategy)}</strong>
          <span>${statusBadgeHtml(a.status)} <span class="small-muted">(${a.execution_time}s)</span></span>
        </div>
        ${a.error_message ? `<pre class="code-block" style="margin-top:0.5rem;">${escapeHtml(a.error_message)}</pre>` : ""}
      </div>`
    )
    .join("");

  document.getElementById("res-lean-env").textContent = `${data.lean_mode || ""} (${data.lean_version || ""})`;
  document.getElementById("res-exec-time").textContent = `${data.execution_time ?? 0}s`;
  document.getElementById("res-form-method").textContent = data.formalization_method || "—";
}

// ==================== THEOREM LIBRARY ====================
document.querySelectorAll(".lib-diff-btn").forEach((btn) => {
  btn.addEventListener("click", () => {
    document.querySelectorAll(".lib-diff-btn").forEach((b) => b.classList.remove("active"));
    btn.classList.add("active");
    libDifficulty = btn.dataset.difficulty;
    libOffset = 0;
    loadLibrary();
  });
});

["library-search", "library-domain-filter", "library-source-filter"].forEach((id) => {
  document.getElementById(id).addEventListener("input", () => {
    libOffset = 0;
    loadLibrary();
  });
});

document.getElementById("lib-view-toggle").addEventListener("click", (e) => {
  const grid = document.getElementById("library-cards-grid");
  const isList = grid.classList.toggle("list-view");
  e.target.textContent = isList ? "Grid View" : "List View";
});

document.getElementById("lib-prev-btn").addEventListener("click", () => {
  if (libOffset >= LIB_PAGE_SIZE) {
    libOffset -= LIB_PAGE_SIZE;
    loadLibrary();
  }
});

document.getElementById("lib-next-btn").addEventListener("click", () => {
  if (libOffset + LIB_PAGE_SIZE < libTotal) {
    libOffset += LIB_PAGE_SIZE;
    loadLibrary();
  }
});

async function loadLibrary() {
  const search = document.getElementById("library-search").value.trim();
  const domain = document.getElementById("library-domain-filter").value;
  const source = document.getElementById("library-source-filter").value;
  const params = new URLSearchParams({
    search,
    difficulty: libDifficulty,
    domain,
    source,
    offset: String(libOffset),
    limit: String(LIB_PAGE_SIZE),
  });
  const res = await fetch(`/api/dataset?${params.toString()}`);
  const data = await res.json();
  libTotal = data.total || 0;
  const recs = data.records || [];
  window._libRecords = recs;

  document.getElementById("lib-total-count").textContent = libTotal;
  const start = libTotal === 0 ? 0 : libOffset + 1;
  const end = Math.min(libOffset + recs.length, libTotal);
  document.getElementById("lib-page-info").textContent = `Showing ${start}–${end} of ${libTotal}`;
  document.getElementById("lib-prev-btn").disabled = libOffset === 0;
  document.getElementById("lib-next-btn").disabled = libOffset + LIB_PAGE_SIZE >= libTotal;

  document.getElementById("library-cards-grid").innerHTML = recs
    .map(
      (r, idx) => `
      <div class="lib-card">
        <div>
          <div style="display:flex;gap:0.35rem;flex-wrap:wrap;margin-bottom:0.45rem;">
            <span class="tag tag-indigo">${escapeHtml(r.domain)}</span>
            <span class="tag tag-neutral">${escapeHtml(r.difficulty)}</span>
          </div>
          <h4>${escapeHtml(r.display_title || r.theorem_name)}</h4>
          <p class="small-muted" style="margin-top:0.25rem;">${escapeHtml((r.natural_language_statement || "").slice(0, 150))}</p>
          ${r.mathematical_expression ? `<p style="font-size:0.84rem;margin-top:0.4rem;font-weight:500;"><code>${escapeHtml(r.mathematical_expression.slice(0, 95))}</code></p>` : ""}
          <p class="small-muted" style="margin-top:0.4rem;">Source: ${escapeHtml(r.source_name)}</p>
        </div>
        <div class="btn-group">
          <button class="btn-gradient btn-xs" onclick="proveFromLibrary(${idx})">Prove This</button>
          <button class="btn-soft btn-xs" onclick="viewLibraryDetail(${idx})">View Details</button>
        </div>
      </div>`
    )
    .join("");
}

window.proveFromLibrary = function (idx) {
  const r = (window._libRecords || [])[idx];
  if (!r) return;
  switchSection("home");
  theoremInput.value = r.formal_lean_statement || r.natural_language_statement;
  charCounter.textContent = `${theoremInput.value.length} / 2000`;
  document.getElementById("input-mode-select").value = "formal";
  document.getElementById("domain-select").value = r.domain || "Auto";
};

window.viewLibraryDetail = function (idx) {
  const r = (window._libRecords || [])[idx];
  if (!r) return;
  openModal(
    r.display_title || r.theorem_name,
    `
    <p><strong>Natural Language:</strong> ${escapeHtml(r.natural_language_statement)}</p>
    ${r.mathematical_expression ? `<p style="margin-top:0.45rem;"><strong>Expression:</strong> <code>${escapeHtml(r.mathematical_expression)}</code></p>` : ""}
    <p style="margin-top:0.5rem;"><strong>Category:</strong> ${escapeHtml(r.domain)} | <strong>Difficulty:</strong> ${escapeHtml(r.difficulty)} | <strong>Compatibility:</strong> ${escapeHtml(r.lean_compatibility)}</p>
    <p style="margin-top:0.5rem;"><strong>Internal Identifiers:</strong> <code>${escapeHtml(r.theorem_id)}</code> · <code>${escapeHtml(r.theorem_name)}</code> (${escapeHtml(r.evaluation_split || r.original_split || "")})</p>
    <p style="margin-top:0.5rem;"><strong>Source:</strong> <a href="${escapeHtml(r.source_url)}" target="_blank">${escapeHtml(r.source_name)}</a> (${escapeHtml(r.source_license)})</p>
    <p style="margin-top:0.5rem;"><strong>Annotation Origin:</strong> ${escapeHtml(r.annotation_origin)}</p>
    <p class="code-label" style="margin-top:0.75rem;">Formal Lean 4 Statement</p>
    <pre class="code-block">${escapeHtml(r.formal_lean_statement)}</pre>
    ${r.reference_proof ? `<p class="code-label" style="margin-top:0.6rem;">Reference Proof</p><pre class="code-block">${escapeHtml(r.reference_proof)}</pre>` : ""}
    `
  );
};

// ==================== PROOF HISTORY ====================
["history-search", "history-status-filter", "history-diff-filter", "history-sort"].forEach((id) => {
  document.getElementById(id).addEventListener("input", loadHistory);
});
document.getElementById("refresh-history-btn").addEventListener("click", loadHistory);

async function loadHistory() {
  const res = await fetch("/api/history?limit=150");
  const data = await res.json();
  let rows = data.history || [];

  document.getElementById("hist-total").textContent = rows.length;
  document.getElementById("hist-verified").textContent = rows.filter((r) => r.final_status === "VERIFIED").length;
  document.getElementById("hist-failed").textContent = rows.filter((r) => r.final_status !== "VERIFIED").length;

  const q = document.getElementById("history-search").value.trim().toLowerCase();
  const st = document.getElementById("history-status-filter").value;
  const df = document.getElementById("history-diff-filter").value;
  const sort = document.getElementById("history-sort").value;

  if (q) rows = rows.filter((r) => (r.original_statement || "").toLowerCase().includes(q));
  if (st === "VERIFIED" || st === "NOT VERIFIED") rows = rows.filter((r) => r.final_status === st);
  if (st === "FLAGGED") rows = rows.filter((r) => Boolean(r.flag_note));
  if (df !== "All") rows = rows.filter((r) => (r.difficulty || "Basic") === df);
  if (sort === "oldest") rows = [...rows].reverse();

  document.getElementById("history-empty-state").classList.toggle("hidden", rows.length > 0);

  document.getElementById("history-table-body").innerHTML = rows
    .map(
      (h) => `
      <tr>
        <td>
          <strong>${escapeHtml(h.original_statement)}</strong>
          ${h.flag_note ? `<div class="flag-note-badge">${escapeHtml(h.flag_note)}</div>` : ""}
        </td>
        <td>${escapeHtml(h.domain)}</td>
        <td>${escapeHtml(h.difficulty || "Basic")}</td>
        <td>${statusBadgeHtml(h.final_status)}</td>
        <td>${h.total_attempts}</td>
        <td>${h.execution_time}s</td>
        <td class="small-muted">${escapeHtml(h.created_at || "")}</td>
        <td><button class="btn-soft btn-xs" onclick="viewHistoryDetail(${h.id})">View Proof</button></td>
      </tr>`
    )
    .join("");
}

window.viewHistoryDetail = async function (id) {
  const res = await fetch(`/api/history/${id}`);
  const d = await res.json();
  openModal(
    `Submission #${d.id}`,
    `
    <p><strong>Original:</strong> ${escapeHtml(d.original_statement)}</p>
    ${d.flag_note ? `<p class="status-badge badge-warn" style="margin:0.5rem 0;display:inline-block;">${escapeHtml(d.flag_note)}</p>` : ""}
    <p style="margin-top:0.4rem;"><strong>Status:</strong> ${statusBadgeHtml(d.final_status)}</p>
    <p class="code-label">Formal Statement</p>
    <pre class="code-block">${escapeHtml(d.formal_statement)}</pre>
    ${(d.attempts || [])
      .map(
        (a) => `
        <div class="attempt-card" style="margin-top:0.65rem;">
          <strong>Attempt ${a.attempt_number}</strong> — ${statusBadgeHtml(a.verification_status)} (${a.verification_time}s)
          <pre class="code-block">${escapeHtml(a.candidate_proof)}</pre>
          ${a.error_message ? `<p class="small-muted">${escapeHtml(a.error_message)}</p>` : ""}
        </div>`
      )
      .join("")}
    `
  );
};

// ==================== MODEL PERFORMANCE ====================
function chartColors() {
  const isDark = document.documentElement.getAttribute("data-theme") === "dark";
  return {
    text: isDark ? "#cbd5e1" : "#475569",
    grid: isDark ? "rgba(148,163,184,0.14)" : "rgba(15,23,42,0.08)",
  };
}

function renderChart(id, cfg) {
  const ctx = document.getElementById(id);
  if (!ctx || typeof Chart === "undefined") return;
  if (chartInstances[id]) chartInstances[id].destroy();
  const c = chartColors();
  cfg.options = cfg.options || {};
  cfg.options.responsive = true;
  if (cfg.type !== "doughnut") {
    cfg.options.scales = cfg.options.scales || {
      x: { ticks: { color: c.text }, grid: { color: c.grid } },
      y: { ticks: { color: c.text }, grid: { color: c.grid } },
    };
  }
  chartInstances[id] = new Chart(ctx, cfg);
}

async function loadPerformance() {
  const [statsRes, evalRes, histRes] = await Promise.all([
    fetch("/api/stats"),
    fetch("/api/evaluation"),
    fetch("/api/history?limit=15"),
  ]);
  const s = await statsRes.json();
  const ev = await evalRes.json();
  const hist = (await histRes.json()).history || [];

  document.getElementById("perf-bench-rate").textContent = ev.proof_success_rate_pct != null ? `${ev.proof_success_rate_pct}%` : "Not Evaluated";
  document.getElementById("perf-passk").textContent = ev.pass_at_1_pct != null ? `${ev.pass_at_1_pct}% / ${ev.pass_at_3_pct}%` : "Not Evaluated";
  const acc = s.classifier_metrics?.accuracy;
  document.getElementById("perf-clf-acc").textContent = acc != null ? `${(acc * 100).toFixed(1)}%` : "N/A";
  document.getElementById("perf-avg-time").textContent = `${s.avg_verification_time ?? 0}s`;
  document.getElementById("perf-ds-total").textContent = s.dataset_records ?? 0;
  document.getElementById("perf-lean").textContent = s.lean_available ? s.lean_mode : "Unavailable";
  document.getElementById("perf-ai-mode").textContent = s.ai_mode || "—";
  document.getElementById("perf-subs").textContent = `${s.verified_theorems || 0} / ${s.total_submitted || 0}`;

  renderChart("chartOutcomes", {
    type: "doughnut",
    data: {
      labels: ["Verified", "Unsuccessful"],
      datasets: [{ data: [s.verified_theorems || 0, s.failed_theorems || 0], backgroundColor: ["#10B981", "#EF4444"] }],
    },
    options: { maintainAspectRatio: false },
  });

  const diffs = s.dataset_difficulties || {};
  renderChart("chartDiff", {
    type: "bar",
    data: {
      labels: Object.keys(diffs),
      datasets: [{ label: "Records", data: Object.values(diffs), backgroundColor: ["#10B981", "#6366F1", "#8B5CF6"] }],
    },
    options: { plugins: { legend: { display: false } } },
  });

  const doms = s.dataset_domains || {};
  renderChart("chartDomains", {
    type: "bar",
    data: {
      labels: Object.keys(doms),
      datasets: [{ label: "Records", data: Object.values(doms), backgroundColor: "#06B6D4" }],
    },
    options: { indexAxis: "y", plugins: { legend: { display: false } } },
  });

  const tiers = ["Basic", "Intermediate", "Advanced"];
  const tierRates = tiers.map((t) => ev.by_difficulty?.[t]?.proof_success_rate_pct ?? 0);
  renderChart("chartBench", {
    type: "bar",
    data: {
      labels: tiers,
      datasets: [{ label: "Success %", data: tierRates, backgroundColor: ["#10B981", "#6366F1", "#7C3AED"] }],
    },
    options: { plugins: { legend: { display: false } } },
  });

  const revHist = [...hist].reverse();
  renderChart("chartTimes", {
    type: "line",
    data: {
      labels: revHist.map((h) => `#${h.id}`),
      datasets: [{ label: "Time (s)", data: revHist.map((h) => h.execution_time), borderColor: "#6366F1", tension: 0.3 }],
    },
    options: { plugins: { legend: { display: false } } },
  });

  // Confusion Matrix Table
  const cm = s.classifier_metrics?.confusion_matrix || [];
  const classes = s.classifier_metrics?.classes || [];
  if (cm.length && classes.length) {
    document.getElementById("confusion-matrix-wrap").innerHTML = `
      <table class="modern-table">
        <thead><tr><th>True \\ Pred</th>${classes.map((c) => `<th>${escapeHtml(c)}</th>`).join("")}</tr></thead>
        <tbody>
          ${cm.map((row, i) => `<tr><td><strong>${escapeHtml(classes[i])}</strong></td>${row.map((v) => `<td>${v}</td>`).join("")}</tr>`).join("")}
        </tbody>
      </table>`;
  }

  document.getElementById("perf-env-note").textContent = ev.note || "Run 3-tier benchmark to populate evaluation results.";
  document.getElementById("eval-tier-body").innerHTML = tiers
    .map((t) => {
      const r = ev.by_difficulty?.[t] || {};
      return `
        <tr>
          <td><strong>${t}</strong></td>
          <td>${r.sample_size ?? 0}</td>
          <td>${r.compatible_count ?? 0}</td>
          <td>${r.verified_count ?? 0}</td>
          <td>${r.proof_success_rate_pct ?? 0}%</td>
          <td>${r.pass_at_1_pct ?? 0}%</td>
          <td>${r.pass_at_3_pct ?? 0}%</td>
          <td>${r.avg_proof_time_sec ?? 0}s</td>
        </tr>`;
    })
    .join("");

  const ue = ev.unseen_evaluation || {};
  document.getElementById("unseen-seen-basic").textContent = ev.by_difficulty?.Basic?.proof_success_rate_pct != null ? `${ev.by_difficulty.Basic.proof_success_rate_pct}%` : "Not Evaluated";
  document.getElementById("unseen-form-rate").textContent = ue.nl_formalization_success_rate_pct != null ? `${ue.nl_formalization_success_rate_pct}%` : "Not Evaluated";
  document.getElementById("unseen-proof-rate").textContent = ue.valid_proof_success_rate_pct != null ? `${ue.valid_proof_success_rate_pct}%` : "Not Evaluated";
  document.getElementById("unseen-passk").textContent = ue.pass_at_1_pct != null ? `${ue.pass_at_1_pct}% / ${ue.pass_at_3_pct}%` : "Not Evaluated";
  document.getElementById("unseen-eval-body").innerHTML = (ue.results || [])
    .map(
      (r) => `
      <tr>
        <td>${escapeHtml(r.statement)}</td>
        <td>${r.in_dataset ? "Yes" : "No (Unseen)"}</td>
        <td>${r.formalization_ok ? "Yes" : "No"}</td>
        <td>${statusBadgeHtml(r.verification_status)}</td>
        <td>${r.attempts}</td>
        <td>${r.time_taken}s</td>
      </tr>`
    )
    .join("");
}

document.getElementById("run-eval-btn").addEventListener("click", async () => {
  const btn = document.getElementById("run-eval-btn");
  btn.disabled = true;
  btn.textContent = "Evaluating...";
  try {
    await fetch("/api/evaluate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ basic_n: 10, intermediate_n: 8, advanced_n: 12, seed: 42, max_attempts: 3 }),
    });
    showToast("3-tier benchmark evaluation completed!");
    await loadPerformance();
  } finally {
    btn.disabled = false;
    btn.textContent = "Run 3-Tier Benchmark";
  }
});

// Initial Boot
loadHomeStats();
loadExamples("Basic");
