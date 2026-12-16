/* @TOtheData Open Data Lab: Zero-CDN Interactive Civic Data Dashboard */

(() => {
  "use strict";

  const SVG_NS = "http://www.w3.org/2000/svg";
  const THEME_KEY = "tothedata_theme";

  const state = {
    data: null,
    activeTab: "catalog",
    catalogPillar: "ALL",
    catalogQuery: "",
    selectedWard311: 14,
    ttcHeatTrack: "bus",
    ttcTrendMode: "bus",
    ttcCausesMode: "bus",
    strTableView: "towers",
    strQuery: "",
  };

  /* ---------- DOM & SVG Helpers (createElement / textContent only) ---------- */

  function el(tag, attrs, children) {
    const node = document.createElement(tag);
    if (attrs) {
      for (const [k, v] of Object.entries(attrs)) {
        if (v === null || v === undefined || v === false) continue;
        if (k === "class") {
          node.className = v;
        } else if (k === "text") {
          node.textContent = String(v);
        } else if (k === "dataset") {
          for (const [dk, dv] of Object.entries(v)) {
            node.dataset[dk] = String(dv);
          }
        } else if (k === "style") {
          for (const [sk, sv] of Object.entries(v)) {
            node.style[sk] = sv;
          }
        } else {
          node.setAttribute(k, String(v));
        }
      }
    }
    if (children !== undefined && children !== null) {
      const list = Array.isArray(children) ? children : [children];
      for (const child of list) {
        if (child === null || child === undefined || child === false) continue;
        node.append(typeof child === "string" ? document.createTextNode(child) : child);
      }
    }
    return node;
  }

  function svgEl(tag, attrs, children) {
    const node = document.createElementNS(SVG_NS, tag);
    if (attrs) {
      for (const [k, v] of Object.entries(attrs)) {
        if (v === null || v === undefined || v === false) continue;
        if (k === "text") {
          node.textContent = String(v);
        } else {
          node.setAttribute(k, String(v));
        }
      }
    }
    if (children !== undefined && children !== null) {
      const list = Array.isArray(children) ? children : [children];
      for (const child of list) {
        if (child === null || child === undefined || child === false) continue;
        node.append(typeof child === "string" ? document.createTextNode(child) : child);
      }
    }
    return node;
  }

  /* ---------- Formatting ---------- */

  const fmtInt = (n) => (n === null || n === undefined ? "-" : Math.round(n).toLocaleString("en-CA"));
  const fmtDec = (n, d = 1) =>
    n === null || n === undefined
      ? "-"
      : Number(n).toLocaleString("en-CA", { minimumFractionDigits: d, maximumFractionDigits: d });
  const fmtPct = (n, d = 1) => `${fmtDec(n, d)}%`;
  const fmtCompact = (n) => {
    if (n >= 1_000_000) return `${(n / 1_000_000).toFixed(2)}M`;
    if (n >= 10_000) return `${(n / 1_000).toFixed(1)}k`;
    return fmtInt(n);
  };
  const fmtShortDate = (ts) => (ts ? String(ts).slice(0, 10) : "-");
  const fmtUtc = (ts) => (ts ? String(ts).replace("T", " ").replace("Z", " UTC") : "-");

  /* ---------- Theme Toggle ---------- */

  function applyTheme(theme) {
    const resolved = theme === "light" ? "light" : "dark";
    document.documentElement.setAttribute("data-theme", resolved);
    const btn = document.getElementById("theme-toggle");
    const label = document.getElementById("theme-label");
    if (btn && label) {
      btn.setAttribute("aria-pressed", resolved === "light" ? "true" : "false");
      label.textContent = resolved === "light" ? "Dark mode" : "Light mode";
    }
  }

  function initTheme() {
    let saved = "dark";
    try {
      saved = window.localStorage.getItem(THEME_KEY) || "dark";
    } catch (_err) {
      saved = "dark";
    }
    applyTheme(saved);
    const btn = document.getElementById("theme-toggle");
    if (btn) {
      btn.addEventListener("click", () => {
        const next = document.documentElement.getAttribute("data-theme") === "light" ? "dark" : "light";
        applyTheme(next);
        try {
          window.localStorage.setItem(THEME_KEY, next);
        } catch (_err) {
          /* ignore storage errors */
        }
      });
    }
  }

  /* ---------- Accessible Floating Tooltip ---------- */

  const tooltipEl = document.getElementById("chart-tooltip");

  function showTooltip(anchor, title, lines) {
    if (!tooltipEl) return;
    const nodes = [el("div", { class: "tooltip-title", text: title })];
    for (const line of lines) {
      nodes.push(el("div", { class: "tooltip-line", text: line }));
    }
    tooltipEl.replaceChildren(...nodes);
    tooltipEl.hidden = false;

    let x = 20;
    let y = 20;
    if (anchor && typeof anchor.clientX === "number") {
      x = anchor.clientX + 14;
      y = anchor.clientY + 14;
    } else if (anchor && typeof anchor.getBoundingClientRect === "function") {
      const rect = anchor.getBoundingClientRect();
      x = rect.left + rect.width / 2 + 10;
      y = rect.top + rect.height / 2 + 10;
    }

    const tw = tooltipEl.offsetWidth || 260;
    const th = tooltipEl.offsetHeight || 80;
    const vw = window.innerWidth;
    const vh = window.innerHeight;
    if (x + tw + 12 > vw) x = Math.max(12, x - tw - 26);
    if (y + th + 12 > vh) y = Math.max(12, y - th - 26);

    tooltipEl.style.left = `${x}px`;
    tooltipEl.style.top = `${y}px`;
  }

  function hideTooltip() {
    if (tooltipEl) tooltipEl.hidden = true;
  }

  /* ---------- Table Builder Helper ---------- */

  function buildTable(ariaLabel, captionText, columns, rows) {
    const theadRow = el(
      "tr",
      null,
      columns.map((col) =>
        el("th", { scope: "col", class: col.num ? "num" : null, text: col.label })
      )
    );
    const tbodyRows = rows.map((row) =>
      el(
        "tr",
        { class: row._isTotal ? "is-total" : null },
        columns.map((col) => {
          const val = col.render ? col.render(row) : row[col.key];
          return el("td", { class: col.cellClass || (col.num ? "num" : null) }, val);
        })
      )
    );

    const table = el("table", { class: "data-table" }, [
      el("caption", { text: captionText }),
      el("thead", null, theadRow),
      el("tbody", null, tbodyRows),
    ]);

    return el(
      "div",
      { class: "table-wrap", role: "region", tabindex: "0", "aria-label": ariaLabel },
      table
    );
  }

  /* ---------- Header & 6-Card KPI Strip ---------- */

  function renderHeaderAndKpis(data) {
    const meta = data.meta;
    const k = data.kpis;
    const isLive = meta.mode === "live";

    const dot = document.getElementById("header-status-dot");
    const badge = document.getElementById("mode-badge");
    const refreshed = document.getElementById("refreshed-at");
    const summary = document.getElementById("source-summary");
    const strChip = document.getElementById("str-tab-chip");

    if (dot) dot.classList.toggle("is-offline", !isLive);
    if (badge) {
      badge.textContent = isLive ? "Live CKAN" : "Offline Snapshot";
      badge.classList.toggle("is-offline", !isLive);
    }
    if (refreshed) refreshed.textContent = fmtUtc(meta.refreshedAt);
    if (summary) {
      summary.textContent = isLive
        ? `${fmtInt(meta.liveCatalogPackages)} live CKAN packages · STR registry live-computed`
        : `${fmtInt(meta.liveCatalogPackages)} catalog packages · offline findings bundle`;
    }
    if (strChip) {
      strChip.textContent = isLive ? "LIVE" : "SNAPSHOT";
      strChip.classList.toggle("is-offline", !isLive);
    }

    const kpiCards = [
      {
        label: "Live CKAN Packages",
        pill: isLive ? "LIVE" : "OFFLINE",
        pillClass: isLive ? "" : "is-offline",
        value: fmtInt(k.liveCatalogPackages),
        valueClass: "accent",
        sub: `${fmtInt(k.refreshed20252026Count)} refreshed in 2025-2026`,
      },
      {
        label: "Audited Rows",
        pill: "VERIFIED",
        pillClass: "is-snapshot",
        value: fmtCompact(k.auditedRows),
        valueClass: "cyan",
        sub: `${fmtInt(k.auditedDatasets)} core civic datasets`,
      },
      {
        label: "311 Ward Gap",
        pill: "EP 01",
        pillClass: "is-snapshot",
        value: `${fmtDec(k.ward311GapRatio, 2)}x`,
        valueClass: "amber",
        sub: `${k.ward311High.wardName} vs ${k.ward311Low.wardName}`,
      },
      {
        label: "TTC Operational Delay",
        pill: "ISSUE 01",
        pillClass: "is-snapshot",
        value: `${fmtDec(k.ttcOperationalDelayDays, 1)} d`,
        valueClass: "violet",
        sub: `${fmtInt(k.ttcOperationalIncidents)} standard incidents (22 mos)`,
      },
      {
        label: "Active Short-Term Rentals",
        pill: k.strStatus === "live" ? "LIVE" : "SNAPSHOT",
        pillClass: k.strStatus === "live" ? "" : "is-offline",
        value: fmtInt(k.strActiveTotal),
        valueClass: "emerald",
        sub: `${fmtPct(k.strDowntownCondoSharePct, 1)} of condo STRs in top 3 wards`,
      },
      {
        label: "Pre-2020 Open Permits",
        pill: "EP 04",
        pillClass: "is-snapshot",
        value: fmtPct(k.zombiePre2020SharePct, 1),
        valueClass: "rose",
        sub: `${fmtInt(k.zombiePre2020Count)} of ${fmtInt(k.zombieActiveTotal)} active files`,
      },
    ];

    const grid = document.getElementById("kpi-grid");
    grid.replaceChildren(
      ...kpiCards.map((c) =>
        el("article", { class: "kpi-card" }, [
          el("div", { class: "kpi-top" }, [
            el("span", { class: "kpi-label", text: c.label }),
            el("span", { class: `mini-pill ${c.pillClass}`.trim(), text: c.pill }),
          ]),
          el("div", { class: `kpi-value ${c.valueClass}`, text: c.value }),
          el("div", { class: "kpi-sub", text: c.sub }),
        ])
      )
    );
  }

  /* ---------- Tab 1: Catalog Overview ---------- */

  function renderCatalogTab() {
    const panel = document.getElementById("panel-catalog");
    const cat = state.data.catalog;

    const header = el("div", { class: "panel-header" }, [
      el("div", null, [
        el("h2", { text: "Toronto Open Data Catalog Audit" }),
        el("p", {
          class: "panel-lead",
          text: `${fmtInt(cat.summary.liveCkanDatasets)} live CKAN packages tracked; ${fmtInt(cat.summary.datasetsAudited)} high-impact civic datasets downloaded and audited across ${fmtInt(cat.summary.totalRowsAnalyzed)} rows.`,
        }),
      ]),
    ]);

    const pillarButtons = cat.pillars.map((p) => {
      const isActive = state.catalogPillar === p.name;
      const btn = el(
        "button",
        {
          type: "button",
          class: `pillar-card ${isActive ? "is-active" : ""}`.trim(),
          "aria-pressed": isActive ? "true" : "false",
          dataset: { pillar: p.name },
        },
        [
          el("div", { class: "pillar-top" }, [
            el("span", { class: "pillar-name", text: p.name }),
            el("span", { class: "pillar-count", text: `${p.datasetCount} datasets` }),
          ]),
          el("div", { class: "pillar-rows", text: `${fmtCompact(p.totalRows)} rows` }),
          el("div", { class: "pillar-desc", text: p.description }),
        ]
      );
      return btn;
    });
    const pillarGrid = el("div", { class: "grid-4" }, pillarButtons);

    const searchInput = el("input", {
      type: "search",
      class: "input-field",
      placeholder: "Filter 20 audited datasets...",
      "aria-label": "Filter audited datasets",
      value: state.catalogQuery,
    });
    const resetBtn = el("button", {
      type: "button",
      class: "seg-btn",
      "aria-pressed": state.catalogPillar === "ALL" ? "true" : "false",
      text: "All pillars",
    });

    const tableContainer = el("div");

    function syncPillarControls() {
      pillarButtons.forEach((btn) => {
        const active = state.catalogPillar === btn.dataset.pillar;
        btn.classList.toggle("is-active", active);
        btn.setAttribute("aria-pressed", active ? "true" : "false");
      });
      resetBtn.setAttribute("aria-pressed", state.catalogPillar === "ALL" ? "true" : "false");
    }

    pillarButtons.forEach((btn) => {
      btn.addEventListener("click", () => {
        const name = btn.dataset.pillar;
        state.catalogPillar = state.catalogPillar === name ? "ALL" : name;
        syncPillarControls();
        renderCatalogTable();
      });
    });

    resetBtn.addEventListener("click", () => {
      state.catalogPillar = "ALL";
      state.catalogQuery = "";
      searchInput.value = "";
      syncPillarControls();
      renderCatalogTable();
    });

    function renderCatalogTable() {
      const q = state.catalogQuery.trim().toLowerCase();
      const filtered = cat.datasets.filter((d) => {
        if (state.catalogPillar !== "ALL" && d.pillar !== state.catalogPillar) return false;
        if (!q) return true;
        return (
          d.title.toLowerCase().includes(q) ||
          d.slug.toLowerCase().includes(q) ||
          d.pillar.toLowerCase().includes(q) ||
          d.headlineFinding.toLowerCase().includes(q)
        );
      });

      const statusBadge = (st) => {
        if (st === "live") return el("span", { class: "badge badge-live", text: "LIVE" });
        if (st === "live-metadata") return el("span", { class: "badge badge-snapshot", text: "LIVE META" });
        if (st === "offline") return el("span", { class: "badge badge-offline", text: "OFFLINE" });
        return el("span", { class: "badge badge-snapshot", text: "SNAPSHOT" });
      };

      const tbl = buildTable(
        "20 audited Toronto Open Data datasets and live CKAN freshness",
        `Showing ${filtered.length} of ${cat.datasets.length} audited datasets (${state.catalogPillar === "ALL" ? "all editorial pillars" : state.catalogPillar}).`,
        [
          {
            label: "Dataset",
            render: (d) =>
              el("div", null, [
                el("div", { style: { fontWeight: "600" }, text: d.title }),
                el("div", { class: "mono", style: { fontSize: "11px", color: "var(--text-dim)" }, text: d.slug }),
              ]),
          },
          {
            label: "Pillar",
            render: (d) => el("span", { class: "badge badge-pillar", text: d.pillar }),
          },
          { label: "Audited Rows", num: true, render: (d) => fmtInt(d.rowCount) },
          { label: "Live CKAN Refresh", num: true, render: (d) => fmtShortDate(d.liveLastRefreshed || d.snapshotLastModified) },
          { label: "Status", render: (d) => statusBadge(d.freshnessStatus) },
          {
            label: "Verified Finding & Data Trap",
            cellClass: "finding-cell",
            render: (d) =>
              el("div", null, [
                el("div", { style: { color: "var(--text)", marginBottom: "4px" }, text: d.headlineFinding }),
                d.dataTrap
                  ? el("div", { style: { fontSize: "11.5px", color: "var(--text-muted)" }, text: `Data trap: ${d.dataTrap}` })
                  : null,
              ]),
          },
        ],
        filtered
      );
      tableContainer.replaceChildren(tbl);
    }

    searchInput.addEventListener("input", (e) => {
      state.catalogQuery = e.target.value;
      renderCatalogTable();
    });

    renderCatalogTable();

    const auditCard = el("section", { class: "card" }, [
      el("div", { class: "card-head" }, [
        el("div", null, [
          el("h3", { class: "card-title", text: "20 Audited Datasets & Live CKAN Freshness" }),
          el("p", {
            class: "card-subtitle",
            text: "Click any pillar card above to filter. In live mode, refresh dates for all 20 datasets come from CKAN package_show; row counts reflect verified deep-dive snapshots (STR rows recompute live).",
          }),
        ]),
        el("div", { class: "control-bar" }, [
          el("div", { class: "seg-group" }, [resetBtn]),
          searchInput,
        ]),
      ]),
      tableContainer,
    ]);

    panel.replaceChildren(header, pillarGrid, auditCard);
  }

  /* ---------- Tab 2: Ep 01: 311 Ward Pulse ---------- */

  function renderEp01Tab() {
    const panel = document.getElementById("panel-ep01");
    const ep01 = state.data.ep01_311;
    const wards = ep01.wards;

    const header = el("div", { class: "panel-header" }, [
      el("div", null, [
        el("h2", { text: "Episode 01: Toronto 311 Per-Capita Ward Pulse (2026 YTD)" }),
        el("p", {
          class: "panel-lead",
          text: `${fmtInt(ep01.citywide.totalRequests)} customer-initiated 311 requests (${ep01.coverage.dateRangeLabel}) normalized against 2021 Census private-household populations across all 25 wards.`,
        }),
      ]),
    ]);

    // Horizontal SVG bar chart of all 25 wards
    const barChartHost = el("div", { class: "chart-wrap" });
    const inspectorHost = el("div");

    const wardSelect = el(
      "select",
      { class: "select-field", "aria-label": "Select a Toronto ward to inspect" },
      wards.map((w) => {
        const opt = el("option", {
          value: String(w.wardNumber),
          text: `#${w.rankPer10k} · Ward ${w.wardNumber}: ${w.wardName} (${fmtDec(w.requestsPer10k, 1)}/10k)`,
        });
        if (w.wardNumber === state.selectedWard311) opt.selected = true;
        return opt;
      })
    );

    function renderWardInspector() {
      const w = wards.find((item) => item.wardNumber === state.selectedWard311) || wards[0];
      const maxLift = Math.max(...w.top3OverIndexed.map((c) => c.lift), 2);

      const liftBars = el(
        "div",
        { class: "bar-list" },
        w.top3OverIndexed.map((c, idx) =>
          el("div", { class: "bar-row" }, [
            el("div", { class: "bar-row-head" }, [
              el("span", { class: "bar-row-label", text: `${idx + 1}. ${c.type}` }),
              el("span", {
                class: "bar-row-meta",
                text: `${fmtDec(c.lift, 2)}x lift · ${fmtInt(c.wardCount)} calls`,
              }),
            ]),
            el("div", { class: "bar-track" }, [
              el("div", {
                class: `bar-fill ${idx === 0 ? "amber" : "accent"}`,
                style: { width: `${Math.min(100, (c.lift / maxLift) * 100)}%` },
              }),
            ]),
            el("div", {
              class: "kbd-hint",
              text: `${fmtPct(c.wardSharePct, 2)} of ward calls vs ${fmtPct(c.citySharePct, 2)} citywide (${fmtInt(c.cityCount)} citywide)`,
            }),
          ])
        )
      );

      inspectorHost.replaceChildren(
        el("div", { class: "mini-stats" }, [
          el("div", { class: "mini-stat" }, [
            el("div", { class: "mini-stat-label", text: "Per-10k Rank" }),
            el("div", { class: "mini-stat-val", text: `#${w.rankPer10k} of 25` }),
          ]),
          el("div", { class: "mini-stat" }, [
            el("div", { class: "mini-stat-label", text: "Rate / 10k" }),
            el("div", { class: "mini-stat-val", text: fmtDec(w.requestsPer10k, 1) }),
          ]),
          el("div", { class: "mini-stat" }, [
            el("div", { class: "mini-stat-label", text: "Raw Calls" }),
            el("div", { class: "mini-stat-val", text: fmtInt(w.rawRequests) }),
          ]),
          el("div", { class: "mini-stat" }, [
            el("div", { class: "mini-stat-label", text: "2021 Census Pop" }),
            el("div", { class: "mini-stat-val", text: fmtInt(w.population2021) }),
          ]),
        ]),
        el("div", { class: "callout" }, [
          el("strong", { text: "Top raw complaint: " }),
          `${w.topRawComplaint.type} (${fmtInt(w.topRawComplaint.count)} requests, ${fmtPct(w.topRawComplaint.sharePct, 2)} of ward volume).`,
        ]),
        el("div", null, [
          el("h4", {
            class: "card-title",
            style: { marginBottom: "8px", fontSize: "13.5px" },
            text: "Signature Over-Indexed Complaints (Lift vs City Baseline)",
          }),
          liftBars,
        ])
      );
    }

    let wardBarItems = [];

    function syncWardBarSelection() {
      wardBarItems.forEach(({ rect, label, ward }) => {
        const isSel = ward.wardNumber === state.selectedWard311;
        const fill = isSel
          ? "var(--amber)"
          : ward.requestsPer10k >= ep01.citywide.citywidePer10k
          ? "var(--accent)"
          : "var(--cyan)";
        rect.setAttribute("fill", fill);
        rect.setAttribute("opacity", isSel ? "1" : "0.86");
        rect.setAttribute("class", `interactive-bar ${isSel ? "is-selected" : ""}`.trim());
        label.setAttribute("class", isSel ? "svg-label-strong" : "svg-label");
      });
    }

    function renderWardBars() {
      const W = 710;
      const rowH = 22;
      const padL = 206;
      const padR = 58;
      const padT = 38;
      const padB = 18;
      const H = padT + wards.length * rowH + padB;
      const plotW = W - padL - padR;
      const maxVal = 3100;
      const xScale = (v) => padL + (v / maxVal) * plotW;

      const svg = svgEl("svg", {
        viewBox: `0 0 ${W} ${H}`,
        class: "chart-svg",
        role: "img",
        tabindex: "0",
        "aria-label": "Horizontal bar chart of 2026 YTD 311 requests per 10,000 residents across all 25 Toronto wards. Use Up and Down arrow keys to inspect wards.",
      });

      // Vertical grid lines
      for (const tick of [0, 1000, 2000, 3000]) {
        const x = xScale(tick);
        svg.append(
          svgEl("line", { x1: x, y1: padT - 4, x2: x, y2: H - padB, class: "svg-grid" }),
          svgEl("text", { x, y: padT - 8, "text-anchor": "middle", class: "svg-mono", text: fmtInt(tick) })
        );
      }

      // Citywide average reference line (label placed cleanly above x-axis ticks)
      const avgX = xScale(ep01.citywide.citywidePer10k);
      svg.append(
        svgEl("line", { x1: avgX, y1: padT - 4, x2: avgX, y2: H - padB, class: "svg-ref-line" }),
        svgEl("text", {
          x: avgX,
          y: 13,
          "text-anchor": "middle",
          class: "svg-mono svg-amber",
          text: `City avg ${fmtDec(ep01.citywide.citywidePer10k, 1)}`,
        })
      );

      wardBarItems = [];
      wards.forEach((w, idx) => {
        const y = padT + idx * rowH;
        const bw = Math.max(2, (w.requestsPer10k / maxVal) * plotW);
        const isSel = w.wardNumber === state.selectedWard311;
        const fill = isSel
          ? "var(--amber)"
          : w.requestsPer10k >= ep01.citywide.citywidePer10k
          ? "var(--accent)"
          : "var(--cyan)";

        const label = svgEl("text", {
          x: padL - 8,
          y: y + 14,
          "text-anchor": "end",
          class: isSel ? "svg-label-strong" : "svg-label",
          text: `${w.rankPer10k}. ${w.wardName}`,
        });
        svg.append(label);

        const rect = svgEl("rect", {
          x: padL,
          y: y + 3,
          width: bw,
          height: rowH - 7,
          rx: 3,
          fill,
          opacity: isSel ? "1" : "0.86",
          class: `interactive-bar ${isSel ? "is-selected" : ""}`.trim(),
        });

        const selectThis = () => {
          state.selectedWard311 = w.wardNumber;
          wardSelect.value = String(w.wardNumber);
          syncWardBarSelection();
          renderWardInspector();
        };

        rect.addEventListener("click", selectThis);
        rect.addEventListener("mousemove", (evt) => {
          showTooltip(evt, `Ward ${w.wardNumber}: ${w.wardName}`, [
            `Rate: ${fmtDec(w.requestsPer10k, 1)} / 10k residents (#${w.rankPer10k})`,
            `Raw calls: ${fmtInt(w.rawRequests)} · Pop: ${fmtInt(w.population2021)}`,
            `Signature: ${w.standout.type} (${fmtDec(w.standout.lift, 2)}x)`,
          ]);
        });
        rect.addEventListener("mouseleave", hideTooltip);

        svg.append(rect);
        wardBarItems.push({ rect, label, ward: w });

        svg.append(
          svgEl("text", {
            x: padL + bw + 6,
            y: y + 14,
            class: "svg-mono",
            text: fmtDec(w.requestsPer10k, 1),
          })
        );
      });

      svg.addEventListener("keydown", (evt) => {
        if (evt.key !== "ArrowDown" && evt.key !== "ArrowUp") return;
        evt.preventDefault();
        if (!wardBarItems.length) return;
        const curIdx = wards.findIndex((w) => w.wardNumber === state.selectedWard311);
        const baseIdx = curIdx === -1 ? 0 : curIdx;
        const nextIdx =
          evt.key === "ArrowDown"
            ? Math.min(wards.length - 1, baseIdx + 1)
            : Math.max(0, baseIdx - 1);
        const item = wardBarItems[nextIdx];
        const nextW = item.ward;
        state.selectedWard311 = nextW.wardNumber;
        wardSelect.value = String(nextW.wardNumber);
        syncWardBarSelection();
        renderWardInspector();
        showTooltip(item.rect, `Ward ${nextW.wardNumber}: ${nextW.wardName}`, [
          `Rate: ${fmtDec(nextW.requestsPer10k, 1)} / 10k (#${nextW.rankPer10k})`,
          `Signature: ${nextW.standout.type} (${fmtDec(nextW.standout.lift, 2)}x)`,
        ]);
      });
      svg.addEventListener("blur", hideTooltip);

      barChartHost.replaceChildren(svg);
    }

    wardSelect.addEventListener("change", (e) => {
      state.selectedWard311 = Number(e.target.value);
      syncWardBarSelection();
      renderWardInspector();
    });

    renderWardBars();
    renderWardInspector();

    // Monthly 311 counts SVG bar chart
    const monthly = ep01.coverage.monthlyCounts;
    const mW = 540;
    const mH = 190;
    const mPadL = 48;
    const mPadR = 16;
    const mPadT = 18;
    const mPadB = 34;
    const mPlotW = mW - mPadL - mPadR;
    const mPlotH = mH - mPadT - mPadB;
    const mMax = 65000;

    const monthlySvg = svgEl("svg", {
      viewBox: `0 0 ${mW} ${mH}`,
      class: "chart-svg",
      role: "img",
      tabindex: "0",
      "aria-label": "Monthly 2026 YTD 311 service request counts from January through November 2026.",
    });
    for (const tick of [0, 20000, 40000, 60000]) {
      const y = mPadT + mPlotH - (tick / mMax) * mPlotH;
      monthlySvg.append(
        svgEl("line", { x1: mPadL, y1: y, x2: mW - mPadR, y2: y, class: "svg-grid" }),
        svgEl("text", { x: mPadL - 6, y: y + 4, "text-anchor": "end", class: "svg-mono", text: `${tick / 1000}k` })
      );
    }
    const slotW = mPlotW / monthly.length;
    monthly.forEach((pt, idx) => {
      const bh = (pt.count / mMax) * mPlotH;
      const x = mPadL + idx * slotW + 5;
      const y = mPadT + mPlotH - bh;
      const rect = svgEl("rect", {
        x,
        y,
        width: Math.max(8, slotW - 10),
        height: bh,
        rx: 3,
        fill: pt.month === "2026-01" ? "var(--amber)" : "var(--accent)",
        class: "interactive-bar",
      });
      rect.addEventListener("mousemove", (evt) => {
        showTooltip(evt, pt.month, [`${fmtInt(pt.count)} 311 requests`]);
      });
      rect.addEventListener("mouseleave", hideTooltip);
      monthlySvg.append(
        rect,
        svgEl("text", {
          x: x + (slotW - 10) / 2,
          y: mH - 12,
          "text-anchor": "middle",
          class: "svg-mono",
          text: pt.month.slice(5),
        })
      );
    });

    const top10Table = buildTable(
      "Top 10 citywide 311 service request types in 2026 YTD",
      "Top 10 citywide 311 service request types out of 576 unique categories (Jan-Nov 2026).",
      [
        { label: "#", num: true, key: "rank" },
        { label: "Service Request Type", key: "type" },
        { label: "Requests", num: true, render: (r) => fmtInt(r.count) },
        { label: "City Share", num: true, render: (r) => fmtPct(r.sharePct, 2) },
      ],
      ep01.top10RequestTypes
    );

    panel.replaceChildren(
      header,
      el("div", { class: "grid-2-wide" }, [
        el("section", { class: "card" }, [
          el("div", { class: "card-head" }, [
            el("div", null, [
              el("h3", { class: "card-title", text: "25 Wards Ranked by 311 Requests per 10,000 Residents" }),
              el("p", {
                class: "card-subtitle",
                text: "Click any bar or focus chart and press Up/Down arrows to inspect that ward's signature lift profile.",
              }),
            ]),
          ]),
          barChartHost,
        ]),
        el("section", { class: "card" }, [
          el("div", { class: "card-head" }, [
            el("div", null, [
              el("h3", { class: "card-title", text: "Ward Signature Complaint Inspector" }),
              el("p", {
                class: "card-subtitle",
                text: "Lift = ward complaint share divided by citywide share (min 50 ward calls, 200 citywide).",
              }),
            ]),
            wardSelect,
          ]),
          inspectorHost,
        ]),
      ]),
      el("div", { class: "grid-2" }, [
        el("section", { class: "card" }, [
          el("div", { class: "card-head" }, [
            el("div", null, [
              el("h3", { class: "card-title", text: "2026 YTD Monthly 311 Request Volume" }),
              el("p", {
                class: "card-subtitle",
                text: "January snow-clearing surge peaked at 59,284 requests (no December extrapolation).",
              }),
            ]),
          ]),
          el("div", { class: "chart-wrap" }, monthlySvg),
        ]),
        el("section", { class: "card" }, [
          el("div", { class: "card-head" }, [
            el("div", null, [
              el("h3", { class: "card-title", text: "Top 10 Citywide 311 Categories" }),
              el("p", { class: "card-subtitle", text: "Customer-initiated requests across all 7 divisions." }),
            ]),
          ]),
          top10Table,
        ]),
      ])
    );
  }

  /* ---------- Tab 3: Issue 01: TTC Heartbeat ---------- */

  function renderTtcTab() {
    const panel = document.getElementById("panel-ttc");
    const ttc = state.data.issue01_ttc;

    const header = el("div", { class: "panel-header" }, [
      el("div", null, [
        el("h2", { text: "Issue 01: The Heartbeat of the TTC (22-Month Delay Audit)" }),
        el("p", {
          class: "panel-lead",
          text: `${fmtInt(ttc.systemSummary.loggedRows)} logged delay rows across Subway, Streetcar, and Bus (${ttc.coverage.windowStart} to ${ttc.coverage.windowEnd}), audited into operational delays, diversions, zero-minute logs, and excluded emergency records.`,
        }),
      ]),
    ]);

    const policyCallout = el("div", { class: "callout is-amber" }, [
      el("strong", { text: "Editorial guardrail: " }),
      "Trauma, track-level, medical, assault, and police-investigation codes are strictly excluded from all headline operational charts, heatmaps, and cause rankings. They appear only in the record classification funnel below for full audit transparency.",
    ]);

    // Stacked horizontal proportion bar for funnel
    const funnelRows = ttc.funnel.slice(0, 3);
    const fW = 720;
    const fRowH = 32;
    const fPadL = 86;
    const fPadR = 16;
    const fPadT = 8;
    const fH = fPadT + funnelRows.length * fRowH + 8;
    const fPlotW = fW - fPadL - fPadR;

    const funnelSvg = svgEl("svg", {
      viewBox: `0 0 ${fW} ${fH}`,
      class: "chart-svg",
      role: "img",
      "aria-label": "Stacked proportion bar comparing standard operational, diversion, excluded trauma/emergency, and zero-minute rows by TTC mode.",
    });

    funnelRows.forEach((row, idx) => {
      const y = fPadT + idx * fRowH;
      const total = row.loggedRows;
      const segs = [
        { label: "Standard Operational", val: row.operationalIncidents, color: "var(--accent)" },
        { label: "Diversions Separated", val: row.diversionIncidents, color: "var(--cyan)" },
        { label: "Excluded Trauma / Emergency", val: row.excludedTraumaIncidents, color: "var(--rose)" },
        { label: "Zero-Minute Logs", val: row.zeroMinuteRows, color: "var(--text-dim)" },
      ];
      funnelSvg.append(
        svgEl("text", { x: fPadL - 10, y: y + 17, "text-anchor": "end", class: "svg-label-strong", text: row.label })
      );
      let cursor = fPadL;
      for (const seg of segs) {
        if (!seg.val) continue;
        const sw = (seg.val / total) * fPlotW;
        const rect = svgEl("rect", {
          x: cursor,
          y: y + 4,
          width: Math.max(1.5, sw),
          height: 18,
          fill: seg.color,
          class: "interactive-bar",
        });
        rect.addEventListener("mousemove", (evt) => {
          showTooltip(evt, `${row.label} · ${seg.label}`, [
            `${fmtInt(seg.val)} rows (${fmtPct((100 * seg.val) / total, 1)} of mode logs)`,
          ]);
        });
        rect.addEventListener("mouseleave", hideTooltip);
        funnelSvg.append(rect);
        cursor += sw;
      }
    });

    const funnelLegend = el("div", { class: "legend-row" }, [
      el("span", { class: "legend-item" }, [el("span", { class: "legend-swatch", style: { background: "var(--accent)" } }), "Standard Operational"]),
      el("span", { class: "legend-item" }, [el("span", { class: "legend-swatch", style: { background: "var(--cyan)" } }), "Diversions Separated"]),
      el("span", { class: "legend-item" }, [el("span", { class: "legend-swatch", style: { background: "var(--rose)" } }), "Excluded Trauma / Emergency"]),
      el("span", { class: "legend-item" }, [el("span", { class: "legend-swatch", style: { background: "var(--text-dim)" } }), "Zero-Minute Logs"]),
    ]);

    const funnelTable = buildTable(
      "TTC record classification audit funnel",
      "Complete 189,335-row classification funnel across Subway, Streetcar, and Bus (Jan 2025 - Oct 2026).",
      [
        { label: "Mode", key: "label" },
        { label: "Logged Rows", num: true, render: (r) => fmtInt(r.loggedRows) },
        { label: "Zero-Min Rows", num: true, render: (r) => `${fmtInt(r.zeroMinuteRows)} (${fmtPct(r.zeroMinutePct, 1)})` },
        { label: "Excluded Trauma/Emerg", num: true, render: (r) => fmtInt(r.excludedTraumaIncidents) },
        { label: "Diversions", num: true, render: (r) => fmtInt(r.diversionIncidents) },
        { label: "Operational Incidents", num: true, render: (r) => fmtInt(r.operationalIncidents) },
        { label: "Operational Delay Days", num: true, render: (r) => fmtDec(r.operationalDays, 2) },
      ],
      ttc.funnel.map((r) => ({ ...r, _isTotal: r.mode === "total" }))
    );

    // Interactive 7x24 Polyrhythm Heatmap
    const heatmapHost = el("div", { class: "chart-wrap" });
    const heatMetaHost = el("div", { class: "mini-stats" });
    const heatTrackKeys = [
      { key: "subway", label: "Subway" },
      { key: "streetcar", label: "Streetcar" },
      { key: "bus", label: "Bus" },
      { key: "no_operator_available", label: "No Operator Available" },
    ];
    let heatFocusDay = 2;
    let heatFocusHour = 17;

    function heatColor(ratio, trackKey) {
      if (ratio <= 0) return "var(--bg-elevated)";
      const alpha = (0.14 + ratio * 0.86).toFixed(3);
      if (trackKey === "subway") return `rgba(76, 141, 255, ${alpha})`;
      if (trackKey === "streetcar") return `rgba(167, 139, 250, ${alpha})`;
      if (trackKey === "no_operator_available") return `rgba(251, 191, 36, ${alpha})`;
      return `rgba(56, 189, 248, ${alpha})`;
    }

    function renderHeatmap() {
      const tr = ttc.polyrhythm.tracks[state.ttcHeatTrack];
      const days = ttc.polyrhythm.days;
      const cellW = 28;
      const cellH = 26;
      const gap = 3;
      const padL = 48;
      const padT = 26;
      const padR = 12;
      const padB = 12;
      const W = padL + 24 * (cellW + gap) + padR;
      const H = padT + 7 * (cellH + gap) + padB;

      const svg = svgEl("svg", {
        viewBox: `0 0 ${W} ${H}`,
        class: "chart-svg",
        role: "img",
        tabindex: "0",
        "aria-label": `7 by 24 day-by-hour operational delay heatmap for ${tr.label}. Use arrow keys to move across days and hours.`,
      });

      for (let h = 0; h < 24; h += 1) {
        if (h % 2 === 0) {
          svg.append(
            svgEl("text", {
              x: padL + h * (cellW + gap) + cellW / 2,
              y: padT - 9,
              "text-anchor": "middle",
              class: "svg-mono",
              text: String(h).padStart(2, "0"),
            })
          );
        }
      }

      const cellMap = [];
      for (let d = 0; d < 7; d += 1) {
        const y = padT + d * (cellH + gap);
        svg.append(
          svgEl("text", { x: padL - 8, y: y + 17, "text-anchor": "end", class: "svg-label-strong", text: days[d] })
        );
        const rowCells = [];
        for (let h = 0; h < 24; h += 1) {
          const val = tr.counts7x24[d][h];
          const ratio = tr.maxSlotCount ? val / tr.maxSlotCount : 0;
          const x = padL + h * (cellW + gap);
          const rect = svgEl("rect", {
            x,
            y,
            width: cellW,
            height: cellH,
            rx: 4,
            fill: heatColor(ratio, state.ttcHeatTrack),
            stroke: "var(--border-subtle)",
            "stroke-width": "0.8",
            class: "heat-cell",
          });
          const describeCell = (anchor) => {
            showTooltip(anchor, `${tr.label} · ${days[d]} ${String(h).padStart(2, "0")}:00`, [
              `Incidents: ${fmtInt(val)}`,
              `${fmtPct(ratio * 100, 1)} of peak slot (${fmtInt(tr.maxSlotCount)})`,
            ]);
          };
          rect.addEventListener("mousemove", (evt) => describeCell(evt));
          rect.addEventListener("mouseleave", hideTooltip);
          svg.append(rect);
          rowCells.push(rect);
        }
        cellMap.push(rowCells);
      }

      function highlightFocusCell() {
        svg.querySelectorAll(".heat-cell.is-focused").forEach((n) => n.classList.remove("is-focused"));
        const target = cellMap[heatFocusDay][heatFocusHour];
        target.classList.add("is-focused");
        const val = tr.counts7x24[heatFocusDay][heatFocusHour];
        const ratio = tr.maxSlotCount ? val / tr.maxSlotCount : 0;
        showTooltip(target, `${tr.label} · ${days[heatFocusDay]} ${String(heatFocusHour).padStart(2, "0")}:00`, [
          `Incidents: ${fmtInt(val)}`,
          `${fmtPct(ratio * 100, 1)} of peak slot (${fmtInt(tr.maxSlotCount)})`,
        ]);
      }

      svg.addEventListener("keydown", (evt) => {
        if (!["ArrowUp", "ArrowDown", "ArrowLeft", "ArrowRight"].includes(evt.key)) return;
        evt.preventDefault();
        if (evt.key === "ArrowUp") heatFocusDay = (heatFocusDay + 6) % 7;
        if (evt.key === "ArrowDown") heatFocusDay = (heatFocusDay + 1) % 7;
        if (evt.key === "ArrowLeft") heatFocusHour = (heatFocusHour + 23) % 24;
        if (evt.key === "ArrowRight") heatFocusHour = (heatFocusHour + 1) % 24;
        highlightFocusCell();
      });
      svg.addEventListener("blur", () => {
        svg.querySelectorAll(".heat-cell.is-focused").forEach((n) => n.classList.remove("is-focused"));
        hideTooltip();
      });

      heatmapHost.replaceChildren(svg);
      heatMetaHost.replaceChildren(
        el("div", { class: "mini-stat" }, [
          el("div", { class: "mini-stat-label", text: "Mapped Incidents" }),
          el("div", { class: "mini-stat-val", text: fmtInt(tr.totalIncidents) }),
        ]),
        el("div", { class: "mini-stat" }, [
          el("div", { class: "mini-stat-label", text: "Peak Slot" }),
          el("div", { class: "mini-stat-val", text: `${tr.peakSlot.day.slice(0, 3)} ${tr.peakSlot.hour_label} (${fmtInt(tr.peakSlot.incident_count)})` }),
        ]),
        el("div", { class: "mini-stat" }, [
          el("div", { class: "mini-stat-label", text: "Quietest Slot" }),
          el("div", { class: "mini-stat-val", text: `${tr.quietestSlot.day.slice(0, 3)} ${tr.quietestSlot.hour_label} (${fmtInt(tr.quietestSlot.incident_count)})` }),
        ])
      );
    }

    const heatToggleGroup = el(
      "div",
      { class: "seg-group", role: "group", "aria-label": "Select heatmap mode" },
      heatTrackKeys.map((tk) => {
        const b = el("button", {
          type: "button",
          class: "seg-btn",
          "aria-pressed": state.ttcHeatTrack === tk.key ? "true" : "false",
          text: tk.label,
        });
        b.addEventListener("click", () => {
          state.ttcHeatTrack = tk.key;
          heatToggleGroup.querySelectorAll(".seg-btn").forEach((btn, i) => {
            btn.setAttribute("aria-pressed", heatTrackKeys[i].key === tk.key ? "true" : "false");
          });
          renderHeatmap();
        });
        return b;
      })
    );
    renderHeatmap();

    // 22-month operational trend line chart
    const trendHost = el("div", { class: "chart-wrap" });
    const trendModes = [
      { key: "bus", label: "Bus", color: "var(--cyan)" },
      { key: "streetcar", label: "Streetcar", color: "var(--violet)" },
      { key: "subway", label: "Subway", color: "var(--accent)" },
    ];
    let trendFocusIdx = 0;

    function renderMonthlyTrend() {
      const series = ttc.monthlyOperational[state.ttcTrendMode];
      const meta = trendModes.find((m) => m.key === state.ttcTrendMode);
      const W = 600;
      const H = 225;
      const padL = 52;
      const padR = 16;
      const padT = 18;
      const padB = 34;
      const plotW = W - padL - padR;
      const plotH = H - padT - padB;
      const maxVal = Math.max(...series.map((s) => s.incidents)) * 1.12;

      const xPos = (i) => padL + (i / (series.length - 1)) * plotW;
      const yPos = (v) => padT + plotH - (v / maxVal) * plotH;

      const svg = svgEl("svg", {
        viewBox: `0 0 ${W} ${H}`,
        class: "chart-svg",
        role: "img",
        tabindex: "0",
        "aria-label": `22-month operational delay incident trend for TTC ${meta.label}. Use Left and Right arrow keys to step across months.`,
      });

      const ticks = 4;
      for (let t = 0; t <= ticks; t += 1) {
        const v = (maxVal / ticks) * t;
        const y = yPos(v);
        svg.append(
          svgEl("line", { x1: padL, y1: y, x2: W - padR, y2: y, class: "svg-grid" }),
          svgEl("text", { x: padL - 7, y: y + 4, "text-anchor": "end", class: "svg-mono", text: fmtInt(v) })
        );
      }

      const linePts = series.map((pt, i) => `${xPos(i).toFixed(1)},${yPos(pt.incidents).toFixed(1)}`).join(" ");
      const areaPts = `${padL},${padT + plotH} ${linePts} ${W - padR},${padT + plotH}`;

      svg.append(
        svgEl("polygon", { points: areaPts, fill: meta.color, opacity: "0.14" }),
        svgEl("polyline", { points: linePts, fill: "none", stroke: meta.color, "stroke-width": "2.4" })
      );

      const crosshair = svgEl("line", {
        x1: padL,
        y1: padT,
        x2: padL,
        y2: padT + plotH,
        stroke: "var(--amber)",
        "stroke-width": "1.2",
        "stroke-dasharray": "3 3",
        opacity: "0",
      });
      svg.append(crosshair);

      const dots = series.map((pt, i) => {
        const cx = xPos(i);
        const cy = yPos(pt.incidents);
        if (i % 3 === 0 || i === series.length - 1) {
          svg.append(
            svgEl("text", { x: cx, y: H - 11, "text-anchor": "middle", class: "svg-mono", text: pt.month.slice(2) })
          );
        }
        const dot = svgEl("circle", {
          cx,
          cy,
          r: 4,
          fill: meta.color,
          stroke: "var(--bg-card)",
          "stroke-width": "1.5",
          class: "interactive-bar",
        });
        const showPt = (anchor) => {
          crosshair.setAttribute("x1", cx);
          crosshair.setAttribute("x2", cx);
          crosshair.setAttribute("opacity", "0.9");
          showTooltip(anchor, `${meta.label} · ${pt.month}`, [
            `Operational incidents: ${fmtInt(pt.incidents)}`,
            `Total delay: ${fmtDec(pt.delayDays, 1)} days (${fmtInt(pt.delayMinutes)} min)`,
            `Median delay: ${fmtDec(pt.medianMin, 1)} min`,
          ]);
        };
        dot.addEventListener("mousemove", (evt) => showPt(evt));
        dot.addEventListener("mouseleave", () => {
          crosshair.setAttribute("opacity", "0");
          hideTooltip();
        });
        svg.append(dot);
        return { dot, pt, cx };
      });

      svg.addEventListener("keydown", (evt) => {
        if (evt.key !== "ArrowLeft" && evt.key !== "ArrowRight") return;
        evt.preventDefault();
        trendFocusIdx =
          evt.key === "ArrowRight"
            ? Math.min(series.length - 1, trendFocusIdx + 1)
            : Math.max(0, trendFocusIdx - 1);
        const item = dots[trendFocusIdx];
        crosshair.setAttribute("x1", item.cx);
        crosshair.setAttribute("x2", item.cx);
        crosshair.setAttribute("opacity", "0.9");
        showTooltip(item.dot, `${meta.label} · ${item.pt.month}`, [
          `Operational incidents: ${fmtInt(item.pt.incidents)}`,
          `Total delay: ${fmtDec(item.pt.delayDays, 1)} days`,
        ]);
      });
      svg.addEventListener("blur", () => {
        crosshair.setAttribute("opacity", "0");
        hideTooltip();
      });

      trendHost.replaceChildren(svg);
    }

    const trendToggleGroup = el(
      "div",
      { class: "seg-group", role: "group", "aria-label": "Select monthly trend mode" },
      trendModes.map((tm) => {
        const b = el("button", {
          type: "button",
          class: "seg-btn",
          "aria-pressed": state.ttcTrendMode === tm.key ? "true" : "false",
          text: tm.label,
        });
        b.addEventListener("click", () => {
          state.ttcTrendMode = tm.key;
          trendToggleGroup.querySelectorAll(".seg-btn").forEach((btn, i) => {
            btn.setAttribute("aria-pressed", trendModes[i].key === tm.key ? "true" : "false");
          });
          renderMonthlyTrend();
        });
        return b;
      })
    );
    renderMonthlyTrend();

    // No Operator Available staffing card
    const noOp = ttc.noOperatorAvailable;
    const avg25 = noOp.byYear["2025"].monthlyAvgIncidents;
    const avg26 = noOp.byYear["2026"].monthlyAvgIncidents;
    const noOpCard = el("section", { class: "card" }, [
      el("div", { class: "card-head" }, [
        el("div", null, [
          el("h3", { class: "card-title", text: "Bus Staffing: \"No Operator Available\" (TFCNO + MFESA)" }),
          el("p", {
            class: "card-subtitle",
            text: `${fmtInt(noOp.summary.incidents)} incidents (${fmtDec(noOp.summary.delayDays, 1)} delay days · ${fmtPct(noOp.summary.shareOfOperationalBusPct, 2)} of operational bus delays).`,
          }),
        ]),
        el("span", { class: "badge badge-live", text: `${noOp.byYear.monthlyPaceChangePct}% YoY monthly pace` }),
      ]),
      el("div", { class: "bar-list" }, [
        el("div", { class: "bar-row" }, [
          el("div", { class: "bar-row-head" }, [
            el("span", { class: "bar-row-label", text: "2025 Full Year (12 mos)" }),
            el("span", { class: "bar-row-meta", text: `${fmtDec(avg25, 1)} incidents / mo (${fmtInt(noOp.byYear["2025"].incidents)} total)` }),
          ]),
          el("div", { class: "bar-track" }, [el("div", { class: "bar-fill amber", style: { width: "100%" } })]),
        ]),
        el("div", { class: "bar-row" }, [
          el("div", { class: "bar-row-head" }, [
            el("span", { class: "bar-row-label", text: "2026 YTD (10 mos)" }),
            el("span", { class: "bar-row-meta", text: `${fmtDec(avg26, 1)} incidents / mo (${fmtInt(noOp.byYear["2026"].incidents)} total)` }),
          ]),
          el("div", { class: "bar-track" }, [
            el("div", { class: "bar-fill emerald", style: { width: `${((avg26 / avg25) * 100).toFixed(1)}%` } }),
          ]),
        ]),
      ]),
      buildTable(
        "Top TTC bus routes impacted by No Operator Available delays",
        "Top bus routes by combined TFCNO + MFESA staffing delay incidents (Jan 2025 - Oct 2026).",
        [
          { label: "Bus Route", key: "line" },
          { label: "Incidents", num: true, render: (r) => fmtInt(r.incidents) },
          { label: "Delay Min", num: true, render: (r) => fmtInt(r.delayMinutes) },
          { label: "Median", num: true, render: (r) => `${fmtDec(r.medianMin, 0)}m` },
        ],
        noOp.topAffectedRoutes
      ),
    ]);

    // Operational causes & lines table
    const causesHost = el("div");
    function renderCausesTables() {
      const m = state.ttcCausesMode;
      causesHost.replaceChildren(
        el("div", { class: "grid-2" }, [
          buildTable(
            `Top operational delay causes for TTC ${m}`,
            `Top standard operational delay codes for ${m} (excluding trauma/emergency and diversions).`,
            [
              { label: "Code", render: (r) => el("span", { class: "mono", text: r.code }) },
              { label: "Description", key: "description" },
              { label: "Incidents", num: true, render: (r) => fmtInt(r.incidents) },
              { label: "Delay Min", num: true, render: (r) => fmtInt(r.delayMinutes) },
            ],
            ttc.topOperationalCauses[m]
          ),
          buildTable(
            `Top operational delay lines for TTC ${m}`,
            `Most impacted ${m} lines by standard operational delay incidents.`,
            [
              { label: "Line / Route", key: "line" },
              { label: "Incidents", num: true, render: (r) => fmtInt(r.incidents) },
              { label: "Delay Min", num: true, render: (r) => fmtInt(r.delayMinutes) },
              { label: "Median", num: true, render: (r) => `${fmtDec(r.medianMin, 0)}m` },
            ],
            ttc.topOperationalLines[m]
          ),
        ])
      );
    }

    const causesToggleGroup = el(
      "div",
      { class: "seg-group", role: "group", "aria-label": "Select mode for operational causes" },
      trendModes.map((tm) => {
        const b = el("button", {
          type: "button",
          class: "seg-btn",
          "aria-pressed": state.ttcCausesMode === tm.key ? "true" : "false",
          text: tm.label,
        });
        b.addEventListener("click", () => {
          state.ttcCausesMode = tm.key;
          causesToggleGroup.querySelectorAll(".seg-btn").forEach((btn, i) => {
            btn.setAttribute("aria-pressed", trendModes[i].key === tm.key ? "true" : "false");
          });
          renderCausesTables();
        });
        return b;
      })
    );
    renderCausesTables();

    panel.replaceChildren(
      header,
      policyCallout,
      el("section", { class: "card" }, [
        el("div", { class: "card-head" }, [
          el("div", null, [
            el("h3", { class: "card-title", text: "7×24 Polyrhythm Heatmap (Day of Week × Hour of Day)" }),
            el("p", {
              class: "card-subtitle",
              text: "Toggle across Subway, Streetcar, Bus, and Bus No Operator Available. Hover or focus and press arrow keys.",
            }),
          ]),
          heatToggleGroup,
        ]),
        heatmapHost,
        heatMetaHost,
      ]),
      el("div", { class: "grid-2" }, [
        el("section", { class: "card" }, [
          el("div", { class: "card-head" }, [
            el("div", null, [
              el("h3", { class: "card-title", text: "22-Month Operational Delay Trend (Jan 2025 – Oct 2026)" }),
              el("p", { class: "card-subtitle", text: "Standard operational incidents per month (zero-min, diversions & trauma excluded)." }),
            ]),
            trendToggleGroup,
          ]),
          trendHost,
        ]),
        noOpCard,
      ]),
      el("section", { class: "card" }, [
        el("div", { class: "card-head" }, [
          el("div", null, [
            el("h3", { class: "card-title", text: "Record Classification Audit Funnel" }),
            el("p", { class: "card-subtitle", text: "Full accounting of all 189,335 raw rows across 22 complete months." }),
          ]),
        ]),
        el("div", { class: "chart-wrap" }, funnelSvg),
        funnelLegend,
        funnelTable,
      ]),
      el("section", { class: "card" }, [
        el("div", { class: "card-head" }, [
          el("div", null, [
            el("h3", { class: "card-title", text: "Top Operational Causes & Routes" }),
            el("p", { class: "card-subtitle", text: "Strictly operational standard codes (trauma/emergency excluded)." }),
          ]),
          causesToggleGroup,
        ]),
        causesHost,
      ])
    );
  }

  /* ---------- Tab 4: Ep 03: Vertical Condo Hotels [LIVE] ---------- */

  function renderStrTab() {
    const panel = document.getElementById("panel-str");
    const str = state.data.ep03_str;
    const isLive = str.status === "live";

    const header = el("div", { class: "panel-header" }, [
      el("div", null, [
        el("h2", { text: "Episode 03: Toronto's Vertical Condo Hotels (Short-Term Rentals)" }),
        el("p", {
          class: "panel-lead",
          text: `${fmtInt(str.rowAudit.totalActiveRows)} active City-registered short-term rentals (${isLive ? "live-computed from CKAN CSV" : "offline verified snapshot"}). Privacy guardrail: only high-density multi-unit Condominium tower addresses appear; zero single-family homes are exposed.`,
        }),
      ]),
      el("span", {
        class: `badge ${isLive ? "badge-live" : "badge-offline"}`,
        text: isLive ? `LIVE CKAN · ${fmtShortDate(str.sourceLastModified)}` : `SNAPSHOT · ${fmtShortDate(str.sourceLastModified)}`,
      }),
    ]);

    const integrityCallout = el("div", { class: "callout is-emerald" }, [
      el("strong", { text: "Row integrity & address normalization: " }),
      `${fmtInt(str.rowAudit.uniqueRegistrationNumbers)} unique registration numbers (${fmtInt(str.rowAudit.duplicateRegistrationNumbers)} duplicates, ${fmtInt(str.rowAudit.missingWardCount)} missing wards). Canonical street-suffix normalization merged ${fmtInt(str.rowAudit.fragmentedStringsMerged)} fragmented address spellings (${fmtInt(str.rowAudit.rawUniqueAddresses)} raw -> ${fmtInt(str.rowAudit.canonicalUniqueAddresses)} canonical). SHA-256: ${str.sha256 ? str.sha256.slice(0, 12) : "-"}...`,
    ]);

    // Downtown top-3 vs Rest of city concentration
    const dv = str.downtownVsRest;
    const concCard = el("section", { class: "card" }, [
      el("div", { class: "card-head" }, [
        el("div", null, [
          el("h3", { class: "card-title", text: "Downtown Top 3 Wards vs Remaining 22 Wards" }),
          el("p", {
            class: "card-subtitle",
            text: `${dv.top3Wards.map((w) => w.wardName).join(", ")} hold ${fmtPct(dv.top3ShareOfCityPct, 1)} of all citywide STRs and ${fmtPct(dv.top3ShareOfCityCondosPct, 1)} of all Condominium STRs.`,
          }),
        ]),
      ]),
      el("div", { class: "bar-list" }, [
        el("div", { class: "bar-row" }, [
          el("div", { class: "bar-row-head" }, [
            el("span", { class: "bar-row-label", text: "All Active STRs Citywide" }),
            el("span", {
              class: "bar-row-meta",
              text: `Top 3: ${fmtInt(dv.top3Registrations)} (${fmtPct(dv.top3ShareOfCityPct, 2)}) vs Rest 22: ${fmtInt(dv.remaining22Registrations)}`,
            }),
          ]),
          el("div", { class: "split-bar" }, [
            el("div", {
              class: "split-seg",
              style: { width: `${dv.top3ShareOfCityPct}%`, background: "var(--emerald)" },
              text: `Top 3 · ${fmtPct(dv.top3ShareOfCityPct, 1)}`,
            }),
            el("div", {
              class: "split-seg",
              style: { width: `${dv.remaining22ShareOfCityPct}%`, background: "var(--border)", color: "var(--text)" },
              text: `22 Wards · ${fmtPct(dv.remaining22ShareOfCityPct, 1)}`,
            }),
          ]),
        ]),
        el("div", { class: "bar-row" }, [
          el("div", { class: "bar-row-head" }, [
            el("span", { class: "bar-row-label", text: "Condominium STRs Only" }),
            el("span", {
              class: "bar-row-meta",
              text: `Top 3: ${fmtInt(dv.top3CondoRegistrations)} (${fmtPct(dv.top3ShareOfCityCondosPct, 2)}) of ${fmtInt(str.concentration.totalCondoRegistrations)}`,
            }),
          ]),
          el("div", { class: "split-bar" }, [
            el("div", {
              class: "split-seg",
              style: { width: `${dv.top3ShareOfCityCondosPct}%`, background: "var(--accent)" },
              text: `Top 3 Downtown · ${fmtPct(dv.top3ShareOfCityCondosPct, 1)}`,
            }),
            el("div", {
              class: "split-seg",
              style: { width: `${(100 - dv.top3ShareOfCityCondosPct).toFixed(2)}%`, background: "var(--border)", color: "var(--text)" },
              text: `${fmtPct(100 - dv.top3ShareOfCityCondosPct, 1)}`,
            }),
          ]),
        ]),
      ]),
      el("div", { class: "mini-stats" }, [
        ...dv.top3Wards.map((w) =>
          el("div", { class: "mini-stat" }, [
            el("div", { class: "mini-stat-label", text: `#${w.rank} · ${w.wardName}` }),
            el("div", { class: "mini-stat-val", text: `${fmtInt(w.registrations)} (${fmtPct(w.shareOfCityPct, 1)})` }),
          ])
        ),
      ]),
      el("h4", { class: "card-title", style: { fontSize: "13.5px" }, text: "Property Type Breakdown" }),
      el(
        "div",
        { class: "bar-list" },
        str.propertyTypes.slice(0, 5).map((pt, i) =>
          el("div", { class: "bar-row" }, [
            el("div", { class: "bar-row-head" }, [
              el("span", { class: "bar-row-label", text: pt.propertyType }),
              el("span", { class: "bar-row-meta", text: `${fmtInt(pt.registrations)} (${fmtPct(pt.sharePct, 2)})` }),
            ]),
            el("div", { class: "bar-track" }, [
              el("div", {
                class: `bar-fill ${i === 0 ? "emerald" : i === 1 ? "cyan" : "accent"}`,
                style: { width: `${pt.sharePct}%` },
              }),
            ]),
          ])
        )
      ),
    ]);

    // Top 15 Condo Towers horizontal SVG bar chart
    const towers = str.top15CondoTowers;
    const tW = 668;
    const tRowH = 26;
    const tPadL = 202;
    const tPadR = 72;
    const tPadT = 22;
    const tPadB = 14;
    const tH = tPadT + towers.length * tRowH + tPadB;
    const tPlotW = tW - tPadL - tPadR;
    const maxTower = Math.max(...towers.map((t) => t.allRegistrationsAtAddress), 1) * 1.06;

    const towerSvg = svgEl("svg", {
      viewBox: `0 0 ${tW} ${tH}`,
      class: "chart-svg",
      role: "img",
      tabindex: "0",
      "aria-label": "Top 15 Toronto Condominium towers by active Short-Term Rental registrations. Use Up and Down arrow keys to inspect towers.",
    });

    for (const tick of [0, 100, 200, 300]) {
      if (tick > maxTower) continue;
      const x = tPadL + (tick / maxTower) * tPlotW;
      towerSvg.append(
        svgEl("line", { x1: x, y1: tPadT - 4, x2: x, y2: tH - tPadB, class: "svg-grid" }),
        svgEl("text", { x, y: tPadT - 8, "text-anchor": "middle", class: "svg-mono", text: String(tick) })
      );
    }

    let towerFocusIdx = 0;
    const towerBarNodes = [];
    towers.forEach((t, idx) => {
      const y = tPadT + idx * tRowH;
      const condoW = (t.condoRegistrations / maxTower) * tPlotW;
      const allW = (t.allRegistrationsAtAddress / maxTower) * tPlotW;

      towerSvg.append(
        svgEl("text", {
          x: tPadL - 8,
          y: y + 16,
          "text-anchor": "end",
          class: "svg-label-strong",
          text: `${t.rank}. ${t.address}`,
        })
      );

      // Background whole-building bar (includes Apartment-tagged units at same tower)
      const bgRect = svgEl("rect", {
        x: tPadL,
        y: y + 4,
        width: Math.max(2, allW),
        height: 17,
        rx: 3,
        fill: "var(--cyan)",
        opacity: "0.35",
      });
      const fgRect = svgEl("rect", {
        x: tPadL,
        y: y + 4,
        width: Math.max(2, condoW),
        height: 17,
        rx: 3,
        fill: "var(--emerald)",
        class: "interactive-bar",
      });
      const tipLines = [
        `Ward: ${t.wardName} (FSA ${t.postalFsa})`,
        `Condominium-tagged STRs: ${fmtInt(t.condoRegistrations)} (${fmtPct(t.pctOfCondoStrs, 2)} of city condo STRs)`,
        `Whole-building total: ${fmtInt(t.allRegistrationsAtAddress)} (${fmtInt(t.nonCondoRowsAtAddress)} non-Condo tagged)`,
      ];
      fgRect.addEventListener("mousemove", (evt) => showTooltip(evt, `#${t.rank} · ${t.address}`, tipLines));
      fgRect.addEventListener("mouseleave", hideTooltip);
      bgRect.addEventListener("mousemove", (evt) => showTooltip(evt, `#${t.rank} · ${t.address}`, tipLines));
      bgRect.addEventListener("mouseleave", hideTooltip);

      towerSvg.append(bgRect, fgRect);
      towerBarNodes.push({ node: fgRect, tower: t, tipLines });

      towerSvg.append(
        svgEl("text", {
          x: tPadL + allW + 6,
          y: y + 16,
          class: "svg-mono",
          text: `${t.condoRegistrations} (${t.allRegistrationsAtAddress})`,
        })
      );
    });

    towerSvg.addEventListener("keydown", (evt) => {
      if (evt.key !== "ArrowDown" && evt.key !== "ArrowUp") return;
      evt.preventDefault();
      if (!towerBarNodes.length) return;
      towerFocusIdx =
        evt.key === "ArrowDown"
          ? Math.min(towerBarNodes.length - 1, towerFocusIdx + 1)
          : Math.max(0, towerFocusIdx - 1);
      const item = towerBarNodes[towerFocusIdx];
      if (!item) return;
      showTooltip(item.node, `#${item.tower.rank} · ${item.tower.address}`, item.tipLines);
    });
    towerSvg.addEventListener("blur", hideTooltip);

    const towerCard = el("section", { class: "card" }, [
      el("div", { class: "card-head" }, [
        el("div", null, [
          el("h3", { class: "card-title", text: "Top 15 Condominium Towers by Active STRs" }),
          el("p", {
            class: "card-subtitle",
            text: `Solid green = Condominium-tagged rows; translucent cyan = whole-building total. Top 15 towers hold ${fmtPct(str.concentration.topN.top_15.pctOfCondoStrs, 1)} of all condo STRs.`,
          }),
        ]),
      ]),
      el("div", { class: "chart-wrap" }, towerSvg),
    ]);

    // Searchable toggleable table (Towers vs 25 Wards)
    const strTableHost = el("div");
    const strSearch = el("input", {
      type: "search",
      class: "input-field",
      placeholder: "Search tower address, ward, or FSA...",
      "aria-label": "Search short-term rental table",
      value: state.strQuery,
    });

    const viewBtns = [
      { key: "towers", label: "Top 15 Condo Towers" },
      { key: "wards", label: "All 25 Wards (incl. per 10k)" },
    ];
    const viewToggle = el(
      "div",
      { class: "seg-group", role: "group", "aria-label": "Select STR table view" },
      viewBtns.map((vb) => {
        const b = el("button", {
          type: "button",
          class: "seg-btn",
          "aria-pressed": state.strTableView === vb.key ? "true" : "false",
          text: vb.label,
        });
        b.addEventListener("click", () => {
          state.strTableView = vb.key;
          viewToggle.querySelectorAll(".seg-btn").forEach((btn, i) => {
            btn.setAttribute("aria-pressed", viewBtns[i].key === vb.key ? "true" : "false");
          });
          renderStrTable();
        });
        return b;
      })
    );

    function renderStrTable() {
      const q = state.strQuery.trim().toLowerCase();
      if (state.strTableView === "towers") {
        const rows = towers.filter(
          (t) =>
            !q ||
            t.address.toLowerCase().includes(q) ||
            t.wardName.toLowerCase().includes(q) ||
            t.postalFsa.toLowerCase().includes(q)
        );
        strTableHost.replaceChildren(
          buildTable(
            "Top 15 Toronto Condominium towers by active STRs",
            "Strictly multi-unit Condominium towers (>=10 condo rows, modal property_type = Condominium). Zero private single-family homes.",
            [
              { label: "#", num: true, key: "rank" },
              { label: "Canonical Tower Address", render: (r) => el("span", { class: "mono", style: { fontWeight: "600" }, text: r.address }) },
              { label: "Ward", key: "wardName" },
              { label: "FSA", render: (r) => el("span", { class: "mono", text: r.postalFsa }) },
              { label: "Condo STRs", num: true, render: (r) => fmtInt(r.condoRegistrations) },
              { label: "% of Condo STRs", num: true, render: (r) => fmtPct(r.pctOfCondoStrs, 2) },
              { label: "All STRs at Tower", num: true, render: (r) => fmtInt(r.allRegistrationsAtAddress) },
            ],
            rows
          )
        );
      } else {
        const rows = str.wards.filter(
          (w) => !q || w.wardName.toLowerCase().includes(q) || String(w.wardNumber) === q
        );
        strTableHost.replaceChildren(
          buildTable(
            "All 25 Toronto wards ranked by active short-term rentals",
            "All 25 official wards joined with 2021 Census private-household population for STRs per 10,000 residents.",
            [
              { label: "#", num: true, key: "rank" },
              { label: "Ward", render: (r) => `Ward ${r.wardNumber}: ${r.wardName}` },
              { label: "Active STRs", num: true, render: (r) => fmtInt(r.registrations) },
              { label: "STRs / 10k Pop", num: true, render: (r) => fmtDec(r.strsPer10k, 1) },
              { label: "% of City", num: true, render: (r) => fmtPct(r.shareOfCityPct, 2) },
              { label: "Condo STRs", num: true, render: (r) => fmtInt(r.condoRegistrations) },
              { label: "Condo % of Ward", num: true, render: (r) => fmtPct(r.condoShareOfWardPct, 1) },
            ],
            rows
          )
        );
      }
    }

    strSearch.addEventListener("input", (e) => {
      state.strQuery = e.target.value;
      renderStrTable();
    });
    renderStrTable();

    panel.replaceChildren(
      header,
      integrityCallout,
      el("div", { class: "grid-2" }, [concCard, towerCard]),
      el("section", { class: "card" }, [
        el("div", { class: "card-head" }, [
          el("div", null, [
            el("h3", { class: "card-title", text: "Searchable Tower & Ward Registry Explorer" }),
            el("p", {
              class: "card-subtitle",
              text: "Toggle between Top 15 high-density Condominium towers and all 25 wards normalized by Census population.",
            }),
          ]),
          el("div", { class: "control-bar" }, [viewToggle, strSearch]),
        ]),
        strTableHost,
      ])
    );
  }

  /* ---------- Tab 5: Ep 04: 1987 Zombie Permits ---------- */

  function renderPermitsTab() {
    const panel = document.getElementById("panel-permits");
    const p4 = state.data.ep04_permits;
    const hm = p4.headline;

    const header = el("div", { class: "panel-header" }, [
      el("div", null, [
        el("h2", { text: "Episode 04: The 1987 Zombie Permit Tower" }),
        el("p", {
          class: "panel-lead",
          text: `${fmtInt(hm.totalRowsAnalyzed)} building permit rows audited (${fmtInt(hm.activePermitsTotal)} active + ${fmtInt(hm.clearedPermitsTotal)} deduplicated cleared permits). Privacy guardrail: all private street addresses are stripped; oldest active permits list Ward and 3-character FSA only.`,
        }),
      ]),
    ]);

    // 1. Active vs Closed Age Comparison SVG bar chart
    const ages = p4.ageComparison;
    const aW = 616;
    const aRowH = 44;
    const aPadL = 226;
    const aPadR = 70;
    const aPadT = 20;
    const aH = aPadT + ages.length * aRowH + 10;
    const aPlotW = aW - aPadL - aPadR;
    const maxYrs = 25;

    const ageSvg = svgEl("svg", {
      viewBox: `0 0 ${aW} ${aH}`,
      class: "chart-svg",
      role: "img",
      "aria-label": "Median age and duration comparison between Active permits and Cleared permits by status.",
    });
    for (const tick of [0, 5, 10, 15, 20, 25]) {
      const x = aPadL + (tick / maxYrs) * aPlotW;
      ageSvg.append(
        svgEl("line", { x1: x, y1: aPadT - 4, x2: x, y2: aH - 8, class: "svg-grid" }),
        svgEl("text", { x, y: aPadT - 8, "text-anchor": "middle", class: "svg-mono", text: `${tick}y` })
      );
    }
    const ageColors = ["var(--rose)", "var(--emerald)", "var(--amber)", "var(--text-dim)"];
    ages.forEach((row, idx) => {
      const y = aPadT + idx * aRowH;
      const bw = Math.max(3, (row.medianYears / maxYrs) * aPlotW);
      ageSvg.append(
        svgEl("text", { x: aPadL - 10, y: y + 17, "text-anchor": "end", class: "svg-label-strong", text: row.group }),
        svgEl("text", { x: aPadL - 10, y: y + 31, "text-anchor": "end", class: "svg-mono", text: `${fmtInt(row.count)} permits` })
      );
      const rect = svgEl("rect", {
        x: aPadL,
        y: y + 7,
        width: bw,
        height: 20,
        rx: 4,
        fill: ageColors[idx],
        class: "interactive-bar",
      });
      rect.addEventListener("mousemove", (evt) => {
        showTooltip(evt, row.group, [
          `Median: ${fmtDec(row.medianYears, 2)} years`,
          `Mean: ${fmtDec(row.meanYears, 2)} years · p90: ${fmtDec(row.p90Years, 2)} years`,
          `Sample: ${fmtInt(row.count)} permits`,
        ]);
      });
      rect.addEventListener("mouseleave", hideTooltip);
      ageSvg.append(
        rect,
        svgEl("text", { x: aPadL + bw + 8, y: y + 21, class: "svg-mono", text: `${fmtDec(row.medianYears, 2)} yrs` })
      );
    });

    // 2. Survivorship-Bias Audit Multi-Line Chart (2015–2026)
    const cohorts = p4.survivorshipBias.cohorts;
    const sW = 580;
    const sH = 230;
    const sPadL = 44;
    const sPadR = 18;
    const sPadT = 20;
    const sPadB = 34;
    const sPlotW = sW - sPadL - sPadR;
    const sPlotH = sH - sPadT - sPadB;
    const maxWait = 52;
    const sx = (i) => sPadL + (i / (cohorts.length - 1)) * sPlotW;
    const sy = (v) => sPadT + sPlotH - (v / maxWait) * sPlotH;

    const survSvg = svgEl("svg", {
      viewBox: `0 0 ${sW} ${sH}`,
      class: "chart-svg",
      role: "img",
      tabindex: "0",
      "aria-label": "Survivorship-bias audit chart comparing Active-Only, Combined, and Cleared-Only median issuance wait days from 2015 to 2026. Use Left and Right arrow keys to step across cohorts.",
    });

    for (const tick of [0, 10, 20, 30, 40, 50]) {
      const y = sy(tick);
      survSvg.append(
        svgEl("line", { x1: sPadL, y1: y, x2: sW - sPadR, y2: y, class: "svg-grid" }),
        svgEl("text", { x: sPadL - 7, y: y + 4, "text-anchor": "end", class: "svg-mono", text: `${tick}d` })
      );
    }

    const linesDef = [
      { key: "activeOnlyWaitDays", label: "Active-Only (Biased)", color: "var(--rose)" },
      { key: "combinedWaitDays", label: "Combined Active + Cleared (True)", color: "var(--accent)" },
      { key: "clearedOnlyWaitDays", label: "Cleared-Only", color: "var(--emerald)" },
    ];
    for (const ld of linesDef) {
      const pts = cohorts.map((c, i) => `${sx(i).toFixed(1)},${sy(c[ld.key]).toFixed(1)}`).join(" ");
      survSvg.append(
        svgEl("polyline", { points: pts, fill: "none", stroke: ld.color, "stroke-width": "2.3" })
      );
    }

    const survCross = svgEl("line", {
      x1: sPadL,
      y1: sPadT,
      x2: sPadL,
      y2: sPadT + sPlotH,
      stroke: "var(--amber)",
      "stroke-width": "1.2",
      "stroke-dasharray": "3 3",
      opacity: "0",
    });
    survSvg.append(survCross);

    let survIdx = cohorts.length - 2;
    const survDots = cohorts.map((c, i) => {
      const cx = sx(i);
      if (i % 2 === 0 || i === cohorts.length - 1) {
        survSvg.append(
          svgEl("text", { x: cx, y: sH - 11, "text-anchor": "middle", class: "svg-mono", text: String(c.year) })
        );
      }
      const dot = svgEl("circle", {
        cx,
        cy: sy(c.combinedWaitDays),
        r: 4.5,
        fill: "var(--accent)",
        stroke: "var(--bg-card)",
        "stroke-width": "1.5",
        class: "interactive-bar",
      });
      const tipLines = [
        `Active-Only median wait: ${fmtDec(c.activeOnlyWaitDays, 0)} days`,
        `Combined true median wait: ${fmtDec(c.combinedWaitDays, 0)} days`,
        `Cleared-Only median wait: ${fmtDec(c.clearedOnlyWaitDays, 0)} days`,
        `Still open share: ${fmtPct(c.stillOpenPct, 1)} (${fmtInt(c.activePermits)} active)`,
      ];
      dot.addEventListener("mousemove", (evt) => {
        survCross.setAttribute("x1", cx);
        survCross.setAttribute("x2", cx);
        survCross.setAttribute("opacity", "0.9");
        showTooltip(evt, `${c.year} Application Cohort`, tipLines);
      });
      dot.addEventListener("mouseleave", () => {
        survCross.setAttribute("opacity", "0");
        hideTooltip();
      });
      survSvg.append(dot);
      return { dot, c, cx, tipLines };
    });

    survSvg.addEventListener("keydown", (evt) => {
      if (evt.key !== "ArrowLeft" && evt.key !== "ArrowRight") return;
      evt.preventDefault();
      survIdx =
        evt.key === "ArrowRight"
          ? Math.min(cohorts.length - 1, survIdx + 1)
          : Math.max(0, survIdx - 1);
      const item = survDots[survIdx];
      survCross.setAttribute("x1", item.cx);
      survCross.setAttribute("x2", item.cx);
      survCross.setAttribute("opacity", "0.9");
      showTooltip(item.dot, `${item.c.year} Application Cohort`, item.tipLines);
    });
    survSvg.addEventListener("blur", () => {
      survCross.setAttribute("opacity", "0");
      hideTooltip();
    });

    const survLegend = el("div", { class: "legend-row" }, [
      el("span", { class: "legend-item" }, [el("span", { class: "legend-swatch", style: { background: "var(--rose)" } }), "Active-Only (Biased)"]),
      el("span", { class: "legend-item" }, [el("span", { class: "legend-swatch", style: { background: "var(--accent)" } }), "Combined Active + Cleared"]),
      el("span", { class: "legend-item" }, [el("span", { class: "legend-swatch", style: { background: "var(--emerald)" } }), "Cleared-Only"]),
    ]);

    const sb2526 = p4.survivorshipBias.issued20252026;

    // 3. Pre-2020 Backlog & Deduplicated Housing Pipeline
    const hp = p4.housingPipeline;
    const backlogCard = el("section", { class: "card" }, [
      el("div", { class: "card-head" }, [
        el("div", null, [
          el("h3", { class: "card-title", text: "Pre-2020 Open Permit Backlog & Status" }),
          el("p", {
            class: "card-subtitle",
            text: `${fmtInt(hm.activePre2020Count)} active permits (${fmtPct(hm.activePre2020Pct, 2)}) predate 2020; 72.5% sit in Inspection status without final closure sign-off.`,
          }),
        ]),
      ]),
      el(
        "div",
        { class: "bar-list" },
        p4.backlog.byCohort.map((c) => {
          const isPre2020 = c.cohort.startsWith("Pre-") || c.cohort.startsWith("2000") || c.cohort.startsWith("201");
          return el("div", { class: "bar-row" }, [
            el("div", { class: "bar-row-head" }, [
              el("span", { class: "bar-row-label", text: c.cohort }),
              el("span", { class: "bar-row-meta", text: `${fmtInt(c.activePermits)} (${fmtPct(c.sharePct, 2)})` }),
            ]),
            el("div", { class: "bar-track" }, [
              el("div", {
                class: `bar-fill ${isPre2020 ? "rose" : "accent"}`,
                style: { width: `${Math.min(100, c.sharePct * 3.1)}%` },
              }),
            ]),
          ]);
        })
      ),
    ]);

    const housingCard = el("section", { class: "card" }, [
      el("div", { class: "card-head" }, [
        el("div", null, [
          el("h3", { class: "card-title", text: "Deduplicated Active Housing Pipeline" }),
          el("p", {
            class: "card-subtitle",
            text: "Project-stem deduplication strips trade/revision double-counting while preserving distinct towers on shared master-planned sites.",
          }),
        ]),
      ]),
      el("div", { class: "mini-stats" }, [
        el("div", { class: "mini-stat" }, [
          el("div", { class: "mini-stat-label", text: "Project-Stem Dedup" }),
          el("div", { class: "mini-stat-val", text: fmtInt(hp.projectStemDedupUnits) }),
        ]),
        el("div", { class: "mini-stat" }, [
          el("div", { class: "mini-stat-label", text: "Pre-2020 Unit Share" }),
          el("div", { class: "mini-stat-val", text: fmtPct(hp.pre2020UnitSharePct, 2) }),
        ]),
        el("div", { class: "mini-stat" }, [
          el("div", { class: "mini-stat-label", text: "Duplicates Removed" }),
          el("div", { class: "mini-stat-val", text: fmtInt(hp.duplicatesRemoved) }),
        ]),
        el("div", { class: "mini-stat" }, [
          el("div", { class: "mini-stat-label", text: "Closed Since 2017" }),
          el("div", { class: "mini-stat-val", text: fmtInt(hp.clearedClosedUnits) }),
        ]),
      ]),
      el("div", { class: "bar-list" }, [
        el("div", { class: "bar-row" }, [
          el("div", { class: "bar-row-head" }, [
            el("span", { class: "bar-row-label", text: "Pre-2020 Active Pipeline Units" }),
            el("span", { class: "bar-row-meta", text: `${fmtInt(hp.pre2020Units)} (${fmtPct(hp.pre2020UnitSharePct, 1)})` }),
          ]),
          el("div", { class: "bar-track" }, [
            el("div", { class: "bar-fill amber", style: { width: `${hp.pre2020UnitSharePct}%` } }),
          ]),
        ]),
        el("div", { class: "bar-row" }, [
          el("div", { class: "bar-row-head" }, [
            el("span", { class: "bar-row-label", text: "2020–2026 Active Pipeline Units" }),
            el("span", { class: "bar-row-meta", text: `${fmtInt(hp.post2020Units)} (${fmtPct(100 - hp.pre2020UnitSharePct, 1)})` }),
          ]),
          el("div", { class: "bar-track" }, [
            el("div", { class: "bar-fill emerald", style: { width: `${(100 - hp.pre2020UnitSharePct).toFixed(2)}%` } }),
          ]),
        ]),
      ]),
      el("div", { class: "callout" }, [
        el("strong", { text: "Conservative floors: " }),
        `Raw row sum = ${fmtInt(hp.rawRowSumUnits)} units; project-stem dedup = ${fmtInt(hp.projectStemDedupUnits)}; address floor = ${fmtInt(hp.addressFloorUnits)}; GEO_ID floor = ${fmtInt(hp.geoidFloorUnits)}.`,
      ]),
    ]);

    // 4. Anonymized Oldest 10 Active Permits table (Ward + FSA only, zero street addresses)
    const oldestTable = buildTable(
      "Oldest 10 active Toronto building permits (anonymized to Ward and 3-character FSA)",
      "Privacy guardrail: private residential street addresses are strictly stripped. Only permit metadata, Ward, and 3-character postal FSA appear.",
      [
        { label: "Permit #", render: (r) => el("span", { class: "mono", text: r.permitNum }) },
        { label: "Applied", num: true, key: "applicationDate" },
        { label: "Issued", num: true, key: "issuedDate" },
        { label: "Age (Yrs)", num: true, render: (r) => fmtDec(r.ageYears, 2) },
        { label: "Status", key: "status" },
        { label: "Type / Structure", render: (r) => `${r.permitType} · ${r.structureType}` },
        { label: "Ward", render: (r) => `Ward ${r.wardNumber}: ${r.wardName}` },
        { label: "Postal FSA", render: (r) => el("span", { class: "mono", text: r.postalFsa }) },
      ],
      p4.oldest10ActiveAnonymized
    );

    panel.replaceChildren(
      header,
      el("div", { class: "grid-2" }, [
        el("section", { class: "card" }, [
          el("div", { class: "card-head" }, [
            el("div", null, [
              el("h3", { class: "card-title", text: "Active Permit Age vs Cleared Permit Duration" }),
              el("p", {
                class: "card-subtitle",
                text: `Open permits carry a ${fmtDec(hm.activeMedianAgeYears, 2)}-year median age, 4.0x longer than typical Closed permits (${fmtDec(hm.clearedClosedMedianYears, 2)} yrs).`,
              }),
            ]),
          ]),
          el("div", { class: "chart-wrap" }, ageSvg),
        ]),
        el("section", { class: "card" }, [
          el("div", { class: "card-head" }, [
            el("div", null, [
              el("h3", { class: "card-title", text: "Survivorship-Bias Audit (Issuance Wait Days)" }),
              el("p", {
                class: "card-subtitle",
                text: `Active-only 2025–2026 median wait (${fmtDec(sb2526.activeOnlyMedianDays, 0)}d) overstates true combined wait (${fmtDec(sb2526.combinedMedianDays, 0)}d) by +${fmtPct(sb2526.medianBiasPct, 1)} (p90 overstated by +${fmtPct(sb2526.p90BiasPct, 1)}).`,
              }),
            ]),
          ]),
          el("div", { class: "chart-wrap" }, survSvg),
          survLegend,
        ]),
      ]),
      el("div", { class: "grid-2" }, [backlogCard, housingCard]),
      el("section", { class: "card" }, [
        el("div", { class: "card-head" }, [
          el("div", null, [
            el("h3", { class: "card-title", text: "Oldest 10 Active Building Permits (Anonymized: Ward & FSA Only)" }),
            el("p", {
              class: "card-subtitle",
              text: "Zero street addresses published. The oldest active file dates to April 1987 in Ward 16 (Don Valley East), FSA M3A.",
            }),
          ]),
        ]),
        oldestTable,
      ])
    );
  }

  /* ---------- Accessible Keyboard-Navigable Tabs ---------- */

  const TAB_IDS = ["catalog", "ep01", "ttc", "str", "permits"];

  function activateTab(tabKey, focusButton = false) {
    if (!TAB_IDS.includes(tabKey)) return;
    state.activeTab = tabKey;

    const buttons = document.querySelectorAll('.tablist [role="tab"]');
    buttons.forEach((btn) => {
      const selected = btn.dataset.tab === tabKey;
      btn.setAttribute("aria-selected", selected ? "true" : "false");
      btn.setAttribute("tabindex", selected ? "0" : "-1");
      if (selected && focusButton) btn.focus();
    });

    TAB_IDS.forEach((key) => {
      const panel = document.getElementById(`panel-${key}`);
      if (panel) panel.hidden = key !== tabKey;
    });

    hideTooltip();
    if (window.location.hash !== `#${tabKey}`) {
      window.history.replaceState(null, "", `#${tabKey}`);
    }
  }

  function initTabs() {
    const buttons = Array.from(document.querySelectorAll('.tablist [role="tab"]'));
    buttons.forEach((btn, idx) => {
      btn.addEventListener("click", () => activateTab(btn.dataset.tab, false));
      btn.addEventListener("keydown", (evt) => {
        let next = null;
        if (evt.key === "ArrowRight") next = (idx + 1) % buttons.length;
        if (evt.key === "ArrowLeft") next = (idx + buttons.length - 1) % buttons.length;
        if (evt.key === "Home") next = 0;
        if (evt.key === "End") next = buttons.length - 1;
        if (next !== null) {
          evt.preventDefault();
          activateTab(buttons[next].dataset.tab, true);
        }
      });
    });

    const initialHash = window.location.hash.replace(/^#/, "");
    if (TAB_IDS.includes(initialHash)) {
      activateTab(initialHash, false);
    }
  }

  /* ---------- Bootstrap ---------- */

  async function boot() {
    initTheme();
    initTabs();

    const errorBanner = document.getElementById("error-banner");
    try {
      const resp = await fetch("data/toronto-lab.json", { cache: "no-cache" });
      if (!resp.ok) {
        throw new Error(`HTTP ${resp.status} while loading data/toronto-lab.json`);
      }
      state.data = await resp.json();
      if (errorBanner) errorBanner.hidden = true;

      renderHeaderAndKpis(state.data);
      renderCatalogTab();
      renderEp01Tab();
      renderTtcTab();
      renderStrTab();
      renderPermitsTab();
    } catch (err) {
      if (errorBanner) {
        errorBanner.textContent = `Unable to load Toronto Open Data Lab payload (data/toronto-lab.json): ${err.message}. Serve docs/ over HTTP or run scripts/refresh_lab_dashboard.py.`;
        errorBanner.hidden = false;
      }
      const badge = document.getElementById("mode-badge");
      if (badge) {
        badge.textContent = "Load Error";
        badge.classList.add("is-offline");
      }
    }
  }

  document.addEventListener("DOMContentLoaded", boot);
})();
