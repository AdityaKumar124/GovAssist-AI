/* ============================================================
   GovAssist AI — Frontend Architecture (script.js)
   Modular vanilla JS consuming existing Express + Python AI APIs
   ============================================================ */

(() => {
  "use strict";

  const INDIAN_STATES = [
    "Andhra Pradesh", "Arunachal Pradesh", "Assam", "Bihar", "Chhattisgarh",
    "Delhi", "Goa", "Gujarat", "Haryana", "Himachal Pradesh", "Jammu and Kashmir",
    "Jharkhand", "Karnataka", "Kerala", "Ladakh", "Madhya Pradesh", "Maharashtra",
    "Manipur", "Meghalaya", "Mizoram", "Nagaland", "Odisha", "Puducherry",
    "Punjab", "Rajasthan", "Sikkim", "Tamil Nadu", "Telangana", "Tripura",
    "Uttar Pradesh", "Uttarakhand", "West Bengal", "Chandigarh"
  ];

  const CATEGORY_LABELS = {
    agriculture: "Agriculture",
    health: "Healthcare",
    housing: "Housing",
    education: "Education",
    women_and_child: "Women & Child",
    social_welfare: "Social Welfare",
    finance: "Finance & Credit",
    skills_and_training: "Skills & Training",
    employment: "Employment",
  };

  const TOPIC_HINTS = {
    farmer: "Agriculture", kisan: "Agriculture", crop: "Agriculture",
    health: "Healthcare", medical: "Healthcare", hospital: "Healthcare", ayushman: "Healthcare",
    house: "Housing", home: "Housing", awas: "Housing", loan: "Housing / Credit",
    scholarship: "Education", student: "Education", study: "Education",
    job: "Employment", skill: "Skills", artisan: "Artisans",
    women: "Women & Child", girl: "Women & Child", gas: "Ujjwala LPG", lpg: "Ujjwala LPG",
  };

  // ── Application State ──────────────────────────────────────
  const state = {
    activeView: "home",
    language: getCurrentLanguage(),
    theme: localStorage.getItem("theme") || "light",
    registryMeta: null,
    schemes: [],
    schemesLoaded: false,
    schemesLoading: false,
    profile: loadStoredJson("govassist_user_profile", {}),
    profileEditMode: false,
    sessions: loadStoredJson("chatHistory", {}),
    activeSessionId: null,
    isSending: false,
    evalStep: 1,
    evalOccupation: "",
    evalResults: null,
    activeEvalTab: "LIKELY_ELIGIBLE",
  };

  // ── Helpers ────────────────────────────────────────────────
  function loadStoredJson(key, fallback) {
    try {
      const raw = localStorage.getItem(key);
      return raw ? JSON.parse(raw) : fallback;
    } catch {
      return fallback;
    }
  }

  function saveStoredJson(key, val) {
    try {
      localStorage.setItem(key, JSON.stringify(val));
    } catch {
      // ignore quota errors
    }
  }

  function escapeHtml(str) {
    if (str === null || str === undefined) return "";
    return String(str)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function formatCategory(cat) {
    if (!cat) return "General";
    return CATEGORY_LABELS[cat] || cat.replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase());
  }

  function formatCurrency(val) {
    if (val === null || val === undefined || isNaN(Number(val))) return "";
    return `₹${Number(val).toLocaleString("en-IN")}`;
  }

  function formatRelativeTime(iso) {
    if (!iso) return "";
    const diff = Date.now() - new Date(iso).getTime();
    const mins = Math.floor(diff / 60000);
    if (mins < 1) return "Just now";
    if (mins < 60) return `${mins}m ago`;
    const hrs = Math.floor(mins / 60);
    if (hrs < 24) return `${hrs}h ago`;
    return new Date(iso).toLocaleDateString();
  }

  let toastTimer = null;
  function showToast(msg) {
    const el = document.getElementById("toast");
    if (!el) return;
    el.textContent = msg;
    el.classList.add("show");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => el.classList.remove("show"), 2600);
  }

  function copyText(text, okMsg = t("common.copied")) {
    navigator.clipboard?.writeText(text).then(() => showToast(okMsg)).catch(() => showToast("Copy failed"));
  }

  function extractEligibilityPreview(elig) {
    if (!elig) return "";
    if (Array.isArray(elig)) return elig.slice(0, 2).join(" · ");
    const parts = [];
    if (elig.minAge || elig.maxAge) {
      parts.push(`Age ${elig.minAge || 0}–${elig.maxAge || "any"}`);
    }
    if (elig.maxIncome || elig.income_ceiling) {
      parts.push(`Income ≤ ${formatCurrency(elig.maxIncome || elig.income_ceiling)}`);
    }
    if (Array.isArray(elig.occupations) && elig.occupations.length > 0 && !elig.occupations.includes("any")) {
      parts.push(elig.occupations.slice(0, 3).join(", "));
    }
    if (elig.gender && elig.gender !== "any") {
      parts.push(`Gender: ${elig.gender}`);
    }
    if (Array.isArray(elig.conditions) && elig.conditions.length > 0 && parts.length === 0) {
      parts.push(elig.conditions[0]);
    }
    return parts.join(" · ");
  }

  function extractFinancialSummary(scheme) {
    const fa = scheme.financial_assistance;
    if (!fa) return typeof scheme.benefits === "string" ? scheme.benefits : "";
    if (typeof fa === "string") return fa;
    if (fa.statutory_amount && fa.nature) return `${fa.statutory_amount} — ${fa.nature}`;
    if (fa.nature) return fa.nature;
    if (fa.annual_amount) return `${formatCurrency(fa.annual_amount)} / year`;
    return typeof scheme.benefits === "string" ? scheme.benefits : "";
  }

  // Lightweight safe Markdown + Statutory Callout renderer
  function renderMarkdown(rawText) {
    const text = String(rawText || "");
    const statutorySplit = text.split(/\n\n(?=\[Statutory Note)/g);
    const mainBody = statutorySplit[0] || "";
    const callouts = statutorySplit.slice(1);

    const htmlMain = renderMarkdownBlock(mainBody);
    const htmlCallouts = callouts
      .map((block) => {
        const lines = block.trim().split("\n");
        const title = escapeHtml(lines[0].replace(/^\[|\]$/g, "").replace(/:$/, ""));
        const rest = renderMarkdownBlock(lines.slice(1).join("\n"));
        return `<div class="md-callout"><div class="md-callout-title">${title}</div>${rest}</div>`;
      })
      .join("");

    return htmlMain + htmlCallouts;
  }

  function formatInlineMd(line) {
    let safe = escapeHtml(line);
    safe = safe.replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>");
    safe = safe.replace(/`([^`]+)`/g, "<code>$1</code>");
    safe = safe.replace(/\[([^\]]+)\]\((https?:\/\/[^\s)]+)\)/g, '<a href="$2" target="_blank" rel="noopener noreferrer">$1</a>');
    return safe;
  }

  function renderMarkdownBlock(md) {
    const lines = md.split("\n");
    const out = [];
    let inUl = false;
    let inOl = false;
    let tableRows = [];

    const flushLists = () => {
      if (inUl) { out.push("</ul>"); inUl = false; }
      if (inOl) { out.push("</ol>"); inOl = false; }
    };

    const flushTable = () => {
      if (tableRows.length === 0) return;
      const rows = tableRows.filter((r) => !/^\|?\s*[-:| ]+\s*\|?$/.test(r));
      if (rows.length > 0) {
        const parseCells = (row) => row.replace(/^\||\|$/g, "").split("|").map((c) => c.trim());
        const head = parseCells(rows[0]).map((c) => `<th>${formatInlineMd(c)}</th>`).join("");
        const body = rows.slice(1).map((r) => `<tr>${parseCells(r).map((c) => `<td>${formatInlineMd(c)}</td>`).join("")}</tr>`).join("");
        out.push(`<table><thead><tr>${head}</tr></thead><tbody>${body}</tbody></table>`);
      }
      tableRows = [];
    };

    for (const rawLine of lines) {
      const line = rawLine.trim();
      if (!line) {
        flushLists();
        flushTable();
        continue;
      }

      if (line.startsWith("|") && line.includes("|")) {
        flushLists();
        tableRows.push(line);
        continue;
      }
      flushTable();

      const hMatch = line.match(/^(#{1,4})\s+(.+)$/);
      if (hMatch) {
        flushLists();
        const lvl = Math.min(4, hMatch[1].length + 1);
        out.push(`<h${lvl}>${formatInlineMd(hMatch[2])}</h${lvl}>`);
        continue;
      }

      const ulMatch = line.match(/^[-•*]\s+(.+)$/);
      if (ulMatch) {
        if (inOl) { out.push("</ol>"); inOl = false; }
        if (!inUl) { out.push("<ul>"); inUl = true; }
        out.push(`<li>${formatInlineMd(ulMatch[1])}</li>`);
        continue;
      }

      const olMatch = line.match(/^\d+\.\s+(.+)$/);
      if (olMatch) {
        if (inUl) { out.push("</ul>"); inUl = false; }
        if (!inOl) { out.push("<ol>"); inOl = true; }
        out.push(`<li>${formatInlineMd(olMatch[1])}</li>`);
        continue;
      }

      flushLists();
      out.push(`<p>${formatInlineMd(line)}</p>`);
    }

    flushLists();
    flushTable();
    return out.join("");
  }

  // ── Theme & Language ───────────────────────────────────────
  function applyTheme(theme) {
    state.theme = theme === "dark" ? "dark" : "light";
    localStorage.setItem("theme", state.theme);
    document.documentElement.setAttribute("data-theme", state.theme);
    const sun = document.querySelector(".icon-sun");
    const moon = document.querySelector(".icon-moon");
    if (sun && moon) {
      sun.style.display = state.theme === "dark" ? "block" : "none";
      moon.style.display = state.theme === "dark" ? "none" : "block";
    }
  }

  function applyLanguage(lang) {
    if (!setLanguage(lang)) return;
    state.language = lang;
    document.documentElement.lang = lang;

    document.getElementById("langEnBtn")?.classList.toggle("active", lang === "en");
    document.getElementById("langHiBtn")?.classList.toggle("active", lang === "hi");

    document.querySelectorAll("[data-i18n]").forEach((el) => {
      const val = t(el.dataset.i18n, lang);
      if (val) el.textContent = val;
    });

    document.querySelectorAll("[data-i18n-placeholder]").forEach((el) => {
      const val = t(el.dataset.i18nPlaceholder, lang);
      if (val) el.placeholder = val;
    });

    document.querySelectorAll("[data-example-key]").forEach((btn) => {
      const val = t(btn.dataset.exampleKey, lang);
      if (val) {
        btn.textContent = val;
        btn.dataset.query = val;
      }
    });

    if (recognition) {
      recognition.lang = lang === "hi" ? "hi-IN" : "en-IN";
    }

    if (state.schemesLoaded && state.activeView === "explore") {
      renderExplorerGrid();
    }
  }

  // ── View Routing ───────────────────────────────────────────
  const VIEW_IDS = {
    home: "viewHome",
    assistant: "viewAssistant",
    explore: "viewExplore",
    eligibility: "viewEligibility",
    transparency: "viewTransparency",
  };

  function navigateTo(view) {
    if (!VIEW_IDS[view]) return;
    state.activeView = view;

    Object.entries(VIEW_IDS).forEach(([key, id]) => {
      document.getElementById(id)?.classList.toggle("active", key === view);
    });

    document.querySelectorAll("[data-nav]").forEach((btn) => {
      if (btn.classList.contains("nav-link") || btn.classList.contains("mobile-nav-btn")) {
        btn.classList.toggle("active", btn.dataset.nav === view);
      }
    });

    if (view === "explore") {
      ensureSchemesLoaded().then(() => renderExplorerGrid());
    } else if (view === "transparency") {
      ensureSchemesLoaded().then(() => renderTransparencyDashboard());
    } else if (view === "assistant") {
      renderSidebarSessions();
      renderActiveSession();
    }

    window.scrollTo({ top: 0, behavior: "smooth" });
  }

  // ── Data Fetching (Unified Policy Registry via /api/schemes) ──
  async function ensureSchemesLoaded() {
    if (state.schemesLoaded || state.schemesLoading) return;
    state.schemesLoading = true;
    renderExplorerSkeletons();

    try {
      const res = await fetch("/api/schemes");
      if (!res.ok) throw new Error("Failed to fetch schemes");
      const data = await res.json();
      state.registryMeta = data.metadata || {};
      state.schemes = Array.isArray(data.schemes) ? data.schemes : [];
      state.schemesLoaded = true;
      hydrateDynamicStats();
      populateStateSelects();
    } catch (err) {
      console.error(err);
      showToast("Could not load scheme registry");
    } finally {
      state.schemesLoading = false;
    }
  }

  function hydrateDynamicStats() {
    const schemes = state.schemes;
    const meta = state.registryMeta || {};
    const breakdown = meta.breakdown || {};

    const total = meta.total_schemes ?? schemes.length;
    const central = breakdown.central_schemes_count ?? schemes.filter((s) => s.level === "Central").length;
    const stateCount = breakdown.state_schemes_count ?? schemes.filter((s) => s.level === "State").length;
    const statesSet = new Set(schemes.filter((s) => s.level === "State" && s.state).map((s) => s.state));
    const statesCount = breakdown.states_represented ?? statesSet.size;

    const setEl = (id, val) => {
      const el = document.getElementById(id);
      if (el) el.textContent = String(val);
    };
    setEl("statTotalSchemes", total);
    setEl("statCentralSchemes", central);
    setEl("statStateSchemes", stateCount);
    setEl("statStatesCovered", statesCount);
  }

  function populateStateSelects() {
    const dynamicStates = Array.from(
      new Set([
        ...INDIAN_STATES,
        ...state.schemes.filter((s) => s.level === "State" && s.state).map((s) => s.state),
      ])
    ).sort();

    ["filterState", "evalStateSelect", "profStateSelect"].forEach((id) => {
      const sel = document.getElementById(id);
      if (!sel) return;
      const currentVal = sel.value;
      const firstOpt = sel.options[0]?.outerHTML || '<option value="">All</option>';
      sel.innerHTML = firstOpt + dynamicStates.map((st) => `<option value="${escapeHtml(st)}">${escapeHtml(st)}</option>`).join("");
      if (currentVal) sel.value = currentVal;
    });
  }

  // ── Shared Intelligent Scheme Card Builder ─────────────────
  function buildSchemeCard(scheme, compact = false) {
    const card = document.createElement("article");
    card.className = "scheme-card";

    const isState = scheme.level === "State";
    const levelLabel = isState ? t("assistant.stateBadge") : t("assistant.centralBadge");
    const levelClass = isState ? "badge-info" : "badge-navy";
    const catLabel = formatCategory(scheme.category);
    const displayName = state.language === "hi" && scheme.name_hi ? scheme.name_hi : scheme.name;
    const secondaryName = state.language === "hi" && scheme.name_hi !== scheme.name ? scheme.name : (scheme.name_hi && scheme.name_hi !== scheme.name ? scheme.name_hi : "");

    const finSummary = extractFinancialSummary(scheme);
    const eligPreview = extractEligibilityPreview(scheme.eligibility);
    const exclusions = Array.isArray(scheme.statutory_exclusions) ? scheme.statutory_exclusions : [];
    const isQuarantined = Array.isArray(scheme.discrepancy_flags) && scheme.discrepancy_flags.includes("MANUAL_REVIEW_QUARANTINED");

    card.innerHTML = `
      <div>
        <div class="scheme-card-header">
          <div class="scheme-card-badges">
            <span class="badge ${levelClass}">${escapeHtml(levelLabel)}</span>
            ${isState && scheme.state ? `<span class="badge badge-neutral">${escapeHtml(scheme.state)}</span>` : ""}
            <span class="badge badge-accent">${escapeHtml(catLabel)}</span>
            ${isQuarantined ? `<span class="badge badge-warning">Manual Review</span>` : ""}
          </div>
          <h3 class="scheme-card-title">${escapeHtml(displayName)}</h3>
          ${secondaryName ? `<div class="scheme-card-hi">${escapeHtml(secondaryName)}</div>` : ""}
        </div>

        <p class="scheme-card-desc" style="margin-top:8px;">${escapeHtml(scheme.description)}</p>

        ${finSummary ? `
          <div class="scheme-card-block" style="margin-top:10px;">
            <div class="scheme-card-block-label">${escapeHtml(t("assistant.financialLabel"))}</div>
            <div>${escapeHtml(finSummary)}</div>
          </div>` : ""}

        ${eligPreview ? `
          <div class="scheme-card-block" style="margin-top:8px;">
            <div class="scheme-card-block-label">${escapeHtml(t("assistant.eligibilityLabel"))}</div>
            <div>${escapeHtml(eligPreview)}</div>
          </div>` : ""}

        ${!compact && exclusions.length > 0 ? `
          <div class="scheme-card-exclusion" style="margin-top:8px;">
            <strong>${escapeHtml(t("assistant.exclusionsLabel"))}:</strong> ${escapeHtml(exclusions.slice(0, 2).join("; "))}
          </div>` : ""}
      </div>

      <div class="scheme-card-actions">
        <button type="button" class="btn btn-primary btn-sm js-view-details">${escapeHtml(t("assistant.viewDetails"))}</button>
        <button type="button" class="btn btn-secondary btn-sm js-check-elig">${escapeHtml(t("assistant.checkEligibility"))}</button>
        ${scheme.applicationUrl ? `
          <a href="${escapeHtml(scheme.applicationUrl)}" target="_blank" rel="noopener noreferrer" class="btn btn-ghost btn-sm" title="Opens official portal">
            <span>${escapeHtml(t("assistant.openPortal"))}</span>
            <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"/><polyline points="15 3 21 3 21 9"/><line x1="10" y1="14" x2="21" y2="3"/></svg>
          </a>` : ""}
      </div>
    `;

    card.querySelector(".js-view-details")?.addEventListener("click", () => openSchemeDetailsModal(scheme));
    card.querySelector(".js-check-elig")?.addEventListener("click", () => {
      navigateTo("eligibility");
    });

    return card;
  }

  // ── Scheme Details Modal ───────────────────────────────────
  function openSchemeDetailsModal(scheme) {
    const modal = document.getElementById("schemeDetailsModal");
    const backdrop = document.getElementById("modalBackdrop");
    const badgesEl = document.getElementById("modalSchemeBadges");
    const titleEl = document.getElementById("modalSchemeTitle");
    const hiEl = document.getElementById("modalSchemeHiTitle");
    const bodyEl = document.getElementById("modalSchemeBody");
    const footerEl = document.getElementById("modalSchemeFooter");

    const isState = scheme.level === "State";
    const flags = Array.isArray(scheme.discrepancy_flags) ? scheme.discrepancy_flags : [];
    const isQuarantined = flags.includes("MANUAL_REVIEW_QUARANTINED");
    const hasDiscrepancy = flags.includes("UNRESOLVED_OFFICIAL_SOURCE_DISCREPANCY");

    badgesEl.innerHTML = `
      <span class="badge ${isState ? "badge-info" : "badge-navy"}">${escapeHtml(scheme.level || "Central")}</span>
      ${scheme.state ? `<span class="badge badge-neutral">${escapeHtml(scheme.state)}</span>` : ""}
      <span class="badge badge-accent">${escapeHtml(formatCategory(scheme.category))}</span>
      ${isQuarantined ? `<span class="badge badge-warning">Manual Review Quarantined</span>` : ""}
      ${hasDiscrepancy ? `<span class="badge badge-warning">Official Source Discrepancy Noted</span>` : ""}
    `;

    titleEl.textContent = scheme.name || "";
    hiEl.textContent = scheme.name_hi && scheme.name_hi !== scheme.name ? scheme.name_hi : "";

    const renderEligContent = (elig) => {
      if (!elig) return `<p>${escapeHtml(t("details.notSpecified"))}</p>`;
      if (Array.isArray(elig)) {
        return `<ul class="detail-list">${elig.map((e) => `<li>${escapeHtml(e)}</li>`).join("")}</ul>`;
      }
      const rows = [];
      if (elig.minAge !== undefined && elig.minAge !== null) rows.push(`<li><strong>Minimum Age:</strong> ${elig.minAge} years</li>`);
      if (elig.maxAge !== undefined && elig.maxAge !== null) rows.push(`<li><strong>Maximum Age:</strong> ${elig.maxAge} years</li>`);
      if (elig.maxIncome || elig.income_ceiling) rows.push(`<li><strong>Annual Income Limit:</strong> ${formatCurrency(elig.maxIncome || elig.income_ceiling)}</li>`);
      if (elig.gender && elig.gender !== "any") rows.push(`<li><strong>Gender:</strong> ${escapeHtml(elig.gender)}</li>`);
      if (Array.isArray(elig.occupations) && elig.occupations.length) rows.push(`<li><strong>Occupations:</strong> ${escapeHtml(elig.occupations.join(", "))}</li>`);
      if (Array.isArray(elig.conditions)) elig.conditions.forEach((c) => rows.push(`<li>${escapeHtml(c)}</li>`));
      Object.entries(elig).forEach(([k, v]) => {
        if (["minAge", "maxAge", "maxIncome", "income_ceiling", "gender", "occupations", "conditions"].includes(k)) return;
        if (v !== null && v !== undefined && v !== "") {
          rows.push(`<li><strong>${escapeHtml(k.replace(/_/g, " "))}:</strong> ${escapeHtml(typeof v === "object" ? JSON.stringify(v) : String(v))}</li>`);
        }
      });
      return rows.length ? `<ul class="detail-list">${rows.join("")}</ul>` : `<p>${escapeHtml(t("details.notSpecified"))}</p>`;
    };

    const docs = Array.isArray(scheme.documents) ? scheme.documents : [];
    const exclusions = Array.isArray(scheme.statutory_exclusions) ? scheme.statutory_exclusions : [];
    const fin = scheme.financial_assistance;
    const ver = scheme.verification_meta || {};

    bodyEl.innerHTML = `
      <section>
        <div class="detail-section-title">${escapeHtml(t("details.overview"))}</div>
        <div class="detail-box">${escapeHtml(scheme.description || t("details.notSpecified"))}</div>
      </section>

      <section>
        <div class="detail-section-title">${escapeHtml(t("details.benefits"))}</div>
        <div class="detail-box">${escapeHtml(typeof scheme.benefits === "string" ? scheme.benefits : JSON.stringify(scheme.benefits))}</div>
      </section>

      <section>
        <div class="detail-section-title">${escapeHtml(t("details.eligibility"))}</div>
        <div class="detail-box">${renderEligContent(scheme.eligibility)}</div>
      </section>

      <section>
        <div class="detail-section-title">${escapeHtml(t("details.documents"))}</div>
        <div class="detail-box">
          ${docs.length ? `<ul class="detail-list">${docs.map((d) => `<li>${escapeHtml(d)}</li>`).join("")}</ul>` : escapeHtml(t("details.notSpecified"))}
        </div>
      </section>

      <section>
        <div class="detail-section-title">${escapeHtml(t("details.financial"))}</div>
        <div class="detail-box">
          ${fin && typeof fin === "object"
            ? `<ul class="detail-list">${Object.entries(fin).filter(([, v]) => v !== null && v !== undefined).map(([k, v]) => `<li><strong>${escapeHtml(k.replace(/_/g, " "))}:</strong> ${escapeHtml(typeof v === "object" ? JSON.stringify(v) : String(v))}</li>`).join("")}</ul>`
            : escapeHtml(fin || t("details.notSpecified"))}
        </div>
      </section>

      <section>
        <div class="detail-section-title">${escapeHtml(t("details.exclusions"))}</div>
        <div class="detail-box">
          ${exclusions.length ? `<ul class="detail-list">${exclusions.map((e) => `<li>${escapeHtml(e)}</li>`).join("")}</ul>` : "None listed in statutory summary."}
        </div>
      </section>

      <section>
        <div class="detail-section-title">${escapeHtml(t("details.howToApply"))}</div>
        <div class="detail-box">
          ${scheme.applicationUrl
            ? `Apply directly via the official portal: <a href="${escapeHtml(scheme.applicationUrl)}" target="_blank" rel="noopener noreferrer">${escapeHtml(scheme.applicationUrl)}</a>`
            : escapeHtml(t("details.notSpecified"))}
        </div>
      </section>

      <section>
        <div class="detail-section-title">${escapeHtml(t("details.officialSource"))}</div>
        <div class="detail-box">
          <div><strong>Authority:</strong> ${escapeHtml(scheme.implementing_ministry || scheme.implementing_department || "Ministry / Department as per statutory guidelines")}</div>
          <div style="margin-top:4px;"><strong>Statutory Reference:</strong> ${escapeHtml(scheme.statutory_source || scheme.applicationUrl || "Not specified")}</div>
        </div>
      </section>

      <section>
        <div class="detail-section-title">${escapeHtml(t("details.verification"))}</div>
        <div class="detail-box">
          <div><strong>Dataset Audit Status:</strong> ${escapeHtml(isQuarantined ? "Manual Review Quarantined" : (ver.status || "Verified against public guidelines"))}</div>
          ${ver.phase ? `<div style="margin-top:4px;"><strong>Audit Phase:</strong> ${escapeHtml(ver.phase)}</div>` : ""}
          ${ver.processed_at || ver.revalidated_at || scheme.last_verified ? `<div style="margin-top:4px;"><strong>Last Checked:</strong> ${escapeHtml(ver.revalidated_at || ver.processed_at || scheme.last_verified)}</div>` : ""}
          ${Array.isArray(scheme.manual_review_notes) && scheme.manual_review_notes.length ? `<div style="margin-top:6px;"><strong>Audit Notes:</strong><ul class="detail-list">${scheme.manual_review_notes.map((n) => `<li>${escapeHtml(n)}</li>`).join("")}</ul></div>` : ""}
        </div>
      </section>
    `;

    footerEl.innerHTML = `
      <button type="button" class="btn btn-secondary" id="modalCheckEligBtn">${escapeHtml(t("details.checkBtn"))}</button>
      ${scheme.applicationUrl ? `
        <a href="${escapeHtml(scheme.applicationUrl)}" target="_blank" rel="noopener noreferrer" class="btn btn-primary">
          <span>${escapeHtml(t("details.applyBtn"))}</span>
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"/><polyline points="15 3 21 3 21 9"/><line x1="10" y1="14" x2="21" y2="3"/></svg>
        </a>` : ""}
    `;

    document.getElementById("modalCheckEligBtn")?.addEventListener("click", () => {
      closeAllOverlays();
      navigateTo("eligibility");
    });

    backdrop.classList.add("open");
    modal.classList.add("open");
    document.getElementById("closeSchemeModalBtn")?.focus();
  }

  function closeAllOverlays() {
    document.getElementById("modalBackdrop")?.classList.remove("open");
    document.getElementById("schemeDetailsModal")?.classList.remove("open");
    document.getElementById("profileDrawer")?.classList.remove("open");
    document.getElementById("chatSidebar")?.classList.remove("mobile-open");
  }

  // ── Citizen Profile Drawer ─────────────────────────────────
  function syncProfileUI() {
    const p = state.profile || {};
    const dot = document.getElementById("profileAvatarDot");
    const triggerText = document.getElementById("profileTriggerText");
    if (p.name && p.name.trim()) {
      dot.textContent = p.name.trim()[0].toUpperCase();
      triggerText.textContent = p.name.trim().split(/\s+/)[0];
    } else {
      dot.textContent = "C";
      triggerText.textContent = t("nav.profile");
    }

    const chip = document.getElementById("assistantProfileChip");
    if (chip) {
      const bits = [];
      if (p.state) bits.push(p.state);
      if (p.occupation) bits.push(p.occupation);
      if (p.age) bits.push(`${p.age} yrs`);
      if (p.income) bits.push(`≤ ${formatCurrency(p.income)}`);
      chip.textContent = bits.length ? bits.join(" · ") : "All India · Any Profile";
    }
  }

  function populateProfileForm() {
    const p = state.profile || {};
    document.getElementById("profNameInput").value = p.name || "";
    document.getElementById("profAgeInput").value = p.age ?? "";
    document.getElementById("profStateSelect").value = p.state || "";
    document.getElementById("profOccupationSelect").value = p.occupation || "";
    document.getElementById("profIncomeInput").value = p.income ?? "";
    document.getElementById("profAgeError").textContent = "";
    document.getElementById("profIncomeError").textContent = "";
  }

  function setProfileEditMode(editing) {
    state.profileEditMode = editing;
    ["profNameInput", "profAgeInput", "profStateSelect", "profOccupationSelect", "profIncomeInput"].forEach((id) => {
      const el = document.getElementById(id);
      if (el) el.disabled = !editing;
    });
    document.getElementById("profileEditBtn").style.display = editing ? "none" : "inline-flex";
    document.getElementById("profileSaveBtn").style.display = editing ? "inline-flex" : "none";
    document.getElementById("profileCancelBtn").style.display = editing ? "inline-flex" : "none";
  }

  function openProfileDrawer() {
    ensureSchemesLoaded().then(() => {
      populateStateSelects();
      populateProfileForm();
    });
    populateProfileForm();
    setProfileEditMode(false);
    document.getElementById("modalBackdrop")?.classList.add("open");
    document.getElementById("profileDrawer")?.classList.add("open");
  }

  function saveProfileForm() {
    const name = document.getElementById("profNameInput").value.trim();
    const ageRaw = document.getElementById("profAgeInput").value.trim();
    const stateVal = document.getElementById("profStateSelect").value;
    const occVal = document.getElementById("profOccupationSelect").value;
    const incRaw = document.getElementById("profIncomeInput").value.trim();

    let valid = true;
    document.getElementById("profAgeError").textContent = "";
    document.getElementById("profIncomeError").textContent = "";

    let ageNum;
    if (ageRaw !== "") {
      ageNum = Number(ageRaw);
      if (isNaN(ageNum) || ageNum < 0 || ageNum > 120) {
        document.getElementById("profAgeError").textContent = "Age must be between 0 and 120.";
        valid = false;
      }
    }

    let incNum;
    if (incRaw !== "") {
      incNum = Number(incRaw);
      if (isNaN(incNum) || incNum < 0) {
        document.getElementById("profIncomeError").textContent = "Income must be 0 or greater.";
        valid = false;
      }
    }

    if (!valid) return;

    const updated = {};
    if (name) updated.name = name;
    if (ageNum !== undefined) updated.age = ageNum;
    if (stateVal) updated.state = stateVal;
    if (occVal) updated.occupation = occVal;
    if (incNum !== undefined) updated.income = incNum;

    state.profile = updated;
    saveStoredJson("govassist_user_profile", updated);
    syncProfileUI();
    setProfileEditMode(false);
    showToast(t("profile.savedToast"));
  }

  // ── AI Assistant Workspace & Conversations ─────────────────
  function createSession(initialTitle = "New conversation") {
    const id = `session_${Date.now()}_${Math.random().toString(36).slice(2, 7)}`;
    state.sessions[id] = {
      id,
      title: initialTitle,
      saved: false,
      timestamp: new Date().toISOString(),
      messages: [],
    };
    state.activeSessionId = id;
    saveStoredJson("chatHistory", state.sessions);
    return id;
  }

  function getActiveSession() {
    if (!state.activeSessionId || !state.sessions[state.activeSessionId]) {
      const ids = Object.keys(state.sessions);
      if (ids.length > 0) {
        ids.sort((a, b) => new Date(state.sessions[b].timestamp) - new Date(state.sessions[a].timestamp));
        state.activeSessionId = ids[0];
      } else {
        createSession();
      }
    }
    return state.sessions[state.activeSessionId];
  }

  function renderSidebarSessions() {
    const container = document.getElementById("sidebarSessionsList");
    if (!container) return;

    const all = Object.values(state.sessions).filter((s) => Array.isArray(s.messages) && s.messages.length > 0);
    all.sort((a, b) => new Date(b.timestamp) - new Date(a.timestamp));

    if (all.length === 0) {
      container.innerHTML = `<p class="field-hint" style="padding:12px; text-align:center;">${escapeHtml(t("assistant.noChats"))}</p>`;
      return;
    }

    const saved = all.filter((s) => s.saved);
    const recent = all.filter((s) => !s.saved);

    const renderGroup = (label, list) => {
      if (list.length === 0) return "";
      const itemsHtml = list
        .map(
          (s) => `
          <div class="chat-session-item ${s.id === state.activeSessionId ? "active" : ""}" data-sid="${escapeHtml(s.id)}">
            <div class="chat-session-info">
              <div class="chat-session-title">${escapeHtml(s.title || "Conversation")}</div>
              <div class="chat-session-time">${escapeHtml(formatRelativeTime(s.timestamp))}</div>
            </div>
            <div class="chat-session-actions ${s.saved ? "has-saved" : ""}">
              <button type="button" class="mini-icon-btn js-pin-chat ${s.saved ? "saved" : ""}" title="Save conversation" aria-label="Save conversation">★</button>
              <button type="button" class="mini-icon-btn js-del-chat" title="Delete conversation" aria-label="Delete conversation">×</button>
            </div>
          </div>`
        )
        .join("");
      return `<div class="sidebar-group-label">${escapeHtml(label)}</div>${itemsHtml}`;
    };

    container.innerHTML =
      renderGroup(t("assistant.savedChats"), saved) +
      renderGroup(t("assistant.recentChats"), recent);

    container.querySelectorAll(".chat-session-item").forEach((row) => {
      const sid = row.dataset.sid;
      row.querySelector(".chat-session-info")?.addEventListener("click", () => {
        state.activeSessionId = sid;
        renderSidebarSessions();
        renderActiveSession();
        document.getElementById("chatSidebar")?.classList.remove("mobile-open");
      });

      row.querySelector(".js-pin-chat")?.addEventListener("click", (e) => {
        e.stopPropagation();
        if (state.sessions[sid]) {
          state.sessions[sid].saved = !state.sessions[sid].saved;
          saveStoredJson("chatHistory", state.sessions);
          renderSidebarSessions();
        }
      });

      row.querySelector(".js-del-chat")?.addEventListener("click", (e) => {
        e.stopPropagation();
        delete state.sessions[sid];
        if (state.activeSessionId === sid) {
          state.activeSessionId = null;
        }
        saveStoredJson("chatHistory", state.sessions);
        renderSidebarSessions();
        renderActiveSession();
      });
    });
  }

  function renderActiveSession() {
    const session = getActiveSession();
    const welcome = document.getElementById("assistantWelcome");
    const list = document.getElementById("messagesList");
    if (!list || !welcome) return;

    list.innerHTML = "";
    const msgs = session.messages || [];
    welcome.classList.toggle("hidden", msgs.length > 0);

    msgs.forEach((msg, index) => {
      if (msg.role === "user") {
        const row = document.createElement("div");
        row.className = "msg-row user";
        row.innerHTML = `<div class="msg-user-bubble">${escapeHtml(msg.text)}</div>`;
        list.appendChild(row);
      } else {
        list.appendChild(buildAssistantMessageNode(msg, index));
      }
    });

    const scrollArea = document.getElementById("chatScrollArea");
    if (scrollArea) scrollArea.scrollTop = scrollArea.scrollHeight;
  }

  function buildAssistantMessageNode(msg, msgIndex) {
    const row = document.createElement("div");
    row.className = "msg-row assistant";

    const card = document.createElement("div");
    card.className = "msg-assistant-card";

    const timeStr = msg.timestamp ? new Date(msg.timestamp).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }) : "";
    const citations = Array.isArray(msg.citations) ? msg.citations : [];

    card.innerHTML = `
      <div class="msg-assistant-head">
        <div class="msg-assistant-identity">
          <span class="badge badge-accent">GovAssist AI</span>
          ${msg.dataSource ? `<span class="badge badge-neutral">${escapeHtml(msg.dataSource === "python-rag-engine" ? "Hybrid RAG Engine" : "Registry Search")}</span>` : ""}
        </div>
        <span class="msg-timestamp">${escapeHtml(timeStr)}</span>
      </div>
      <div class="md-body">${renderMarkdown(msg.text)}</div>
      ${citations.length > 0 ? `
        <div class="citations-block">
          <div class="citations-label">${escapeHtml(t("assistant.sourcesTitle"))}</div>
          <div class="citations-chips">
            ${citations.map((c) => `
              <a class="citation-chip" href="${escapeHtml(c.official_url)}" target="_blank" rel="noopener noreferrer">
                <span>${escapeHtml(c.scheme_name)}</span>
                <svg width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"/><polyline points="15 3 21 3 21 9"/><line x1="10" y1="14" x2="21" y2="3"/></svg>
              </a>`).join("")}
          </div>
        </div>` : ""}
      <div class="msg-actions">
        <div class="msg-action-group">
          <button type="button" class="msg-action-btn js-copy-msg">${escapeHtml(t("assistant.copyResponse"))}</button>
          <button type="button" class="msg-action-btn js-retry-msg">${escapeHtml(t("assistant.retryResponse"))}</button>
        </div>
        <div class="msg-action-group">
          <button type="button" class="msg-action-btn js-fb-up ${msg.feedback === "up" ? "active-up" : ""}" aria-label="Mark helpful">👍 ${escapeHtml(t("assistant.helpful"))}</button>
          <button type="button" class="msg-action-btn js-fb-down ${msg.feedback === "down" ? "active-down" : ""}" aria-label="Mark not helpful">👎</button>
        </div>
      </div>
    `;

    card.querySelector(".js-copy-msg")?.addEventListener("click", () => copyText(msg.text));
    card.querySelector(".js-retry-msg")?.addEventListener("click", () => {
      const session = getActiveSession();
      const prevUser = [...session.messages.slice(0, msgIndex)].reverse().find((m) => m.role === "user");
      if (prevUser) sendChatMessage(prevUser.text);
    });
    card.querySelector(".js-fb-up")?.addEventListener("click", () => {
      msg.feedback = msg.feedback === "up" ? null : "up";
      saveStoredJson("chatHistory", state.sessions);
      renderActiveSession();
    });
    card.querySelector(".js-fb-down")?.addEventListener("click", () => {
      msg.feedback = msg.feedback === "down" ? null : "down";
      saveStoredJson("chatHistory", state.sessions);
      renderActiveSession();
    });

    row.appendChild(card);

    if (Array.isArray(msg.schemes) && msg.schemes.length > 0) {
      const grid = document.createElement("div");
      grid.className = "chat-schemes-grid";
      msg.schemes.forEach((scheme) => grid.appendChild(buildSchemeCard(scheme)));
      row.appendChild(grid);
    }

    return row;
  }

  async function sendChatMessage(overrideText) {
    const textarea = document.getElementById("chatComposerInput");
    const text = (overrideText !== undefined ? overrideText : textarea?.value || "").trim();
    if (!text || state.isSending) return;

    if (state.activeView !== "assistant") {
      navigateTo("assistant");
    }

    const session = getActiveSession();
    if (session.messages.length === 0) {
      session.title = text.length > 48 ? `${text.slice(0, 48)}...` : text;
    }

    session.messages.push({
      role: "user",
      text,
      timestamp: new Date().toISOString(),
    });
    session.timestamp = new Date().toISOString();

    if (overrideText === undefined && textarea) {
      textarea.value = "";
      textarea.style.height = "auto";
    }

    state.isSending = true;
    updateComposerControls();
    saveStoredJson("chatHistory", state.sessions);
    renderSidebarSessions();
    renderActiveSession();

    // Append honest loading card
    const list = document.getElementById("messagesList");
    const loadingEl = document.createElement("div");
    loadingEl.className = "assistant-loading-card";
    loadingEl.id = "chatLoadingCard";
    loadingEl.innerHTML = `<span class="spinner" aria-hidden="true"></span><span>${escapeHtml(t("assistant.loading"))}</span>`;
    list?.appendChild(loadingEl);
    const scrollArea = document.getElementById("chatScrollArea");
    if (scrollArea) scrollArea.scrollTop = scrollArea.scrollHeight;

    try {
      const payload = {
        message: text,
        language: state.language,
      };
      if (state.profile && Object.keys(state.profile).length > 0) {
        payload.userProfile = state.profile;
      }

      const res = await fetch("/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data = await res.json();

      session.messages.push({
        role: "bot",
        text: data.reply || "",
        schemes: Array.isArray(data.matchedSchemes) ? data.matchedSchemes : [],
        citations: Array.isArray(data.citations) ? data.citations : [],
        dataSource: data.dataSource || "",
        timestamp: new Date().toISOString(),
        feedback: null,
      });
    } catch (err) {
      session.messages.push({
        role: "bot",
        text: "Unable to reach the scheme service right now. Please make sure the server is running and try again.",
        schemes: [],
        citations: [],
        timestamp: new Date().toISOString(),
      });
    } finally {
      state.isSending = false;
      document.getElementById("chatLoadingCard")?.remove();
      saveStoredJson("chatHistory", state.sessions);
      updateComposerControls();
      renderSidebarSessions();
      renderActiveSession();
    }
  }

  function updateComposerControls() {
    const textarea = document.getElementById("chatComposerInput");
    const sendBtn = document.getElementById("chatSendBtn");
    if (!textarea || !sendBtn) return;
    textarea.disabled = state.isSending;
    sendBtn.disabled = state.isSending || !textarea.value.trim();

    const hintsEl = document.getElementById("composerTopicHints");
    if (hintsEl) {
      const words = textarea.value.toLowerCase().split(/\W+/);
      const topics = Array.from(new Set(words.map((w) => TOPIC_HINTS[w]).filter(Boolean)));
      hintsEl.innerHTML = topics.length
        ? topics.map((tp) => `<span class="badge badge-neutral">${escapeHtml(tp)}</span>`).join("")
        : `<span>Enter to send · Shift+Enter for new line</span>`;
    }
  }

  // ── Scheme Explorer ────────────────────────────────────────
  function renderExplorerSkeletons() {
    const grid = document.getElementById("explorerGrid");
    if (!grid) return;
    grid.innerHTML = Array.from({ length: 6 })
      .map(
        () => `
        <div class="skeleton-card" aria-hidden="true">
          <div class="skeleton-line" style="width:45%;"></div>
          <div class="skeleton-line" style="width:85%; height:18px;"></div>
          <div class="skeleton-line" style="width:100%;"></div>
          <div class="skeleton-line" style="width:70%;"></div>
        </div>`
      )
      .join("");
  }

  function renderExplorerGrid() {
    const grid = document.getElementById("explorerGrid");
    const countEl = document.getElementById("explorerResultCount");
    const chipsEl = document.getElementById("activeFilterChips");
    if (!grid) return;

    const search = (document.getElementById("explorerSearchInput")?.value || "").toLowerCase().trim();
    const cat = document.getElementById("filterCategory")?.value || "";
    const level = document.getElementById("filterLevel")?.value || "";
    const st = document.getElementById("filterState")?.value || "";
    const eligFilter = document.getElementById("filterEligibility")?.value || "";
    const sortBy = document.getElementById("filterSort")?.value || "default";

    let list = state.schemes.filter((s) => {
      if (cat && (s.category || "").toLowerCase() !== cat.toLowerCase()) return false;
      if (level && (s.level || "") !== level) return false;
      if (st && (s.state || "").toLowerCase() !== st.toLowerCase()) return false;

      if (eligFilter) {
        const el = s.eligibility || {};
        const maxInc = el.maxIncome || el.income_ceiling;
        if (eligFilter === "no_income_cap" && maxInc !== null && maxInc !== undefined) return false;
        if (eligFilter === "income_3l" && (!maxInc || maxInc > 300000)) return false;
        if (eligFilter === "income_8l" && (!maxInc || maxInc > 800000)) return false;
        if (eligFilter === "women_only" && (el.gender || "").toLowerCase() !== "female" && (s.category || "") !== "women_and_child") return false;
      }

      if (search) {
        const hay = [
          s.name || "",
          s.name_hi || "",
          s.description || "",
          s.state || "",
          ...(Array.isArray(s.keywords) ? s.keywords : []),
        ]
          .join(" ")
          .toLowerCase();
        if (!hay.includes(search)) return false;
      }
      return true;
    });

    if (sortBy === "name_asc") {
      list = [...list].sort((a, b) => (a.name || "").localeCompare(b.name || ""));
    } else if (sortBy === "central_first") {
      list = [...list].sort((a, b) => (a.level === "Central" ? -1 : 1) - (b.level === "Central" ? -1 : 1));
    } else if (sortBy === "state_first") {
      list = [...list].sort((a, b) => (a.level === "State" ? -1 : 1) - (b.level === "State" ? -1 : 1));
    }

    if (countEl) {
      countEl.textContent = `${t("explorer.showingPrefix")} ${list.length} ${t("explorer.ofText")} ${state.schemes.length} ${t("explorer.schemesText")}`;
    }

    if (chipsEl) {
      const chips = [];
      if (search) chips.push({ label: `Search: "${search}"`, clear: () => { document.getElementById("explorerSearchInput").value = ""; } });
      if (cat) chips.push({ label: formatCategory(cat), clear: () => { document.getElementById("filterCategory").value = ""; } });
      if (level) chips.push({ label: level, clear: () => { document.getElementById("filterLevel").value = ""; } });
      if (st) chips.push({ label: st, clear: () => { document.getElementById("filterState").value = ""; } });
      if (eligFilter) chips.push({ label: eligFilter.replace(/_/g, " "), clear: () => { document.getElementById("filterEligibility").value = ""; } });

      chipsEl.innerHTML = chips
        .map((c, idx) => `<span class="filter-chip">${escapeHtml(c.label)} <button type="button" data-chip-idx="${idx}" aria-label="Remove filter">×</button></span>`)
        .join("");

      chipsEl.querySelectorAll("button[data-chip-idx]").forEach((btn) => {
        btn.addEventListener("click", () => {
          chips[Number(btn.dataset.chipIdx)].clear();
          renderExplorerGrid();
        });
      });
    }

    grid.innerHTML = "";
    if (list.length === 0) {
      grid.innerHTML = `<div class="audit-panel" style="grid-column:1/-1; text-align:center; padding:36px;">
        <p class="field-hint" style="font-size:0.95rem;">${escapeHtml(t("explorer.noResults"))}</p>
      </div>`;
      return;
    }

    const frag = document.createDocumentFragment();
    list.forEach((scheme) => frag.appendChild(buildSchemeCard(scheme, true)));
    grid.appendChild(frag);
  }

  // ── Guided 4-Step Eligibility Checker ──────────────────────
  function setEvalStep(step) {
    state.evalStep = step;
    document.querySelectorAll(".step-node").forEach((node) => {
      const n = Number(node.dataset.step);
      node.classList.toggle("active", n === step);
      node.classList.toggle("completed", n < step);
      node.setAttribute("aria-selected", n === step ? "true" : "false");
    });

    document.querySelectorAll(".step-pane").forEach((pane) => {
      pane.classList.toggle("active", Number(pane.dataset.stepPane) === step);
    });

    document.getElementById("evalBackBtn").style.visibility = step > 1 ? "visible" : "hidden";
    document.getElementById("evalNextBtn").style.display = step < 4 ? "inline-flex" : "none";
    document.getElementById("evalSubmitBtn").style.display = step === 4 ? "inline-flex" : "none";

    if (step === 4) renderEvalReview();
  }

  function validateEvalStep(step) {
    if (step === 1) {
      const ageRaw = document.getElementById("evalAgeInput").value.trim();
      document.getElementById("evalAgeError").textContent = "";
      if (ageRaw !== "") {
        const a = Number(ageRaw);
        if (isNaN(a) || a < 0 || a > 120) {
          document.getElementById("evalAgeError").textContent = "Please enter an age between 0 and 120.";
          return false;
        }
      }
    }
    if (step === 2) {
      const incRaw = document.getElementById("evalIncomeInput").value.trim();
      document.getElementById("evalIncomeError").textContent = "";
      if (incRaw !== "") {
        const inc = Number(incRaw);
        if (isNaN(inc) || inc < 0) {
          document.getElementById("evalIncomeError").textContent = "Annual income cannot be negative.";
          return false;
        }
      }
    }
    return true;
  }

  function collectEvalProfile() {
    const ageRaw = document.getElementById("evalAgeInput").value.trim();
    const gender = document.getElementById("evalGenderSelect").value;
    const st = document.getElementById("evalStateSelect").value;
    const incRaw = document.getElementById("evalIncomeInput").value.trim();
    const isTax = document.getElementById("evalTaxSelect").value === "true";

    const profile = { is_tax_payee: isTax };
    if (ageRaw !== "") profile.age = Number(ageRaw);
    if (gender) profile.gender = gender;
    if (st) profile.state = st;
    if (incRaw !== "") profile.income = Number(incRaw);
    if (state.evalOccupation) profile.occupation = state.evalOccupation;
    return profile;
  }

  function renderEvalReview() {
    const p = collectEvalProfile();
    const grid = document.getElementById("evalReviewGrid");
    if (!grid) return;

    const rows = [
      { key: "Age", val: p.age !== undefined ? `${p.age} years` : "Not provided", step: 1 },
      { key: "Gender", val: p.gender ? p.gender.charAt(0).toUpperCase() + p.gender.slice(1) : "Not specified", step: 1 },
      { key: "State / UT", val: p.state || "All India / Not specified", step: 1 },
      { key: "Annual Income", val: p.income !== undefined ? formatCurrency(p.income) : "Not provided", step: 2 },
      { key: "Income Tax Payee", val: p.is_tax_payee ? "Yes" : "No", step: 2 },
      { key: "Occupation", val: p.occupation || "Not specified", step: 3 },
    ];

    grid.innerHTML = rows
      .map(
        (r) => `
        <div class="review-item">
          <div>
            <div class="review-key">${escapeHtml(r.key)}</div>
            <div class="review-val">${escapeHtml(r.val)}</div>
          </div>
          <button type="button" class="btn btn-ghost btn-sm" data-goto-step="${r.step}">${escapeHtml(t("eligibility.editBtn"))}</button>
        </div>`
      )
      .join("");

    grid.querySelectorAll("[data-goto-step]").forEach((btn) => {
      btn.addEventListener("click", () => setEvalStep(Number(btn.dataset.gotoStep)));
    });
  }

  async function runEligibilityEvaluation() {
    const btn = document.getElementById("evalSubmitBtn");
    btn.disabled = true;
    btn.textContent = t("common.loading");

    try {
      const profile = collectEvalProfile();
      const res = await fetch("/api/chat/evaluate", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ profile }),
      });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      state.evalResults = await res.json();
      renderEvalResults();
      document.getElementById("evalResultsShell")?.scrollIntoView({ behavior: "smooth", block: "start" });
    } catch (err) {
      showToast("Could not run eligibility check");
    } finally {
      btn.disabled = false;
      btn.textContent = t("eligibility.submitBtn");
    }
  }

  function renderEvalResults() {
    const shell = document.getElementById("evalResultsShell");
    const grid = document.getElementById("evalResultsGrid");
    if (!shell || !grid || !state.evalResults) return;

    shell.style.display = "block";
    const evals = state.evalResults.evaluations || {};
    const lists = {
      LIKELY_ELIGIBLE: evals.LIKELY_ELIGIBLE || [],
      NEEDS_MORE_INFORMATION: evals.NEEDS_MORE_INFORMATION || [],
      MANUAL_VERIFICATION_REQUIRED: evals.MANUAL_VERIFICATION_REQUIRED || [],
      LIKELY_INELIGIBLE: evals.LIKELY_INELIGIBLE || [],
    };

    document.getElementById("countEligible").textContent = lists.LIKELY_ELIGIBLE.length;
    document.getElementById("countNeedsInfo").textContent = lists.NEEDS_MORE_INFORMATION.length;
    document.getElementById("countManual").textContent = lists.MANUAL_VERIFICATION_REQUIRED.length;
    document.getElementById("countIneligible").textContent = lists.LIKELY_INELIGIBLE.length;

    const currentItems = lists[state.activeEvalTab] || [];
    const badgeMap = {
      LIKELY_ELIGIBLE: { cls: "badge-success", label: t("eligibility.tabEligible") },
      NEEDS_MORE_INFORMATION: { cls: "badge-warning", label: t("eligibility.tabNeedsInfo") },
      MANUAL_VERIFICATION_REQUIRED: { cls: "badge-info", label: t("eligibility.tabManual") },
      LIKELY_INELIGIBLE: { cls: "badge-error", label: t("eligibility.tabIneligible") },
    };

    grid.innerHTML = "";
    if (currentItems.length === 0) {
      grid.innerHTML = `<div class="audit-panel" style="grid-column:1/-1; text-align:center; padding:32px;">
        <p class="field-hint">No schemes fall into this category for the entered profile.</p>
      </div>`;
      return;
    }

    currentItems.forEach((item) => {
      const s = item.scheme;
      const ev = item.evaluation || { status: state.activeEvalTab, reasons: [], criteria: [] };
      const stInfo = badgeMap[ev.status || state.activeEvalTab];
      const reasons = state.language === "hi" && Array.isArray(ev.reasons_hi) && ev.reasons_hi.length ? ev.reasons_hi : (ev.reasons || []);
      const criteria = Array.isArray(ev.criteria) ? ev.criteria : [];
      const missingRows = criteria.filter((c) => c.status === "MISSING_DATA");

      const card = document.createElement("article");
      card.className = "eval-result-card";
      card.innerHTML = `
        <div style="display:flex; justify-content:space-between; align-items:flex-start; gap:10px;">
          <div>
            <h3 style="font-size:0.98rem; font-weight:700; line-height:1.3;">${escapeHtml(s.name)}</h3>
            <span class="field-hint">${escapeHtml(s.level || "Central")}${s.state ? ` · ${escapeHtml(s.state)}` : ""}</span>
          </div>
          <span class="badge ${stInfo.cls}">${escapeHtml(stInfo.label)}</span>
        </div>

        ${reasons.length ? `<p style="font-size:0.83rem; color:var(--text-secondary); line-height:1.5;">${escapeHtml(reasons.join(" "))}</p>` : ""}

        ${missingRows.length ? `
          <div class="scheme-card-exclusion" style="background:var(--warning-bg); border-color:var(--warning-border);">
            <strong>${escapeHtml(t("eligibility.missingTitle"))}:</strong>
            ${escapeHtml(missingRows.map((m) => `${m.criterion} (required: ${m.required})`).join(", "))}
          </div>` : ""}

        ${criteria.length ? `
          <div class="criteria-list">
            <div class="detail-section-title" style="margin-bottom:2px;">${escapeHtml(t("eligibility.criteriaTitle"))}</div>
            ${criteria.map((c) => {
              const cls = c.status === "PASSED" ? "badge-success" : c.status === "FAILED" ? "badge-error" : "badge-warning";
              return `
                <div class="criteria-row">
                  <span><strong>${escapeHtml(c.criterion)}:</strong> ${escapeHtml(String(c.required))}</span>
                  <span class="badge ${cls}">${escapeHtml(c.status)}</span>
                </div>`;
            }).join("")}
          </div>` : ""}

        <div class="scheme-card-actions" style="margin-top:auto;">
          <button type="button" class="btn btn-secondary btn-sm js-eval-details">${escapeHtml(t("assistant.viewDetails"))}</button>
          ${s.applicationUrl ? `
            <a href="${escapeHtml(s.applicationUrl)}" target="_blank" rel="noopener noreferrer" class="btn btn-primary btn-sm">
              ${escapeHtml(t("assistant.openPortal"))}
            </a>` : ""}
        </div>
      `;
      card.querySelector(".js-eval-details")?.addEventListener("click", () => openSchemeDetailsModal(s));
      grid.appendChild(card);
    });
  }

  // ── Data & Transparency Audit Dashboard ────────────────────
  function renderTransparencyDashboard() {
    const meta = state.registryMeta || {};
    const schemes = state.schemes || [];
    const breakdown = meta.breakdown || {};

    document.getElementById("auditRegistryVersionBadge").textContent = `Registry v${meta.version || "—"}`;

    const total = meta.total_schemes ?? schemes.length;
    const central = breakdown.central_schemes_count ?? schemes.filter((s) => s.level === "Central").length;
    const stateCount = breakdown.state_schemes_count ?? schemes.filter((s) => s.level === "State").length;
    const quarantined = schemes.filter((s) => (s.discrepancy_flags || []).includes("MANUAL_REVIEW_QUARANTINED"));
    const discrepancy = schemes.filter((s) => (s.discrepancy_flags || []).includes("UNRESOLVED_OFFICIAL_SOURCE_DISCREPANCY"));
    const fullyCheckedCount = total - quarantined.length - discrepancy.length;

    document.getElementById("auditMetricsGrid").innerHTML = `
      <div class="stat-tile">
        <div class="stat-value">${total}</div>
        <div class="stat-label">Total Schemes (v${escapeHtml(meta.version || "—")})</div>
      </div>
      <div class="stat-tile">
        <div class="stat-value">${central} / ${stateCount}</div>
        <div class="stat-label">Central / State (${breakdown.states_represented ?? "—"} States & UTs)</div>
      </div>
      <div class="stat-tile">
        <div class="stat-value">${fullyCheckedCount}</div>
        <div class="stat-label">Standard Verification Passed</div>
      </div>
      <div class="stat-tile">
        <div class="stat-value">${quarantined.length + discrepancy.length}</div>
        <div class="stat-label">Manual Review / Source Discrepancy</div>
      </div>
    `;

    const pmay = schemes.find((s) => s.id === "pm-awas-yojana")?.policy_distinction;
    const pmuy = schemes.find((s) => s.id === "pm-ujjwala-yojana")?.discrepancy_details;

    document.getElementById("auditPanelsContainer").innerHTML = `
      <div class="audit-panel">
        <div style="display:flex; justify-content:space-between; align-items:center; gap:8px;">
          <h2 style="font-size:1.05rem; font-weight:700;">PMAY-U 2.0 (Interest Subsidy Scheme)</h2>
          <span class="badge badge-info">${escapeHtml(pmay?.cabinet_approval || "Verified Rules")}</span>
        </div>
        <table class="audit-table">
          <tbody>
            <tr><th>Interest Subvention</th><td>${pmay ? `${(pmay.subsidy_rules.interest_subvention_rate * 100).toFixed(1)}% p.a. on first ${formatCurrency(pmay.subsidy_rules.calculation_loan_tranche_limit)}` : "—"}</td></tr>
            <tr><th>Loan / Property Cap</th><td>${pmay ? `${formatCurrency(pmay.eligibility.max_loan)} loan / ${formatCurrency(pmay.eligibility.max_property_value)} property` : "—"}</td></tr>
            <tr><th>Max NPV / Release Cap</th><td>${pmay ? `${formatCurrency(pmay.subsidy_rules.max_npv)} NPV (@ ${(pmay.subsidy_rules.npv_discount_rate * 100).toFixed(1)}%) / ${formatCurrency(pmay.subsidy_rules.actual_subsidy_ceiling)} cap` : "—"}</td></tr>
            <tr><th>Disbursement</th><td>${pmay ? `${pmay.subsidy_rules.disbursement_schedule} (tenure up to ${pmay.subsidy_rules.calculation_tenure_years_max} yrs)` : "—"}</td></tr>
          </tbody>
        </table>
      </div>

      <div class="audit-panel">
        <div style="display:flex; justify-content:space-between; align-items:center; gap:8px;">
          <h2 style="font-size:1.05rem; font-weight:700;">PMUY Official Source Reconciliation</h2>
          <span class="badge badge-warning">${escapeHtml(pmuy?.cause || "DISCREPANCY_NOTED")}</span>
        </div>
        <table class="audit-table">
          <tbody>
            <tr><th>Beneficiary Cost</th><td>${pmuy ? `${formatCurrency(pmuy.category_a_pmuy_connection_assistance.beneficiary_cost)} (Deposit-free)` : "—"}</td></tr>
            <tr><th>PMUY Homepage</th><td>${pmuy ? `${formatCurrency(pmuy.category_a_pmuy_connection_assistance.homepage_assistance.cylinder_14_2kg)} (14.2kg) / ${formatCurrency(pmuy.category_a_pmuy_connection_assistance.homepage_assistance.cylinder_5kg)} (5kg)` : "—"}</td></tr>
            <tr><th>FAQ & MoPNG</th><td>${pmuy ? `${formatCurrency(pmuy.category_a_pmuy_connection_assistance.faq_mopng_assistance.cylinder_14_2kg)} (14.2kg) / ${formatCurrency(pmuy.category_a_pmuy_connection_assistance.faq_mopng_assistance.cylinder_5kg)} (5kg)` : "—"}</td></tr>
            <tr><th>Refill Subsidy</th><td>${pmuy ? `${formatCurrency(pmuy.refill_subsidy_schedule.amount_per_refill)}/refill (FY24-25: ${pmuy.refill_subsidy_schedule.fy_2024_25_refills}, FY25-26: ${pmuy.refill_subsidy_schedule.fy_2025_26_refills}, FY26-27: ${pmuy.refill_subsidy_schedule.fy_2026_27_status})` : "—"}</td></tr>
          </tbody>
        </table>
      </div>

      <div class="audit-panel" style="grid-column: 1 / -1;">
        <h2 style="font-size:1.05rem; font-weight:700;">Schemes Requiring Manual Review / Source Reconciliation</h2>
        <p class="field-hint" style="margin-top:4px;">Quarantined records are explicitly separated from standard verified records so users verify dynamic income thresholds directly.</p>
        <table class="audit-table">
          <thead>
            <tr><th>Scheme</th><th>Level / State</th><th>Audit Flag</th><th>Notes</th></tr>
          </thead>
          <tbody>
            ${[...discrepancy, ...quarantined].map((s) => `
              <tr>
                <td><strong>${escapeHtml(s.name)}</strong></td>
                <td>${escapeHtml(s.level)}${s.state ? ` (${escapeHtml(s.state)})` : ""}</td>
                <td><span class="badge badge-warning">${escapeHtml((s.discrepancy_flags || []).join(", "))}</span></td>
                <td>${escapeHtml((s.manual_review_notes || [s.discrepancy_details?.notes || "Manual verification recommended"]).join(" "))}</td>
              </tr>`).join("")}
          </tbody>
        </table>

        <details class="tech-accordion">
          <summary>Technical Registry Metadata & Internal QA Standards</summary>
          <div style="margin-top:10px; font-size:0.8rem; color:var(--text-secondary);">
            <div><strong>Generated At:</strong> ${escapeHtml(meta.generated_at || "N/A")}</div>
            <div style="margin-top:6px;"><strong>Internal Governance Rules:</strong></div>
            <ul class="detail-list" style="margin-top:4px;">
              ${(meta.governance_standards || []).map((g) => `<li>${escapeHtml(g)}</li>`).join("")}
            </ul>
          </div>
        </details>
      </div>
    `;
  }

  // ── Speech Recognition (Optional Browser Capability) ───────
  const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  let recognition = null;
  let activeMicTarget = null;

  if (SpeechRecognition) {
    recognition = new SpeechRecognition();
    recognition.continuous = false;
    recognition.interimResults = false;
    recognition.lang = state.language === "hi" ? "hi-IN" : "en-IN";

    const heroMic = document.getElementById("heroMicBtn");
    const chatMic = document.getElementById("chatMicBtn");
    if (heroMic) heroMic.style.display = "inline-flex";
    if (chatMic) chatMic.style.display = "inline-flex";

    recognition.onresult = (event) => {
      const transcript = event.results?.[0]?.[0]?.transcript || "";
      if (!transcript.trim()) return;
      if (activeMicTarget === "hero") {
        document.getElementById("heroSearchInput").value = transcript.trim();
      } else if (activeMicTarget === "chat") {
        const ta = document.getElementById("chatComposerInput");
        ta.value = transcript.trim();
        updateComposerControls();
      }
    };

    recognition.onend = () => {
      heroMic?.classList.remove("listening");
      chatMic?.classList.remove("listening");
      activeMicTarget = null;
    };

    recognition.onerror = () => {
      showToast("Voice input unavailable");
      activeMicTarget = null;
    };

    heroMic?.addEventListener("click", () => {
      activeMicTarget = "hero";
      heroMic.classList.add("listening");
      recognition.start();
    });

    chatMic?.addEventListener("click", () => {
      activeMicTarget = "chat";
      chatMic.classList.add("listening");
      recognition.start();
    });
  }

  // ── Event Binding & Initialization ─────────────────────────
  function bindEvents() {
    // Navigation buttons across header, cards, footer, mobile nav
    document.querySelectorAll("[data-nav]").forEach((el) => {
      el.addEventListener("click", () => navigateTo(el.dataset.nav));
    });

    // Language switcher
    document.getElementById("langEnBtn")?.addEventListener("click", () => {
      applyLanguage("en");
      showToast("Language switched to English");
    });
    document.getElementById("langHiBtn")?.addEventListener("click", () => {
      applyLanguage("hi");
      showToast("भाषा हिन्दी में बदली गई");
    });

    // Theme toggle
    document.getElementById("themeToggleBtn")?.addEventListener("click", () => {
      applyTheme(state.theme === "dark" ? "light" : "dark");
    });

    // Hero search
    document.getElementById("heroSearchForm")?.addEventListener("submit", (e) => {
      e.preventDefault();
      const q = document.getElementById("heroSearchInput")?.value.trim();
      if (!q) return;
      document.getElementById("heroSearchInput").value = "";
      sendChatMessage(q);
    });

    document.querySelectorAll(".example-chip").forEach((chip) => {
      chip.addEventListener("click", () => {
        const q = chip.dataset.query || chip.textContent;
        sendChatMessage(q);
      });
    });

    // Assistant sidebar & welcome cards
    document.getElementById("newChatBtn")?.addEventListener("click", () => {
      createSession();
      renderSidebarSessions();
      renderActiveSession();
      document.getElementById("chatComposerInput")?.focus();
    });

    document.getElementById("clearHistoryBtn")?.addEventListener("click", () => {
      state.sessions = {};
      state.activeSessionId = null;
      saveStoredJson("chatHistory", {});
      renderSidebarSessions();
      renderActiveSession();
      showToast("Conversations cleared");
    });

    document.getElementById("sidebarCollapseBtn")?.addEventListener("click", () => {
      const sb = document.getElementById("chatSidebar");
      if (window.innerWidth <= 768) sb?.classList.remove("mobile-open");
      else sb?.classList.add("collapsed");
    });

    document.getElementById("sidebarExpandBtn")?.addEventListener("click", () => {
      const sb = document.getElementById("chatSidebar");
      if (window.innerWidth <= 768) sb?.classList.toggle("mobile-open");
      else sb?.classList.toggle("collapsed");
    });

    document.querySelectorAll(".welcome-card").forEach((card) => {
      card.addEventListener("click", () => sendChatMessage(card.dataset.prompt));
    });

    // Assistant composer
    const composer = document.getElementById("chatComposerInput");
    composer?.addEventListener("input", () => {
      composer.style.height = "auto";
      composer.style.height = `${Math.min(composer.scrollHeight, 150)}px`;
      updateComposerControls();
    });

    composer?.addEventListener("keydown", (e) => {
      if (e.key === "Enter" && !e.shiftKey) {
        e.preventDefault();
        sendChatMessage();
      }
    });

    document.getElementById("chatSendBtn")?.addEventListener("click", () => sendChatMessage());

    // Explorer filters
    ["explorerSearchInput", "filterCategory", "filterLevel", "filterState", "filterEligibility", "filterSort"].forEach((id) => {
      const ev = id === "explorerSearchInput" ? "input" : "change";
      document.getElementById(id)?.addEventListener(ev, renderExplorerGrid);
    });

    document.getElementById("explorerClearBtn")?.addEventListener("click", () => {
      document.getElementById("explorerSearchInput").value = "";
      document.getElementById("filterCategory").value = "";
      document.getElementById("filterLevel").value = "";
      document.getElementById("filterState").value = "";
      document.getElementById("filterEligibility").value = "";
      document.getElementById("filterSort").value = "default";
      renderExplorerGrid();
    });

    document.getElementById("mobileFilterToggleBtn")?.addEventListener("click", () => {
      document.getElementById("explorerFiltersRow")?.classList.toggle("mobile-open");
    });

    // Eligibility stepper
    document.querySelectorAll(".step-node").forEach((node) => {
      node.addEventListener("click", () => {
        const target = Number(node.dataset.step);
        if (target < state.evalStep || validateEvalStep(state.evalStep)) {
          setEvalStep(target);
        }
      });
    });

    document.getElementById("evalBackBtn")?.addEventListener("click", () => {
      if (state.evalStep > 1) setEvalStep(state.evalStep - 1);
    });

    document.getElementById("evalNextBtn")?.addEventListener("click", () => {
      if (validateEvalStep(state.evalStep) && state.evalStep < 4) {
        setEvalStep(state.evalStep + 1);
      }
    });

    document.getElementById("evalSubmitBtn")?.addEventListener("click", runEligibilityEvaluation);

    document.querySelectorAll("#evalOccupationGrid .occ-card").forEach((card) => {
      card.addEventListener("click", () => {
        document.querySelectorAll("#evalOccupationGrid .occ-card").forEach((c) => c.classList.remove("selected"));
        card.classList.add("selected");
        state.evalOccupation = card.dataset.occ || "";
      });
    });

    document.querySelectorAll("#evalStatusTabs .status-tab").forEach((tab) => {
      tab.addEventListener("click", () => {
        document.querySelectorAll("#evalStatusTabs .status-tab").forEach((t) => t.classList.remove("active"));
        tab.classList.add("active");
        state.activeEvalTab = tab.dataset.evalTab;
        renderEvalResults();
      });
    });

    document.getElementById("loadProfileIntoEvalBtn")?.addEventListener("click", () => {
      const p = state.profile || {};
      if (!Object.keys(p).length) {
        showToast("No saved profile yet — open Profile to add details");
        return;
      }
      if (p.age !== undefined) document.getElementById("evalAgeInput").value = p.age;
      if (p.state) document.getElementById("evalStateSelect").value = p.state;
      if (p.income !== undefined) document.getElementById("evalIncomeInput").value = p.income;
      if (p.occupation) {
        state.evalOccupation = p.occupation;
        document.querySelectorAll("#evalOccupationGrid .occ-card").forEach((c) => {
          c.classList.toggle("selected", c.dataset.occ === p.occupation);
        });
      }
      showToast("Profile loaded into checker");
    });

    // Modals & Profile Drawer
    document.getElementById("profileBtn")?.addEventListener("click", openProfileDrawer);
    document.getElementById("closeProfileDrawerBtn")?.addEventListener("click", closeAllOverlays);
    document.getElementById("closeSchemeModalBtn")?.addEventListener("click", closeAllOverlays);
    document.getElementById("modalBackdrop")?.addEventListener("click", closeAllOverlays);

    document.getElementById("profileEditBtn")?.addEventListener("click", () => setProfileEditMode(true));
    document.getElementById("profileCancelBtn")?.addEventListener("click", () => {
      populateProfileForm();
      setProfileEditMode(false);
    });
    document.getElementById("profileSaveBtn")?.addEventListener("click", saveProfileForm);
    document.getElementById("profileClearBtn")?.addEventListener("click", () => {
      state.profile = {};
      localStorage.removeItem("govassist_user_profile");
      populateProfileForm();
      syncProfileUI();
      setProfileEditMode(false);
      showToast("Profile cleared");
    });
    document.getElementById("profileUseInCheckerBtn")?.addEventListener("click", () => {
      closeAllOverlays();
      navigateTo("eligibility");
      document.getElementById("loadProfileIntoEvalBtn")?.click();
    });

    // Keyboard shortcuts: Escape closes modals, "/" focuses search on Home
    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape") closeAllOverlays();
      if (e.key === "/" && state.activeView === "home" && document.activeElement?.tagName !== "INPUT") {
        e.preventDefault();
        document.getElementById("heroSearchInput")?.focus();
      }
    });

    // Mobile filter button visibility
    const updateMobileFilterBtn = () => {
      const btn = document.getElementById("mobileFilterToggleBtn");
      if (btn) btn.style.display = window.innerWidth <= 768 ? "inline-flex" : "none";
    };
    window.addEventListener("resize", updateMobileFilterBtn);
    updateMobileFilterBtn();
  }

  // Boot
  applyTheme(state.theme);
  applyLanguage(state.language);
  bindEvents();
  syncProfileUI();
  ensureSchemesLoaded();
})();
