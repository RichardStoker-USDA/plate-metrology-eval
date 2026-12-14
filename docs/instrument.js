(() => {
  "use strict";

  const NS = "http://www.w3.org/2000/svg";
  const el = (id) => document.getElementById(id);
  const svgEl = (tag, attrs, text) => {
    const node = document.createElementNS(NS, tag);
    for (const [k, v] of Object.entries(attrs || {})) {
      node.setAttribute(k, String(v));
    }
    if (text !== undefined) node.textContent = text;
    return node;
  };

  function setupTheme() {
    const btn = el("theme");
    if (!btn) return;
    const root = document.documentElement;
    const apply = (mode) => {
      if (mode === "dark") {
        root.dataset.theme = "dark";
        btn.setAttribute("aria-label", "Use light theme");
        btn.setAttribute("title", "Use light theme");
      } else {
        delete root.dataset.theme;
        btn.setAttribute("aria-label", "Use dark theme");
        btn.setAttribute("title", "Use dark theme");
      }
    };
    let saved = null;
    try {
      saved = localStorage.getItem("pme-theme");
    } catch {
      saved = null;
    }
    const initial =
      saved || (window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light");
    apply(initial);
    btn.addEventListener("click", () => {
      const next = root.dataset.theme === "dark" ? "light" : "dark";
      apply(next);
      try {
        localStorage.setItem("pme-theme", next);
      } catch {
        // Storage unavailable; session state still updates.
      }
    });
  }

  function renderChart(targetId, config) {
    const svg = el(targetId);
    if (!svg) return;
    while (svg.firstChild) svg.removeChild(svg.firstChild);

    const W = 460;
    const H = 220;
    const pad = { l: 48, r: 22, t: 16, b: 36 };
    const pw = W - pad.l - pad.r;
    const ph = H - pad.t - pad.b;

    const sx = (x) => pad.l + ((x - config.xMin) / (config.xMax - config.xMin)) * pw;
    const sy = (y) => pad.t + ph - ((y - config.yMin) / (config.yMax - config.yMin)) * ph;

    for (const yv of config.yTicks) {
      const y = sy(yv);
      svg.appendChild(svgEl("line", { x1: pad.l, y1: y, x2: W - pad.r, y2: y, class: "grid-line" }));
      svg.appendChild(
        svgEl("text", { x: pad.l - 8, y: y + 3.5, "text-anchor": "end", class: "tick-label" }, String(yv)),
      );
    }
    for (const xv of config.xTicks) {
      const x = sx(xv);
      svg.appendChild(svgEl("line", { x1: x, y1: pad.t + ph, x2: x, y2: pad.t + ph + 4, class: "axis-line" }));
      svg.appendChild(
        svgEl("text", { x, y: pad.t + ph + 16, "text-anchor": "middle", class: "tick-label" }, String(xv)),
      );
    }

    svg.appendChild(svgEl("line", { x1: pad.l, y1: pad.t, x2: pad.l, y2: pad.t + ph, class: "axis-line" }));
    svg.appendChild(svgEl("line", { x1: pad.l, y1: pad.t + ph, x2: W - pad.r, y2: pad.t + ph, class: "axis-line" }));
    svg.appendChild(
      svgEl("text", { x: pad.l + pw / 2, y: H - 4, "text-anchor": "middle", class: "tick-label" }, config.xLabel),
    );
    svg.appendChild(
      svgEl(
        "text",
        {
          x: 13,
          y: pad.t + ph / 2,
          "text-anchor": "middle",
          transform: `rotate(-90 13 ${pad.t + ph / 2})`,
          class: "tick-label",
        },
        config.yLabel,
      ),
    );

    for (const line of config.series) {
      const d = line.points
        .map(([x, y], i) => `${i === 0 ? "M" : "L"}${sx(x).toFixed(1)},${sy(y).toFixed(1)}`)
        .join(" ");
      svg.appendChild(svgEl("path", { d, class: line.cls }));
      const [lx, ly] = line.labelAt;
      svg.appendChild(
        svgEl(
          "text",
          {
            x: sx(lx) + (line.dx || 0),
            y: sy(ly) + (line.dy || 0),
            "text-anchor": line.anchor || "end",
            class: "curve-label",
          },
          line.label,
        ),
      );
    }
  }

  function renderWorkedTable(worked) {
    const tbody = el("worked-rows");
    if (!tbody || !worked) return;
    const fmtCi = (ci) =>
      ci && ci[0] !== null && ci[1] !== null ? `[${ci[0].toFixed(2)}, ${ci[1].toFixed(2)}]` : "n/a";
    const fmtBias = (v) => `${v >= 0 ? "+" : ""}${v.toFixed(2)}`;
    const rows = [
      {
        name: "Accepted only",
        n: `${worked.accepted_n} / ${worked.attempts} (${(worked.coverage * 100).toFixed(1)}%)`,
        m: worked.accepted_only,
      },
      {
        name: "All attempts (with fallback)",
        n: `${worked.attempts} / ${worked.attempts} (100.0%)`,
        m: worked.all_attempts,
      },
    ];
    while (tbody.firstChild) tbody.removeChild(tbody.firstChild);
    for (const row of rows) {
      const tr = document.createElement("tr");
      const th = document.createElement("th");
      th.scope = "row";
      th.textContent = row.name;
      tr.appendChild(th);
      const cells = [
        ["Attempts (n)", row.n],
        ["MAE (g)", row.m.mae_g.toFixed(2)],
        ["95% Cluster CI (g)", fmtCi(row.m.mae_g_ci)],
        ["Bias (g)", fmtBias(row.m.bias_g)],
        ["MAE (kcal)", row.m.mae_kcal.toFixed(2)],
      ];
      for (const [label, val] of cells) {
        const td = document.createElement("td");
        td.dataset.label = label;
        td.textContent = val;
        tr.appendChild(td);
      }
      tbody.appendChild(tr);
    }
  }

  async function init() {
    setupTheme();
    try {
      const res = await fetch("series.json", { cache: "no-cache" });
      if (!res.ok) return;
      const data = await res.json();
      renderWorkedTable(data.worked_example);

      renderChart("fig-transfer", {
        xMin: 0,
        xMax: 55,
        yMin: 0,
        yMax: 160,
        xTicks: [0, 15, 30, 45, 55],
        yTicks: [0, 40, 80, 120, 160],
        xLabel: "Camera tilt from vertical (deg)",
        yLabel: "MAE (g)",
        series: [
          {
            label: "Uncorrected ray",
            cls: "curve-primary",
            points: data.transfer.map(([t, hand]) => [t, hand]),
            labelAt: [52, 138],
            anchor: "end",
            dy: -8,
          },
          {
            label: "cos(theta) corrected (4.0 g)",
            cls: "curve-secondary",
            points: data.transfer.map(([t, , corr]) => [t, corr]),
            labelAt: [53, 4],
            anchor: "end",
            dy: -8,
          },
        ],
      });

      renderChart("fig-lids", {
        xMin: 20,
        xMax: 300,
        yMin: 0,
        yMax: 30,
        xTicks: [20, 60, 120, 180, 240, 300],
        yTicks: [0, 10, 20, 30],
        xLabel: "Independent opaque trials (n)",
        yLabel: "95% upper bound (%)",
        series: [
          {
            label: "k = 2",
            cls: "curve-accent",
            points: data.lids["2"].map(([n, up]) => [n, up]),
            labelAt: [60, 10.2],
            anchor: "start",
            dx: 6,
            dy: -6,
          },
          {
            label: "k = 1",
            cls: "curve-secondary",
            points: data.lids["1"].map(([n, up]) => [n, up]),
            labelAt: [120, 4.0],
            anchor: "start",
            dx: 4,
            dy: -8,
          },
          {
            label: "k = 0 false accepts",
            cls: "curve-primary",
            points: data.lids["0"].map(([n, up]) => [n, up]),
            labelAt: [295, 1.0],
            anchor: "end",
            dy: -7,
          },
        ],
      });

      renderChart("fig-intervals", {
        xMin: 20,
        xMax: 110,
        yMin: 40,
        yMax: 100,
        xTicks: [20, 40, 60, 80, 100],
        yTicks: [40, 60, 80, 100],
        xLabel: "Mean conformal interval width (g)",
        yLabel: "Test coverage (%)",
        series: [
          {
            label: "Plate (in-distribution)",
            cls: "curve-primary",
            points: data.intervals.Plate.map(([w, cov]) => [w, cov]),
            labelAt: [46, 93],
            anchor: "start",
            dx: 4,
            dy: -6,
          },
          {
            label: "Bowl (+6 g shift)",
            cls: "curve-secondary",
            points: data.intervals.Bowl.map(([w, cov]) => [w, cov]),
            labelAt: [96, 80],
            anchor: "end",
            dy: 14,
          },
        ],
      });

      renderChart("fig-capture", {
        xMin: 0,
        xMax: 120,
        yMin: 0,
        yMax: 60,
        xTicks: [0, 30, 60, 90, 120],
        yTicks: [0, 20, 40, 60],
        xLabel: "Prespecified fallback error (g)",
        yLabel: "All-attempt MAE (g)",
        series: [
          {
            label: "Photo (60% accepted)",
            cls: "curve-primary",
            points: data.capture.Photo.rows.map(([pen, allMae]) => [pen, allMae]),
            labelAt: [118, 54],
            anchor: "end",
            dy: -6,
          },
          {
            label: "Two views (85%)",
            cls: "curve-secondary",
            points: data.capture["Two views"].rows.map(([pen, allMae]) => [pen, allMae]),
            labelAt: [118, 30],
            anchor: "end",
            dy: -6,
          },
          {
            label: "Sweep (95%)",
            cls: "curve-accent",
            points: data.capture.Sweep.rows.map(([pen, allMae]) => [pen, allMae]),
            labelAt: [118, 15],
            anchor: "end",
            dy: 12,
          },
        ],
      });
    } catch {
      // Static HTML fallback remains intact.
    }
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    void init();
  }
})();
