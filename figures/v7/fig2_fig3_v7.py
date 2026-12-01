"""Figures 2 and 3 (v8): Full-freedom Nature editorial upgrade — zero grey text, visual sub-strips, deep frozen data."""
from __future__ import annotations

import json
from collections import Counter, defaultdict
from decimal import Decimal, ROUND_HALF_UP

import numpy as np
from scipy.stats import gaussian_kde
from matplotlib.lines import Line2D
from matplotlib.patches import Patch, Polygon, Rectangle

from theme_v7 import (
    BG_TINT, BLACK, CONFIRMED, CRITIQUE, DOMAIN_COLORS, FG_DATA, INSUFFICIENT,
    NEGATIVE, OUT_SCOPE, OUTCOME_SPEC, RULE_LIGHT, RULE_MED, SD, SHORT_NAMES,
    SUSPECTED, TOPICS, MMCanvas, apply_nature_style, audit_and_save,
    cohen_kappa, read_csv, style_classic_ax, tint, wilson_ci,
)


def _ratio_str(num: int, den: int) -> str:
    return str((Decimal(num) / Decimal(den)).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP))


def build_figure2() -> dict:
    apply_nature_style()
    H = 158.0
    c = MMCanvas(H)

    const_rows = {r['topic']: {k: int(v) for k, v in r.items() if k != 'topic'}
                  for r in read_csv(FG_DATA / 'construction_final.csv')}
    accum_rows = read_csv(FG_DATA / 'construction_accumulation.csv')
    ci_rows = read_csv(SD / 'construction_completed_20261101/citation_instances.csv')
    recall_data = json.loads((SD / 'construction_recall_20261103/SUMMARY.json').read_text())
    review_data = json.loads((SD / 'human_comment_recheck/color_review_summary_20261029.json').read_text())['cohorts']

    tot_proc = sum(const_rows[t]['processed_candidates'] for t in TOPICS)
    tot_ret = sum(const_rows[t]['final_confirmed'] for t in TOPICS)
    tot_match = sum(const_rows[t]['released_benchmark_linked'] for t in TOPICS)
    tot_new = tot_ret - tot_match
    tot_zs_match = sum(const_rows[t]['zero_shot_benchmark_linked'] for t in TOPICS)
    tot_enc_bench = sum(const_rows[t]['processed_benchmark_linked'] for t in TOPICS)
    assert (tot_proc, tot_ret, tot_match, tot_new, tot_zs_match, tot_enc_bench) == (2122, 1000, 594, 406, 749, 861)

    per_entry = defaultdict(lambda: defaultdict(int))
    for r in ci_rows:
        if r['excluded_database_or_tool'].lower() == 'false':
            assert r['source_and_attributed_text_verified'].lower() == 'true'
            per_entry[r['topic']][r['case_id']] += 1
    assert sum(sum(d.values()) for d in per_entry.values()) == 7689
    assert all(len(per_entry[t]) == 200 for t in TOPICS)

    # ================================================================
    # Panel a: Accumulation trajectories with subtle 1:1–2:1 efficiency corridor
    # ================================================================
    c.panel_letter(2.0, 3.5, 'a')
    ax_a = c.ax(15.0, 10.5, 70.0, 52.0)
    style_classic_ax(ax_a)

    # Subtle shaded 1:1–2:1 efficiency zone
    ax_a.add_patch(Polygon([(0, 0), (200, 200), (400, 200)], closed=True,
                           fc='#F3F6FA', ec='none', zorder=0))

    for mult, lbl in [(1, '1:1'), (2, '2:1'), (3, '3:1')]:
        ax_a.plot([0, 200 * mult], [0, 200], color=RULE_MED, lw=0.6, ls=':', zorder=1)
        ax_a.text(200 * mult, 205, lbl, color=BLACK, fontsize=6.5, ha='center', va='bottom', zorder=5)
    ax_a.axhline(200, color=BLACK, lw=0.65, ls='--', zorder=1)

    for i, t in enumerate(TOPICS):
        sub = [r for r in accum_rows if r['topic'] == t]
        xs = [0] + [int(r['processed_records']) for r in sub]
        ys = [0] + [int(r['retained_rows']) for r in sub]
        assert ys[-1] == 200
        ax_a.step(xs, ys, where='post', color=DOMAIN_COLORS[i], lw=1.45, zorder=3)
        ax_a.plot(xs[-1], 200, 'o', ms=4.4, mfc=DOMAIN_COLORS[i], mec=BLACK, mew=0.6, zorder=5)

    ax_a.set(xlim=(0, 745), ylim=(0, 222), xticks=[0, 200, 400, 600], yticks=[0, 50, 100, 150, 200],
             xlabel='Processed candidate records', ylabel='Retained entries')

    # Hairline-separated legend with Total row (pure black, zero floating banner)
    lx, ly_top, dy = 408.0, 98.0, 14.8
    for i, t in enumerate(TOPICS):
        r = const_rows[t]
        yy = ly_top - i * dy
        ax_a.plot([lx, lx + 26], [yy, yy], color=DOMAIN_COLORS[i], lw=1.6, solid_capstyle='round', zorder=6)
        ax_a.text(lx + 34, yy, f"{SHORT_NAMES[i]} ({r['processed_candidates']}; {_ratio_str(r['processed_candidates'], 200)}×)",
                  color=BLACK, fontsize=6.35, va='center', ha='left', zorder=6)
    rule_y = ly_top - 4 * dy - 8.0
    ax_a.plot([lx, 738], [rule_y, rule_y], color=BLACK, lw=0.55, zorder=6)
    ax_a.text(lx, rule_y - 8.0, f"Total: {tot_proc:,} → {tot_ret:,} ({_ratio_str(tot_proc, tot_ret)}×)",
              color=BLACK, fontsize=6.4, fontweight='bold', va='center', ha='left', zorder=6)

    # ================================================================
    # Panel b: Composition bars + ALIGNED VISUAL BENCHMARK-RETENTION LOLLIPOP STRIP!
    # ================================================================
    c.panel_letter(93.0, 3.5, 'b')
    ax_b = c.ax(108.5, 17.5, 41.5, 45.0)
    style_classic_ax(ax_b, left=False, bottom=True)

    leg_handles = [
        Patch(fc='#2B2F36', ec=BLACK, lw=0.55, label=f'Matched ({tot_match})'),
        Patch(fc='#EAEDF1', ec=BLACK, lw=0.55, label=f'New ({tot_new})'),
        Line2D([], [], ls='', marker='D', ms=4.4, mfc='white', mec=BLACK, mew=1.0,
               label=f'Zero-shot ({tot_zs_match})'),
    ]
    ax_b.legend(handles=leg_handles, loc='lower left', bbox_to_anchor=(-0.22, 1.03),
                ncol=3, fontsize=6.25, handlelength=1.0, handletextpad=0.3, columnspacing=0.8,
                frameon=False, labelcolor=BLACK)

    # Aligned visual Benchmark-Retention strip right beside Panel b!
    ax_br = c.ax(159.5, 17.5, 21.0, 45.0)
    style_classic_ax(ax_br, left=True, bottom=True)
    ov_ret = 100.0 * tot_match / tot_enc_bench
    ax_br.axvline(ov_ret, color=BLACK, lw=0.65, ls='--', zorder=1)
    ax_br.text(50.0, -0.78, 'Bench. ret. (%)', color=BLACK, fontsize=6.1, fontweight='bold',
               ha='center', va='bottom', clip_on=False)

    for i, t in enumerate(TOPICS):
        r = const_rows[t]
        m = r['released_benchmark_linked']
        nw = 200 - m
        zs = r['zero_shot_benchmark_linked']
        ret_pct = 100.0 * m / r['processed_benchmark_linked']
        col = DOMAIN_COLORS[i]

        ax_b.barh(i, m, height=0.62, color=col, edgecolor=BLACK, linewidth=0.55, zorder=2)
        ax_b.barh(i, nw, left=m, height=0.62, color=tint(col, 0.22), edgecolor=BLACK, linewidth=0.55, zorder=2)
        ax_b.plot(zs, i, 'D', ms=4.6, mfc='white', mec=BLACK, mew=1.0, zorder=5)

        ax_b.text(m / 2, i, str(m), color='white', fontsize=6.4, fontweight='bold',
                  ha='center', va='center', zorder=4)
        if t == 'microbial_natural_products':
            ax_b.text(158.0, i, f'+{nw}', color=BLACK, fontsize=6.3, ha='center', va='center', zorder=4)
        elif nw >= 45:
            ax_b.text(m + nw / 2, i, f'+{nw}', color=BLACK, fontsize=6.3, ha='center', va='center', zorder=4)
        else:
            ax_b.text(204.5, i, f'+{nw}', color=BLACK, fontsize=6.0, ha='left', va='center', zorder=5, clip_on=False)

        # Visual benchmark retention lollipop in ax_br (white knockout keeps 60% crisp over 69.0% dashed line!)
        ax_br.plot([0, ret_pct], [i, i], color=col, lw=1.45, solid_capstyle='round', zorder=3)
        ax_br.plot(ret_pct, i, 'o', ms=4.3, mfc=col, mec=BLACK, mew=0.55, zorder=5)
        ax_br.text(ret_pct + 4.8, i, f'{ret_pct:.0f}%', color=BLACK, fontsize=6.05,
                   ha='left', va='center', clip_on=False, zorder=6,
                   bbox=dict(boxstyle='square,pad=0.05', fc='white', ec='none'))

    ax_b.set(xlim=(0, 200), ylim=(4.7, -0.6), xticks=[0, 50, 100, 150, 200], yticks=range(5),
             xlabel='Retained entries per topic')
    ax_b.set_yticklabels(SHORT_NAMES, fontsize=7.0, color=BLACK)

    ax_br.set(xlim=(0, 106), ylim=(4.7, -0.6), xticks=[0, 50, 100], yticks=range(5),
              xlabel=f'Overall {ov_ret:.1f}%')
    ax_br.set_yticklabels([])
    ax_br.tick_params(axis='y', length=0)
    ax_br.tick_params(axis='x', labelsize=6.5)

    # ================================================================
    # Panel c: Per-entry verified primary paper distributions (all 1,000 entries!)
    # ================================================================
    c.panel_letter(2.0, 79.0, 'c')
    ax_c = c.ax(15.0, 94.0, 68.0, 52.0)
    style_classic_ax(ax_c)

    # Subtle coral baseline cue along y = 0 for Zero-shot
    ax_c.axhspan(0.0, 0.85, color=tint(NEGATIVE, 0.08), zorder=0)

    rng = np.random.default_rng(42)
    overall_mean = 7689 / 1000.0
    ax_c.axhline(overall_mean, color=BLACK, lw=0.65, ls='--', zorder=1)
    ax_c.text(4.68, overall_mean, f'Mean\n{overall_mean:.1f}', color=BLACK,
              fontsize=6.2, ha='left', va='center', linespacing=1.05, clip_on=False, zorder=6)

    for i, t in enumerate(TOPICS):
        vals = np.array(list(per_entry[t].values()), dtype=float)
        col = DOMAIN_COLORS[i]
        jx = i - 0.17 + rng.uniform(-0.08, 0.08, size=len(vals))
        ax_c.scatter(jx, vals, s=3.8, color=col, alpha=0.28, edgecolors='none', zorder=2)

        grid = np.linspace(max(1.0, vals.min()), vals.max(), 160)
        kde = gaussian_kde(vals, bw_method=0.38)(grid)
        kde = kde / kde.max() * 0.28
        ax_c.fill_betweenx(grid, i + 0.02, i + 0.02 + kde, color=tint(col, 0.35),
                           edgecolor=BLACK, lw=0.5, zorder=3)

        q25, q50, q75 = np.percentile(vals, [25, 50, 75])
        mn = float(np.mean(vals))
        # Crisp IQR box + white median tick + domain-colored mean diamond
        ax_c.add_patch(Rectangle((i - 0.025, q25), 0.09, q75 - q25, fc=tint(col, 0.72), ec=BLACK, lw=0.55, zorder=4))
        ax_c.plot([i - 0.025, i + 0.065], [q50, q50], color='white', lw=1.1, zorder=5)
        ax_c.plot(i + 0.02, mn, 'D', ms=4.8, mfc=col, mec=BLACK, mew=0.65, zorder=6)
        ax_c.text(i + 0.02, vals.max() + 1.1, f'{mn:.1f}', color=BLACK, fontsize=6.6,
                  fontweight='bold', ha='center', va='bottom', zorder=6)

        ax_c.plot(i, 0.0, 's', ms=4.4, mfc='white', mec=NEGATIVE, mew=1.0, zorder=6, clip_on=False)

    ax_c.set(xlim=(-0.55, 4.65), ylim=(0, 38.5), xticks=range(5),
             yticks=[0, 10, 20, 30], ylabel='Verified papers per entry')
    ax_c.set_xticklabels(SHORT_NAMES, fontsize=7.0, color=BLACK)

    leg_c = [
        Line2D([], [], ls='', marker='D', ms=4.5, mfc=BLACK, mec=BLACK,
               label='DB-Curator mean (7,689/7,689; 100%)'),
        Line2D([], [], ls='', marker='s', ms=4.2, mfc='white', mec=NEGATIVE, mew=1.0,
               label='Zero-shot (0/991; 0%)'),
    ]
    ax_c.legend(handles=leg_c, loc='lower left', bbox_to_anchor=(-0.06, 1.01),
                ncol=1, fontsize=6.35, handletextpad=0.4, labelspacing=0.22, frameon=False, labelcolor=BLACK)

    # ================================================================
    # Panel d: Expert Audit (Precision/Recall CIs + exact fractions + 9-objection bar)
    # ================================================================
    c.panel_letter(93.0, 79.0, 'd')
    ax_d = c.ax(109.0, 94.0, 53.5, 36.0)
    style_classic_ax(ax_d, left=False, bottom=True)

    rec_by_topic = {r['topic']: r for r in recall_data['topic_results']}
    ov = recall_data['overall']
    zs_fit = 100.0 * review_data['zero_shot_250']['agreement'] / review_data['zero_shot_250']['n']
    assert abs(zs_fit - 99.2) < 1e-6

    ax_d.axvline(zs_fit, color=BLACK, lw=0.7, ls='--', zorder=1)
    ax_d.text(104.0, -0.78, 'Accepted', color=BLACK, fontsize=6.1, fontweight='bold',
              ha='left', va='bottom', clip_on=False)

    for i, t in enumerate(TOPICS):
        r = rec_by_topic[t]
        col = DOMAIN_COLORS[i]
        p_val, p_lo, p_hi = wilson_ci(r['TP'], r['TP'] + r['FP'])
        rec_val, rec_lo, rec_hi = wilson_ci(r['TP'], r['TP'] + r['FN'])
        ax_d.plot([p_lo, p_hi], [i - 0.15, i - 0.15], color=col, lw=1.05, zorder=3)
        ax_d.plot(p_val, i - 0.15, 'o', ms=4.4, mfc=col, mec=BLACK, mew=0.55, zorder=5, clip_on=False)
        ax_d.plot([rec_lo, rec_hi], [i + 0.15, i + 0.15], color=col, lw=0.85, ls=':', zorder=2)
        ax_d.plot(rec_val, i + 0.15, 's', ms=3.9, mfc='white', mec=col, mew=0.95, zorder=4, clip_on=False)

        cnt_lbl = f"{r['TP']}/{r['TP'] + r['FP']}"
        if r['FN'] > 0:
            cnt_lbl += f" ({r['TP']}/{r['TP'] + r['FN']})"
        ax_d.text(103.5, i, cnt_lbl, color=BLACK, fontsize=6.0, ha='left', va='center', clip_on=False)

    ax_d.axhline(4.62, color=RULE_LIGHT, lw=0.65, zorder=1)
    op_val, op_lo, op_hi = wilson_ci(ov['TP'], ov['TP'] + ov['FP'])
    or_val, or_lo, or_hi = wilson_ci(ov['TP'], ov['TP'] + ov['FN'])
    ax_d.plot([op_lo, op_hi], [5.12, 5.12], color=BLACK, lw=1.25, zorder=3)
    ax_d.plot(op_val, 5.12, '*', ms=7.2, mfc=BLACK, mec=BLACK, zorder=6)
    ax_d.text(op_lo - 0.7, 5.12, f'{op_val:.1f}%', color=BLACK, fontsize=6.3, fontweight='bold', ha='right', va='center')

    ax_d.plot([or_lo, or_hi], [5.52, 5.52], color=BLACK, lw=1.0, ls=':', zorder=3)
    ax_d.plot(or_val, 5.52, 's', ms=4.1, mfc='white', mec=BLACK, mew=1.0, zorder=6)
    ax_d.text(103.5, 5.32, f"{ov['TP']}/{ov['TP'] + ov['FP']}", color=BLACK, fontsize=6.1,
              fontweight='bold', ha='left', va='center', clip_on=False)

    ax_d.set(xlim=(78.0, 101.2), ylim=(5.9, -0.65),
             xticks=[80, 85, 90, 95, 100], yticks=[0, 1, 2, 3, 4, 5.3],
             xlabel='Expert review (%)')
    ax_d.set_yticklabels(SHORT_NAMES + ['Overall'], fontsize=6.9, color=BLACK)
    ax_d.get_yticklabels()[-1].set_fontweight('bold')

    leg_d = [
        Line2D([], [], ls='', marker='o', ms=4.2, mfc=BLACK, mec=BLACK,
               label=f"Precision ({ov['TP']}/{ov['TP'] + ov['FP']} = {op_val:.1f}%)"),
        Line2D([], [], ls='', marker='s', ms=3.9, mfc='white', mec=BLACK, mew=0.95,
               label=f"Recall ({ov['TP']}/{ov['TP'] + ov['FN']} = {or_val:.1f}%)"),
        Line2D([], [], ls='--', color=BLACK, lw=0.8,
               label='Zero-shot fit (99.2%; 0% verified)'),
    ]
    ax_d.legend(handles=leg_d, loc='lower left', bbox_to_anchor=(-0.20, 1.02),
                ncol=1, fontsize=6.15, handletextpad=0.38, labelspacing=0.16, frameon=False, labelcolor=BLACK)

    c250 = review_data['construction_250_labeled_version']
    n_cls, n_oth = c250['class_level_not_accepted'], c250['other_not_accepted']
    assert (n_cls, n_oth) == (5, 4)

    ax_err = c.ax(109.0, 143.5, 71.0, 7.8)
    ax_err.set(xlim=(0, 9), ylim=(0, 1))
    ax_err.axis('off')
    ax_err.text(0, 1.25, '9/250 not accepted (2 missed in Blood):', color=BLACK,
                fontsize=6.25, fontweight='bold', ha='left', va='bottom')
    ax_err.barh(0.5, n_cls, height=0.82, color=NEGATIVE, edgecolor=BLACK, lw=0.55)
    ax_err.barh(0.5, n_oth, left=n_cls, height=0.82, color=tint(CRITIQUE, 0.30), edgecolor=BLACK, lw=0.55)
    ax_err.text(n_cls / 2, 0.5, '5 class-level', color='white', fontsize=6.2, fontweight='bold', ha='center', va='center')
    ax_err.text(n_cls + n_oth / 2, 0.5, '4 scope / isotope', color=BLACK, fontsize=6.1, ha='center', va='center')

    return audit_and_save(c, 'Figure2')


def build_figure3() -> dict:
    apply_nature_style()
    H = 162.0
    c = MMCanvas(H)

    bench = {r['topic']: r for r in read_csv(FG_DATA / 'benchmark_final.csv')}
    labels = {r['topic']: json.loads(r['final_label_counts']) for r in read_csv(FG_DATA / 'benchmark_labels.csv')}
    review_1887 = read_csv(SD / 'review_cohort_reconciliation_20261109/candidate_level_review_1887.csv')
    op_rows = read_csv(FG_DATA / 'benchmark_operational_current.csv')
    tok_links = read_csv(SD / 'token_analysis_consolidated_20261104/token_review_case_links.csv')
    tok_sum = {(r['topic'], r['outcome']): r for r in read_csv(SD / 'token_analysis_consolidated_20261104/token_review_summary.csv')}

    assert len(review_1887) == len(op_rows) == len(tok_links) == 1887

    # ================================================================
    # Panel a: 5 domains + Pooled (1,887) 6th column!
    # ================================================================
    c.panel_letter(2.0, 3.5, 'a')
    ax_a = c.ax(14.5, 10.5, 75.5, 48.0)
    style_classic_ax(ax_a)

    pooled_counts = Counter()
    for t in TOPICS:
        pooled_counts.update(labels[t])

    bar_specs = [(SHORT_NAMES[i], int(bench[t]['candidates']), labels[t], float(i)) for i, t in enumerate(TOPICS)]
    bar_specs.append(('Pooled', 1887, dict(pooled_counts), 5.35))
    ax_a.axvline(4.68, color=RULE_LIGHT, lw=0.65, ls='--', zorder=1)

    for nm, n, lc, xpos in bar_specs:
        other_sc = lc.get('Out of Scope Matrix or Context', 0) + lc.get('Indirect or Class-Level Only', 0)
        parts = [
            lc['Confirmed'],
            lc.get('Suspected', 0),
            lc.get('Insufficient Direct Evidence', 0),
            lc.get('Explicit Negative Evidence', 0),
            other_sc,
        ]
        assert sum(parts) == n
        bottom = 0.0
        for (key, _, col), v in zip(OUTCOME_SPEC, parts):
            pct = 100.0 * v / n
            if v > 0:
                ax_a.bar(xpos, pct, bottom=bottom, width=0.64, color=col, edgecolor=BLACK, lw=0.55, zorder=2)
                if pct >= 10.0:
                    tcol = 'white' if key in ('Confirmed', 'Explicit Negative Evidence') else BLACK
                    ax_a.text(xpos, bottom + pct / 2, str(v), color=tcol, fontsize=6.3,
                              fontweight='bold' if key == 'Confirmed' else 'normal',
                              ha='center', va='center', zorder=4)
            bottom += pct
        ax_a.text(xpos, 103.0, f'{100.0 * parts[0] / n:.1f}%', color=BLACK, fontsize=6.3,
                  fontweight='bold', ha='center', va='bottom')

    ax_a.set(xlim=(-0.58, 5.95), ylim=(0, 113), xticks=[0, 1, 2, 3, 4, 5.35],
             yticks=[0, 25, 50, 75, 100], ylabel='Candidates (%)')
    ax_a.set_xticklabels([f'{nm}\n({n:,})' for nm, n, _, _ in bar_specs], fontsize=6.25, color=BLACK)
    ax_a.get_xticklabels()[-1].set_fontweight('bold')

    leg_a = [Patch(fc=col, ec=BLACK, lw=0.5, label=lbl) for _, lbl, col in OUTCOME_SPEC]
    c.fig.legend(handles=leg_a[:3], loc='upper center', bbox_to_anchor=(0.29, 1 - 66.8 / H),
                 ncol=3, fontsize=6.15, handlelength=0.95, handletextpad=0.32, columnspacing=0.85,
                 frameon=False, labelcolor=BLACK)
    c.fig.legend(handles=leg_a[3:], loc='upper center', bbox_to_anchor=(0.29, 1 - 71.6 / H),
                 ncol=2, fontsize=6.15, handlelength=0.95, handletextpad=0.32, columnspacing=1.0,
                 frameon=False, labelcolor=BLACK)

    # ================================================================
    # Panel b: 45° Calibration (with ±5 pp ribbon) + Inset 2×2 Confusion Matrix
    # ================================================================
    c.panel_letter(96.0, 3.5, 'b')
    ax_b = c.ax(111.0, 10.5, 69.0, 53.0)
    style_classic_ax(ax_b)

    # Subtle ±5 pp identity corridor
    band_x = np.array([12.0, 92.0])
    ax_b.fill_between(band_x, band_x - 5.0, band_x + 5.0, color='#F3F6FA', zorder=0)
    ax_b.plot([12, 92], [12, 92], color=RULE_MED, lw=0.75, ls='--', zorder=1)
    ax_b.text(85.5, 81.5, 'y = x', color=BLACK, fontsize=6.6, style='italic', ha='left', va='top')

    tp = fp = fn = tn = 0
    topic_stats = {}
    for t in TOPICS:
        sub = [r for r in review_1887 if r['topic'] == t]
        n = len(sub)
        r_conf = sum(r['current_system_label'] == 'Confirmed' for r in sub)
        e_conf = sum(r['human_confirmed'] == 'True' for r in sub)
        agree = sum(r['binary_agreement'] == 'True' for r in sub)
        topic_stats[t] = (e_conf, r_conf, agree, n)
        tp += sum(r['current_system_label'] == 'Confirmed' and r['human_confirmed'] == 'True' for r in sub)
        fp += sum(r['current_system_label'] == 'Confirmed' and r['human_confirmed'] == 'False' for r in sub)
        fn += sum(r['current_system_label'] != 'Confirmed' and r['human_confirmed'] == 'True' for r in sub)
        tn += sum(r['current_system_label'] != 'Confirmed' and r['human_confirmed'] == 'False' for r in sub)

    assert (tp, fp, fn, tn) == (892, 83, 78, 834)
    kap = cohen_kappa(tp, fp, fn, tn)

    lbl_offsets = {
        'dbp': (-2.2, 6.2, 'right'),
        'blood_exposome': (4.2, -1.5, 'left'),
        'drug_compounds': (-4.5, 2.2, 'right'),
        'human_endogenous_metabolites': (-4.5, 2.0, 'right'),
        'microbial_natural_products': (-4.5, 2.5, 'right'),
    }
    for i, t in enumerate(TOPICS):
        ec, rc, ag, n = topic_stats[t]
        ex, elo, ehi = wilson_ci(ec, n)
        ry, rlo, rhi = wilson_ci(rc, n)
        col = DOMAIN_COLORS[i]
        ax_b.plot([elo, ehi], [ry, ry], color=col, lw=0.85, zorder=3)
        ax_b.plot([ex, ex], [rlo, rhi], color=col, lw=0.85, zorder=3)
        ax_b.plot(ex, ry, 'o', ms=5.8, mfc=col, mec=BLACK, mew=0.65, zorder=5)
        dx, dy, ha = lbl_offsets[t]
        ax_b.text(ex + dx, ry + dy, f'{SHORT_NAMES[i]} ({100.0 * ag / n:.0f}%)',
                  color=BLACK, fontsize=6.4, ha=ha, va='center', zorder=6)

    ax_b.set(xlim=(12, 92), ylim=(12, 92), xticks=[20, 40, 60, 80], yticks=[20, 40, 60, 80],
             xlabel='Expert Confirmed (%)', ylabel='Researcher Confirmed (%)')

    cm_ax = c.ax(153.0, 39.8, 24.5, 19.8)
    cm_ax.set(xlim=(0, 2), ylim=(2, 0))
    cm_ax.axis('off')
    cm_ax.text(1.0, -0.62, f'91.5% agree · κ = {kap:.2f}', color=BLACK, fontsize=6.2, fontweight='bold', ha='center', va='bottom')
    cm_ax.text(1.0, -0.30, 'Expert', color=BLACK, fontsize=5.9, fontweight='bold', ha='center', va='bottom')
    cm_ax.text(-0.78, 1.0, 'Researcher', color=BLACK, fontsize=5.8, fontweight='bold', ha='center', va='center', rotation=90)
    for col_i, clbl in enumerate(['Conf.', 'Other']):
        cm_ax.text(col_i + 0.5, -0.05, clbl, color=BLACK, fontsize=5.6, ha='center', va='bottom')
    for row_i, rlbl in enumerate(['Conf.', 'Other']):
        cm_ax.text(-0.08, row_i + 0.5, rlbl, color=BLACK, fontsize=5.6, ha='right', va='center')

    cells = [
        (0, 0, tp, 'TP', tint(CONFIRMED, 0.72), 'white'),
        (1, 0, fp, 'FP', tint(NEGATIVE, 0.22), BLACK),
        (0, 1, fn, 'FN', tint(NEGATIVE, 0.22), BLACK),
        (1, 1, tn, 'TN', tint(CONFIRMED, 0.40), BLACK),
    ]
    for cx, cy, val, tag, fc, tc in cells:
        cm_ax.add_patch(Rectangle((cx, cy), 1, 1, fc=fc, ec=BLACK, lw=0.6))
        cm_ax.text(cx + 0.5, cy + 0.42, str(val), color=tc, fontsize=6.8, fontweight='bold', ha='center', va='center')
        cm_ax.text(cx + 0.5, cy + 0.78, tag, color=tc, fontsize=5.1, ha='center', va='center')

    # ================================================================
    # Panel c: Token raincloud with BOTH 1-round (76k) AND multi-round (292k) modes annotated!
    # ================================================================
    c.panel_letter(2.0, 82.0, 'c')
    ax_cd = c.ax(15.0, 93.5, 72.5, 39.0)
    ax_cb = c.ax(15.0, 132.5, 72.5, 17.0)
    style_classic_ax(ax_cd, left=True, bottom=False)
    style_classic_ax(ax_cb, left=False, bottom=True)

    conf_vals = np.array([float(r['tokens']) for r in op_rows if r['final_label'] == 'Confirmed'])
    oth_vals = np.array([float(r['tokens']) for r in op_rows if r['final_label'] != 'Confirmed'])
    med_c, med_o = float(np.median(conf_vals)), float(np.median(oth_vals))
    c_1rnd = float(np.median([float(r['tokens']) for r in tok_links if r['final_label'] == 'Confirmed' and r['repeated_review'] == 'False']))
    c_mrnd = float(np.median([float(r['tokens']) for r in tok_links if r['final_label'] == 'Confirmed' and r['repeated_review'] == 'True']))

    xgrid = np.linspace(3.85, 6.65, 360)
    kde_c = gaussian_kde(np.log10(conf_vals))(xgrid)
    kde_o = gaussian_kde(np.log10(oth_vals))(xgrid)

    ax_cd.fill_between(xgrid, kde_c, color=tint(CONFIRMED, 0.22), zorder=2)
    ax_cd.plot(xgrid, kde_c, color=CONFIRMED, lw=1.45, zorder=3)
    ax_cd.fill_between(xgrid, kde_o, color=tint(NEGATIVE, 0.18), zorder=2)
    ax_cd.plot(xgrid, kde_o, color=NEGATIVE, lw=1.45, zorder=3)

    yc_m = float(gaussian_kde(np.log10(conf_vals))([np.log10(med_c)])[0])
    yo_m = float(gaussian_kde(np.log10(oth_vals))([np.log10(med_o)])[0])
    ax_cd.plot([np.log10(med_c)] * 2, [0, yc_m], color=CONFIRMED, lw=0.85, ls='--', zorder=4)
    ax_cd.plot([np.log10(med_o)] * 2, [0, yo_m], color=NEGATIVE, lw=0.85, ls='--', zorder=4)

    ax_cd.annotate(f'med. {med_c / 1e3:.1f}k', xy=(np.log10(med_c), yc_m), xytext=(4.62, 1.80),
                   color=CONFIRMED, fontsize=6.6, fontweight='bold', ha='center', va='bottom',
                   arrowprops=dict(arrowstyle='-', color=CONFIRMED, lw=0.7))
    ax_cd.annotate(f'{med_o / 1e3:.1f}k ({med_o / med_c:.1f}×)', xy=(np.log10(med_o), yo_m),
                   xytext=(5.96, 1.80), color=NEGATIVE, fontsize=6.6, fontweight='bold', ha='left', va='bottom',
                   arrowprops=dict(arrowstyle='-', color=NEGATIVE, lw=0.7))

    # Dual mechanistic pointers on Confirmed bimodality (neither arrow crosses the red Other curve!)
    ax_cd.annotate(f'1-round\n({c_1rnd / 1e3:.0f}k)', xy=(np.log10(c_1rnd), 1.35), xytext=(4.20, 1.25),
                   color=BLACK, fontsize=5.75, ha='center', va='center', linespacing=1.08,
                   arrowprops=dict(arrowstyle='->', color=BLACK, lw=0.6))
    ax_cd.annotate(f'multi-round\n({c_mrnd / 1e3:.0f}k)', xy=(np.log10(c_mrnd), 0.72), xytext=(5.24, 1.48),
                   color=BLACK, fontsize=5.65, ha='center', va='center', linespacing=1.06,
                   arrowprops=dict(arrowstyle='->', color=BLACK, lw=0.6))

    ax_cd.set(xlim=(3.85, 6.65), ylim=(0, 2.15), yticks=[0, 1, 2], ylabel='Density')
    ax_cd.set_xticks([])
    ax_cd.axhline(0, color=BLACK, lw=0.6, zorder=4)

    leg_c = [
        Patch(fc=tint(CONFIRMED, 0.28), ec=CONFIRMED, lw=0.9, label='Confirmed (n = 975)'),
        Patch(fc=tint(NEGATIVE, 0.22), ec=NEGATIVE, lw=0.9, label='Other outcomes (n = 912)'),
    ]
    ax_cd.legend(handles=leg_c, loc='lower center', bbox_to_anchor=(0.5, 1.02),
                 ncol=2, fontsize=6.5, handlelength=1.0, columnspacing=1.2, frameon=False, labelcolor=BLACK)

    rng = np.random.default_rng(7)
    for row_y, vals, col in [(0.72, conf_vals, CONFIRMED), (0.26, oth_vals, NEGATIVE)]:
        lv = np.log10(vals)
        samp = lv if len(lv) <= 450 else rng.choice(lv, 450, replace=False)
        jy = row_y + rng.uniform(-0.12, 0.12, size=len(samp))
        ax_cb.scatter(samp, jy, s=2.5, color=col, alpha=0.22, edgecolors='none', zorder=1)
        p5, q25, q50, q75, p95 = np.percentile(lv, [5, 25, 50, 75, 95])
        ax_cb.plot([p5, p95], [row_y, row_y], color=BLACK, lw=0.85, zorder=2)
        ax_cb.add_patch(Rectangle((q25, row_y - 0.13), q75 - q25, 0.26,
                                  fc=tint(col, 0.45), ec=BLACK, lw=0.7, zorder=3))
        ax_cb.plot(q50, row_y, 'o', ms=3.5, mfc='white', mec=BLACK, mew=0.85, zorder=4)

    ax_cb.set(xlim=(3.85, 6.65), ylim=(0.0, 1.02), xticks=[4, 5, 6], yticks=[],
              xlabel='Recorded tokens per candidate')
    ax_cb.set_xticklabels(['10k', '100k', '1M'], fontsize=7.0, color=BLACK)

    # ================================================================
    # Panel d: PARALLEL VISUAL SHIFT TRACKS (Median Tokens + Multi-Round Rate!)
    # ================================================================
    c.panel_letter(96.0, 82.0, 'd')
    ax_d1 = c.ax(109.5, 96.5, 36.5, 53.0)   # Median tokens
    ax_d2 = c.ax(157.5, 96.5, 23.0, 53.0)   # Parallel Multi-round (%) dumbbell!
    style_classic_ax(ax_d1, left=False, bottom=True)
    style_classic_ax(ax_d2, left=False, bottom=True)

    leg_d = [
        Line2D([], [], ls='', marker='o', ms=4.4, mfc=CONFIRMED, mec=BLACK, mew=0.6,
               label='Confirmed (33.3% tok.)'),
        Line2D([], [], ls='', marker='D', ms=4.2, mfc='white', mec=NEGATIVE, mew=1.05,
               label='Other (66.7% tok.)'),
    ]
    c.fig.legend(handles=leg_d, loc='upper left', bbox_to_anchor=(102.0 / 183.0, 1 - 84.5 / H),
                 ncol=2, fontsize=6.2, handletextpad=0.28, columnspacing=0.75, frameon=False, labelcolor=BLACK)

    ax_d1.text(6.28, -0.78, 'Ratio', color=BLACK, fontsize=6.1, fontweight='bold', ha='center', va='bottom', clip_on=False)
    ax_d2.text(50.0, -0.78, 'Multi-round (%)', color=BLACK, fontsize=6.1, fontweight='bold', ha='center', va='bottom', clip_on=False)

    for i, t in enumerate(TOPICS):
        vc = np.array([float(r['tokens']) for r in op_rows if r['topic'] == t and r['final_label'] == 'Confirmed'])
        vo = np.array([float(r['tokens']) for r in op_rows if r['topic'] == t and r['final_label'] != 'Confirmed'])
        qc25, mc, qc75 = np.percentile(np.log10(vc), [25, 50, 75])
        qo25, mo, qo75 = np.percentile(np.log10(vo), [25, 50, 75])
        ratio = float(np.median(vo) / np.median(vc))

        ax_d1.plot([qc25, qc75], [i - 0.14, i - 0.14], color=tint(CONFIRMED, 0.50), lw=1.3, solid_capstyle='butt', zorder=2)
        ax_d1.plot([qo25, qo75], [i + 0.14, i + 0.14], color=tint(NEGATIVE, 0.45), lw=1.3, solid_capstyle='butt', zorder=2)
        ax_d1.annotate('', xy=(mo - 0.05, i), xytext=(mc + 0.05, i),
                       arrowprops=dict(arrowstyle='-|>', color=BLACK, lw=0.95, mutation_scale=7.0), zorder=3)
        ax_d1.plot(mc, i, 'o', ms=4.5, mfc=CONFIRMED, mec=BLACK, mew=0.6, zorder=5)
        ax_d1.plot(mo, i, 'D', ms=4.3, mfc='white', mec=NEGATIVE, mew=1.05, zorder=5)
        ax_d1.text(6.28, i, f'{ratio:.1f}×', color=BLACK, fontsize=6.25, fontweight='bold', ha='center', va='center', clip_on=False)

        # Parallel visual Multi-round (%) arrow in ax_d2!
        mr_c = 100.0 * float(tok_sum[(t, 'Confirmed')]['repeated_review_fraction'])
        mr_o = 100.0 * float(tok_sum[(t, 'non_Confirmed')]['repeated_review_fraction'])
        ax_d2.annotate('', xy=(mr_o - 3.5, i), xytext=(mr_c + 3.5, i),
                       arrowprops=dict(arrowstyle='-|>', color=BLACK, lw=0.9, mutation_scale=6.5), zorder=3)
        ax_d2.plot(mr_c, i, 'o', ms=4.3, mfc=CONFIRMED, mec=BLACK, mew=0.55, zorder=5)
        ax_d2.plot(mr_o, i, 'D', ms=4.1, mfc='white', mec=NEGATIVE, mew=1.0, zorder=5)

    # Pooled summary row at bottom (y = 5.15)
    ax_d1.axhline(4.58, color=RULE_LIGHT, lw=0.65, zorder=1)
    ax_d2.axhline(4.58, color=RULE_LIGHT, lw=0.65, zorder=1)
    ax_d1.annotate('', xy=(np.log10(med_o) - 0.05, 5.15), xytext=(np.log10(med_c) + 0.05, 5.15),
                   arrowprops=dict(arrowstyle='-|>', color=BLACK, lw=1.1, mutation_scale=7.2), zorder=3)
    ax_d1.plot(np.log10(med_c), 5.15, 'o', ms=4.8, mfc=CONFIRMED, mec=BLACK, mew=0.65, zorder=5)
    ax_d1.plot(np.log10(med_o), 5.15, 'D', ms=4.6, mfc='white', mec=NEGATIVE, mew=1.1, zorder=5)
    ax_d1.text(6.28, 5.15, f'{med_o / med_c:.1f}×', color=BLACK, fontsize=6.3, fontweight='bold', ha='center', va='center', clip_on=False)

    ax_d2.annotate('', xy=(70.9 - 3.5, 5.15), xytext=(33.4 + 3.5, 5.15),
                   arrowprops=dict(arrowstyle='-|>', color=BLACK, lw=1.1, mutation_scale=6.8), zorder=3)
    ax_d2.plot(33.4, 5.15, 'o', ms=4.6, mfc=CONFIRMED, mec=BLACK, mew=0.65, zorder=5)
    ax_d2.plot(70.9, 5.15, 'D', ms=4.4, mfc='white', mec=NEGATIVE, mew=1.1, zorder=5)

    ax_d1.set(xlim=(4.48, 6.08), ylim=(5.65, -0.65),
              xticks=[np.log10(5e4), 5.0, np.log10(3e5), 6.0], yticks=[0, 1, 2, 3, 4, 5.15],
              xlabel='Median tokens')
    ax_d1.set_xticklabels(['50k', '100k', '300k', '1M'], fontsize=6.6, color=BLACK)
    ax_d1.set_yticklabels(SHORT_NAMES + ['All'], fontsize=6.8, color=BLACK)
    ax_d1.get_yticklabels()[-1].set_fontweight('bold')

    ax_d2.set(xlim=(0, 102), ylim=(5.65, -0.65), xticks=[0, 50, 100], yticks=[0, 1, 2, 3, 4, 5.15],
              xlabel='Multi-round (%)')
    ax_d2.set_xticklabels(['0', '50', '100'], fontsize=6.6, color=BLACK)
    ax_d2.set_yticklabels([])
    ax_d2.axvline(50, color='#ECEFF3', lw=0.45, zorder=0)

    return audit_and_save(c, 'Figure3')


if __name__ == '__main__':
    print(build_figure2())
    print(build_figure3())
