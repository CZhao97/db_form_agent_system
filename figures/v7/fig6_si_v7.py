"""Figure 6 and Supplementary Figures 2-4 (v8): Nature Chemistry plates directly echoing Figure 1b Criterion Board."""
from __future__ import annotations

import json
import re
import numpy as np
from scipy.stats import gaussian_kde
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.font_manager import FontProperties
from matplotlib.lines import Line2D
from matplotlib.patches import Circle, FancyArrowPatch, FancyBboxPatch, Rectangle

from theme_v7 import (
    BG_ALERT, BG_TINT, BG_WARM, BLACK, CONFIRMED, CRITIQUE, DOMAIN_COLORS,
    FG_DATA, LONG_NAMES, MED_NAMES, NEGATIVE, RULE_LIGHT, SD, STORY_DATA,
    TOPICS, MMCanvas, W_MM, apply_nature_style, audit_and_save,
    draw_pc_lipid_with_diff, draw_rdkit_molecule, read_csv, style_classic_ax,
    tint,
)


def _dot_sup(ax, x: float, y: float, r: float = 1.25, z: int = 8):
    """Navy filled dot — identical visual language to Figure 1b Criterion State Board!"""
    ax.add_patch(Circle((x, y), r, fc=CONFIRMED, ec=BLACK, lw=0.55, zorder=z))


def _dot_unr(ax, x: float, y: float, r: float = 1.25, color: str = CRITIQUE, z: int = 8):
    """Open circle — identical visual language to Figure 1b Criterion State Board!"""
    ax.add_patch(Circle((x, y), r, fc='white', ec=color, lw=1.15, zorder=z))


def _draw_highlighted_quote(ax, x: float, top_y: float, width_mm: float, text: str,
                            phrases: list[tuple[str, str]], size: float = 6.75) -> float:
    spans = []
    for ph, col in phrases:
        idx = text.find(ph)
        assert idx >= 0, f'Phrase not found in verbatim quote: {ph}'
        spans.append((idx, idx + len(ph), col))

    renderer = ax.figure.canvas.get_renderer()
    px_per_mm = abs(ax.transData.transform((1.0, 0.0))[0] - ax.transData.transform((0.0, 0.0))[0])
    props = {
        False: FontProperties(family='sans-serif', size=size, weight='normal'),
        True: FontProperties(family='sans-serif', size=size, weight='bold'),
    }

    def measure(s: str, bold: bool) -> float:
        return renderer.get_text_width_height_descent(s, props[bold], ismath=False)[0] / px_per_mm

    lines, cur, used = [], [], 0.0
    for m in re.finditer(r'\S+\s*', text):
        w = m.group()
        col = next((c for lo, hi, c in spans if m.start() < hi and m.end() > lo), None)
        bold = col is not None
        wlen = measure(w, bold)
        if cur and used + measure(w.rstrip(), bold) > width_mm:
            lines.append(cur)
            cur, used = [], 0.0
        cur.append((w, bold, col or BLACK))
        used += wlen
    if cur:
        lines.append(cur)

    line_h = size * 25.4 / 72.0 * 1.30
    for row_i, words in enumerate(lines):
        cursor = x
        runs = []
        for w, bold, col in words:
            if runs and runs[-1][1:] == (bold, col):
                runs[-1] = (runs[-1][0] + w, bold, col)
            else:
                runs.append((w, bold, col))
        for s, bold, col in runs:
            ax.text(cursor, top_y + row_i * line_h, s, fontproperties=props[bold],
                    color=col, ha='left', va='top', zorder=6)
            cursor += measure(s, bold)

    return len(lines) * line_h


def build_figure6() -> dict:
    """Nature Chemistry-grade case plates: optimal horizontal Isoterrelumamide A + Fig 1b Criterion Board echo."""
    apply_nature_style()
    sentences = {r['candidate']: r for r in json.loads((SD / 'figure6_verbatim_20261103/sentences.json').read_text())}
    H = 184.0
    c = MMCanvas(H)
    ax = c.full_ax()
    c.fig.canvas.draw()

    cases = [
        dict(
            letter='a',
            title='4-Hydroxyphthalic acid',
            domain='Disinfection by-products',
            domain_col=DOMAIN_COLORS[0],
            candidate='4-Hydroxybenzene-1,2-dicarboxylic acid',
            formula=r'C$_8$H$_6$O$_5$',
            sub='Aromatic DBP intermediate',
            smiles='O=C(O)c1ccc(O)cc1C(=O)O',
            rotate=0.0,
            expected_formula='C8H6O5',
            pass1_sup='Chlorination product [a1]',
            pass1_gap='Organic precursor link',
            request='Critique → follow-up: link formation explicitly to an organic precursor.',
            src_tag='Same abstract [a1]',
            supported=True,
            accent=CONFIRMED,
            dois='[a1] doi:10.1021/acs.est.9b06403',
            card_h=50.5,
        ),
        dict(
            letter='b',
            title='Isoterrelumamide A',
            domain='Microbial natural products',
            domain_col=DOMAIN_COLORS[4],
            candidate='Isoterrelumamide A',
            formula=r'C$_{20}$H$_{20}$N$_6$O$_7$',
            sub='Fungal lumazine peptide',
            smiles='COC(=O)c1ccccc1NC(=O)C(NC(=O)c1cnc2n(C)c(=O)[nH]c(=O)c2n1)C(C)O',
            rotate=165.0,
            expected_formula='C20H20N6O7',
            pass1_sup='Fungal origin & NMR/MS [b1]',
            pass1_gap='Secondary-metabolite status',
            request='Critique → follow-up: establish secondary-metabolite classification explicitly.',
            src_tag='Added full text [b2]',
            supported=True,
            accent=CONFIRMED,
            dois='[b1] doi:10.1016/j.fitote.2018.10.008    [b2] doi:10.3390/md23020069',
            card_h=54.5,
        ),
        dict(
            letter='c',
            title='PC(20:2(11Z,14Z)/20:1(11Z))',
            domain='Endogenous metabolites',
            domain_col=DOMAIN_COLORS[3],
            candidate='PC(20:2(11Z,14Z)/20:1(11Z))',
            formula=r'C$_{48}$H$_{90}$NO$_8$P',
            sub='Target vs cited sn-1 chain',
            smiles=None,
            rotate=0.0,
            expected_formula='C48H90NO8P',
            pass1_sup='Related PC(20:3/20:1) [c1]',
            pass1_gap='Exact species PC(20:2/20:1)',
            request='Critique → follow-up: find direct evidence for exact target PC(20:2/20:1).',
            src_tag='Added full text [c2]',
            supported=False,
            accent=NEGATIVE,
            dois='[c1] doi:10.1016/j.heliyon.2025.e41927    [c2] doi:10.3390/medicina61112057',
            card_h=57.0,
        ),
    ]

    y = 3.0
    left_x, left_w = 2.5, 60.0
    right_x, right_w = 66.5, 114.0

    for idx, case in enumerate(cases):
        ch = case['card_h']
        ax.text(2.5, y + 3.2, case['letter'], color=BLACK, fontsize=9.5, fontweight='bold', ha='left', va='center')
        ax.text(7.5, y + 3.2, case['title'], color=BLACK, fontsize=8.4, fontweight='bold', ha='left', va='center')

        # Domain badge with orthogonal accent stripe
        bw = 42.0
        ax.add_patch(Rectangle((W_MM - 2.5 - bw, y + 0.9), bw, 4.6, fc=BG_TINT, ec=RULE_LIGHT, lw=0.6, zorder=2))
        ax.add_patch(Rectangle((W_MM - 2.5 - bw, y + 0.9), 1.4, 4.6, fc=case['domain_col'], ec='none', zorder=3))
        ax.text(W_MM - 2.5 - bw / 2 + 0.6, y + 3.2, case['domain'], color=BLACK,
                fontsize=6.5, ha='center', va='center', zorder=4)

        plate_y = y + 7.8
        plate_h = ch - 8.6

        # ---- LEFT PLATE: Uniform ChemDraw-style structure plate (60 mm wide!) ----
        ax.add_patch(Rectangle((left_x, plate_y), left_w, plate_h, fc='white', ec=RULE_LIGHT, lw=0.7, zorder=2))
        ax.add_patch(Rectangle((left_x, plate_y), left_w, 1.0, fc=BLACK, ec='none', zorder=3))

        if case['smiles'] is not None:
            draw_rdkit_molecule(
                ax, case['smiles'],
                cx=left_x + left_w / 2, cy=plate_y + plate_h * 0.43,
                box_w=left_w - 6.0, box_h=plate_h * 0.68,
                bond_len_mm=3.5 if case['letter'] == 'a' else 3.0,
                lw=0.92, font_size=5.8, rotate_deg=case['rotate'],
                expected_formula=case['expected_formula'], zorder=5,
            )
            ax.text(left_x + left_w / 2, plate_y + plate_h - 6.8, case['formula'],
                    color=BLACK, fontsize=7.0, fontweight='bold', ha='center', va='center')
            ax.text(left_x + left_w / 2, plate_y + plate_h - 2.8, case['sub'],
                    color=BLACK, fontsize=6.0, ha='center', va='center')
        else:
            draw_pc_lipid_with_diff(
                ax, x0=left_x + 1.5, y0=plate_y + 2.5, w=left_w - 3.0, h=plate_h - 9.5,
                lw=0.92, font_size=5.7, zorder=5,
            )
            ax.text(left_x + left_w / 2, plate_y + plate_h - 3.0,
                    f"{case['formula']}   ({case['sub']})",
                    color=BLACK, fontsize=6.2, fontweight='bold', ha='center', va='center')

        # ---- RIGHT PLATE: 3-beat Criterion Board Echo (Pass 1 -> Critique -> Pass 2 Quote) ----
        # Beat 1: Pass 1 Criterion Strip (directly echoes Fig. 1b dots!)
        b1_h = 6.2
        ax.add_patch(Rectangle((right_x, plate_y), right_w, b1_h, fc=BG_TINT, ec=RULE_LIGHT, lw=0.55, zorder=2))
        ax.text(right_x + 2.0, plate_y + b1_h / 2, 'Pass 1:', color=BLACK, fontsize=6.2, fontweight='bold', ha='left', va='center')
        _dot_sup(ax, right_x + 16.0, plate_y + b1_h / 2, r=1.1)
        ax.text(right_x + 18.6, plate_y + b1_h / 2, case['pass1_sup'], color=BLACK, fontsize=6.15, ha='left', va='center')
        _dot_unr(ax, right_x + 67.0, plate_y + b1_h / 2, r=1.1, color=CRITIQUE)
        ax.text(right_x + 69.6, plate_y + b1_h / 2, case['pass1_gap'], color=BLACK, fontsize=6.15, fontweight='bold', ha='left', va='center')

        # Beat 2: Critique directive + Pass 1 -> Pass 2 transition badge
        b2_y = plate_y + b1_h + 1.8
        b2_h = 7.4
        ax.add_patch(Rectangle((right_x, b2_y), right_w, b2_h,
                               fc=BG_WARM if case['supported'] else BG_ALERT,
                               ec=CRITIQUE if case['supported'] else NEGATIVE, lw=0.6, zorder=2))
        ax.add_patch(Rectangle((right_x, b2_y), 1.1, b2_h,
                               fc=CRITIQUE if case['supported'] else NEGATIVE, ec='none', zorder=3))
        ax.text(right_x + 2.8, b2_y + b2_h / 2, case['request'], color=BLACK,
                fontsize=6.05, fontweight='bold', ha='left', va='center', zorder=4)

        # Beat 3: Pass 2 Verbatim Source Excerpt + Outcome Stamp
        b3_y = b2_y + b2_h + 2.4
        # Top status sub-bar: source type on left, transition -> outcome on right!
        ax.text(right_x + 0.5, b3_y + 1.4, f"Pass 2 · {case['src_tag']}:", color=BLACK,
                fontsize=6.15, fontweight='bold', ha='left', va='center')
        tx0, tx1 = right_x + 64.0, right_x + 77.0
        _dot_unr(ax, tx0, b3_y + 1.4, r=1.05, color=CRITIQUE)
        ax.add_patch(FancyArrowPatch((tx0 + 1.8, b3_y + 1.4), (tx1 - 1.8, b3_y + 1.4),
                                     arrowstyle='-|>', mutation_scale=6.0, color=BLACK, lw=0.8, zorder=5))
        if case['supported']:
            _dot_sup(ax, tx1, b3_y + 1.4, r=1.15)
            ax.text(tx1 + 2.6, b3_y + 1.4, 'Explicitly supported', color=CONFIRMED,
                    fontsize=6.4, fontweight='bold', ha='left', va='center')
        else:
            _dot_unr(ax, tx1, b3_y + 1.4, r=1.15, color=NEGATIVE)
            ax.text(tx1 + 2.6, b3_y + 1.4, 'Still unresolved (held)', color=NEGATIVE,
                    fontsize=6.4, fontweight='bold', ha='left', va='center')

        sent_row = sentences[case['candidate']]
        quote_str = '“' + sent_row['sentence'] + '” [' + sent_row['source_key'] + ']'
        hl = [(ph, case['accent']) for ph in sent_row['highlight_phrases']]
        q_top = b3_y + 4.4
        q_h = _draw_highlighted_quote(ax, right_x + 3.0, q_top, right_w - 3.6, quote_str, hl, size=6.65)
        ax.add_patch(Rectangle((right_x + 0.5, q_top - 0.3), 1.0, q_h + 0.4, fc=case['accent'], ec='none', zorder=4))

        # Pure black DOI footer
        ax.text(right_x + 0.5, plate_y + plate_h - 1.0, case['dois'], color=BLACK, fontsize=6.05, ha='left', va='bottom')

        if idx < 2:
            ax.plot([2.5, W_MM - 2.5], [y + ch + 1.2, y + ch + 1.2], color=RULE_LIGHT, lw=0.6)
        y += ch + 3.2

    # Bottom symbol key matching Figure 1b!
    ly = H - 4.2
    _dot_sup(ax, 5.5, ly, r=1.2)
    ax.text(9.0, ly, 'Explicit support in cited evidence', color=BLACK, fontsize=6.8, ha='left', va='center')
    _dot_unr(ax, 84.0, ly, r=1.2, color=CRITIQUE)
    ax.text(87.5, ly, 'Unresolved / not established by cited evidence', color=BLACK, fontsize=6.8, ha='left', va='center')

    return audit_and_save(c, 'Figure6')


def build_supplementary_cost() -> dict:
    apply_nature_style()
    costs = {r['condition']: r for r in read_csv(STORY_DATA / 'costs.csv')}
    H = 84.0
    c = MMCanvas(H)

    c.panel_letter(2.0, 3.5, 'a')
    ax_a = c.ax(16.0, 11.0, 102.0, 58.0)
    style_classic_ax(ax_a)

    pts = [
        ('Zero-shot', 'Zero-shot', int(costs['Zero-shot']['mean_tokens']),
         int(costs['Zero-shot']['confirmed'].split('/')[0]) / 15.0, RULE_LIGHT),
        ('Static RAG', 'Frozen retrieval', int(costs['Static RAG']['mean_tokens']),
         int(costs['Static RAG']['confirmed'].split('/')[0]) / 15.0, tint(CONFIRMED, 0.45)),
        ('Full DB-Curator', 'Full DB-Curator', int(costs['Full DB-Curator']['mean_tokens']),
         int(costs['Full DB-Curator']['confirmed'].split('/')[0]) / 15.0, CONFIRMED),
    ]
    adapt_y = int(costs['Adaptive search']['confirmed'].split('/')[0]) / 15.0

    ax_a.axhline(adapt_y, color=CRITIQUE, lw=1.0, ls='--', zorder=2)
    ax_a.text(280, adapt_y + 1.6, f'Adaptive research (pre-Critique): {adapt_y:.1f}%',
              color=BLACK, fontsize=6.6, ha='left', va='bottom')

    ax_a.plot([p[2] for p in pts], [p[3] for p in pts], color=BLACK, lw=1.1, zorder=3)
    ann_pos = [(14, -14, 'left'), (0, 11, 'center'), (-8, 12, 'right')]
    for (_, lbl, x, y, col), (dx, dy, ha) in zip(pts, ann_pos):
        ax_a.plot(x, y, 'o', ms=6.2, mfc=col, mec=BLACK, mew=0.75, zorder=5)
        ax_a.annotate(f'{lbl}\n{y:.1f}% ({x:,} tokens)', (x, y), xytext=(dx, dy),
                      textcoords='offset points', color=BLACK, fontsize=6.5, ha=ha,
                      va='bottom' if dy > 0 else 'top', linespacing=1.15)

    ax_a.set_xscale('log')
    ax_a.set(xlim=(220, 1.4e6), ylim=(0, 62), xticks=[1e3, 1e4, 1e5, 1e6], yticks=[0, 20, 40, 60],
             xlabel='Mean recorded tokens per candidate', ylabel='Confirmed (%)')
    ax_a.set_xticklabels(['1k', '10k', '100k', '1M'], color=BLACK)
    ax_a.minorticks_off()

    c.panel_letter(126.0, 3.5, 'b')
    ax_b = c.ax(142.0, 11.0, 38.0, 58.0)
    style_classic_ax(ax_b)
    t_fr = float(costs['Static RAG']['mean_seconds'])
    t_fu = float(costs['Full DB-Curator']['mean_seconds'])
    ax_b.bar([0, 1], [t_fr, t_fu], width=0.52, color=[tint(CONFIRMED, 0.45), CONFIRMED],
             edgecolor=BLACK, lw=0.7, zorder=3)
    ax_b.text(0, t_fr + 7, f'{t_fr:.1f} s', color=BLACK, fontsize=6.8, ha='center', va='bottom')
    ax_b.text(1, t_fu + 7, f'{t_fu:.1f} s\n({t_fu / 60:.1f} min)', color=BLACK, fontsize=6.8,
              ha='center', va='bottom', linespacing=1.12)
    ax_b.set(xlim=(-0.6, 1.6), ylim=(0, 330), xticks=[0, 1], yticks=[0, 100, 200, 300],
             ylabel='Mean runtime (s)')
    ax_b.set_xticklabels(['Frozen\nretrieval', 'Full\nDB-Curator'], fontsize=6.8, color=BLACK)

    return audit_and_save(c, 'SupplementaryCost')


def build_supplementary_runtime() -> dict:
    apply_nature_style()
    op_rows = read_csv(FG_DATA / 'benchmark_operational_current.csv')
    assert len(op_rows) == 1887
    H = 168.0
    c = MMCanvas(H)

    all_min = np.array([float(r['duration_sec']) / 60.0 for r in op_rows])
    ov_med = float(np.median(all_min))

    c.panel_letter(2.0, 3.5, 'a')
    ax_a = c.ax(17.0, 11.0, 152.0, 62.0)
    style_classic_ax(ax_a)

    # Pooled median runtime reference line (pure black!)
    ax_a.axhline(np.log10(ov_med), color=BLACK, lw=0.65, ls='--', zorder=1)
    ax_a.text(4.60, np.log10(ov_med), f'Median\n{ov_med:.1f} min', color=BLACK, fontsize=6.2,
              ha='left', va='center', linespacing=1.08, clip_on=False)

    rng = np.random.default_rng(13)
    for i, t in enumerate(TOPICS):
        vals = np.array([float(r['duration_sec']) / 60.0 for r in op_rows if r['topic'] == t])
        lv = np.log10(vals)
        col = DOMAIN_COLORS[i]

        jx = i - 0.19 + rng.uniform(-0.10, 0.10, size=len(lv))
        ax_a.scatter(jx, lv, s=3.2, color=col, alpha=0.25, edgecolors='none', zorder=1)
        grid = np.linspace(lv.min(), lv.max(), 180)
        kde = gaussian_kde(lv, bw_method=0.30)(grid)
        kde = kde / kde.max() * 0.34
        ax_a.fill_betweenx(grid, i + 0.05, i + 0.05 + kde, color=tint(col, 0.36),
                           edgecolor=BLACK, lw=0.55, zorder=2)
        p5, q25, q50, q75, p95 = np.percentile(lv, [5, 25, 50, 75, 95])
        ax_a.plot([i - 0.02, i - 0.02], [p5, p95], color=BLACK, lw=0.8, zorder=3)
        ax_a.add_patch(Rectangle((i - 0.07, q25), 0.10, q75 - q25, fc=col, ec=BLACK, lw=0.65, zorder=4))
        ax_a.plot(i - 0.02, q50, 'o', ms=3.8, mfc='white', mec=BLACK, mew=0.8, zorder=5)
        ax_a.text(i, 2.15, f'{float(np.median(vals)):.1f} min', color=BLACK, fontsize=6.9,
                  fontweight='bold', ha='center', va='bottom')

    ax_a.set(xlim=(-0.55, 4.55), ylim=(-0.42, 2.35), xticks=range(5), yticks=[0, 1, 2], ylabel='Runtime (min)')
    ax_a.set_yticklabels(['1', '10', '100'], color=BLACK)
    ax_a.set_xticklabels([f'{MED_NAMES[i]}\n({sum(r["topic"] == t for r in op_rows)})' for i, t in enumerate(TOPICS)],
                         fontsize=7.0, color=BLACK)

    c.panel_letter(2.0, 86.0, 'b')
    ax_b = c.ax(17.0, 95.0, 138.0, 58.0)
    style_classic_ax(ax_b)

    lx = np.log10([float(r['tokens']) for r in op_rows])
    ly = np.log10([float(r['duration_sec']) / 60.0 for r in op_rows])
    r_val = float(np.corrcoef(lx, ly)[0, 1])
    slope, intercept = np.polyfit(lx, ly, 1)

    cmap = LinearSegmentedColormap.from_list('navy_hex', [tint(CONFIRMED, 0.10), tint(CONFIRMED, 0.55), CONFIRMED])
    hb = ax_b.hexbin(lx, ly, gridsize=34, mincnt=1, cmap=cmap, linewidths=0.1, edgecolors='white')
    xx = np.linspace(4.15, 6.45, 50)
    ax_b.plot(xx, slope * xx + intercept, color=NEGATIVE, lw=1.1, ls='--', zorder=5)

    ax_b.text(0.03, 0.94, f'n = {len(op_rows):,}\nr = {r_val:.2f} (log$_{{10}}$ scale)\nslope = {slope:.2f}',
              transform=ax_b.transAxes, color=BLACK, fontsize=7.0, va='top', ha='left', linespacing=1.25)

    ax_b.set(xlim=(4.0, 6.55), ylim=(-0.38, 2.12), xticks=[4, 5, 6], yticks=[0, 1, 2],
             xlabel='Recorded tokens per candidate', ylabel='Runtime (min)')
    ax_b.set_xticklabels(['10k', '100k', '1M'], color=BLACK)
    ax_b.set_yticklabels(['1', '10', '100'], color=BLACK)

    cb = c.fig.colorbar(hb, cax=c.ax(160.0, 100.0, 3.2, 46.0))
    cb.set_ticks([1, 10, 20, 30])
    cb.set_label('Candidates per bin', fontsize=6.8, color=BLACK)
    cb.ax.tick_params(labelsize=6.6, colors=BLACK)
    cb.outline.set_edgecolor(BLACK)
    cb.outline.set_linewidth(0.6)

    return audit_and_save(c, 'SupplementaryRuntime')


def build_supplementary_profiles() -> dict:
    apply_nature_style()
    data = read_csv(FG_DATA / 'criterion_full_profiles.csv')
    assert len(data) == 28
    identity_criteria = {'Specific chemical', 'Small molecule'}
    H = 188.0
    c = MMCanvas(H)

    ax = c.ax(80.0, 10.0, 68.0, 158.0)
    style_classic_ax(ax, left=False, bottom=True)

    for gx in (0, 50, 100):
        ax.axvline(gx, color='#E6EAF0', lw=0.45, zorder=0)

    total_h = len(data) + 5 * 1.6
    ax.text(110.0, -1.0, r'$\Delta$ (pp)', color=BLACK, fontsize=6.8, fontweight='bold', ha='left', va='center', clip_on=False)

    h = 0.0
    for j, t in enumerate(TOPICS):
        sub = sorted([r for r in data if r['topic'] == t], key=lambda r: -float(r['delta']))
        nco = int(float(sub[0]['rows_confirmed']))
        notr = int(float(sub[0]['rows_other']))
        dcol = DOMAIN_COLORS[j]

        ax.plot([-112, -112], [h - 0.35, h + 0.35], color=dcol, lw=2.6, solid_capstyle='butt', clip_on=False)
        ax.text(-108, h, LONG_NAMES[j], color=BLACK, fontsize=7.3, fontweight='bold', ha='left', va='center', clip_on=False)
        ax.text(110.0, h, f'{nco} / {notr}', color=BLACK, fontsize=6.5, ha='left', va='center', clip_on=False)

        for k, r in enumerate(sub):
            y = h + 1.05 + k
            lbl = r['criterion_label'].replace('--', '–').replace('Eligible drug modality (ANY)', 'Drug modality (ANY)')
            role = r['gate_type']
            co = 100.0 * float(r['pass_rate_confirmed'])
            ot = 100.0 * float(r['pass_rate_other'])

            if lbl in identity_criteria:
                ax.add_patch(Rectangle((-112, y - 0.44), 246, 0.88, fc=BG_TINT, ec='none', zorder=1, clip_on=False))

            ax.text(-14, y, lbl, color=BLACK, fontsize=6.4, ha='right', va='center', clip_on=False)
            rcol = CONFIRMED if role == 'M' else NEGATIVE if role == 'X' else BLACK
            ax.text(-6.5, y, role, color=rcol, fontsize=5.8, fontweight='bold', ha='center', va='center',
                    bbox=dict(boxstyle='square,pad=0.16', fc='white', ec=rcol, lw=0.55), clip_on=False)
            ax.plot([ot, co], [y, y], color=BLACK, lw=1.05, zorder=2)
            ax.plot(ot, y, 'D', ms=4.0, mfc='white', mec=NEGATIVE, mew=1.0, zorder=4)
            ax.plot(co, y, 'o', ms=4.4, mfc=CONFIRMED, mec=BLACK, mew=0.55, zorder=5)
            ax.text(110.0, y, f'{co - ot:+.1f} pp', color=BLACK, fontsize=6.4, ha='left', va='center', clip_on=False)

        h += len(sub) + 1.65
        if j < 4:
            ax.plot([-112, 134], [h - 0.72, h - 0.72], color=RULE_LIGHT, lw=0.55, clip_on=False)

    ax.set(xlim=(-2, 103), ylim=(total_h - 0.2, -1.3), xticks=[0, 25, 50, 75, 100], yticks=[],
           xlabel='Recorded criterion indicator (%)')

    leg = [
        Line2D([], [], ls='', marker='o', ms=4.6, mfc=CONFIRMED, mec=BLACK, mew=0.55, label='Confirmed rows'),
        Line2D([], [], ls='', marker='D', ms=4.2, mfc='white', mec=NEGATIVE, mew=1.0, label='Other outcomes'),
        Line2D([], [], ls='', label='M mandatory  ·  X exclusion  ·  O optional'),
    ]
    c.fig.legend(handles=leg, loc='lower center', bbox_to_anchor=(0.5, 2.0 / H),
                 ncol=3, fontsize=6.6, handletextpad=0.35, columnspacing=1.2, frameon=False, labelcolor=BLACK)

    return audit_and_save(c, 'SupplementaryProfiles')


if __name__ == '__main__':
    print(build_figure6())
    print(build_supplementary_cost())
    print(build_supplementary_runtime())
    print(build_supplementary_profiles())
