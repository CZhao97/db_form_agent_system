"""Figures 4 and 5 (v8): Full-freedom Nature editorial polish — stage bands, visual stability bars, paired agreement, hairline guides."""
from __future__ import annotations

import numpy as np
from matplotlib.lines import Line2D
from matplotlib.patches import Patch, Polygon, Rectangle

from theme_v7 import (
    BG_TINT, BLACK, CONFIRMED, CRITIQUE, DOMAIN_COLORS, FG_DATA, LONG_NAMES,
    NEGATIVE, OUTCOME_SPEC, RULE_LIGHT, SD, SHORT_NAMES, STORY_DATA,
    TABLE1_DATA, TOPICS, MMCanvas, apply_nature_style, audit_and_save, read_csv,
    style_classic_ax, tint,
)


def _load_feedback_all100() -> list[dict]:
    fb_dir = SD / 'manuscript_clarity_20261101'
    raw = read_csv(fb_dir / 'feedback_all100_operational.csv')
    out = []
    for arm in ('A', 'B', 'C'):
        sub = [r for r in raw if r['arm'] == arm]
        assert len(sub) == 100
        out.append({
            'arm': arm,
            'confirmed': sum(r['confirmed'] == 'True' for r in sub),
            'rounds': float(np.mean([float(r['rounds']) for r in sub])),
            'tokens_k': float(np.mean([float(r['tokens']) for r in sub])) / 1000.0,
            'usd': float(np.mean([float(r['accounted_usd']) for r in sub])),
            'files': float(np.mean([float(r['new_source_files']) for r in sub])),
        })
    return out


def build_figure4() -> dict:
    apply_nature_style()
    H = 162.0
    c = MMCanvas(H)

    comp_tbl = read_csv(TABLE1_DATA / 'component_statistics.csv')
    paired = read_csv(FG_DATA / 'adjacent_stage_contrasts.csv')
    swap = read_csv(STORY_DATA / 'model_swap.csv')
    costs = {r['condition']: r for r in read_csv(STORY_DATA / 'costs.csv')}
    fb = _load_feedback_all100()

    pooled = [int(costs[k]['confirmed'].split('/')[0]) / 15.0
              for k in ('Zero-shot', 'Static RAG', 'Adaptive search', 'Full DB-Curator')]
    assert [round(v, 1) for v in pooled] == [21.1, 32.5, 43.2, 44.9]

    # ================================================================
    # Panel a: Stage trajectories with subtle alternating stage bands + inline stability bars!
    # ================================================================
    c.panel_letter(2.0, 3.5, 'a')
    ax_a = c.ax(15.0, 12.0, 61.5, 54.5)
    style_classic_ax(ax_a)

    # Subtle alternating vertical stage strips
    for sx in (1, 3):
        ax_a.axvspan(sx - 0.36, sx + 0.36, color='#F5F7FA', zorder=0)

    xs = np.arange(4)
    ax_a.text(4.24, 83.0, '3-repeat\nstability', color=BLACK, fontsize=6.3, fontweight='bold',
              ha='center', va='bottom', linespacing=1.05, clip_on=False)

    end_ys = {}
    for i, row in enumerate(comp_tbl):
        col = DOMAIN_COLORS[i]
        ys = [float(row[k]) for k in ('zero', 'static', 'adaptive', 'full')]
        sds = [float(row[k + '_sd']) for k in ('zero', 'static', 'adaptive', 'full')]
        ax_a.errorbar(xs, ys, yerr=sds, color=col, lw=1.3, marker='o', ms=3.9,
                      mfc=col, mec='white', mew=0.45, elinewidth=0.75, capsize=1.8, zorder=3)
        end_ys[i] = (ys[-1], float(row['agreement']))

    ax_a.plot(xs, pooled, color=BLACK, lw=2.35, marker='o', ms=4.8, mfc=BLACK, mec='white', mew=0.5, zorder=5)
    poff = [(0, -9.5), (0, 8.5), (0, -10.5), (-3, -10.0)]
    for k, (val, (dx, dy)) in enumerate(zip(pooled, poff)):
        ax_a.annotate(f'{val:.1f}', (k, val), xytext=(dx, dy), textcoords='offset points',
                      color=BLACK, fontsize=6.7, fontweight='bold', ha='center', va='center', zorder=6)

    label_y_override = {4: 70.3, 2: 59.0, 0: 47.4, 3: 30.0, 1: 18.7}
    for i in range(5):
        _, stab = end_ys[i]
        y_lbl = label_y_override[i]
        col = DOMAIN_COLORS[i]
        ax_a.text(3.16, y_lbl, SHORT_NAMES[i], color=col, fontsize=6.4, fontweight='bold',
                  ha='left', va='center', clip_on=False)
        # Sleek inline proportional stability bar + crisp %
        bar_x0, bar_w = 3.92, 0.56
        ax_a.add_patch(Rectangle((bar_x0, y_lbl - 2.3), bar_w, 4.6,
                                 fc='#ECEFF3', ec='none', zorder=2, clip_on=False))
        ax_a.add_patch(Rectangle((bar_x0, y_lbl - 2.3), bar_w * (stab / 100.0), 4.6,
                                 fc=tint(col, 0.35), ec=col, lw=0.45, zorder=3, clip_on=False))
        ax_a.text(bar_x0 + bar_w / 2, y_lbl, f'{stab:.0f}%', color=BLACK, fontsize=6.1,
                  fontweight='bold', ha='center', va='center', zorder=4, clip_on=False)
    ax_a.text(3.16, 41.2, 'Pooled mean', color=BLACK, fontsize=6.4, fontweight='bold',
              ha='left', va='center', clip_on=False)

    ax_a.set(xlim=(-0.22, 3.12), ylim=(0, 84), xticks=xs, yticks=[0, 20, 40, 60, 80],
             ylabel='Confirmed (%)')
    ax_a.set_xticklabels(['Zero-shot', 'Frozen', 'Adaptive', 'Full'], fontsize=7.0, color=BLACK)

    # ================================================================
    # Panel b: Classic Nature Forest Plot with shaded 95% CI bands + topic ranges
    # ================================================================
    c.panel_letter(114.0, 3.5, 'b')
    ax_b = c.ax(132.5, 12.0, 47.0, 54.5)
    style_classic_ax(ax_b, left=False, bottom=True)

    ax_b.axvline(0, color=BLACK, lw=0.7, ls='--', zorder=1)
    contrasts = [
        ('Static-Zero', 'Frozen −\nzero-shot', tint(CONFIRMED, 0.45)),
        ('Dynamic-Static', 'Adaptive −\nfrozen', tint(CONFIRMED, 0.72)),
        ('Full-Dynamic', 'Full −\nadaptive', CONFIRMED),
    ]
    for i, (key, lbl, col) in enumerate(contrasts):
        r_all = next(r for r in paired if r['topic'] == 'all' and r['contrast'] == key)
        m, lo, hi = float(r_all['difference_pp']), float(r_all['ci95_low_pp']), float(r_all['ci95_high_pp'])
        t_diffs = [float(r['difference_pp']) for r in paired if r['topic'] != 'all' and r['contrast'] == key]
        tmin, tmax = min(t_diffs), max(t_diffs)

        # Shaded 95% CI ribbon + crisp whiskers + point estimate
        ax_b.add_patch(Rectangle((lo, i - 0.11), hi - lo, 0.22, fc=tint(col, 0.28), ec='none', zorder=3))
        ax_b.errorbar(m, i, xerr=[[m - lo], [hi - m]], fmt='o', ms=5.6, mfc=col, mec=BLACK,
                      mew=0.65, ecolor=BLACK, elinewidth=1.05, capsize=3.2, zorder=5)
        tx = 0.6 if i == 2 else m
        tha = 'left' if i == 2 else 'center'
        ax_b.text(tx, i - 0.26, f'+{m:.1f} pp [{lo:.1f}, {hi:.1f}]', color=BLACK,
                  fontsize=6.45, fontweight='bold', ha=tha, va='bottom', zorder=6)
        ax_b.text(tx, i + 0.27, f'topics: {tmin:+.1f} to {tmax:+.1f}', color=BLACK,
                  fontsize=5.85, ha=tha, va='top', zorder=6)

    ax_b.set(xlim=(-1.2, 18.0), ylim=(2.75, -0.75), xticks=[0, 5, 10, 15], yticks=range(3),
             xlabel='Confirmed gain (pp)')
    ax_b.set_yticklabels([lbl for _, lbl, _ in contrasts], fontsize=6.8, color=BLACK)

    # ================================================================
    # Panel c: Critique-Model Swap (zero-anchored lollipops + paired agreement callout!)
    # ================================================================
    c.panel_letter(2.0, 81.5, 'c')
    ax_c = c.ax(18.5, 96.0, 54.5, 53.0)
    style_classic_ax(ax_c, left=False, bottom=True)

    ax_c.axvline(0, color=BLACK, lw=0.75, ls='--', zorder=1)
    gpt_vals, gem_vals = [], []
    for i in range(5):
        g_row, m_row = swap[2 * i], swap[2 * i + 1]
        assert g_row['critic'] == 'GPT-5-mini'
        g, m = float(g_row['change_pp']), float(m_row['change_pp'])
        gpt_vals.append(g)
        gem_vals.append(m)

        ax_c.plot([0, g], [i - 0.16, i - 0.16], color=CONFIRMED, lw=1.3, zorder=3)
        ax_c.plot(g, i - 0.16, 'o', ms=4.8, mfc=CONFIRMED, mec=BLACK, mew=0.6, zorder=5, clip_on=False)
        ax_c.text(g + 0.14, i - 0.16, f'+{g:.1f}', color=BLACK, fontsize=6.2, ha='left', va='center', zorder=6)

        ax_c.plot([0, m], [i + 0.16, i + 0.16], color=NEGATIVE, lw=1.1, zorder=2)
        ax_c.plot(m, i + 0.16, 's', ms=4.4, mfc='white', mec=NEGATIVE, mew=1.05, zorder=5, clip_on=False)
        ax_c.text(m + 0.14, i + 0.16, f'+{m:.1f}', color=BLACK, fontsize=6.2, ha='left', va='center', zorder=6)

    gm, mm = float(np.mean(gpt_vals)), float(np.mean(gem_vals))
    ax_c.axvline(gm, color=CONFIRMED, lw=0.65, ls=':', zorder=1)
    ax_c.axvline(mm, color=NEGATIVE, lw=0.65, ls=':', zorder=1)

    # Exact cross-model paired agreement from SI Note 10 (pure black inside open right space!)
    ax_c.text(4.08, 1.95, 'Paired agreement:\n86.8% (1,302/1,500)', color=BLACK, fontsize=5.8,
              ha='right', va='center', linespacing=1.18,
              bbox=dict(boxstyle='square,pad=0.25', fc=BG_TINT, ec=RULE_LIGHT, lw=0.5))

    ax_c.set(xlim=(-0.25, 4.18), ylim=(4.65, -0.65), xticks=[0, 1, 2, 3, 4], yticks=range(5),
             xlabel='Full − adaptive gain (pp)')
    ax_c.set_yticklabels(SHORT_NAMES, fontsize=7.0, color=BLACK)

    leg_c = [
        Line2D([], [], ls='', marker='o', ms=4.6, mfc=CONFIRMED, mec=BLACK, mew=0.6,
               label=f'GPT-5-mini (mean +{gm:.1f} pp)'),
        Line2D([], [], ls='', marker='s', ms=4.2, mfc='white', mec=NEGATIVE, mew=1.05,
               label=f'Gemini 2.5 Flash (+{mm:.1f} pp)'),
    ]
    ax_c.legend(handles=leg_c, loc='lower left', bbox_to_anchor=(-0.20, 1.03),
                ncol=1, fontsize=6.3, handletextpad=0.35, labelspacing=0.22, frameon=False, labelcolor=BLACK)

    # ================================================================
    # Panel d: Same-State Feedback Comparison (Yield vs Tokens + 3 Mechanistic Strips!)
    # ================================================================
    c.panel_letter(82.0, 81.5, 'd')
    arm_meta = [
        ('A', 'Criterion-directed', CONFIRMED, 'o'),
        ('B', 'General review', BLACK, 's'),
        ('C', 'No explicit rubric', NEGATIVE, 'D'),
    ]
    leg_d = [
        Line2D([], [], ls='', marker=mk, ms=4.7, mfc=col, mec=BLACK, mew=0.6, label=f'{code}: {nm}')
        for code, nm, col, mk in arm_meta
    ]
    c.fig.legend(handles=leg_d, loc='upper left', bbox_to_anchor=(88.0 / 183.0, 1 - 81.0 / H),
                 ncol=2, fontsize=6.25, handletextpad=0.32, columnspacing=0.95, labelspacing=0.22,
                 frameon=False, labelcolor=BLACK)

    ax_d1 = c.ax(95.0, 96.5, 43.5, 52.5)
    style_classic_ax(ax_d1)

    pts = {r['arm']: r for r in fb}
    # Subtle gain triangle shading B -> A
    ax_d1.add_patch(Polygon([
        (pts['B']['tokens_k'], pts['B']['confirmed']),
        (pts['A']['tokens_k'], pts['B']['confirmed']),
        (pts['A']['tokens_k'], pts['A']['confirmed']),
    ], closed=True, fc=tint(CONFIRMED, 0.06), ec='none', zorder=1))

    ax_d1.annotate('', xy=(pts['A']['tokens_k'] - 3.0, pts['A']['confirmed'] - 0.8),
                   xytext=(pts['B']['tokens_k'] + 3.0, pts['B']['confirmed'] + 0.8),
                   arrowprops=dict(arrowstyle='-|>', color=CONFIRMED, lw=1.2, ls='--', mutation_scale=8.5), zorder=3)
    ax_d1.text(196.0, 50.8, '+10 pp\n(+21.5% tok.)', color=CONFIRMED, fontsize=6.25,
               fontweight='bold', ha='left', va='center', linespacing=1.12)

    lbl_pos = {
        'A': (-2.5, 2.0, 'right', 'bottom'),
        'B': (0.0, -2.5, 'center', 'top'),
        'C': (0.5, 2.2, 'left', 'bottom'),
    }
    for code, _, col, mk in arm_meta:
        r = pts[code]
        ax_d1.plot(r['tokens_k'], r['confirmed'], mk, ms=6.8, mfc=col, mec=BLACK, mew=0.7, zorder=5)
        dx, dy, ha, va = lbl_pos[code]
        ax_d1.text(r['tokens_k'] + dx, r['confirmed'] + dy, f"{code}: {r['confirmed']}%",
                   color=BLACK, fontsize=6.7, fontweight='bold', ha=ha, va=va, zorder=6)

    ax_d1.text(137.5, 62.2, 'Identical start\nn = 100 / arm', color=BLACK, fontsize=6.0,
               ha='left', va='top', linespacing=1.15)
    ax_d1.set(xlim=(134, 226), ylim=(43.5, 63.5), xticks=[140, 160, 180, 200, 220],
              yticks=[45, 50, 55, 60], xlabel='Mean post-feedback tokens (k)', ylabel='Confirmed (%)')

    metrics = [
        ('Rounds / cand.', 'rounds', 2.05, lambda v: f'{v:.2f}'),
        ('New source files', 'files', 190.0, lambda v: f'{v:.0f}'),
        ('Cost (US$ / cand.)', 'usd', 0.115, lambda v: f'${v:.3f}'),
    ]
    for m_idx, (title, key, xmax, fmt) in enumerate(metrics):
        my = 96.5 + m_idx * 18.6
        am = c.ax(147.5, my, 25.5, 12.6)
        style_classic_ax(am, left=True, bottom=False)
        am.set_title(title, fontsize=6.4, fontweight='bold', color=BLACK, loc='left', pad=2.0)
        # Subtle highlight behind arm A row
        am.add_patch(Rectangle((0, -0.45), xmax, 0.90, fc=tint(CONFIRMED, 0.06), ec='none', zorder=0))
        for k, (code, _, col, mk) in enumerate(arm_meta):
            v = pts[code][key]
            am.plot([0, v], [k, k], color=col, lw=1.45, solid_capstyle='round', zorder=2)
            am.plot(v, k, mk, ms=4.5, mfc=col, mec=BLACK, mew=0.55, zorder=4)
            am.text(v + xmax * 0.045, k, fmt(v), color=BLACK, fontsize=6.15,
                    fontweight='bold' if code == 'A' else 'normal', ha='left', va='center', clip_on=False)
        am.set(xlim=(0, xmax), ylim=(2.55, -0.55), yticks=[0, 1, 2], xticks=[])
        am.set_yticklabels(['A', 'B', 'C'], fontsize=6.3, color=BLACK)
        am.tick_params(axis='y', length=0, pad=2.5)

    return audit_and_save(c, 'Figure4')


def build_figure5() -> dict:
    apply_nature_style()
    H = 186.0
    c = MMCanvas(H)

    ind_rows = read_csv(FG_DATA / 'criterion_indicators.csv')
    dist_rows = read_csv(FG_DATA / 'criterion_count_distribution.csv')
    raw_rows = read_csv(FG_DATA / 'criterion_count_rows.csv')
    assert len(raw_rows) == 1887

    short_names = {
        'Disinfectant--precursor reaction': 'Disinfectant–precursor link',
        'External-environment relation': 'External-environment link',
        'Pharmacologically relevant effect': 'Pharmacological effect',
        'Blood or systemic circulation': 'Blood / systemic circulation',
        'Eligible drug modality (ANY)': 'Drug modality (ANY)',
    }
    identity_criteria = {'Specific chemical', 'Small molecule'}

    c.panel_letter(2.0, 3.5, 'a')
    c.panel_letter(134.0, 3.5, 'b')

    leg_a = [
        Line2D([], [], ls='', marker='o', ms=4.8, mfc=CONFIRMED, mec=BLACK, mew=0.6, label='Confirmed'),
        Line2D([], [], ls='', marker='D', ms=4.5, mfc='white', mec=NEGATIVE, mew=1.1, label='Other outcomes'),
        Line2D([], [], ls='', marker='', label='M mandatory  ·  X exclusion  ·  O optional'),
    ]
    c.fig.legend(handles=leg_a, loc='upper left', bbox_to_anchor=(14.0 / 183.0, 1 - 3.5 / H),
                 ncol=3, fontsize=6.6, handletextpad=0.35, columnspacing=1.1, frameon=False, labelcolor=BLACK)

    ax_a = c.ax(68.0, 17.0, 44.0, 147.0)
    style_classic_ax(ax_a, left=False, bottom=True)

    # Subtle vertical reference hairlines at 0, 50, 100 for effortless cross-row comparison
    for gx in (0, 50, 100):
        ax_a.axvline(gx, color='#E6EAF0', lw=0.45, zorder=0)

    dist_map = [
        ('Confirmed', CONFIRMED),
        ('Suspected', OUTCOME_SPEC[1][2]),
        ('Insufficient evidence', OUTCOME_SPEC[2][2]),
        ('Explicit negative', NEGATIVE),
        ('Other scope / identity', OUTCOME_SPEC[4][2]),
    ]

    ax_a.text(118.0, -0.95, r'$\Delta$ (pp)', color=BLACK, fontsize=6.8, fontweight='bold',
              ha='left', va='center', clip_on=False)

    for j, t in enumerate(TOPICS):
        sub = [r for r in ind_rows if r['topic'] == t]
        assert len(sub) == 4
        h = j * 5.6
        nco = int(float(sub[0]['rows_confirmed']))
        notr = int(float(sub[0]['rows_other']))
        dcol = DOMAIN_COLORS[j]

        ax_a.plot([-146, -146], [h - 0.35, h + 0.35], color=dcol, lw=2.6, solid_capstyle='butt', clip_on=False)
        ax_a.text(-141, h, LONG_NAMES[j], color=BLACK, fontsize=7.4, fontweight='bold',
                  ha='left', va='center', clip_on=False)
        ax_a.text(118.0, h, f'{nco} / {notr}', color=BLACK, fontsize=6.5, ha='left', va='center', clip_on=False)

        for k, r in enumerate(sub):
            name = short_names.get(r['criterion_label'], r['criterion_label'])
            y = h + k + 1.15
            co = 100.0 * float(r['pass_rate_confirmed'])
            ot = 100.0 * float(r['pass_rate_other'])
            role = r['gate_type']

            if name in identity_criteria:
                ax_a.add_patch(Rectangle((-146, y - 0.44), 287, 0.88, fc=BG_TINT, ec='none', zorder=1, clip_on=False))

            ax_a.text(-18, y, name, color=BLACK, fontsize=6.6, ha='right', va='center', clip_on=False)
            rcol = CONFIRMED if role == 'M' else NEGATIVE if role == 'X' else BLACK
            ax_a.text(-8.5, y, role, color=rcol, fontsize=6.0, fontweight='bold', ha='center', va='center',
                      bbox=dict(boxstyle='square,pad=0.18', fc='white', ec=rcol, lw=0.6), clip_on=False)

            ax_a.plot([ot, co], [y, y], color=BLACK, lw=1.15, zorder=2)
            ax_a.plot(ot, y, 'D', ms=4.2, mfc='white', mec=NEGATIVE, mew=1.05, zorder=4)
            ax_a.plot(co, y, 'o', ms=4.6, mfc=CONFIRMED, mec=BLACK, mew=0.55, zorder=5)
            ax_a.text(118.0, y, f'{co - ot:+.1f}', color=BLACK, fontsize=6.6, ha='left', va='center', clip_on=False)

        if j < 4:
            ax_a.plot([-146, 140], [h + 4.95, h + 4.95], color=RULE_LIGHT, lw=0.55, clip_on=False)

        top_mm = 17.0 + (h + 1.0) / 28.5 * 147.0
        ax_b = c.ax(142.0, top_mm, 37.5, 19.5)
        style_classic_ax(ax_b)

        sub_raw = [r for r in raw_rows if r['topic'] == t]
        max_k = max(int(r['criteria_total']) for r in sub_raw)
        bx = np.arange(max_k + 1)
        bot = np.zeros(len(bx))
        conf_max = 0.0
        for dkey, ocol in dist_map:
            lk = {int(r['criteria_passed']): float(r['topic_fraction_percent'])
                  for r in dist_rows if r['topic'] == t and r['outcome'] == dkey}
            ys = np.array([lk.get(int(v), 0.0) for v in bx])
            if dkey == 'Confirmed':
                conf_max = float(ys[-1])
            ax_b.bar(bx, ys, bottom=bot, width=0.72, color=ocol, edgecolor=BLACK, lw=0.45, zorder=2)
            bot += ys
        assert abs(bot.sum() - 100.0) < 1e-6

        if j == 0:
            ax_b.text(max_k, bot[-1] + 4.5, f'{conf_max:.0f}% Confirmed\nat max', color=CONFIRMED,
                      fontsize=5.9, fontweight='bold', ha='right', va='bottom', linespacing=1.02)
        else:
            ax_b.text(max_k, bot[-1] + 4.5, f'{conf_max:.0f}%', color=CONFIRMED,
                      fontsize=6.3, fontweight='bold', ha='center', va='bottom')

        if t == 'human_endogenous_metabolites':
            ax_b.annotate('contradicted\nat max', xy=(max_k - 0.15, bot[-1] - 3.5),
                          xytext=(2.3, 66.0), color=NEGATIVE, fontsize=5.7, fontweight='bold',
                          ha='center', va='center', linespacing=1.02,
                          arrowprops=dict(arrowstyle='->', color=NEGATIVE, lw=0.65))

        ax_b.set(xlim=(-0.6, max_k + 0.65), ylim=(0, 106), xticks=bx, yticks=[0, 50, 100])
        ax_b.tick_params(labelsize=6.6, colors=BLACK)
        if j == 0:
            ax_b.set_ylabel('Rows (%)', fontsize=7.0, color=BLACK)
        if j == 4:
            ax_b.set_xlabel('Recorded indicators', fontsize=7.2, color=BLACK)

    ax_a.set(xlim=(-2, 103), ylim=(27.6, -1.1), xticks=[0, 25, 50, 75, 100], yticks=[],
             xlabel='Recorded criterion indicator (%)')

    c.text(4.0, 174.5, 'Shaded rows: generic identity criteria (near-zero separation vs domain-relational criteria).',
           fontsize=6.3, color=BLACK)
    leg_b = [Patch(fc=col, ec=BLACK, lw=0.5, label=lbl) for _, lbl, col in OUTCOME_SPEC]
    c.fig.legend(handles=leg_b, loc='lower center', bbox_to_anchor=(0.5, 1.5 / H),
                 ncol=5, fontsize=6.2, handlelength=0.95, handletextpad=0.32, columnspacing=0.85,
                 frameon=False, labelcolor=BLACK)

    return audit_and_save(c, 'Figure5')


if __name__ == '__main__':
    print(build_figure4())
    print(build_figure5())
