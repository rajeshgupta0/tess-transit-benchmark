(function () {
  "use strict";

  const D = window.VIZ_DATA;
  const COLORS = {
    BLS: "var(--c-bls)",
    TLS: "var(--c-tls)",
    "ML-A v2": "var(--c-mla)",
    "ML-A": "var(--c-mla)",
    "ML-B1": "var(--c-mlb1)",
    "ML-B0": "var(--c-mlb0)",
    REF: "var(--c-ref)",
    MUTED: "var(--c-muted)",
  };
  const HEX_COLORS = {
    BLS: "#0072B2",
    TLS: "#D55E00",
    "ML-A v2": "#CC79A7",
    "ML-A": "#CC79A7",
    "ML-B1": "#009E73",
    "ML-B0": "#6D28D9",
    REF: "#009E73",
    MUTED: "#64748b",
  };
  const DASH = { BLS: "", TLS: "6,3", "ML-A v2": "2,3", "ML-A": "2,3", "ML-B1": "4,2", "ML-B0": "1,2" };

  let currentIdx = 0;
  let overviewMode = false;
  const state = {
    v2Rule: "ALL",
    v5Stratum: "ALL",
    v7Outcome: "Raw Strict Top-1",
    v12Category: "ALL",
    v13Mode: "FAR_0.05",
    v14Far: "0.05",
  };

  function esc(s) {
    return String(s ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function num(v, d = 2) {
    const x = Number(v);
    return Number.isFinite(x) ? x.toFixed(d) : "NA";
  }

  function shaFooter(files) {
    const sh = D.metadata.source_short_hashes || {};
    return files
      .map((f) => `${f} (sha256:${sh[f] || "untracked"})`)
      .join(" | ");
  }

  function badgeClass(kind) {
    if (kind === "CONFIRMATORY") return "badge badge-confirmatory";
    if (kind === "EXPLORATORY") return "badge badge-exploratory";
    return "badge badge-post-hoc";
  }

  function drawMarker(det, cx, cy, r = 5, fill = "currentColor") {
    if (det === "TLS") {
      return `<rect x="${cx - r}" y="${cy - r}" width="${r * 2}" height="${r * 2}" fill="${fill}" stroke="#fff" stroke-width="1"/>`;
    }
    if (det === "ML-A v2" || det === "ML-A") {
      const h = r * 1.25;
      return `<polygon points="${cx},${cy - h} ${cx - h},${cy + h * 0.85} ${cx + h},${cy + h * 0.85}" fill="${fill}" stroke="#fff" stroke-width="1"/>`;
    }
    if (det === "ML-B1") {
      const h = r * 1.25;
      return `<polygon points="${cx},${cy - h} ${cx + h},${cy} ${cx},${cy + h} ${cx - h},${cy}" fill="${fill}" stroke="#fff" stroke-width="1"/>`;
    }
    if (det === "ML-B0") {
      const h = r * 1.25;
      return `<polygon points="${cx - h},${cy - h * 0.85} ${cx + h},${cy - h * 0.85} ${cx},${cy + h}" fill="${fill}" stroke="#fff" stroke-width="1"/>`;
    }
    if (det === "REF") {
      const h = r * 1.25;
      return `<polygon points="${cx},${cy - h} ${cx + h},${cy} ${cx},${cy + h} ${cx - h},${cy}" fill="${fill}" stroke="#fff" stroke-width="1"/>`;
    }
    return `<circle cx="${cx}" cy="${cy}" r="${r}" fill="${fill}" stroke="#fff" stroke-width="1"/>`;
  }

  function legendSvg(items, x0, y0) {
    let x = x0;
    let out = `<g class="svg-legend" font-size="12" fill="var(--text)">`;
    for (const label of items) {
      const c = COLORS[label] || "var(--axis)";
      const dash = DASH[label] ? ` stroke-dasharray="${DASH[label]}"` : "";
      out += `<line x1="${x}" y1="${y0}" x2="${x + 22}" y2="${y0}" stroke="${c}" stroke-width="2.5"${dash}/>`;
      out += drawMarker(label, x + 11, y0, 4.5, c);
      out += `<text x="${x + 28}" y="${y0 + 4}" font-weight="600">${esc(label)}</text>`;
      x += label.length * 8 + 54;
    }
    out += `</g>`;
    return out;
  }

  function svgFrame(w, h, inner) {
    return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${w} ${h}" role="img">${inner}</svg>`;
  }

  function getCore(id) {
    return D.core_results.find((r) => r.id === id) || {};
  }

  // =========================================================================
  // VIEWS V1 - V12
  // =========================================================================
  const VIEWS = [
    {
      id: "V1",
      short: "V1 Confirmatory Recall",
      title: "V1: Primary Confirmatory Recall (Nominal FAR <= 0.05) vs Raw Top-1 (N=478)",
      badge: "CONFIRMATORY",
      sources: [
        "reports/paper_inputs/tables_v2/core_results_v2l.csv",
        "reports/r4_evaluation/r4_detector_comparison.csv",
      ],
      caption: () => {
        const b = getCore("NOM_REC_BLS"), t = getCore("NOM_REC_TLS"), m = getCore("NOM_REC_MLA");
        const h1 = D.r4_detector_comparison.find((r) => r.hyp_id === "F-H1");
        const h2 = D.r4_detector_comparison.find((r) => r.hyp_id === "F-H2");
        return `On R4 accepted injections (N=${D.r4_cohort_summary.accepted_injections}, M=${D.r4_cohort_summary.unique_hosts} host stars), nominal FAR<=0.05 strict Top-1 recall is BLS ${b.value}, TLS ${t.value}, and ML-A v2 ${m.value}. Primary hypothesis tests F-H1 (t=${num(h1.t_stat)}, 95% CI [${num(h1.boot_ci_lo * 100)}%, ${num(h1.boot_ci_hi * 100)}%]) and F-H2 (t=${num(h2.t_stat)}, 95% CI [${num(h2.boot_ci_lo * 100)}%, ${num(h2.boot_ci_hi * 100)}%]) do not reject the weak null.`;
      },
      render: () => {
        const w = 960, h = 400, pad = { l: 80, r: 40, t: 54, b: 68 };
        const pw = w - pad.l - pad.r, ph = h - pad.t - pad.b;
        const cats = [
          { group: "Nominal Gated (FAR <= 0.05)", det: "BLS", k: 173, pct: 36.19, lo: 31.93, hi: 40.67, tau: "6.3002" },
          { group: "Nominal Gated (FAR <= 0.05)", det: "TLS", k: 188, pct: 39.33, lo: 34.94, hi: 43.88, tau: "8.0633" },
          { group: "Nominal Gated (FAR <= 0.05)", det: "ML-A v2", k: 0, pct: 0.0, lo: 0.0, hi: 0.0, tau: "0.7551" },
          { group: "Raw Ungated Top-1", det: "BLS", k: 261, pct: 54.60, lo: 49.89, hi: 59.00, tau: "none" },
          { group: "Raw Ungated Top-1", det: "TLS", k: 232, pct: 48.54, lo: 44.21, hi: 53.03, tau: "none" },
          { group: "Raw Ungated Top-1", det: "ML-A v2", k: 191, pct: 39.96, lo: 35.83, hi: 44.12, tau: "none" },
        ];
        const yMax = 68;
        let s = legendSvg(["BLS", "TLS", "ML-A v2"], pad.l, 22);
        for (let yv = 0; yv <= 60; yv += 15) {
          const yy = pad.t + ph - (yv / yMax) * ph;
          s += `<line x1="${pad.l}" y1="${yy}" x2="${w - pad.r}" y2="${yy}" stroke="var(--grid)"/>`;
          s += `<text x="${pad.l - 10}" y="${yy + 4}" text-anchor="end" font-size="11" fill="var(--axis)">${yv}%</text>`;
        }
        s += `<line x1="${pad.l}" y1="${pad.t}" x2="${pad.l}" y2="${pad.t + ph}" stroke="var(--axis)"/>`;
        s += `<line x1="${pad.l}" y1="${pad.t + ph}" x2="${w - pad.r}" y2="${pad.t + ph}" stroke="var(--axis)"/>`;
        s += `<text x="22" y="${pad.t + ph / 2}" transform="rotate(-90 22 ${pad.t + ph / 2})" text-anchor="middle" font-size="12" font-weight="600" fill="var(--text)">Strict Top-1 Recovery (%)</text>`;
        const groupCenters = [pad.l + pw * 0.25, pad.l + pw * 0.75];
        s += `<text x="${groupCenters[0]}" y="${h - 22}" text-anchor="middle" font-size="12" font-weight="700" fill="var(--text)">Nominal Frozen Threshold (FAR <= 0.05) — Confirmatory</text>`;
        s += `<text x="${groupCenters[1]}" y="${h - 22}" text-anchor="middle" font-size="12" font-weight="700" fill="var(--text)">Ungated Raw Top-1 Period Match — Exploratory</text>`;
        const bw = 66, offsets = [-82, 0, 82];
        cats.forEach((c, i) => {
          const gi = i < 3 ? 0 : 1;
          const cx = groupCenters[gi] + offsets[i % 3];
          const bh = (c.pct / yMax) * ph;
          const by = pad.t + ph - bh;
          const yLo = pad.t + ph - (c.lo / yMax) * ph;
          const yHi = pad.t + ph - (c.hi / yMax) * ph;
          const tip = `${c.group} | ${c.det}: ${c.k}/478 (${c.pct.toFixed(2)}%), CI [${c.lo.toFixed(2)}%, ${c.hi.toFixed(2)}%], tau=${c.tau}`;
          s += `<g class="hover-target" data-tip="${esc(tip)}">`;
          s += `<rect x="${cx - bw / 2}" y="${by}" width="${bw}" height="${Math.max(bh, 2)}" fill="${COLORS[c.det]}" opacity="0.88" rx="3"/>`;
          if (c.hi > c.lo) {
            s += `<line x1="${cx}" y1="${yLo}" x2="${cx}" y2="${yHi}" stroke="var(--text)" stroke-width="2"/>`;
            s += `<line x1="${cx - 6}" y1="${yLo}" x2="${cx + 6}" y2="${yLo}" stroke="var(--text)" stroke-width="2"/>`;
            s += `<line x1="${cx - 6}" y1="${yHi}" x2="${cx + 6}" y2="${yHi}" stroke="var(--text)" stroke-width="2"/>`;
          }
          const topMarkY = c.pct > 0 ? by + 14 : by - 10;
          s += drawMarker(c.det, cx, topMarkY, 4.5, COLORS[c.det]);
          const labelY = Math.max((c.hi > c.lo ? yHi : topMarkY) - 10, pad.t + 12);
          s += `<text x="${cx}" y="${labelY}" text-anchor="middle" font-size="11" font-weight="700" fill="var(--text)">${c.pct.toFixed(2)}% (${c.k})</text>`;
          s += `</g>`;
        });

        const hypRows = D.r4_detector_comparison
          .map(
            (r) => `<tr>
              <td><strong>${esc(r.hyp_id)}</strong></td>
              <td>${esc(r.family)}</td>
              <td>${esc(r.operating_point)}</td>
              <td>${esc(r.k_a)}/478 vs ${esc(r.k_b)}/478</td>
              <td>${num(Number(r.delta_hat) * 100)} pp</td>
              <td>[${num(Number(r.boot_ci_lo) * 100)}%, ${num(Number(r.boot_ci_hi) * 100)}%]</td>
              <td>${num(r.t_stat, 2)} (p_sup=${Number(r.p_t_sup).toExponential(2)})</td>
              <td>${Number(r.mcnemar_p).toExponential(2)}</td>
              <td>${esc(r.superiority_declared)}</td>
            </tr>`
          )
          .join("");
        return `
          <div class="svg-wrap">${svgFrame(w, h, s)}</div>
          <div class="table-wrap"><table class="data-table">
            <thead><tr><th>Hyp ID</th><th>Family</th><th>Operating Point</th><th>Counts</th><th>Delta</th><th>Host Boot 95% CI</th><th>Cluster t</th><th>McNemar p</th><th>Superiority Declared</th></tr></thead>
            <tbody>${hypRows}</tbody>
          </table></div>`;
      },
    },
    {
      id: "V2",
      short: "V2 Matched FAR",
      title: "V2: B2-Calibrated Matched-FAR Recovery & Quantile Rule Sensitivity",
      badge: "POST HOC",
      sources: [
        "reports/paper_inputs/tables_v2/matched_far_quantile_dependence_v2l.csv",
        "reports/paper_inputs/tables_v2/matched_far_paired_quantile_v2l.csv",
      ],
      caption: () => {
        const r5 = D.matched_far_quantile.filter((r) => r.quantile_rule === "protocol_round" && Number(r.target_far) === 0.05);
        const byD = Object.fromEntries(r5.map((r) => [r.detector, r]));
        return `At B2-calibrated 5% FAR (protocol_round, N=539 cal controls, k_fa=27 -> 5.01% cal FAR), R4 strict recovery is BLS ${byD.BLS.r4_k_hits}/478 (${num(byD.BLS.r4_tpr_pct)}%), TLS ${byD.TLS.r4_k_hits}/478 (${num(byD.TLS.r4_tpr_pct)}%), and ML-A v2 ${byD["ML-A v2"].r4_k_hits}/478 (${num(byD["ML-A v2"].r4_tpr_pct)}%). Achieved FAR on 500 untouched B2 eval controls: BLS ${num(byD.BLS.eval_far_pct)}%, TLS ${num(byD.TLS.eval_far_pct)}%, ML-A v2 ${num(byD["ML-A v2"].eval_far_pct)}%.`;
      },
      controls: () => `
        <div class="view-controls">
          <label for="sel-v2-rule">Quantile Rule:</label>
          <select id="sel-v2-rule">
            <option value="ALL" ${state.v2Rule === "ALL" ? "selected" : ""}>Compare protocol_round vs v2h_floor</option>
            <option value="protocol_round" ${state.v2Rule === "protocol_round" ? "selected" : ""}>protocol_round only (k=round(N*FAR))</option>
            <option value="v2h_floor" ${state.v2Rule === "v2h_floor" ? "selected" : ""}>v2h_floor only (k=floor(N*FAR))</option>
          </select>
        </div>`,
      bindControls: (rerender) => {
        const el = document.getElementById("sel-v2-rule");
        if (el) el.onchange = (e) => { state.v2Rule = e.target.value; rerender(); };
      },
      render: () => {
        const ruleToPlot = state.v2Rule === "v2h_floor" ? "v2h_floor" : "protocol_round";
        const rowsPlot = D.matched_far_quantile.filter((r) => r.quantile_rule === ruleToPlot);
        const fars = [0.01, 0.025, 0.05, 0.10];
        const w = 960, h = 380, pad = { l: 80, r: 30, t: 45, b: 60 };
        const pw = w - pad.l - pad.r, ph = h - pad.t - pad.b;
        let s = legendSvg(["BLS", "TLS", "ML-A v2"], pad.l, 20);
        s += `<text x="${w - pad.r}" y="22" text-anchor="end" font-size="11" fill="var(--text-muted)">Plotted rule: ${esc(ruleToPlot)}</text>`;
        for (let yv = 0; yv <= 50; yv += 10) {
          const yy = pad.t + ph - (yv / 55) * ph;
          s += `<line x1="${pad.l}" y1="${yy}" x2="${w - pad.r}" y2="${yy}" stroke="var(--grid)"/>`;
          s += `<text x="${pad.l - 8}" y="${yy + 4}" text-anchor="end" font-size="11" fill="var(--axis)">${yv}%</text>`;
        }
        s += `<line x1="${pad.l}" y1="${pad.t}" x2="${pad.l}" y2="${pad.t + ph}" stroke="var(--axis)"/>`;
        s += `<line x1="${pad.l}" y1="${pad.t + ph}" x2="${w - pad.r}" y2="${pad.t + ph}" stroke="var(--axis)"/>`;
        s += `<text x="22" y="${pad.t + ph / 2}" transform="rotate(-90 22 ${pad.t + ph / 2})" text-anchor="middle" font-size="12" font-weight="600" fill="var(--text)">R4 Strict Top-1 Recovery (%)</text>`;
        s += `<text x="${pad.l + pw / 2}" y="${h - 14}" text-anchor="middle" font-size="12" font-weight="600" fill="var(--text)">Target Calibration FAR on B2 Controls (N=539)</text>`;

        fars.forEach((f, fi) => {
          const gx = pad.l + ((fi + 0.5) / fars.length) * pw;
          s += `<text x="${gx}" y="${pad.t + ph + 20}" text-anchor="middle" font-size="12" font-weight="700" fill="var(--text)">${(f * 100).toFixed(1)}%</text>`;
          ["BLS", "TLS", "ML-A v2"].forEach((det, di) => {
            const row = rowsPlot.find((r) => Number(r.target_far) === f && r.detector === det);
            if (!row) return;
            const tpr = Number(row.r4_tpr_pct);
            const lo = Number(row.r4_tpr_ci_lo_pct);
            const hi = Number(row.r4_tpr_ci_hi_pct);
            const cx = gx + (di - 1) * 44;
            const bw = 36;
            const bh = (tpr / 55) * ph;
            const by = pad.t + ph - bh;
            const yLo = pad.t + ph - (lo / 55) * ph;
            const yHi = pad.t + ph - (hi / 55) * ph;
            const tip = `${det} @ ${(f * 100).toFixed(1)}% (${ruleToPlot}): ${row.r4_k_hits}/478 (${tpr.toFixed(2)}%), CI [${lo.toFixed(2)}%, ${hi.toFixed(2)}%], tau=${num(row.threshold_tau, 4)}, B2 eval FAR=${num(row.eval_far_pct, 2)}%`;
            s += `<g class="hover-target" data-tip="${esc(tip)}">`;
            s += `<rect x="${cx - bw / 2}" y="${by}" width="${bw}" height="${Math.max(bh, 2)}" fill="${COLORS[det]}" opacity="0.88" rx="3"/>`;
            s += `<line x1="${cx}" y1="${yLo}" x2="${cx}" y2="${yHi}" stroke="var(--text)" stroke-width="1.6"/>`;
            s += drawMarker(det, cx, Math.max(by - 8, pad.t + 6), 3.8, COLORS[det]);
            s += `<text x="${cx}" y="${Math.max(yHi - 5, pad.t + 12)}" text-anchor="middle" font-size="10" font-weight="700" fill="var(--text)">${tpr.toFixed(1)}%</text>`;
            s += `</g>`;
          });
        });

        const tableRows = D.matched_far_quantile
          .filter((r) => state.v2Rule === "ALL" || r.quantile_rule === state.v2Rule)
          .map(
            (r) => `<tr>
              <td>${esc(r.quantile_rule)}</td>
              <td>${(Number(r.target_far) * 100).toFixed(1)}%</td>
              <td><strong>${esc(r.detector)}</strong></td>
              <td>${num(r.threshold_tau, 4)}</td>
              <td>${esc(r.cal_k_fa)}/${esc(r.cal_n)} (${num(r.cal_far_pct)}%)</td>
              <td>${esc(r.eval_k_fa)}/${esc(r.eval_n)} (${num(r.eval_far_pct)}%)</td>
              <td>${esc(r.r4_k_hits)}/${esc(r.r4_n_accepted)} (${num(r.r4_tpr_pct)}%)</td>
              <td>[${num(r.r4_tpr_ci_lo_pct)}%, ${num(r.r4_tpr_ci_hi_pct)}%]</td>
            </tr>`
          )
          .join("");
        return `
          <div class="svg-wrap">${svgFrame(w, h, s)}</div>
          <div class="table-wrap"><table class="data-table">
            <thead><tr><th>Rule</th><th>Target FAR</th><th>Detector</th><th>Tau</th><th>B2 Cal FAR</th><th>B2 Eval FAR</th><th>R4 Recovery</th><th>Host Boot CI</th></tr></thead>
            <tbody>${tableRows}</tbody>
          </table></div>`;
      },
    },
    {
      id: "V3",
      short: "V3 Sensitivity Curve",
      title: "V3: Sensitivity vs Empirical FAR Curve (0.5% - 20.0% FAR) & Partial AUC",
      badge: "POST HOC",
      sources: ["reports/paper_inputs/tables_v2/sensitivity_curve_v2h.csv"],
      caption: () => {
        const aucs = {};
        D.sensitivity_curve.forEach((r) => {
          aucs[r.detector] = r;
        });
        return `Across 20 target FAR levels from 0.5% to 20.0% calibrated on 539 B2 controls, partial AUC (0-20% FAR) is BLS ${num(aucs.BLS.partial_auc_0_20, 6)} (CI [${num(aucs.BLS.partial_auc_ci_low, 4)}, ${num(aucs.BLS.partial_auc_ci_high, 4)}]), TLS ${num(aucs.TLS.partial_auc_0_20, 6)} (CI [${num(aucs.TLS.partial_auc_ci_low, 4)}, ${num(aucs.TLS.partial_auc_ci_high, 4)}]), and ML-A v2 ${num(aucs["ML-A v2"].partial_auc_0_20, 6)} (CI [${num(aucs["ML-A v2"].partial_auc_ci_low, 4)}, ${num(aucs["ML-A v2"].partial_auc_ci_high, 4)}]).`;
      },
      render: () => {
        const w = 960, h = 420, pad = { l: 80, r: 40, t: 45, b: 64 };
        const pw = w - pad.l - pad.r, ph = h - pad.t - pad.b;
        const dets = ["BLS", "TLS", "ML-A v2"];
        let s = legendSvg(dets, pad.l, 20);
        for (let xv = 0; xv <= 20; xv += 5) {
          const xx = pad.l + (xv / 21) * pw;
          s += `<line x1="${xx}" y1="${pad.t}" x2="${xx}" y2="${pad.t + ph}" stroke="var(--grid)"/>`;
          s += `<text x="${xx}" y="${pad.t + ph + 18}" text-anchor="middle" font-size="11" fill="var(--axis)">${xv}%</text>`;
        }
        for (let yv = 0; yv <= 60; yv += 15) {
          const yy = pad.t + ph - (yv / 60) * ph;
          s += `<line x1="${pad.l}" y1="${yy}" x2="${w - pad.r}" y2="${yy}" stroke="var(--grid)"/>`;
          s += `<text x="${pad.l - 8}" y="${yy + 4}" text-anchor="end" font-size="11" fill="var(--axis)">${yv}%</text>`;
        }
        s += `<line x1="${pad.l}" y1="${pad.t}" x2="${pad.l}" y2="${pad.t + ph}" stroke="var(--axis)"/>`;
        s += `<line x1="${pad.l}" y1="${pad.t + ph}" x2="${w - pad.r}" y2="${pad.t + ph}" stroke="var(--axis)"/>`;
        s += `<text x="${pad.l + pw / 2}" y="${h - 16}" text-anchor="middle" font-size="12" font-weight="600" fill="var(--text)">B2 Calibration Achieved Empirical FAR (%)</text>`;
        s += `<text x="22" y="${pad.t + ph / 2}" transform="rotate(-90 22 ${pad.t + ph / 2})" text-anchor="middle" font-size="12" font-weight="600" fill="var(--text)">R4 Strict Top-1 Recovery (%)</text>`;

        dets.forEach((det) => {
          const pts = D.sensitivity_curve
            .filter((r) => r.detector === det)
            .sort((a, b) => Number(a.target_far) - Number(b.target_far));
          const coords = pts.map((r) => ({
            x: pad.l + (Number(r.achieved_cal_far_pct) / 21) * pw,
            y: pad.t + ph - (Number(r.r4_recovery_pct) / 60) * ph,
            r,
          }));
          const dPath = coords.map((c, idx) => `${idx === 0 ? "M" : "L"}${c.x.toFixed(1)},${c.y.toFixed(1)}`).join(" ");
          const dash = DASH[det] ? ` stroke-dasharray="${DASH[det]}"` : "";
          s += `<path d="${dPath}" fill="none" stroke="${COLORS[det]}" stroke-width="2.6"${dash}/>`;
          coords.forEach((c) => {
            const tip = `${det} | Target ${num(c.r.target_far_pct, 1)}% (Cal ${num(c.r.achieved_cal_far_pct)}%, FA=${c.r.cal_false_alarms}/539) -> R4 ${c.r.r4_recovered_count}/478 (${num(c.r.r4_recovery_pct)}%, CI [${num(c.r.boot_ci_low_pct)}%, ${num(c.r.boot_ci_high_pct)}%]), tau=${num(c.r.calibrated_threshold, 4)}`;
            s += `<g class="hover-target" data-tip="${esc(tip)}">${drawMarker(det, c.x, c.y, 4.2, COLORS[det])}</g>`;
          });
        });

        const summaryRows = dets
          .map((det) => {
            const r = D.sensitivity_curve.find((x) => x.detector === det);
            return `<tr><td><strong>${esc(det)}</strong></td><td>${num(r.partial_auc_0_20, 6)}</td><td>[${num(r.partial_auc_ci_low, 4)}, ${num(r.partial_auc_ci_high, 4)}]</td><td>${num(r.normalized_auc, 4)} [${num(r.normalized_auc_ci_low, 4)}, ${num(r.normalized_auc_ci_high, 4)}]</td></tr>`;
          })
          .join("");
        return `
          <div class="svg-wrap">${svgFrame(w, h, s)}</div>
          <div class="table-wrap"><table class="data-table">
            <thead><tr><th>Detector</th><th>Partial AUC (0-20% FAR)</th><th>Host Boot 95% CI</th><th>Normalized AUC</th></tr></thead>
            <tbody>${summaryRows}</tbody>
          </table></div>`;
      },
    },
    {
      id: "V4",
      short: "V4 Re-ranking Funnel",
      title: "V4: Three-Stage Re-ranking Attrition & Promotion/Demotion Dynamics",
      badge: "POST HOC",
      sources: [
        "reports/paper_inputs/tables_v2/reranking_vs_frontend_v2i.csv",
        "reports/paper_inputs/tables_v2/core_results_v2l.csv",
      ],
      caption: () => {
        const r4 = D.reranking_vs_frontend.find((r) => r.cohort === "R4 Confirmatory" && r.positive_definition.includes("strict_match"));
        return `On R4 Confirmatory (N=${r4.total_trials}), the BLS candidate frontend places ${Number(r4.frontend_rank1_positives)} signals at Rank 1 (${num(r4.frontend_rank1_pct)}%), whereas ML-A v2 CNN Rank 1 places ${Number(r4.cnn_rank1_positives)} signals (${num(r4.cnn_rank1_pct)}%), with b=${Number(r4.promotions_b)} promotions and c=${Number(r4.demotions_c)} demotions (ratio ${num(r4.demotion_to_promotion_ratio, 2)}:1, net ${Number(r4.net_exchange)}, paired delta ${num(r4.paired_delta_pp)} pp, McNemar p=${Number(r4.mcnemar_p_exact).toExponential(2)}).`;
      },
      render: () => {
        const validBlocks = D.reranking_vs_frontend.filter((r) => r.frontend_rank1_positives !== "");
        const w = 960, h = 370, pad = { l: 240, r: 60, t: 36, b: 64 };
        const pw = w - pad.l - pad.r, ph = h - pad.t - pad.b;
        const stages = [
          { label: "Total Accepted R4 Injections", val: 478, pct: 100.0, color: COLORS.MUTED },
          { label: "BLS Frontend Top-5 Capture Pool", val: 316, pct: 66.11, color: COLORS.BLS },
          { label: "BLS Frontend Rank 1 Strict (<=1%)", val: 262, pct: 54.81, color: COLORS.BLS },
          { label: "ML-A v2 CNN Rank 1 Strict (<=1%)", val: 191, pct: 39.96, color: COLORS["ML-A v2"] },
          { label: "B2 Matched-5% FAR (protocol_round)", val: 44, pct: 9.21, color: COLORS["ML-A v2"] },
          { label: "Nominal Frozen Threshold (tau=0.7551)", val: 0, pct: 0.0, color: COLORS.TLS },
        ];
        let s = "";
        for (let xv = 0; xv <= 500; xv += 100) {
          const xx = pad.l + (xv / 500) * pw;
          s += `<line x1="${xx}" y1="${pad.t}" x2="${xx}" y2="${pad.t + ph}" stroke="var(--grid)"/>`;
          s += `<text x="${xx}" y="${pad.t + ph + 18}" text-anchor="middle" font-size="11" fill="var(--axis)">${xv}</text>`;
        }
        s += `<text x="${pad.l + pw / 2}" y="${h - 12}" text-anchor="middle" font-size="12" font-weight="600" fill="var(--text)">Recovered R4 Injections (Count out of 478)</text>`;
        stages.forEach((st, idx) => {
          const y = pad.t + idx * (ph / stages.length) + 8;
          const bh = ph / stages.length - 16;
          const bw = (st.val / 500) * pw;
          const tip = `${st.label}: ${st.val}/478 (${st.pct.toFixed(2)}%)`;
          s += `<g class="hover-target" data-tip="${esc(tip)}">`;
          s += `<text x="${pad.l - 10}" y="${y + bh / 2 + 4}" text-anchor="end" font-size="12" font-weight="600" fill="var(--text)">${esc(st.label)}</text>`;
          s += `<rect x="${pad.l}" y="${y}" width="${Math.max(bw, 3)}" height="${bh}" fill="${st.color}" opacity="0.88" rx="4"/>`;
          s += `<text x="${pad.l + bw + 8}" y="${y + bh / 2 + 4}" font-size="12" font-weight="700" fill="var(--text)">${st.val} (${st.pct.toFixed(2)}%)</text>`;
          s += `</g>`;
        });

        const rowsHtml = validBlocks
          .map(
            (r) => `<tr>
              <td><strong>${esc(r.cohort)}</strong></td>
              <td>${esc(r.rule_block)}</td>
              <td>${esc(r.positive_definition)}</td>
              <td>${Number(r.frontend_rank1_positives)}/${esc(r.total_trials)} (${num(r.frontend_rank1_pct)}%)</td>
              <td>${Number(r.cnn_rank1_positives)}/${esc(r.total_trials)} (${num(r.cnn_rank1_pct)}%)</td>
              <td>${Number(r.promotions_b)} / ${Number(r.demotions_c)}</td>
              <td>${num(r.demotion_to_promotion_ratio, 2)} : 1</td>
              <td>${num(r.paired_delta_pp)} pp [${num(r.boot_ci95_low_pp)}, ${num(r.boot_ci95_high_pp)}]</td>
              <td>${Number(r.mcnemar_p_exact).toExponential(2)}</td>
            </tr>`
          )
          .join("");
        return `
          <div class="svg-wrap">${svgFrame(w, h, s)}</div>
          <div class="table-wrap"><table class="data-table">
            <thead><tr><th>Cohort</th><th>Rule</th><th>Positive Def</th><th>Frontend Rank-1</th><th>CNN Rank-1</th><th>Promo b / Demo c</th><th>Demo:Promo</th><th>Paired Delta [95% CI]</th><th>McNemar p</th></tr></thead>
            <tbody>${rowsHtml}</tbody>
          </table></div>`;
      },
    },
    {
      id: "V5",
      short: "V5 Noise Strata",
      title: "V5: Stratified Recovery at Matched 5% FAR (B2 Calibrated) & sigma_r Within S_r",
      badge: "POST HOC",
      sources: [
        "reports/paper_inputs/tables_v2/strata_matched5_v2k.csv",
        "reports/paper_inputs/tables_v2/strata_sigmar_within_sr_v2j.csv",
      ],
      caption: () => {
        const srRows = D.strata_matched5.filter((r) => r.stratum_variable === "Injected S_r");
        const low = srRows[0] || {}, high = srRows[srRows.length - 1] || {};
        return `At matched 5% FAR (B2 v2h_floor, N=478), recovery rises across S_r tertiles from Low (${esc(low.bin_range)}: BLS ${num(low.bls_recovery_rate_pct)}%, TLS ${num(low.tls_recovery_rate_pct)}%, ML-A v2 ${num(low.mla_recovery_rate_pct)}%) to High (${esc(high.bin_range)}: BLS ${num(high.bls_recovery_rate_pct)}%, TLS ${num(high.tls_recovery_rate_pct)}%, ML-A v2 ${num(high.mla_recovery_rate_pct)}%).`;
      },
      controls: () => {
        const vars = ["ALL", ...Array.from(new Set(D.strata_matched5.map((r) => r.stratum_variable)))];
        const opts = vars.map((v) => `<option value="${esc(v)}" ${state.v5Stratum === v ? "selected" : ""}>${esc(v === "ALL" ? "All 5 Stratum Variables" : v)}</option>`).join("");
        return `<div class="view-controls"><label for="sel-v5-stratum">Stratum Variable:</label><select id="sel-v5-stratum">${opts}</select></div>`;
      },
      bindControls: (rerender) => {
        const el = document.getElementById("sel-v5-stratum");
        if (el) el.onchange = (e) => { state.v5Stratum = e.target.value; rerender(); };
      },
      render: () => {
        const sel = state.v5Stratum === "ALL" ? "Injected S_r" : state.v5Stratum;
        const plotRows = D.strata_matched5.filter((r) => r.stratum_variable === sel);
        const w = 960, h = 360, pad = { l: 80, r: 40, t: 45, b: 65 };
        const pw = w - pad.l - pad.r, ph = h - pad.t - pad.b;
        let s = legendSvg(["BLS", "TLS", "ML-A v2"], pad.l, 20);
        s += `<text x="${w - pad.r}" y="22" text-anchor="end" font-size="11" fill="var(--text-muted)">Plotted stratum: ${esc(sel)}</text>`;
        for (let yv = 0; yv <= 100; yv += 20) {
          const yy = pad.t + ph - (yv / 100) * ph;
          s += `<line x1="${pad.l}" y1="${yy}" x2="${w - pad.r}" y2="${yy}" stroke="var(--grid)"/>`;
          s += `<text x="${pad.l - 8}" y="${yy + 4}" text-anchor="end" font-size="11" fill="var(--axis)">${yv}%</text>`;
        }
        s += `<line x1="${pad.l}" y1="${pad.t}" x2="${pad.l}" y2="${pad.t + ph}" stroke="var(--axis)"/>`;
        s += `<line x1="${pad.l}" y1="${pad.t + ph}" x2="${w - pad.r}" y2="${pad.t + ph}" stroke="var(--axis)"/>`;
        s += `<text x="22" y="${pad.t + ph / 2}" transform="rotate(-90 22 ${pad.t + ph / 2})" text-anchor="middle" font-size="12" font-weight="600" fill="var(--text)">Matched 5% FAR Recovery (%)</text>`;

        plotRows.forEach((r, ri) => {
          const gx = pad.l + ((ri + 0.5) / plotRows.length) * pw;
          s += `<text x="${gx}" y="${pad.t + ph + 18}" text-anchor="middle" font-size="11" font-weight="700" fill="var(--text)">${esc(r.tertile)} (${esc(r.bin_range)})</text>`;
          s += `<text x="${gx}" y="${pad.t + ph + 33}" text-anchor="middle" font-size="10" fill="var(--text-muted)">n=${esc(r.n_injections)}, med depth=${num(r.median_depth_ppm, 0)} ppm</text>`;
          [
            { det: "BLS", v: r.bls_recovery_rate_pct, lo: r.bls_boot_ci_low_pct, hi: r.bls_boot_ci_high_pct, k: r.bls_recovered },
            { det: "TLS", v: r.tls_recovery_rate_pct, lo: r.tls_boot_ci_low_pct, hi: r.tls_boot_ci_high_pct, k: r.tls_recovered },
            { det: "ML-A v2", v: r.mla_recovery_rate_pct, lo: r.mla_boot_ci_low_pct, hi: r.mla_boot_ci_high_pct, k: r.mla_recovered },
          ].forEach((b, bi) => {
            const pct = Number(b.v), lo = Number(b.lo), hi = Number(b.hi);
            const cx = gx + (bi - 1) * 48, bw = 40;
            const bh = (pct / 100) * ph, by = pad.t + ph - bh;
            const yLo = pad.t + ph - (lo / 100) * ph, yHi = pad.t + ph - (hi / 100) * ph;
            const tip = `${r.stratum_variable} | ${r.tertile}: ${b.det} = ${b.k}/${r.n_injections} (${pct.toFixed(1)}%), CI [${lo.toFixed(1)}%, ${hi.toFixed(1)}%]`;
            s += `<g class="hover-target" data-tip="${esc(tip)}">`;
            s += `<rect x="${cx - bw / 2}" y="${by}" width="${bw}" height="${Math.max(bh, 2)}" fill="${COLORS[b.det]}" opacity="0.88" rx="3"/>`;
            s += `<line x1="${cx}" y1="${yLo}" x2="${cx}" y2="${yHi}" stroke="var(--text)" stroke-width="1.6"/>`;
            s += `<text x="${cx}" y="${Math.max(yHi - 4, pad.t + 12)}" text-anchor="middle" font-size="10" font-weight="700" fill="var(--text)">${pct.toFixed(1)}%</text>`;
            s += `</g>`;
          });
        });

        const tableRows = D.strata_matched5
          .filter((r) => state.v5Stratum === "ALL" || r.stratum_variable === state.v5Stratum)
          .map(
            (r) => `<tr>
              <td>${esc(r.stratum_variable)}</td>
              <td>${esc(r.tertile)} (${esc(r.bin_range)})</td>
              <td>${esc(r.n_injections)}</td>
              <td>${num(r.bls_recovery_rate_pct, 1)}% [${num(r.bls_boot_ci_low_pct, 1)}, ${num(r.bls_boot_ci_high_pct, 1)}]</td>
              <td>${num(r.tls_recovery_rate_pct, 1)}% [${num(r.tls_boot_ci_low_pct, 1)}, ${num(r.tls_boot_ci_high_pct, 1)}]</td>
              <td>${num(r.mla_recovery_rate_pct, 1)}% [${num(r.mla_boot_ci_low_pct, 1)}, ${num(r.mla_boot_ci_high_pct, 1)}]</td>
            </tr>`
          )
          .join("");
        const srWithinRows = D.strata_sigmar_within_sr
          .map(
            (r) => `<tr>
              <td>${esc(r.sr_tertile)}</td><td>${esc(r.sigmar_group)}</td><td>${esc(r.n_trials)}</td>
              <td>${esc(r.bls_m5_floor_count)}</td><td>${esc(r.tls_m5_floor_count)}</td><td>${esc(r.mla_m5_floor_count)}</td>
            </tr>`
          )
          .join("");
        return `
          <div class="svg-wrap">${svgFrame(w, h, s)}</div>
          <div class="table-wrap"><table class="data-table">
            <thead><tr><th>Stratum</th><th>Tertile (Range)</th><th>n</th><th>BLS Matched-5% [95% CI]</th><th>TLS Matched-5% [95% CI]</th><th>ML-A v2 Matched-5% [95% CI]</th></tr></thead>
            <tbody>${tableRows}</tbody>
          </table></div>
          <div class="table-wrap"><table class="data-table">
            <thead><tr><th>S_r Tertile</th><th>sigma_r Group</th><th>n</th><th>BLS Matched-5% Hits</th><th>TLS Matched-5% Hits</th><th>ML-A v2 Matched-5% Hits</th></tr></thead>
            <tbody>${srWithinRows}</tbody>
          </table></div>`;
      },
    },
    {
      id: "V6",
      short: "V6 Empirical FAR",
      title: "V6: Empirical Control False Alarm Rates & F-D1 Calibration Drift",
      badge: "POST HOC",
      sources: [
        "reports/paper_inputs/tables_v2/r4_empirical_far_v2.csv",
        "reports/paper_inputs/tables_v2/f_d1_drift_v2l.csv",
      ],
      caption: () => {
        const nom = D.r4_empirical_far.filter((r) => r.far_level === "Nominal 5% FAR");
        const pr = D.f_d1_drift.filter((r) => r.quantile_method.startsWith("protocol_round"));
        const byD = Object.fromEntries(pr.map((r) => [r.detector, r]));
        return `Under frozen R3 Nominal 5% thresholds, B2 Sector 15 evaluation controls (N=500) yield BLS 5.6% (28/500), TLS 8.0% (40/500), and ML-A v2 0.0% (0/500), whereas R4 Sector 16 eval controls (N=80) yield BLS 5.0% (4/80), TLS 5.0% (4/80), ML-A v2 0.0% (0/80). Descriptive F-D1 threshold drift (protocol_round, R4 cal 80 vs B2 cal 539): BLS +${num(byD.BLS.delta_tau_drift, 4)}, TLS +${num(byD.TLS.delta_tau_drift, 4)}, ML-A v2 +${num(byD["ML-A v2"].delta_tau_drift, 4)}.`;
      },
      render: () => {
        const nomRows = D.r4_empirical_far.filter((r) => r.far_level === "Nominal 5% FAR");
        const groups = Array.from(new Set(nomRows.map((r) => `${r.cohort} ${r.control_group}`)));
        const w = 960, h = 360, pad = { l: 80, r: 40, t: 45, b: 62 };
        const pw = w - pad.l - pad.r, ph = h - pad.t - pad.b;
        let s = legendSvg(["BLS", "TLS", "ML-A v2"], pad.l, 20);
        const y5 = pad.t + ph - (5 / 20) * ph;
        s += `<line x1="${pad.l}" y1="${y5}" x2="${w - pad.r}" y2="${y5}" stroke="var(--c-ref)" stroke-dasharray="5,4" stroke-width="1.8"/>`;
        s += `<text x="${w - pad.r - 4}" y="${y5 - 5}" text-anchor="end" font-size="11" font-weight="700" fill="var(--c-ref)">Nominal Target FAR = 5.0%</text>`;
        for (let yv = 0; yv <= 20; yv += 5) {
          const yy = pad.t + ph - (yv / 20) * ph;
          s += `<line x1="${pad.l}" y1="${yy}" x2="${w - pad.r}" y2="${yy}" stroke="var(--grid)"/>`;
          s += `<text x="${pad.l - 8}" y="${yy + 4}" text-anchor="end" font-size="11" fill="var(--axis)">${yv}%</text>`;
        }
        s += `<line x1="${pad.l}" y1="${pad.t}" x2="${pad.l}" y2="${pad.t + ph}" stroke="var(--axis)"/>`;
        s += `<line x1="${pad.l}" y1="${pad.t + ph}" x2="${w - pad.r}" y2="${pad.t + ph}" stroke="var(--axis)"/>`;
        s += `<text x="22" y="${pad.t + ph / 2}" transform="rotate(-90 22 ${pad.t + ph / 2})" text-anchor="middle" font-size="12" font-weight="600" fill="var(--text)">Empirical False Alarm Rate (%)</text>`;

        groups.forEach((grp, gi) => {
          const gx = pad.l + ((gi + 0.5) / groups.length) * pw;
          s += `<text x="${gx}" y="${pad.t + ph + 20}" text-anchor="middle" font-size="11" font-weight="700" fill="var(--text)">${esc(grp)}</text>`;
          ["BLS", "TLS", "ML-A v2"].forEach((det, di) => {
            const row = nomRows.find((r) => `${r.cohort} ${r.control_group}` === grp && r.detector === det);
            if (!row) return;
            const rate = Number(row.rate) * 100, lo = Number(row.ci_low) * 100, hi = Number(row.ci_high) * 100;
            const cx = gx + (di - 1) * 48, bw = 40;
            const bh = (rate / 20) * ph, by = pad.t + ph - bh;
            const yLo = pad.t + ph - (lo / 20) * ph, yHi = pad.t + ph - (hi / 20) * ph;
            const tip = `${grp} | ${det}: ${row.numerator}/${row.denominator} (${rate.toFixed(2)}%), Clopper-Pearson 95% CI [${lo.toFixed(2)}%, ${hi.toFixed(2)}%]`;
            s += `<g class="hover-target" data-tip="${esc(tip)}">`;
            s += `<rect x="${cx - bw / 2}" y="${by}" width="${bw}" height="${Math.max(bh, 2)}" fill="${COLORS[det]}" opacity="0.88" rx="3"/>`;
            s += `<line x1="${cx}" y1="${yLo}" x2="${cx}" y2="${yHi}" stroke="var(--text)" stroke-width="1.6"/>`;
            s += `<text x="${cx}" y="${Math.max(yHi - 5, pad.t + 12)}" text-anchor="middle" font-size="10" font-weight="700" fill="var(--text)">${rate.toFixed(1)}%</text>`;
            s += `</g>`;
          });
        });

        const driftHtml = D.f_d1_drift
          .map(
            (r) => `<tr>
              <td><strong>${esc(r.detector)}</strong></td>
              <td>${esc(r.quantile_method)}</td>
              <td>${num(r.tau_r4_cal_005, 4)}</td>
              <td>${num(r.tau_b2_cal_005, 4)}</td>
              <td>${num(r.delta_tau_drift, 4)}</td>
              <td>${esc(r.analysis_type)}</td>
            </tr>`
          )
          .join("");
        return `
          <div class="svg-wrap">${svgFrame(w, h, s)}</div>
          <div class="table-wrap"><table class="data-table">
            <thead><tr><th>Detector</th><th>Quantile Method</th><th>tau R4 Cal (n=80)</th><th>tau B2 Cal (n=539)</th><th>Delta tau</th><th>Analysis Type</th></tr></thead>
            <tbody>${driftHtml}</tbody>
          </table></div>`;
      },
    },
    {
      id: "V7",
      short: "V7 Logit & Holm",
      title: "V7: Pairwise Clustered Logistic Regression & Holm Family (K=27)",
      badge: "POST HOC",
      sources: [
        "reports/paper_inputs/tables_v2/logit_pairwise_v2l.csv",
        "reports/paper_inputs/tables_v2/holm_family_v2l.csv",
      ],
      caption: () => {
        const minH = D.holm_family.reduce((acc, r) => (Number(r.holm_p_value) < Number(acc.holm_p_value) ? r : acc), D.holm_family[0]);
        const firth = D.logit_pairwise.filter((r) => r.estimation_method.includes("Firth"));
        return `Across K=${D.holm_family.length} non-Firth Detector x log(sigma_r) interaction tests (3 contrasts x 3 outcomes x 3 zero-handling specs), minimum Holm-adjusted p-value is ${num(minH.holm_p_value, 4)} (${esc(minH.contrast)} / ${esc(minH.outcome)} / ${esc(minH.specification)}). Complete separation cases use Firth penalized likelihood ratio (PLR) in ${firth.length} parameter rows.`;
      },
      controls: () => {
        const outs = Array.from(new Set(D.logit_pairwise.map((r) => r.outcome)));
        return `<div class="view-controls"><label for="sel-v7-out">Outcome:</label><select id="sel-v7-out">${outs.map((o) => `<option value="${esc(o)}" ${state.v7Outcome === o ? "selected" : ""}>${esc(o)}</option>`).join("")}</select></div>`;
      },
      bindControls: (rerender) => {
        const el = document.getElementById("sel-v7-out");
        if (el) el.onchange = (e) => { state.v7Outcome = e.target.value; rerender(); };
      },
      render: () => {
        const sub = D.logit_pairwise.filter((r) => r.outcome === state.v7Outcome && r.specification === "Spec (i)" && r.term !== "Intercept");
        const w = 960, h = 380, pad = { l: 260, r: 60, t: 36, b: 56 };
        const pw = w - pad.l - pad.r, ph = h - pad.t - pad.b;
        const xs = sub.flatMap((r) => [Number(r.ci95_low), Number(r.ci95_high), Number(r.beta)]).filter(Number.isFinite);
        const xmin = Math.min(-10, ...xs) - 0.5, xmax = Math.max(6, ...xs) + 0.5;
        const xToPx = (x) => pad.l + ((x - xmin) / (xmax - xmin)) * pw;
        let s = `<line x1="${xToPx(0)}" y1="${pad.t}" x2="${xToPx(0)}" y2="${pad.t + ph}" stroke="var(--c-ref)" stroke-dasharray="5,4" stroke-width="1.8"/>`;
        for (let xv = Math.ceil(xmin / 2) * 2; xv <= xmax; xv += 2) {
          const xx = xToPx(xv);
          s += `<line x1="${xx}" y1="${pad.t}" x2="${xx}" y2="${pad.t + ph}" stroke="var(--grid)"/>`;
          s += `<text x="${xx}" y="${pad.t + ph + 18}" text-anchor="middle" font-size="11" fill="var(--axis)">${xv}</text>`;
        }
        s += `<line x1="${pad.l}" y1="${pad.t + ph}" x2="${w - pad.r}" y2="${pad.t + ph}" stroke="var(--axis)"/>`;
        s += `<text x="${pad.l + pw / 2}" y="${h - 12}" text-anchor="middle" font-size="12" font-weight="600" fill="var(--text)">Log-Odds Coefficient Beta (with 95% CI) — ${esc(state.v7Outcome)} [Spec (i)]</text>`;

        sub.forEach((r, idx) => {
          const y = pad.t + ((idx + 0.5) / sub.length) * ph;
          const b = Number(r.beta), lo = Number(r.ci95_low), hi = Number(r.ci95_high);
          const col = r.term.includes("TLS") ? COLORS.TLS : r.term.includes("ML-A") ? COLORS["ML-A v2"] : COLORS.BLS;
          const tip = `${r.contrast} | ${r.term}: beta=${num(b, 3)} [${num(lo, 3)}, ${num(hi, 3)}], p=${Number(r.p_value).toExponential(2)} (${r.p_value_method})`;
          s += `<g class="hover-target" data-tip="${esc(tip)}">`;
          s += `<text x="${pad.l - 10}" y="${y + 4}" text-anchor="end" font-size="11" fill="var(--text)">${esc(r.contrast)} : ${esc(r.term)}</text>`;
          if (Number.isFinite(lo) && Number.isFinite(hi)) {
            s += `<line x1="${xToPx(lo)}" y1="${y}" x2="${xToPx(hi)}" y2="${y}" stroke="${col}" stroke-width="2.2"/>`;
          }
          s += `<circle cx="${xToPx(b)}" cy="${y}" r="4.5" fill="${col}"/>`;
          s += `</g>`;
        });

        const holmHtml = D.holm_family
          .map(
            (r) => `<tr>
              <td>${esc(r.contrast)}</td><td>${esc(r.outcome)}</td><td>${esc(r.specification)}</td>
              <td>${num(r.beta, 4)}</td><td>${num(r.robust_se, 4)}</td><td>${num(r.p_value, 4)}</td><td><strong>${num(r.holm_p_value, 4)}</strong></td>
            </tr>`
          )
          .join("");
        return `
          <div class="svg-wrap">${svgFrame(w, h, s)}</div>
          <div class="table-wrap"><table class="data-table">
            <thead><tr><th>Contrast</th><th>Outcome</th><th>Spec</th><th>Interaction Beta</th><th>Robust SE</th><th>Raw p</th><th>Holm p (K=27)</th></tr></thead>
            <tbody>${holmHtml}</tbody>
          </table></div>`;
      },
    },
    {
      id: "V8",
      short: "V8 Score Compression",
      title: "V8: ML-A v2 Score Compression Across Cohorts & Frozen Threshold Mismatch",
      badge: "POST HOC",
      sources: [
        "reports/r4_evaluation/r4_unified_injection_eval.csv",
        "reports/paper_inputs/posthoc/b2_calibration_scores_posthoc.csv",
        "reports/paper_inputs/posthoc/b2_evaluation_scores_posthoc.csv",
        "reports/paper_inputs/tables_v2/mla_v2_score_facts_v2h.csv",
      ],
      caption: () => {
        const cfg12 = D.mla_v2_score_facts.find((r) => r.config_id === "CFG-12");
        const maxObs = Math.max(...D.score_distributions.map((s) => s.max));
        return `Selected CFG-12 checkpoint (focal loss gamma=${cfg12.focal_gamma}, alpha=${cfg12.focal_alpha}) yields R3 validation max sigmoid score ${num(cfg12.val_max_sigmoid_score, 4)} (p95=${num(cfg12.val_score_p95, 4)}). Across all 5 R4/B2 evaluated cohorts, maximum ML-A v2 score is ${num(maxObs, 4)} (< 0.56), strictly below all frozen thresholds (0.701942, 0.755072, 0.887625).`;
      },
      render: () => {
        const dists = D.score_distributions;
        const w = 960, h = 375, pad = { l: 250, r: 45, t: 44, b: 64 };
        const pw = w - pad.l - pad.r, ph = h - pad.t - pad.b;
        const xPx = (v) => pad.l + v * pw;
        let s = "";
        for (let xv = 0; xv <= 1.001; xv += 0.2) {
          const xx = xPx(xv);
          s += `<line x1="${xx}" y1="${pad.t}" x2="${xx}" y2="${pad.t + ph}" stroke="var(--grid)"/>`;
          s += `<text x="${xx}" y="${pad.t + ph + 18}" text-anchor="middle" font-size="11" fill="var(--axis)">${xv.toFixed(1)}</text>`;
        }
        const threshs = [
          { label: "B2 Match 5% (0.3712)", val: 0.3712, col: COLORS.REF },
          { label: "B2 v1 0.7019", val: 0.701942, col: COLORS.TLS },
          { label: "Nom 0.7551", val: 0.755072, col: COLORS.TLS },
          { label: "Strict 0.8876", val: 0.887625, col: COLORS.TLS },
        ];
        threshs.forEach((t, ti) => {
          const xx = xPx(t.val);
          s += `<line x1="${xx}" y1="${pad.t}" x2="${xx}" y2="${pad.t + ph}" stroke="${t.col}" stroke-width="1.8" stroke-dasharray="5,4"/>`;
          s += `<text x="${xx}" y="${pad.t - 8 - (ti % 2) * 13}" text-anchor="middle" font-size="10" font-weight="700" fill="${t.col}">${esc(t.label)}</text>`;
        });
        s += `<line x1="${pad.l}" y1="${pad.t + ph}" x2="${w - pad.r}" y2="${pad.t + ph}" stroke="var(--axis)"/>`;
        s += `<text x="${pad.l + pw / 2}" y="${h - 12}" text-anchor="middle" font-size="12" font-weight="600" fill="var(--text)">ML-A v2 Sigmoid Output Score (Range [0, 1])</text>`;

        dists.forEach((d, idx) => {
          const y = pad.t + ((idx + 0.5) / dists.length) * ph;
          const tip = `${d.cohort} (${d.n_label}): min=${num(d.min, 4)}, q25=${num(d.q25, 4)}, med=${num(d.median, 4)}, q75=${num(d.q75, 4)}, p95=${num(d.p95, 4)}, max=${num(d.max, 4)}`;
          s += `<g class="hover-target" data-tip="${esc(tip)}">`;
          s += `<text x="${pad.l - 10}" y="${y + 4}" text-anchor="end" font-size="11" font-weight="600" fill="var(--text)">${esc(d.cohort)} (${d.n_label})</text>`;
          s += `<line x1="${xPx(d.min)}" y1="${y}" x2="${xPx(d.max)}" y2="${y}" stroke="${COLORS["ML-A v2"]}" stroke-width="2"/>`;
          s += `<rect x="${xPx(d.q25)}" y="${y - 11}" width="${Math.max(xPx(d.q75) - xPx(d.q25), 2)}" height="22" fill="${COLORS["ML-A v2"]}" opacity="0.55" stroke="${COLORS["ML-A v2"]}" stroke-width="1.5" rx="3"/>`;
          s += `<line x1="${xPx(d.median)}" y1="${y - 12}" x2="${xPx(d.median)}" y2="${y + 12}" stroke="var(--text)" stroke-width="2.2"/>`;
          s += drawMarker("ML-A v2", xPx(d.max), y, 4.5, COLORS["ML-A v2"]);
          s += `</g>`;
        });

        const factsRows = D.mla_v2_score_facts
          .map(
            (r) => `<tr>
              <td><strong>${esc(r.config_id)}</strong></td><td>${esc(r.loss_mode)}</td><td>${esc(r.ranking_lambda)}</td>
              <td>${num(r.val_max_sigmoid_score, 4)}</td><td>${num(r.val_score_p95, 4)}</td><td>${esc(r.notes)}</td>
            </tr>`
          )
          .join("");
        return `
          <div class="svg-wrap">${svgFrame(w, h, s)}</div>
          <div class="table-wrap"><table class="data-table">
            <thead><tr><th>Config</th><th>Loss Mode</th><th>Lambda</th><th>R3 Val Max Score</th><th>R3 Val p95</th><th>Note</th></tr></thead>
            <tbody>${factsRows}</tbody>
          </table></div>`;
      },
    },
    {
      id: "V9",
      short: "V9 Detrending",
      title: "V9: Exploratory Post Hoc Oracle-Masked vs Unmasked Detrending (R4, N=478)",
      badge: "EXPLORATORY",
      sources: [
        "reports/r4_evaluation/exploratory_detrending/r4_detrending_paired_b2matched_v2l.csv",
        "reports/r4_evaluation/exploratory_detrending/r4_detrending_t14_bins_v2l.csv",
      ],
      caption: () => {
        const b2 = D.detrending_paired_b2matched.filter((r) => r.metric.includes("Matched-5%"));
        const byD = Object.fromEntries(b2.map((r) => [r.detector, r]));
        return `Protocol Section 4.2 specifies unmasked 0.5 d biweight detrending for confirmatory claims. Post hoc oracle-masked 0.5 d detrending changes matched-5% recovery by +${num(byD.BLS.delta_pp)} pp for BLS (${byD.BLS.unmasked_count} -> ${byD.BLS.masked_count}/478, McNemar p=${Number(byD.BLS.mcnemar_p).toExponential(2)}) and +${num(byD.TLS.delta_pp)} pp for TLS (${byD.TLS.unmasked_count} -> ${byD.TLS.masked_count}/478, McNemar p=${Number(byD.TLS.mcnemar_p).toExponential(2)}).`;
      },
      render: () => {
        const bins = D.detrending_t14_bins;
        const binNames = Array.from(new Set(bins.map((r) => r.t14_bin)));
        const w = 960, h = 350, pad = { l: 80, r: 40, t: 45, b: 60 };
        const pw = w - pad.l - pad.r, ph = h - pad.t - pad.b;
        let s = legendSvg(["BLS", "TLS"], pad.l, 20);
        for (let yv = 0; yv <= 70; yv += 10) {
          const yy = pad.t + ph - (yv / 70) * ph;
          s += `<line x1="${pad.l}" y1="${yy}" x2="${w - pad.r}" y2="${yy}" stroke="var(--grid)"/>`;
          s += `<text x="${pad.l - 8}" y="${yy + 4}" text-anchor="end" font-size="11" fill="var(--axis)">${yv}%</text>`;
        }
        s += `<line x1="${pad.l}" y1="${pad.t}" x2="${pad.l}" y2="${pad.t + ph}" stroke="var(--axis)"/>`;
        s += `<line x1="${pad.l}" y1="${pad.t + ph}" x2="${w - pad.r}" y2="${pad.t + ph}" stroke="var(--axis)"/>`;
        s += `<text x="22" y="${pad.t + ph / 2}" transform="rotate(-90 22 ${pad.t + ph / 2})" text-anchor="middle" font-size="12" font-weight="600" fill="var(--text)">Matched 5% FAR Recovery (%): Unmasked vs Masked</text>`;

        binNames.forEach((bn, bi) => {
          const gx = pad.l + ((bi + 0.5) / binNames.length) * pw;
          const nInj = (bins.find((r) => r.t14_bin === bn) || {}).n_injections;
          s += `<text x="${gx}" y="${pad.t + ph + 18}" text-anchor="middle" font-size="11" font-weight="700" fill="var(--text)">${esc(bn)} (n=${nInj})</text>`;
          ["BLS", "TLS"].forEach((det, di) => {
            const r = bins.find((x) => x.t14_bin === bn && x.detector === det);
            if (!r) return;
            const u = Number(r.matched5_unmasked_pct), m = Number(r.matched5_masked_pct);
            const x0 = gx + (di === 0 ? -42 : 10);
            const bu = (u / 70) * ph, bm = (m / 70) * ph;
            const tip = `${bn} | ${det}: Unmasked ${u.toFixed(1)}% -> Oracle-Masked ${m.toFixed(1)}% (delta +${num(r.matched5_delta_pp, 2)} pp)`;
            s += `<g class="hover-target" data-tip="${esc(tip)}">`;
            s += `<rect x="${x0}" y="${pad.t + ph - bu}" width="18" height="${bu}" fill="${COLORS[det]}" opacity="0.45" rx="2"/>`;
            s += `<rect x="${x0 + 20}" y="${pad.t + ph - bm}" width="18" height="${bm}" fill="${COLORS[det]}" opacity="0.95" rx="2"/>`;
            s += `<text x="${x0 + 19}" y="${pad.t + ph - Math.max(bu, bm) - 5}" text-anchor="middle" font-size="9.5" font-weight="700" fill="var(--text)">${u.toFixed(0)}->${m.toFixed(0)}%</text>`;
            s += `</g>`;
          });
        });

        const tRows = D.detrending_paired_b2matched
          .map(
            (r) => `<tr>
              <td><strong>${esc(r.detector)}</strong></td><td>${esc(r.metric)}</td>
              <td>${esc(r.unmasked_count)}/${esc(r.n_total)} (${num(r.unmasked_pct)}%)</td>
              <td>${esc(r.masked_count)}/${esc(r.n_total)} (${num(r.masked_pct)}%)</td>
              <td>+${num(r.delta_pp)} pp [${num(r.delta_ci_lower_pp)}, ${num(r.delta_ci_upper_pp)}]</td>
              <td>${esc(r.mcnemar_b)} / ${esc(r.mcnemar_c)} (p=${Number(r.mcnemar_p).toExponential(2)})</td>
            </tr>`
          )
          .join("");
        return `
          <div class="svg-wrap">${svgFrame(w, h, s)}</div>
          <div class="table-wrap"><table class="data-table">
            <thead><tr><th>Detector</th><th>Metric</th><th>Unmasked 0.5d</th><th>Oracle-Masked 0.5d</th><th>Delta [Host Boot CI]</th><th>Discordant b/c (McNemar p)</th></tr></thead>
            <tbody>${tRows}</tbody>
          </table></div>`;
      },
    },
    {
      id: "V10",
      short: "V10 Ungated Strata & SNR",
      title: "V10: Ungated Top-1 Strata, SNR < 10.7 Threshold & Pont Red-Noise Zeros",
      badge: "POST HOC",
      sources: [
        "reports/paper_inputs/tables_v2/strata_ungated_v2.csv",
        "reports/r4_evaluation/r4_unified_injection_eval.csv",
      ],
      caption: () => {
        const cs = D.r4_cohort_summary;
        const rnRows = D.strata_ungated.filter((r) => r.stratum_variable.includes("Red Noise"));
        const snrLow = D.strata_ungated.find((r) => r.bin_name.includes("<10.7"));
        return `On ungated Top-1 recovery across Red Noise (sigma_r) tertiles, BLS recovers ${rnRows.map((r) => `${num(r.bls_recovery_rate, 1)}%`).join("/")}, TLS ${rnRows.map((r) => `${num(r.tls_recovery_rate, 1)}%`).join("/")}, ML-A v2 ${rnRows.map((r) => `${num(r.mla_recovery_rate, 1)}%`).join("/")}. In the Low SNR (<10.7, n=${snrLow.n_injections}) stratum, nominal FAR<=0.05 recovery is BLS ${cs.sr_lt_107_bls_nom}/${cs.sr_lt_107_n}, TLS ${cs.sr_lt_107_tls_nom}/${cs.sr_lt_107_n}, ML-A v2 ${cs.sr_lt_107_mla_nom}/${cs.sr_lt_107_n}. Exactly ${cs.sigma_r_zero_count}/${cs.accepted_injections} (${num(cs.sigma_r_zero_pct, 1)}%) injections across ${cs.sigma_r_zero_tics} TICs have Pont sigma_r == 0.`;
      },
      render: () => {
        const rows = D.strata_ungated.filter((r) => r.stratum_variable.includes("Signal-to-Noise") || r.stratum_variable.includes("Red Noise"));
        const w = 960, h = 350, pad = { l: 80, r: 30, t: 45, b: 64 };
        const pw = w - pad.l - pad.r, ph = h - pad.t - pad.b;
        let s = legendSvg(["BLS", "TLS", "ML-A v2"], pad.l, 20);
        for (let yv = 0; yv <= 100; yv += 20) {
          const yy = pad.t + ph - (yv / 100) * ph;
          s += `<line x1="${pad.l}" y1="${yy}" x2="${w - pad.r}" y2="${yy}" stroke="var(--grid)"/>`;
          s += `<text x="${pad.l - 8}" y="${yy + 4}" text-anchor="end" font-size="11" fill="var(--axis)">${yv}%</text>`;
        }
        s += `<line x1="${pad.l}" y1="${pad.t}" x2="${pad.l}" y2="${pad.t + ph}" stroke="var(--axis)"/>`;
        s += `<line x1="${pad.l}" y1="${pad.t + ph}" x2="${w - pad.r}" y2="${pad.t + ph}" stroke="var(--axis)"/>`;
        s += `<text x="22" y="${pad.t + ph / 2}" transform="rotate(-90 22 ${pad.t + ph / 2})" text-anchor="middle" font-size="12" font-weight="600" fill="var(--text)">Ungated Raw Top-1 Recovery (%)</text>`;

        rows.forEach((r, ri) => {
          const gx = pad.l + ((ri + 0.5) / rows.length) * pw;
          s += `<text x="${gx}" y="${pad.t + ph + 16}" text-anchor="middle" font-size="10" font-weight="700" fill="var(--text)">${esc(r.bin_name)}</text>`;
          s += `<text x="${gx}" y="${pad.t + ph + 30}" text-anchor="middle" font-size="9.5" fill="var(--text-muted)">n=${esc(r.n_injections)}</text>`;
          [
            { det: "BLS", v: r.bls_recovery_rate, k: r.bls_recovered },
            { det: "TLS", v: r.tls_recovery_rate, k: r.tls_recovered },
            { det: "ML-A v2", v: r.mla_recovery_rate, k: r.mla_recovered },
          ].forEach((b, bi) => {
            const pct = Number(b.v), cx = gx + (bi - 1) * 26, bw = 22;
            const bh = (pct / 100) * ph, by = pad.t + ph - bh;
            const tip = `${r.stratum_variable} | ${r.bin_name} | ${b.det}: ${b.k}/${r.n_injections} (${pct.toFixed(1)}%)`;
            s += `<g class="hover-target" data-tip="${esc(tip)}">`;
            s += `<rect x="${cx - bw / 2}" y="${by}" width="${bw}" height="${Math.max(bh, 2)}" fill="${COLORS[b.det]}" opacity="0.88" rx="2"/>`;
            s += `<text x="${cx}" y="${Math.max(by - 4, pad.t + 12)}" text-anchor="middle" font-size="9" font-weight="700" fill="var(--text)">${pct.toFixed(0)}%</text>`;
            s += `</g>`;
          });
        });

        const tRows = D.strata_ungated
          .map(
            (r) => `<tr><td>${esc(r.stratum_variable)}</td><td>${esc(r.bin_name)}</td><td>${esc(r.n_injections)}</td><td>${esc(r.bls_recovered)} (${num(r.bls_recovery_rate, 1)}%)</td><td>${esc(r.tls_recovered)} (${num(r.tls_recovery_rate, 1)}%)</td><td>${esc(r.mla_recovered)} (${num(r.mla_recovery_rate, 1)}%)</td></tr>`
          )
          .join("");
        return `
          <div class="svg-wrap">${svgFrame(w, h, s)}</div>
          <div class="table-wrap"><table class="data-table">
            <thead><tr><th>Stratum Variable</th><th>Bin</th><th>n</th><th>BLS Raw Top-1</th><th>TLS Raw Top-1</th><th>ML-A v2 Raw Top-1</th></tr></thead>
            <tbody>${tRows}</tbody>
          </table></div>`;
      },
    },
    {
      id: "V11",
      short: "V11 Cohort & FAs",
      title: "V11: R4 Cohort Accounting, R4 Eval Control False-Alarm TICs & Non-Deviations",
      badge: "CONFIRMATORY",
      sources: [
        "reports/r4_evaluation/r4_unified_injection_eval.csv",
        "reports/paper_inputs/tables_v2/r4_eval_control_fa_tics_v2m.csv",
        "reports/paper_inputs/tables_v2/checked_no_deviations_v2l.csv",
      ],
      caption: () => {
        const cs = D.r4_cohort_summary;
        const nFa = D.r4_eval_control_fa_tics.length;
        return `Phase R4 attempted ${cs.total_attempts} injections across ${cs.unique_hosts} host stars (${cs.hosts_with_3} with 3 accepted, ${cs.hosts_with_2} with 2 accepted, ${cs.rejected_injections} rejected unphysical draws -> ${cs.accepted_injections} accepted). On 80 R4 evaluation controls at nominal 5% FAR, 4 BLS and 4 TLS false alarms occurred across ${nFa} distinct TICs.`;
      },
      render: () => {
        const cs = D.r4_cohort_summary;
        const w = 960, h = 240, pad = { l: 40, r: 40, t: 36, b: 36 };
        const boxes = [
          { label: "R4 Accepted Injections", val: `${cs.accepted_injections} / ${cs.total_attempts}`, sub: `${cs.rejected_injections} unphysical rejected`, col: COLORS.BLS },
          { label: "R4 Injection Hosts", val: `${cs.unique_hosts} TICs`, sub: `${cs.hosts_with_3}x3 + ${cs.hosts_with_2}x2`, col: COLORS.BLS },
          { label: "R4 Controls (Sector 16)", val: `160 TICs`, sub: `80 Cal + 80 Eval`, col: COLORS.REF },
          { label: "B2 Controls (Sector 15)", val: `1,039 TICs`, sub: `539 Cal + 500 Eval`, col: COLORS.TLS },
        ];
        let s = "";
        boxes.forEach((b, i) => {
          const bw = (w - pad.l - pad.r - 45) / 4;
          const x = pad.l + i * (bw + 15), y = pad.t, bh = h - pad.t - pad.b;
          const tip = `${b.label}: ${b.val} (${b.sub})`;
          s += `<g class="hover-target" data-tip="${esc(tip)}">`;
          s += `<rect x="${x}" y="${y}" width="${bw}" height="${bh}" rx="10" fill="var(--surface-alt)" stroke="${b.col}" stroke-width="2.5"/>`;
          s += `<text x="${x + bw / 2}" y="${y + 42}" text-anchor="middle" font-size="12" font-weight="700" fill="var(--text-muted)">${esc(b.label)}</text>`;
          s += `<text x="${x + bw / 2}" y="${y + 88}" text-anchor="middle" font-size="24" font-weight="800" fill="${b.col}">${esc(b.val)}</text>`;
          s += `<text x="${x + bw / 2}" y="${y + 124}" text-anchor="middle" font-size="12" fill="var(--text)">${esc(b.sub)}</text>`;
          s += `</g>`;
        });

        const faRows = D.r4_eval_control_fa_tics
          .map(
            (r) => `<tr><td><strong>${esc(r.tic)}</strong></td><td>${num(r.flux_rms_ppm, 1)} ppm</td><td>${esc(r.bls_fa)}</td><td>${esc(r.tls_fa)}</td><td>${esc(r.mla_fa)}</td><td>${num(r.bls_sde, 4)}</td><td>${num(r.tls_sde, 4)}</td><td>${num(r.mla_max_score, 4)}</td></tr>`
          )
          .join("");
        const chkRows = D.checked_no_deviations
          .map(
            (r) => `<tr><td><strong>${esc(r.item_id)}</strong></td><td>${esc(r.location)}</td><td>${esc(r.what_was_implemented)}</td><td>${esc(r.finding)}</td></tr>`
          )
          .join("");
        return `
          <div class="svg-wrap">${svgFrame(w, h, s)}</div>
          <h3>R4 Evaluation Controls with False Alarms (DEV-22, N=80 Total Controls)</h3>
          <div class="table-wrap"><table class="data-table">
            <thead><tr><th>TIC</th><th>Flux RMS (ppm)</th><th>BLS FA</th><th>TLS FA</th><th>ML-A FA</th><th>BLS SDE</th><th>TLS SDE</th><th>ML-A Max Score</th></tr></thead>
            <tbody>${faRows}</tbody>
          </table></div>
          <h3>Checked Protocol Non-Deviations</h3>
          <div class="table-wrap"><table class="data-table">
            <thead><tr><th>Item</th><th>Location</th><th>Implemented</th><th>Finding</th></tr></thead>
            <tbody>${chkRows}</tbody>
          </table></div>`;
      },
    },
    {
      id: "V12",
      short: "V12 Deviations & Caveats",
      title: "V12: Protocol Deviation Ledger (v2q, N=23) & Verbatim Repository Limitations",
      badge: "POST HOC",
      sources: [
        "reports/paper_inputs/tables_v2/protocol_deviation_ledger_v2q.csv",
        "README.md",
      ],
      caption: () => {
        const cats = {};
        D.deviation_ledger.forEach((r) => { cats[r.category] = (cats[r.category] || 0) + 1; });
        return `Ledger v2q logs ${D.deviation_ledger.length} entries: ${cats.execution_deviation || 0} execution_deviation, ${cats.protocol_design_limitation || 0} protocol_design_limitation, ${cats.analysis_post_hoc || 0} analysis_post_hoc, ${cats.compliance_check || 0} compliance_check, and ${cats.exploratory_analysis || 0} exploratory_analysis (includes DEV-24 disclosed_in_readme=Y and DEV-25). Caveats below are loaded verbatim from README.md Section 7.`;
      },
      controls: () => {
        const cats = ["ALL", "execution_deviation", "protocol_design_limitation", "analysis_post_hoc", "compliance_check", "exploratory_analysis"];
        return `<div class="view-controls"><label for="sel-v12-cat">Filter Category:</label><select id="sel-v12-cat">${cats.map((c) => `<option value="${c}" ${state.v12Category === c ? "selected" : ""}>${c}</option>`).join("")}</select></div>`;
      },
      bindControls: (rerender) => {
        const el = document.getElementById("sel-v12-cat");
        if (el) el.onchange = (e) => { state.v12Category = e.target.value; rerender(); };
      },
      render: () => {
        const filtered = D.deviation_ledger.filter((r) => state.v12Category === "ALL" || r.category === state.v12Category);
        const catCounts = [
          { k: "execution_deviation", n: D.deviation_ledger.filter((r) => r.category === "execution_deviation").length, col: COLORS.BLS },
          { k: "protocol_design_limitation", n: D.deviation_ledger.filter((r) => r.category === "protocol_design_limitation").length, col: COLORS.TLS },
          { k: "analysis_post_hoc", n: D.deviation_ledger.filter((r) => r.category === "analysis_post_hoc").length, col: COLORS["ML-A v2"] },
          { k: "compliance_check", n: D.deviation_ledger.filter((r) => r.category === "compliance_check").length, col: COLORS["ML-B1"] },
          { k: "exploratory_analysis", n: D.deviation_ledger.filter((r) => r.category === "exploratory_analysis").length, col: COLORS["ML-B0"] },
        ];
        const w = 960, h = 240, pad = { l: 230, r: 60, t: 24, b: 44 };
        const pw = w - pad.l - pad.r, ph = h - pad.t - pad.b;
        let s = "";
        for (let xv = 0; xv <= 16; xv += 4) {
          const xx = pad.l + (xv / 16) * pw;
          s += `<line x1="${xx}" y1="${pad.t}" x2="${xx}" y2="${pad.t + ph}" stroke="var(--grid)"/>`;
          s += `<text x="${xx}" y="${pad.t + ph + 16}" text-anchor="middle" font-size="11" fill="var(--axis)">${xv}</text>`;
        }
        s += `<text x="${pad.l + pw / 2}" y="${h - 8}" text-anchor="middle" font-size="11" font-weight="600" fill="var(--text)">Deviation Ledger Entries by Category (v2q Total = ${D.deviation_ledger.length})</text>`;
        catCounts.forEach((c, idx) => {
          const rowH = ph / catCounts.length;
          const y = pad.t + idx * rowH + 4, bh = rowH - 8, bw = (c.n / 16) * pw;
          s += `<g class="hover-target" data-tip="${esc(c.k)}: ${c.n} entries">`;
          s += `<text x="${pad.l - 10}" y="${y + bh / 2 + 4}" text-anchor="end" font-size="11" font-weight="600" fill="var(--text)">${esc(c.k)}</text>`;
          s += `<rect x="${pad.l}" y="${y}" width="${Math.max(bw, 4)}" height="${bh}" fill="${c.col}" opacity="0.88" rx="3"/>`;
          s += `<text x="${pad.l + bw + 8}" y="${y + bh / 2 + 4}" font-size="11" font-weight="700" fill="var(--text)">${c.n}</text>`;
          s += `</g>`;
        });

        const devRows = filtered
          .map(
            (r) => `<tr>
              <td><strong>${esc(r.id)}</strong></td><td>${esc(r.category)}</td>
              <td>${esc(r.date_utc)} (${esc(r.date_type)})</td>
              <td>${esc(r.what_was_implemented)}</td>
              <td>${esc(r.impact_on_confirmatory_results)}</td>
            </tr>`
          )
          .join("");
        const cavHtml = D.limitations.map((l) => `<li>${esc(l)}</li>`).join("");
        return `
          <div class="svg-wrap">${svgFrame(w, h, s)}</div>
          <h3>Benchmark Caveats (Verbatim from README.md Section 7: Limitations)</h3>
          <ol class="caveat-list">${cavHtml}</ol>
          <div class="table-wrap"><table class="data-table">
            <thead><tr><th>ID</th><th>Category</th><th>Date (Type)</th><th>Implemented</th><th>Impact</th></tr></thead>
            <tbody>${devRows}</tbody>
          </table></div>`;
      },
    },
    {
      id: "V13",
      short: "V13 Detrend Sweep",
      title: "V13: Exploratory Biweight Detrending Window & Masking Sweep (R4, N=478)",
      badge: "EXPLORATORY",
      sources: [
        "reports/r4_evaluation/exploratory_detrending/r4_detrending_sweep_recovery_v2o.csv",
        "reports/r4_evaluation/exploratory_detrending/r4_detrending_sweep_raw_v2o.csv",
        "reports/r4_evaluation/exploratory_detrending/r4_detrending_detector_contrasts_v2o.csv",
        "reports/r4_evaluation/exploratory_detrending/r4_detrending_baseline_parity_v2o.csv",
        "reports/paper_inputs/tables_v2/protocol_deviation_ledger_v2o.csv",
      ],
      caption: () => {
        const w05u = D.detrending_sweep_recovery_v2o.filter((r) => r.setting === "W05_unmasked" && Number(r.target_far) === 0.05);
        const w05m = D.detrending_sweep_recovery_v2o.filter((r) => r.setting === "W05_masked" && Number(r.target_far) === 0.05);
        const by5u = Object.fromEntries(w05u.map((r) => [r.detector, r]));
        const by5m = Object.fromEntries(w05m.map((r) => [r.detector, r]));
        const parOk = D.detrending_baseline_parity_v2o.every((r) => r.status === "PASS");
        return `EXPLORATORY (post hoc; Protocol 4.2 specifies 0.5 d unmasked; masked settings use oracle ephemeris). Baseline 0.5 d unmasked parity vs frozen ledgers: ${parOk ? "PASS" : "CHECK"} (tolerance=0). At B2-calibrated 5% FAR (protocol_round), recovery moves from BLS ${by5u.BLS.k_hits}/478 (${num(by5u.BLS.rate_pct)}%), TLS ${by5u.TLS.k_hits}/478 (${num(by5u.TLS.rate_pct)}%), ML-A v2 ${by5u["ML-A v2"].k_hits}/478 (${num(by5u["ML-A v2"].rate_pct)}%) at 0.5d unmasked to BLS ${by5m.BLS.k_hits}/478 (${num(by5m.BLS.rate_pct)}%), TLS ${by5m.TLS.k_hits}/478 (${num(by5m.TLS.rate_pct)}%), ML-A v2 ${by5m["ML-A v2"].k_hits}/478 (${num(by5m["ML-A v2"].rate_pct)}%) at 0.5d masked.`;
      },
      controls: () => {
        const modes = [
          { v: "FAR_0.05", l: "Matched 5.0% FAR (protocol_round)" },
          { v: "FAR_0.01", l: "Matched 1.0% FAR (protocol_round)" },
          { v: "FAR_0.025", l: "Matched 2.5% FAR (protocol_round)" },
          { v: "FAR_0.1", l: "Matched 10.0% FAR (protocol_round)" },
          { v: "RAW", l: "Ungated Raw Top-1 (no FAR gating)" },
        ];
        return `<div class="view-controls">
          <label for="sel-v13-mode">Operating Point:</label>
          <select id="sel-v13-mode">${modes.map((m) => `<option value="${m.v}" ${state.v13Mode === m.v ? "selected" : ""}>${esc(m.l)}</option>`).join("")}</select>
        </div>`;
      },
      bindControls: (rerender) => {
        const el = document.getElementById("sel-v13-mode");
        if (el) el.onchange = (e) => { state.v13Mode = e.target.value; rerender(); };
      },
      render: () => {
        const settings = [
          { id: "W03_unmasked", label: "0.3d unmasked" },
          { id: "W05_unmasked", label: "0.5d unmasked" },
          { id: "W10_unmasked", label: "1.0d unmasked" },
          { id: "W20_unmasked", label: "2.0d unmasked" },
          { id: "W05_masked", label: "0.5d masked" },
          { id: "W10_masked", label: "1.0d masked" },
        ];
        const isRaw = state.v13Mode === "RAW";
        const targetFar = isRaw ? null : Number(state.v13Mode.replace("FAR_", ""));
        const rows = isRaw
          ? D.detrending_sweep_raw_v2o
          : D.detrending_sweep_recovery_v2o.filter((r) => Math.abs(Number(r.target_far) - targetFar) < 1e-6);

        const yMax = isRaw ? 65 : 55;
        const yStep = 10;
        const w = 960, h = 385, pad = { l: 80, r: 30, t: 48, b: 64 };
        const pw = w - pad.l - pad.r, ph = h - pad.t - pad.b;
        let s = legendSvg(["BLS", "TLS", "ML-A v2"], pad.l, 20);
        const modeTxt = isRaw ? "Ungated Raw Top-1 (Holm family=15)" : `Matched ${(targetFar * 100).toFixed(1)}% FAR, protocol_round (Holm family=60)`;
        s += `<text x="${w - pad.r}" y="22" text-anchor="end" font-size="11" fill="var(--text-muted)">${esc(modeTxt)}</text>`;
        for (let yv = 0; yv <= yMax; yv += yStep) {
          const yy = pad.t + ph - (yv / yMax) * ph;
          s += `<line x1="${pad.l}" y1="${yy}" x2="${w - pad.r}" y2="${yy}" stroke="var(--grid)"/>`;
          s += `<text x="${pad.l - 8}" y="${yy + 4}" text-anchor="end" font-size="11" fill="var(--axis)">${yv}%</text>`;
        }
        s += `<line x1="${pad.l}" y1="${pad.t}" x2="${pad.l}" y2="${pad.t + ph}" stroke="var(--axis)"/>`;
        s += `<line x1="${pad.l}" y1="${pad.t + ph}" x2="${w - pad.r}" y2="${pad.t + ph}" stroke="var(--axis)"/>`;
        s += `<text x="22" y="${pad.t + ph / 2}" transform="rotate(-90 22 ${pad.t + ph / 2})" text-anchor="middle" font-size="12" font-weight="600" fill="var(--text)">R4 Strict Top-1 Recovery (%)</text>`;
        s += `<text x="${pad.l + pw / 2}" y="${h - 14}" text-anchor="middle" font-size="12" font-weight="600" fill="var(--text)">Exploratory Wotan Biweight Detrending Setting (Baseline = 0.5d unmasked)</text>`;

        settings.forEach((st, si) => {
          const gx = pad.l + ((si + 0.5) / settings.length) * pw;
          s += `<text x="${gx}" y="${pad.t + ph + 18}" text-anchor="middle" font-size="10.5" font-weight="700" fill="var(--text)">${esc(st.label)}</text>`;
          ["BLS", "TLS", "ML-A v2"].forEach((det, di) => {
            const row = rows.find((r) => r.setting === st.id && r.detector === det);
            if (!row) return;
            const rate = Number(row.rate_pct);
            const lo = Number(row.boot_ci_lo_pct);
            const hi = Number(row.boot_ci_hi_pct);
            const cx = gx + (di - 1) * 32;
            const bw = 26;
            const bh = (rate / yMax) * ph;
            const by = pad.t + ph - bh;
            const yLo = pad.t + ph - (lo / yMax) * ph;
            const yHi = pad.t + ph - (hi / yMax) * ph;
            const dStr = `${Number(row.delta_vs_05u_pp) >= 0 ? "+" : ""}${num(row.delta_vs_05u_pp)} pp`;
            const extra = isRaw ? "" : `, tau=${num(row.tau_protocol_round, 4)}, B2 eval FAR=${num(row.b2_eval_far_pct, 2)}%`;
            const tip = `${st.id} | ${det}: ${row.k_hits}/478 (${rate.toFixed(2)}%), CI [${lo.toFixed(2)}%, ${hi.toFixed(2)}%], vs 0.5d_u: ${dStr} (McNemar p=${Number(row.mcnemar_p).toExponential(2)}, Holm p=${row.holm_p ? Number(row.holm_p).toExponential(2) : "ref"})${extra}`;
            s += `<g class="hover-target" data-tip="${esc(tip)}">`;
            s += `<rect x="${cx - bw / 2}" y="${by}" width="${bw}" height="${Math.max(bh, 2)}" fill="${COLORS[det]}" opacity="0.88" rx="2"/>`;
            s += `<line x1="${cx}" y1="${yLo}" x2="${cx}" y2="${yHi}" stroke="var(--text)" stroke-width="1.5"/>`;
            s += drawMarker(det, cx, Math.max(by - 7, pad.t + 6), 3.4, COLORS[det]);
            s += `<text x="${cx}" y="${Math.max(yHi - 4, pad.t + 11)}" text-anchor="middle" font-size="9" font-weight="700" fill="var(--text)">${rate.toFixed(1)}</text>`;
            s += `</g>`;
          });
        });

        const sweepRows = rows
          .map((r) => {
            const dStr = r.setting === "W05_unmasked" ? "0.00 pp (ref)" : `${Number(r.delta_vs_05u_pp) >= 0 ? "+" : ""}${num(r.delta_vs_05u_pp)} pp`;
            const pStr = r.setting === "W05_unmasked" ? "ref" : `Mc=${Number(r.mcnemar_p).toExponential(2)}; H=${r.holm_p ? Number(r.holm_p).toExponential(2) : "NA"}`;
            const tauStr = isRaw ? "Raw Top-1" : `${num(r.tau_protocol_round, 4)} (ev ${num(r.b2_eval_far_pct, 2)}%)`;
            return `<tr>
              <td><strong>${esc(r.setting)}</strong></td>
              <td>${esc(r.detector)}</td>
              <td>${esc(tauStr)}</td>
              <td>${esc(r.k_hits)}/${esc(r.n_total)} (${num(r.rate_pct)}%)</td>
              <td>[${num(r.boot_ci_lo_pct)}%, ${num(r.boot_ci_hi_pct)}%]</td>
              <td>${esc(dStr)}</td>
              <td>${esc(pStr)}</td>
            </tr>`;
          })
          .join("");

        const contrastRows = D.detrending_detector_contrasts_v2o
          .map(
            (r) => `<tr>
              <td><strong>${esc(r.setting)}</strong></td>
              <td>${esc(r.contrast)}</td>
              <td>${esc(r.k_det1)} vs ${esc(r.k_det2)} (${num(r.delta_pp)} pp)</td>
              <td>[${num(r.boot_ci_lo_pp)}, ${num(r.boot_ci_hi_pp)}]</td>
              <td>Mc=${Number(r.mcnemar_p).toExponential(2)}; H=${Number(r.holm_p).toExponential(2)}</td>
              <td>${esc(r.ranking_matched5)}</td>
            </tr>`
          )
          .join("");

        return `
          <div class="svg-wrap">${svgFrame(w, h, s)}</div>
          <h3>Exploratory Recovery vs 0.5d Unmasked (${esc(modeTxt)})</h3>
          <div class="table-wrap"><table class="data-table">
            <thead><tr><th>Setting</th><th>Detector</th><th>Tau (B2 Eval FAR)</th><th>R4 Recovery</th><th>Host Boot CI</th><th>Delta vs 0.5d_u</th><th>p (McNemar; Holm)</th></tr></thead>
            <tbody>${sweepRows}</tbody>
          </table></div>
          <h3>Exploratory Matched-5% Detector Contrasts &amp; Ranking (Holm family=12)</h3>
          <div class="table-wrap"><table class="data-table">
            <thead><tr><th>Setting</th><th>Contrast</th><th>Counts (Delta)</th><th>Host Boot CI (pp)</th><th>p (McNemar; Holm)</th><th>Matched-5% Ranking</th></tr></thead>
            <tbody>${contrastRows}</tbody>
          </table></div>`;
      },
    },
    {
      id: "V14",
      short: "V14 Exploratory ML-B",
      title: "V14 (EXPLORATORY): ML-B Feature Ablation vs Frozen Baselines on R4 (N=478, Post Hoc)",
      badge: "EXPLORATORY",
      sources: [
        "reports/paper_inputs/tables_v2/ml_b_r4_matched_far_v2p.csv",
        "reports/paper_inputs/tables_v2/ml_b_r4_contrasts_v2p.csv",
        "reports/paper_inputs/tables_v2/ml_b_reranking_vs_frontend_v2p.csv",
        "reports/paper_inputs/tables_v2/ml_b_per_seed_variability_v2p.csv",
        "reports/paper_inputs/tables_v2/ml_b_r4_control_far_v2p.csv",
        "reports/paper_inputs/tables_v2/protocol_deviation_ledger_v2q.csv",
      ],
      caption: () => {
        const rows = D.ml_b_r4_matched_far_v2p || [];
        const getM5 = (det) => rows.find((r) => r.operating_point === "Matched 5.0% FAR" && r.detector === det);
        const b = getM5("BLS"), t = getM5("TLS"), a = getM5("ML-A v2"), m1 = getM5("ML-B1"), m0 = getM5("ML-B0");
        const cBls = (D.ml_b_r4_contrasts_v2p || []).find((r) => Number(r.target_far) === 0.05 && r.contrast === "ML-B1 vs BLS");
        const cM0 = (D.ml_b_r4_contrasts_v2p || []).find((r) => Number(r.target_far) === 0.05 && r.contrast === "ML-B1 vs ML-B0");
        return `EXPLORATORY (post hoc; pre-registered ML_B_Preregistration_v2p.md, DEV-25). Adding 8 TRAIN-standardized BLS features raises matched-5% FAR recovery from ML-A v2 ${a.k_hits}/478 (${num(a.rate_pct)}%) to ML-B1 ${m1.k_hits}/478 (${num(m1.rate_pct)}%), while features-only linear control ML-B0 reaches ${m0.k_hits}/478 (${num(m0.rate_pct)}%) vs BLS ${b.k_hits}/478 (${num(b.rate_pct)}%) and TLS ${t.k_hits}/478 (${num(t.rate_pct)}%). ML-B1 does not beat BLS (${num(cBls.delta_pp)} pp, p=${Number(cBls.mcnemar_p).toFixed(3)}) or ML-B0 (${num(cM0.delta_pp)} pp, p=${Number(cM0.mcnemar_p).toFixed(3)}).`;
      },
      controls: () => `
        <div class="controls-bar">
          <label for="sel-v14-far">Contrasts Table FAR Filter:</label>
          <select id="sel-v14-far">
            <option value="0.05" ${state.v14Far === "0.05" ? "selected" : ""}>Matched 5.0% FAR (7 contrasts, Holm fam=7)</option>
            <option value="0.01" ${state.v14Far === "0.01" ? "selected" : ""}>Matched 1.0% FAR (7 contrasts)</option>
            <option value="0.025" ${state.v14Far === "0.025" ? "selected" : ""}>Matched 2.5% FAR (7 contrasts)</option>
            <option value="0.1" ${state.v14Far === "0.1" ? "selected" : ""}>Matched 10.0% FAR (7 contrasts)</option>
            <option value="ALL" ${state.v14Far === "ALL" ? "selected" : ""}>All 4 FAR Levels (28 contrasts, Holm fam=28)</option>
          </select>
        </div>`,
      bindControls: (rerender) => {
        const el = document.getElementById("sel-v14-far");
        if (el) el.onchange = () => { state.v14Far = el.value; rerender(); };
      },
      render: () => {
        const dets = ["BLS", "TLS", "ML-A v2", "ML-B1", "ML-B0"];
        const ops = [
          { id: "Matched 1.0% FAR", label: "Matched 1.0% FAR" },
          { id: "Matched 2.5% FAR", label: "Matched 2.5% FAR" },
          { id: "Matched 5.0% FAR", label: "Matched 5.0% FAR" },
          { id: "Matched 10.0% FAR", label: "Matched 10.0% FAR" },
          { id: "Raw Top-1", label: "Raw Top-1 (Ungated)" },
        ];
        const mfRows = D.ml_b_r4_matched_far_v2p || [];
        const w = 960, h = 420, pad = { l: 74, r: 28, t: 54, b: 68 };
        const pw = w - pad.l - pad.r, ph = h - pad.t - pad.b;
        const yMax = 68;
        let s = legendSvg(dets, pad.l, 22);
        for (let yv = 0; yv <= 60; yv += 15) {
          const yy = pad.t + ph - (yv / yMax) * ph;
          s += `<line x1="${pad.l}" y1="${yy}" x2="${w - pad.r}" y2="${yy}" stroke="var(--grid)"/>`;
          s += `<text x="${pad.l - 8}" y="${yy + 4}" text-anchor="end" font-size="11" fill="var(--axis)">${yv}%</text>`;
        }
        s += `<line x1="${pad.l}" y1="${pad.t}" x2="${pad.l}" y2="${pad.t + ph}" stroke="var(--axis)"/>`;
        s += `<line x1="${pad.l}" y1="${pad.t + ph}" x2="${w - pad.r}" y2="${pad.t + ph}" stroke="var(--axis)"/>`;
        s += `<text x="22" y="${pad.t + ph / 2}" transform="rotate(-90 22 ${pad.t + ph / 2})" text-anchor="middle" font-size="12" font-weight="600" fill="var(--text)">R4 Strict Top-1 Recovery (%)</text>`;
        s += `<text x="${pad.l + pw / 2}" y="${h - 14}" text-anchor="middle" font-size="12" font-weight="600" fill="var(--text)">B2-Calibrated Operating Point (protocol_round, N_cal=539) &amp; Ungated Raw Top-1</text>`;

        ops.forEach((op, oi) => {
          const gx = pad.l + ((oi + 0.5) / ops.length) * pw;
          s += `<text x="${gx}" y="${pad.t + ph + 18}" text-anchor="middle" font-size="10.5" font-weight="700" fill="var(--text)">${esc(op.label)}</text>`;
          dets.forEach((det, di) => {
            const row = mfRows.find((r) => r.operating_point === op.id && r.detector === det);
            if (!row) return;
            const rate = Number(row.rate_pct);
            const lo = Number(row.boot_ci_lo_pct);
            const hi = Number(row.boot_ci_hi_pct);
            const cx = gx + (di - 2) * 26;
            const bw = 21;
            const bh = (rate / yMax) * ph;
            const by = pad.t + ph - bh;
            const yLo = pad.t + ph - (lo / yMax) * ph;
            const yHi = pad.t + ph - (hi / yMax) * ph;
            const tauTxt = row.tau_protocol_round ? `, tau=${num(row.tau_protocol_round, 4)}, B2 eval FAR=${num(row.b2_eval_far_pct, 2)}%` : " (ungated)";
            const tip = `${op.label} | ${det} (seed=${row.seed_used}): ${row.k_hits}/478 (${rate.toFixed(2)}%), CI [${lo.toFixed(2)}%, ${hi.toFixed(2)}%]${tauTxt}`;
            s += `<g class="hover-target" data-tip="${esc(tip)}">`;
            s += `<rect x="${cx - bw / 2}" y="${by}" width="${bw}" height="${Math.max(bh, 2)}" fill="${COLORS[det]}" opacity="0.88" rx="2"/>`;
            s += `<line x1="${cx}" y1="${yLo}" x2="${cx}" y2="${yHi}" stroke="var(--text)" stroke-width="1.4"/>`;
            s += drawMarker(det, cx, Math.max(by - 7, pad.t + 6), 3.1, COLORS[det]);
            s += `<text x="${cx}" y="${Math.max(yHi - 4, pad.t + 11)}" text-anchor="middle" font-size="8.5" font-weight="700" fill="var(--text)">${rate.toFixed(1)}</text>`;
            s += `</g>`;
          });
        });

        const contrastAll = D.ml_b_r4_contrasts_v2p || [];
        const contrastFilt = state.v14Far === "ALL" ? contrastAll : contrastAll.filter((r) => Math.abs(Number(r.target_far) - Number(state.v14Far)) < 1e-9);
        const contrastHtml = contrastFilt
          .map((r) => {
            const h7 = r.holm_p_fam7_at_5pct ? Number(r.holm_p_fam7_at_5pct).toExponential(2) : "-";
            const h28 = r.holm_p_fam28_all_fars ? Number(r.holm_p_fam28_all_fars).toExponential(2) : "-";
            return `<tr>
              <td>${num(r.target_far_pct, 1)}%</td>
              <td><strong>${esc(r.contrast)}</strong></td>
              <td>${esc(r.k_det1)} vs ${esc(r.k_det2)}</td>
              <td>${Number(r.delta_pp) >= 0 ? "+" : ""}${num(r.delta_pp)} pp [${num(r.boot_ci_lo_pp)}, ${num(r.boot_ci_hi_pp)}]</td>
              <td>Mc=${Number(r.mcnemar_p).toExponential(2)}; H7=${esc(h7)}; H28=${esc(h28)}</td>
              <td>${esc(r.outcome_note)}</td>
            </tr>`;
          })
          .join("");

        const rerankHtml = (D.ml_b_reranking_vs_frontend_v2p || [])
          .map((r) => `<tr>
            <td><strong>${esc(r.reranker)}</strong></td>
            <td>${esc(r.frontend_k)}/478 (${num(r.frontend_pct)}%)</td>
            <td>${esc(r.reranker_k)}/478 (${num(r.reranker_pct)}%)</td>
            <td>${esc(r.promotions_b)} / ${esc(r.demotions_c)} (net ${Number(r.net_promotions) >= 0 ? "+" : ""}${esc(r.net_promotions)})</td>
            <td>${Number(r.delta_pp) >= 0 ? "+" : ""}${num(r.delta_pp)} pp [${num(r.boot_ci_lo_pp)}, ${num(r.boot_ci_hi_pp)}]</td>
            <td>${Number(r.mcnemar_p).toExponential(2)}</td>
          </tr>`)
          .join("");

        const seedHtml = (D.ml_b_per_seed_variability_v2p || [])
          .map((r) => `<tr>
            <td><strong>${esc(r.model)}</strong></td>
            <td>${esc(r.seed)} ${String(r.selected_on_r3_val) === "True" ? "(SELECTED)" : ""}</td>
            <td>${esc(r.r3_val_strict01_k)}/238 (${num(r.r3_val_strict01_pct)}%)</td>
            <td>${num(r.r3_val_candidate_auc, 4)}</td>
            <td>${num(r.b2_cal_tau_5pct, 4)} (B2 eval ${num(r.b2_eval_far_5pct, 2)}%)</td>
            <td>${esc(r.r4_raw_top1_k)}/478 (${num(r.r4_raw_top1_pct)}%)</td>
            <td>${esc(r.r4_matched5_k)}/478 (${num(r.r4_matched5_pct)}%)</td>
          </tr>`)
          .join("");

        return `
          <div class="svg-wrap">${svgFrame(w, h, s)}</div>
          <h3>Exploratory Matched-FAR Paired Contrasts (McNemar Exact &amp; Holm-Bonferroni)</h3>
          <div class="table-wrap"><table class="data-table">
            <thead><tr><th>Target FAR</th><th>Contrast</th><th>Counts</th><th>Delta (Host Boot 95% CI)</th><th>p-values</th><th>Outcome Note</th></tr></thead>
            <tbody>${contrastHtml}</tbody>
          </table></div>
          <h3>Raw Top-1 Re-Ranking vs 4-Duration BLS Frontend (Strict &le;1%)</h3>
          <p class="view-caption">Post hoc design finalized after ML-A v2's confirmatory R4 results were known. ML-B1 raw Top-1 vs frontend: 14 promotions / 28 demotions (net -14, p=0.0436 uncorrected).</p>
          <div class="table-wrap"><table class="data-table">
            <thead><tr><th>Re-ranker</th><th>Frontend Top-1</th><th>Re-ranker Top-1</th><th>Promotions / Demotions</th><th>Paired Delta (95% CI)</th><th>McNemar p</th></tr></thead>
            <tbody>${rerankHtml}</tbody>
          </table></div>
          <h3>Exploratory 5-Seed Variability Log (R3 Val Selection &amp; R4 Exploratory Evaluation)</h3>
          <p class="view-caption">Note: ML-B0 is a deterministic L2 logistic regression, so its 5 seeds are identical and carry no variance information.</p>
          <div class="table-wrap"><table class="data-table">
            <thead><tr><th>Model</th><th>Seed</th><th>R3 Val Strict &le;1%</th><th>R3 Val AUC</th><th>B2 Cal 5% Tau (Eval FAR)</th><th>R4 Raw Top-1</th><th>R4 Matched 5%</th></tr></thead>
            <tbody>${seedHtml}</tbody>
          </table></div>`;
      },
    },
  ];

  // =========================================================================
  // RENDERING & INTERACTION
  // =========================================================================
  function buildCardHtml(view, isPrint = false) {
    const ctrl = !isPrint && view.controls ? view.controls() : "";
    return `
      <div class="view-header">
        <div class="view-title-block">
          <h2>${esc(view.title)}</h2>
        </div>
        <span class="${badgeClass(view.badge)}">${esc(view.badge)}</span>
      </div>
      <p class="view-caption">${esc(view.caption())}</p>
      ${ctrl}
      ${view.render()}
      <div class="view-footer">Sources: ${esc(shaFooter(view.sources))}</div>
    `;
  }

  function bindTooltips(container) {
    const tipEl = document.getElementById("tooltip");
    container.querySelectorAll(".hover-target").forEach((el) => {
      el.addEventListener("mousemove", (e) => {
        tipEl.textContent = el.getAttribute("data-tip") || "";
        tipEl.classList.remove("hidden");
        const x = Math.min(window.innerWidth - 340, e.clientX + 14);
        const y = Math.min(window.innerHeight - 90, e.clientY + 14);
        tipEl.style.left = `${Math.max(8, x)}px`;
        tipEl.style.top = `${Math.max(8, y)}px`;
      });
      el.addEventListener("mouseleave", () => {
        tipEl.classList.add("hidden");
      });
    });
  }

  function renderTabs() {
    const nav = document.getElementById("view-tabs");
    nav.innerHTML = VIEWS.map(
      (v, i) => `<button type="button" class="tab-btn ${!overviewMode && i === currentIdx ? "active" : ""}" data-idx="${i}">
        <span>${esc(v.short)}</span>
      </button>`
    ).join("");
    nav.querySelectorAll(".tab-btn").forEach((btn) => {
      btn.onclick = () => {
        overviewMode = false;
        currentIdx = Number(btn.getAttribute("data-idx"));
        renderAll();
      };
    });
  }

  function renderAll() {
    document.getElementById("bench-title").textContent = D.metadata.title;
    document.getElementById("view-counter").textContent = `${currentIdx + 1} / ${VIEWS.length}`;
    document.getElementById("btn-overview").classList.toggle("active", overviewMode);
    renderTabs();

    const single = document.getElementById("single-view-container");
    const grid = document.getElementById("overview-grid");

    if (overviewMode) {
      single.classList.add("hidden");
      grid.classList.remove("hidden");
      grid.innerHTML = VIEWS.map(
        (v, idx) => `<article class="mini-card" data-idx="${idx}">
          <div class="view-header"><strong>${esc(v.short)}</strong><span class="${badgeClass(v.badge)}">${esc(v.badge)}</span></div>
          <p class="view-caption">${esc(v.caption())}</p>
        </article>`
      ).join("");
      grid.querySelectorAll(".mini-card").forEach((card) => {
        card.onclick = () => {
          overviewMode = false;
          currentIdx = Number(card.getAttribute("data-idx"));
          renderAll();
        };
      });
    } else {
      grid.classList.add("hidden");
      single.classList.remove("hidden");
      const v = VIEWS[currentIdx];
      single.innerHTML = buildCardHtml(v, false);
      if (v.bindControls) v.bindControls(renderAll);
      bindTooltips(single);
    }
  }

  function renderPrintLayout() {
    const pCont = document.getElementById("print-all-container");
    pCont.innerHTML = VIEWS.map((v) => `<article class="print-card">${buildCardHtml(v, true)}</article>`).join("");
  }

  function getActiveSvgElement() {
    return document.querySelector("#single-view-container svg");
  }

  function serializeActiveSvg() {
    const svg = getActiveSvgElement();
    if (!svg) return null;
    const clone = svg.cloneNode(true);
    const bg = getComputedStyle(document.body).getPropertyValue("--surface").trim() || "#ffffff";
    const textCol = getComputedStyle(document.body).getPropertyValue("--text").trim() || "#0f172a";
    const resolvedStyle = document.createElementNS("http://www.w3.org/2000/svg", "style");
    resolvedStyle.textContent = `
      svg { background: ${bg}; font-family: system-ui, sans-serif; color: ${textCol}; }
      .hover-target text, .svg-legend text { fill: ${textCol}; }
    `;
    clone.insertBefore(resolvedStyle, clone.firstChild);
    let raw = new XMLSerializer().serializeToString(clone);
    const vars = {
      "var(--c-bls)": HEX_COLORS.BLS,
      "var(--c-tls)": HEX_COLORS.TLS,
      "var(--c-mla)": HEX_COLORS["ML-A v2"],
      "var(--c-mlb1)": HEX_COLORS["ML-B1"],
      "var(--c-mlb0)": HEX_COLORS["ML-B0"],
      "var(--c-ref)": HEX_COLORS.REF,
      "var(--c-muted)": HEX_COLORS.MUTED,
      "var(--text)": textCol,
      "var(--text-muted)": "#64748b",
      "var(--axis)": "#334155",
      "var(--grid)": "#e2e8f0",
      "var(--surface-alt)": "#f1f5f9",
    };
    Object.entries(vars).forEach(([k, val]) => {
      raw = raw.split(k).join(val);
    });
    return raw;
  }

  function downloadSvg() {
    const raw = serializeActiveSvg();
    if (!raw) return;
    const blob = new Blob([raw], { type: "image/svg+xml;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `exoai_tess_${VIEWS[currentIdx].id}.svg`;
    a.click();
    URL.revokeObjectURL(url);
  }

  function downloadPng() {
    const raw = serializeActiveSvg();
    const svg = getActiveSvgElement();
    if (!raw || !svg) return;
    const vb = svg.viewBox.baseVal;
    const w = vb && vb.width ? vb.width : 960;
    const h = vb && vb.height ? vb.height : 400;
    const img = new Image();
    const blob = new Blob([raw], { type: "image/svg+xml;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    img.onload = () => {
      const canvas = document.createElement("canvas");
      canvas.width = w * 2;
      canvas.height = h * 2;
      const ctx = canvas.getContext("2d");
      ctx.fillStyle = "#ffffff";
      ctx.fillRect(0, 0, canvas.width, canvas.height);
      ctx.drawImage(img, 0, 0, canvas.width, canvas.height);
      URL.revokeObjectURL(url);
      const a = document.createElement("a");
      a.href = canvas.toDataURL("image/png");
      a.download = `exoai_tess_${VIEWS[currentIdx].id}.png`;
      a.click();
    };
    img.src = url;
  }

  function renderGlossary() {
    const list = document.getElementById("glossary-list");
    list.innerHTML = (D.glossary || [])
      .map(
        (g) => `<div class="glossary-item">
          <h3>${esc(g.term)}</h3>
          <div class="glossary-src">${esc(g.source)}</div>
          <pre class="glossary-quote">${esc(g.quote)}</pre>
        </div>`
      )
      .join("");
  }

  function toggleGlossary(force) {
    const dr = document.getElementById("glossary-drawer");
    const open = force !== undefined ? force : dr.classList.contains("hidden");
    dr.classList.toggle("hidden", !open);
    dr.setAttribute("aria-hidden", open ? "false" : "true");
  }

  function toggleFullscreen() {
    document.body.classList.toggle("presentation-fs");
    if (!document.fullscreenElement && document.documentElement.requestFullscreen) {
      document.documentElement.requestFullscreen().catch(() => {});
    } else if (document.fullscreenElement && document.exitFullscreen) {
      document.exitFullscreen().catch(() => {});
    }
  }

  function bindUi() {
    document.getElementById("btn-prev").onclick = () => {
      overviewMode = false;
      currentIdx = (currentIdx - 1 + VIEWS.length) % VIEWS.length;
      renderAll();
    };
    document.getElementById("btn-next").onclick = () => {
      overviewMode = false;
      currentIdx = (currentIdx + 1) % VIEWS.length;
      renderAll();
    };
    document.getElementById("btn-overview").onclick = () => {
      overviewMode = !overviewMode;
      renderAll();
    };
    document.getElementById("btn-glossary").onclick = () => toggleGlossary();
    document.getElementById("btn-close-glossary").onclick = () => toggleGlossary(false);
    document.getElementById("btn-dl-svg").onclick = downloadSvg;
    document.getElementById("btn-dl-png").onclick = downloadPng;
    document.getElementById("btn-print").onclick = () => {
      renderPrintLayout();
      window.print();
    };
    document.getElementById("btn-fullscreen").onclick = toggleFullscreen;

    document.addEventListener("keydown", (e) => {
      if (e.target && (e.target.tagName === "SELECT" || e.target.tagName === "INPUT")) return;
      if (e.key === "ArrowLeft") {
        overviewMode = false;
        currentIdx = (currentIdx - 1 + VIEWS.length) % VIEWS.length;
        renderAll();
      } else if (e.key === "ArrowRight") {
        overviewMode = false;
        currentIdx = (currentIdx + 1) % VIEWS.length;
        renderAll();
      } else if (e.key === "f" || e.key === "F") {
        toggleFullscreen();
      } else if (e.key === "p" || e.key === "P") {
        renderPrintLayout();
        window.print();
      } else if (e.key === "o" || e.key === "O") {
        overviewMode = !overviewMode;
        renderAll();
      } else if (e.key === "g" || e.key === "G") {
        toggleGlossary();
      } else if (e.key === "Escape") {
        toggleGlossary(false);
      }
    });

    window.addEventListener("beforeprint", renderPrintLayout);
    window.__VIZ_API__ = {
      getViewCount: () => VIEWS.length,
      setView: (idx) => {
        overviewMode = false;
        currentIdx = Math.max(0, Math.min(VIEWS.length - 1, idx));
        renderAll();
      },
      setOverview: (flag) => {
        overviewMode = Boolean(flag);
        renderAll();
      },
      toggleGlossary,
    };
  }

  renderGlossary();
  bindUi();
  renderAll();
})();
