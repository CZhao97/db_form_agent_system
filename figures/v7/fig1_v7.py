"""Figure 1 (v8): Flagship Nature Machine Intelligence editorial schematic.

Two-panel composition:
  (a) Domain-swappable specification -> hybrid literature corpus -> chemical NER & grounding -> visual relevance funnel.
  (b) Circular Researcher <-> Critique verification cycle orbiting a live Criterion State Board -> Release gate ->
      inspectable multi-domain database table (with real verified RDKit structures & DOIs from frozen data) + audit trail.
Zero grey text, zero clipart, zero UI pill clutter.
"""
from __future__ import annotations

import math
import numpy as np
from matplotlib.patches import Circle, FancyArrowPatch, Polygon, Rectangle

from theme_v7 import (
    BG_TINT, BG_WARM, BLACK, CONFIRMED, CRITIQUE, DOMAIN_COLORS, NEGATIVE,
    RULE_LIGHT, MMCanvas, W_MM, apply_nature_style, audit_and_save,
    draw_rdkit_molecule, tint,
)


def _dot_sup(ax, x: float, y: float, r: float = 1.15, z: int = 8):
    ax.add_patch(Circle((x, y), r, fc=CONFIRMED, ec=BLACK, lw=0.5, zorder=z))


def _dot_unr(ax, x: float, y: float, r: float = 1.15, z: int = 8):
    ax.add_patch(Circle((x, y), r, fc='white', ec=CRITIQUE, lw=1.1, zorder=z))


def _sym_neg(ax, x: float, y: float, r: float = 1.0, z: int = 8):
    ax.plot([x - r, x + r], [y - r, y + r], color=NEGATIVE, lw=1.15, solid_capstyle='round', zorder=z)
    ax.plot([x - r, x + r], [y + r, y - r], color=NEGATIVE, lw=1.15, solid_capstyle='round', zorder=z)


def _sym_tick(ax, x: float, y: float, s: float = 0.95, color: str = CONFIRMED, z: int = 8):
    ax.plot([x - 0.85 * s, x - 0.15 * s, x + 0.95 * s],
            [y + 0.05 * s, y + 0.72 * s, y - 0.72 * s],
            color=color, lw=1.15, solid_capstyle='round', solid_joinstyle='round', zorder=z)


def _arrow(ax, p0, p1, color: str = BLACK, lw: float = 0.85, ls: str = '-', ms: float = 6.5, rad: float = 0.0, z: int = 6):
    ax.add_patch(FancyArrowPatch(
        p0, p1, arrowstyle='-|>', mutation_scale=ms, color=color, lw=lw, ls=ls,
        connectionstyle=f'arc3,rad={rad}', shrinkA=0.4, shrinkB=0.4, zorder=z,
    ))


def _role_tag(ax, x: float, y: float, code: str, color: str, z: int = 7):
    ax.add_patch(Rectangle((x, y - 1.5), 3.8, 3.0, fc='white', ec=color, lw=0.65, zorder=z))
    ax.text(x + 1.9, y, code, color=color, fontsize=5.6, fontweight='bold', ha='center', va='center', zorder=z + 1)


def _draw_monochrome_ring(ax, cx: float, cy: float, r: float = 2.4, z: int = 5):
    pts = [(cx + r * math.cos(math.radians(60 * k - 30)),
            cy + r * math.sin(math.radians(60 * k - 30))) for k in range(6)]
    for k in range(6):
        ax.plot([pts[k][0], pts[(k + 1) % 6][0]], [pts[k][1], pts[(k + 1) % 6][1]],
                color=BLACK, lw=0.8, solid_capstyle='round', zorder=z)
    ax.add_patch(Circle((cx, cy), r * 0.54, fc='none', ec=BLACK, lw=0.55, zorder=z))
    for idx, (dx, dy) in [(5, (1.8, -0.9)), (2, (-1.8, 0.9))]:
        ax.plot([pts[idx][0], pts[idx][0] + dx], [pts[idx][1], pts[idx][1] + dy],
                color=BLACK, lw=0.75, solid_capstyle='round', zorder=z)


def build_figure1() -> dict:
    apply_nature_style()
    H = 116.0
    c = MMCanvas(H)
    ax = c.full_ax()

    # ========================================================================
    # PANEL a (TOP BAND, y = 2..44): From user scope to ranked candidate queue
    # ========================================================================
    c.panel_letter(2.0, 2.5, 'a')
    ax.text(7.2, 4.4, 'Scope definition, hybrid discovery and relevance triage',
            color=BLACK, fontsize=8.0, fontweight='bold', ha='left', va='center')

    # --- a1: User-approved Specification (fanned swappable domain sheets!) ---
    s_x, s_y, s_w, s_h = 4.0, 17.5, 38.0, 23.0
    # Top interaction strip: User <-> Refinement agent
    ax.text(s_x, 11.2, 'User request (u)', color=BLACK, fontsize=6.4, fontweight='bold', ha='left', va='center')
    _arrow(ax, (s_x + 21.8, 10.2), (s_x + 27.8, 10.2), color=BLACK, lw=0.75, ms=5.5)
    _arrow(ax, (s_x + 27.8, 12.2), (s_x + 21.8, 12.2), color=CONFIRMED, lw=0.75, ls='--', ms=5.5)
    ax.text(s_x + 29.0, 11.2, 'Refinement\nagent', color=CONFIRMED, fontsize=6.1, fontweight='bold',
            ha='left', va='center', linespacing=1.08)
    _arrow(ax, (s_x + 19.0, 13.6), (s_x + 19.0, 17.2), color=BLACK, lw=0.8, ms=5.5)

    # 4 subtle fanned sheets behind the active rubric sheet (encoding swappable domains cleanly!)
    for k in range(4, 0, -1):
        ox, oy = k * 1.15, -k * 0.72
        ax.add_patch(Rectangle((s_x + ox, s_y + oy), s_w, s_h, fc='white', ec=RULE_LIGHT, lw=0.55, zorder=2))
        ax.add_patch(Rectangle((s_x + ox + s_w - 1.2, s_y + oy), 1.2, s_h, fc=DOMAIN_COLORS[k], ec='none', zorder=3))
    # Front active specification sheet
    ax.add_patch(Rectangle((s_x, s_y), s_w, s_h, fc='white', ec=BLACK, lw=0.8, zorder=4))
    ax.add_patch(Rectangle((s_x, s_y), 1.4, s_h, fc=DOMAIN_COLORS[0], ec='none', zorder=5))
    ax.text(s_x + 3.2, s_y + 3.4, 'Approved scope (s) & rubric (r)', color=BLACK,
            fontsize=6.2, fontweight='bold', ha='left', va='center', zorder=6)
    ax.plot([s_x + 3.2, s_x + s_w - 2.0], [s_y + 5.8, s_y + 5.8], color=RULE_LIGHT, lw=0.5, zorder=6)

    for k, (code, desc, col) in enumerate([
        ('M', 'Mandatory criteria', CONFIRMED),
        ('X', 'Exclusion conditions', NEGATIVE),
        ('O', 'Optional guidance', BLACK),
    ]):
        ry = s_y + 9.0 + k * 4.5
        _role_tag(ax, s_x + 3.2, ry, code, col, z=6)
        ax.text(s_x + 8.4, ry, desc, color=BLACK, fontsize=5.8, ha='left', va='center', zorder=6)

    ax.text(s_x + s_w / 2 + 2.0, s_y + s_h + 2.6, 'Swap (s, r) across domains',
            color=CONFIRMED, fontsize=5.8, fontweight='bold', ha='center', va='center')

    _arrow(ax, (s_x + s_w + 5.2, 28.5), (53.2, 28.5), color=BLACK, lw=0.9, ms=6.5)

    # --- a2: Hybrid Literature Corpus (layered vector journal pages) ---
    l_x, l_y, l_w, l_h = 53.8, 13.0, 38.0, 27.5
    # Layered journal pages icon on left
    for k in (2, 1, 0):
        px, py = l_x + 1.2 + k * 1.1, l_y + 4.8 + k * 0.9
        ax.add_patch(Rectangle((px, py), 10.5, 14.5, fc='white', ec=BLACK, lw=0.6, zorder=3 + (2 - k)))
    # Crisp typographic lines + highlighted chemical span on front page
    fx, fy = l_x + 1.2, l_y + 4.8
    ax.add_patch(Rectangle((fx + 1.4, fy + 1.8), 7.6, 1.5, fc=CONFIRMED, ec='none', zorder=7))
    for ly in (4.8, 6.6, 8.4, 10.2, 12.0):
        ax.plot([fx + 1.4, fx + 8.9], [fy + ly, fy + ly], color=BLACK, lw=0.45, zorder=7)
    ax.add_patch(Rectangle((fx + 2.4, fy + 7.7), 4.8, 1.4, fc=tint(CONFIRMED, 0.35), ec='none', zorder=6))

    ax.text(l_x + 15.2, l_y + 6.5, 'Hybrid retrieval', color=BLACK, fontsize=6.6, fontweight='bold', ha='left', va='center')
    ax.text(l_x + 15.2, l_y + 10.8, 'PubMed · EPMC · S2', color=BLACK, fontsize=5.7, ha='left', va='center')
    ax.text(l_x + 15.2, l_y + 14.4, '+ 6.3M local papers', color=BLACK, fontsize=5.7, ha='left', va='center')
    ax.text(l_x + 15.2, l_y + 18.0, 'RRF rank fusion', color=CONFIRMED, fontsize=5.6, fontweight='bold', ha='left', va='center')
    ax.text(l_x + 15.2, l_y + 21.8, 'Full-text hydration', color=BLACK, fontsize=5.6, ha='left', va='center')

    _arrow(ax, (l_x + l_w + 0.5, 28.5), (97.5, 28.5), color=BLACK, lw=0.9, ms=6.5)

    # --- a3: Chemical NER & Grounding ---
    n_x, n_y, n_w, n_h = 98.2, 13.0, 37.5, 27.5
    ax.add_patch(Rectangle((n_x, n_y + 2.2), n_w, 24.0, fc=BG_TINT, ec=RULE_LIGHT, lw=0.65, zorder=2))
    ax.text(n_x + 2.0, n_y + 5.6, 'NER & identity grounding', color=BLACK, fontsize=6.4, fontweight='bold', ha='left', va='center')
    ax.text(n_x + 2.0, n_y + 9.2, 'HunFlair2 · PubChem · RDKit', color=BLACK, fontsize=5.5, ha='left', va='center')

    # Extracted compound-context row visual
    ax.add_patch(Rectangle((n_x + 2.0, n_y + 11.8), 22.0, 12.2, fc='white', ec=BLACK, lw=0.55, zorder=3))
    ax.text(n_x + 3.0, n_y + 14.5, '“...detected', color=BLACK, fontsize=5.5, ha='left', va='center', zorder=4)
    ax.text(n_x + 3.0, n_y + 17.8, 'entity e', color=CONFIRMED, fontsize=5.6, fontweight='bold', ha='left', va='center', zorder=4)
    ax.text(n_x + 11.5, n_y + 17.8, 'in sample', color=BLACK, fontsize=5.5, ha='left', va='center', zorder=4)
    ax.text(n_x + 3.0, n_y + 21.2, 'matrix...” [DOI]', color=BLACK, fontsize=5.5, ha='left', va='center', zorder=4)

    _draw_monochrome_ring(ax, cx=n_x + 30.8, cy=n_y + 16.5, r=2.3, z=5)
    ax.text(n_x + 30.8, n_y + 22.6, 'IDs & aliases', color=BLACK, fontsize=5.4, ha='center', va='center', zorder=5)

    _arrow(ax, (n_x + n_w + 0.5, 28.5), (141.5, 28.5), color=BLACK, lw=0.9, ms=6.5)

    # --- a4: Geometric Relevance Funnel (Top-K -> l >= 0.7 -> Verification queue E') ---
    f_x, f_w = 142.2, 38.0
    ax.text(f_x + f_w / 2, 13.6, 'Ranking & triage', color=BLACK, fontsize=6.5, fontweight='bold', ha='center', va='center')
    ax.text(f_x + f_w / 2, 17.0, r'Top-$K$ by $s_{\mathrm{topic}}$, $\ell(e,s,r)\geq 0.7$',
            color=BLACK, fontsize=5.5, ha='center', va='center')

    # Tapering funnel trapezoid
    fcx = f_x + f_w * 0.42
    funnel_pts = [
        (fcx - 14.5, 19.6),
        (fcx + 14.5, 19.6),
        (fcx + 5.6, 37.8),
        (fcx - 5.6, 37.8),
    ]
    ax.add_patch(Polygon(funnel_pts, closed=True, fc=BG_TINT, ec=BLACK, lw=0.65, zorder=2))
    # Scatter dots inside funnel: discarded (open/light) above cutoff vs kept (navy) below cutoff!
    rng = np.random.default_rng(11)
    cut_y = 29.8
    # Upper pool dots (filtered out)
    for px, py in [(-10.5, 21.5), (-6.0, 22.8), (-1.5, 21.4), (3.5, 22.6), (8.8, 21.8),
                   (-8.2, 25.4), (-3.5, 24.8), (1.8, 25.6), (6.5, 25.2), (-5.2, 27.8), (4.2, 27.6)]:
        ax.add_patch(Circle((fcx + px, py), 0.78, fc='white', ec=BLACK, lw=0.55, zorder=4))
    # Highlighted relevant dots passing downward
    for px, py in [(-1.8, 27.5), (1.4, 24.2), (-3.8, 32.0), (0.0, 31.8), (3.5, 32.2),
                   (-2.2, 35.2), (1.8, 35.0), (0.0, 36.2)]:
        ax.add_patch(Circle((fcx + px, py), 0.85, fc=CONFIRMED, ec=BLACK, lw=0.45, zorder=5))

    # Crisp red dashed cutoff line l >= 0.7
    ax.plot([fcx - 11.2, fcx + 11.2], [cut_y, cut_y], color=NEGATIVE, lw=0.95, ls='--', zorder=6)
    ax.text(fcx + 12.2, cut_y, r'$\ell \geq 0.7$', color=NEGATIVE, fontsize=6.0, fontweight='bold', ha='left', va='center', zorder=7)
    ax.text(fcx + 14.0, 23.2, 'Filtered\nout', color=BLACK, fontsize=5.3, ha='left', va='center', linespacing=1.08)
    ax.text(fcx + 8.4, 35.0, r'Queue $E^{\prime}$', color=CONFIRMED, fontsize=5.8, fontweight='bold', ha='left', va='center')

    # Clean horizontal divider between Panel a and Panel b
    ax.plot([2.0, W_MM - 2.0], [45.8, 45.8], color=RULE_LIGHT, lw=0.7, zorder=1)

    # Routing arrow from Queue E' cleanly down into Panel b Researcher (at x = 82.0, completely clear of Panel b title!)
    ax.plot([fcx, fcx, 82.0], [38.0, 42.4, 42.4], color=CONFIRMED, lw=0.95, zorder=5)
    _arrow(ax, (82.0, 42.4), (82.0, 53.6), color=CONFIRMED, lw=0.95, ms=6.5, z=6)
    ax.text(120.0, 42.4, r'Per-candidate session ($e \in E^{\prime}$)',
            color=CONFIRMED, fontsize=5.8, fontweight='bold', ha='center', va='center',
            bbox=dict(boxstyle='square,pad=0.18', fc='white', ec='none'), zorder=7)

    # ========================================================================
    # PANEL b (BOTTOM HERO BAND, y = 47..114):
    #   Left: Circular Researcher <-> Critique engine orbiting Live Criterion Board
    #   Right: Release gate -> Multi-Domain Verified Database Table + Audit Trail
    # ========================================================================
    c.panel_letter(2.0, 47.4, 'b')
    ax.text(7.2, 49.3, 'Dual-agent verification and database release',
            color=BLACK, fontsize=8.0, fontweight='bold', ha='left', va='center')

    # --- b-LEFT: Circular Researcher <-> Critique Cycle ---
    bx, bw = 18.2, 70.0

    # Top module: Researcher Agent
    ax.add_patch(Rectangle((bx, 54.0), bw, 13.8, fc=tint(CONFIRMED, 0.055), ec=CONFIRMED, lw=0.85, zorder=3))
    ax.text(bx + 2.0, 57.5, 'Researcher agent', color=CONFIRMED, fontsize=6.9, fontweight='bold', ha='left', va='center', zorder=4)
    ax.text(bx + bw - 2.0, 57.5, 'PubChem · adaptive search · FAISS + rerank', color=BLACK,
            fontsize=5.3, ha='right', va='center', zorder=4)
    ax.plot([bx + 2.0, bx + bw - 2.0], [60.2, 60.2], color=RULE_LIGHT, lw=0.45, zorder=4)
    ax.text(bx + bw / 2, 63.8, '1. Enrich IDs  →  2. Adaptive search (exact → relaxed)  →  3. Retrieve spans',
            color=BLACK, fontsize=5.2, ha='center', va='center', zorder=4)

    # Center core: LIVE CRITERION STATE BOARD (minimal booktabs table!)
    mx, my, mw, mh = bx + 2.0, 71.5, bw - 4.0, 19.8
    ax.add_patch(Rectangle((mx, my), mw, mh, fc='white', ec=BLACK, lw=0.65, zorder=3))
    ax.text(mx + 1.8, my + 2.8, 'Criterion state board', color=BLACK, fontsize=6.0, fontweight='bold', ha='left', va='center', zorder=4)
    p1_x, p2_x, sp_x = mx + 34.0, mx + 43.5, mx + 49.2
    ax.text(p1_x, my + 2.8, 'Pass 1', color=BLACK, fontsize=5.6, style='italic', ha='center', va='center', zorder=4)
    ax.text(p2_x, my + 2.8, 'Pass 2', color=CONFIRMED, fontsize=5.6, fontweight='bold', ha='center', va='center', zorder=4)
    ax.text(sp_x, my + 2.8, 'Cited span', color=BLACK, fontsize=5.6, fontweight='bold', ha='left', va='center', zorder=4)
    ax.plot([mx + 1.4, mx + mw - 1.4], [my + 5.1, my + 5.1], color=BLACK, lw=0.55, zorder=4)

    board_rows = [
        ('M1', 'Origin / formation', CONFIRMED, 'sup', 'sup', '[ref 1] exact'),
        ('M2', 'Target context link', CONFIRMED, 'unr', 'sup', '[ref 2] added'),
        ('X1', 'Not class-only', NEGATIVE, 'sup', 'sup', 'cleared'),
    ]
    for k, (code, lbl, ccol, s1, s2, span_txt) in enumerate(board_rows):
        ry = my + 8.0 + k * 4.5
        _role_tag(ax, mx + 1.6, ry, code, ccol, z=5)
        ax.text(mx + 6.5, ry, lbl, color=BLACK, fontsize=5.55, ha='left', va='center', zorder=5)
        if s1 == 'sup':
            _dot_sup(ax, p1_x, ry, r=1.08)
        else:
            _dot_unr(ax, p1_x, ry, r=1.08)
            _arrow(ax, (p1_x + 1.6, ry), (p2_x - 1.6, ry), color=CRITIQUE, lw=0.95, ms=5.5, z=7)
        _dot_sup(ax, p2_x, ry, r=1.08)
        ax.text(sp_x, ry, span_txt, color=CONFIRMED if 'added' in span_txt else BLACK,
                fontsize=5.35, fontweight='bold' if 'added' in span_txt else 'normal', ha='left', va='center', zorder=5)

    # Short vertical coupling ticks: Researcher -> Board -> Critique
    _arrow(ax, (bx + bw / 2, 68.0), (bx + bw / 2, 71.2), color=CONFIRMED, lw=0.8, ms=5.5)
    _arrow(ax, (bx + bw / 2, 91.5), (bx + bw / 2, 94.7), color=BLACK, lw=0.8, ms=5.5)

    # Bottom module: Critique Agent (read-only)
    ax.add_patch(Rectangle((bx, 95.0), bw, 13.0, fc=BG_WARM, ec=CRITIQUE, lw=0.85, zorder=3))
    ax.text(bx + 2.0, 98.4, 'Critique agent', color=CRITIQUE, fontsize=6.9, fontweight='bold', ha='left', va='center', zorder=4)
    ax.text(bx + bw - 2.0, 98.4, 'read-only review · no search tools', color=BLACK,
            fontsize=5.35, ha='right', va='center', zorder=4)
    ax.text(bx + 2.0, 102.2, 'Reviews label & cited spans criterion by criterion; flags gap (M2) or approves',
            color=BLACK, fontsize=5.3, ha='left', va='center', zorder=4)
    ax.text(bx + 2.0, 105.6, 'Stops on approval, exclusion, or search budget  ·  Case walkthroughs in Fig. 6',
            color=CONFIRMED, fontsize=5.3, style='italic', ha='left', va='center', zorder=4)

    # TRUE CURVED CYCLE ARCS (cleanly separated from side labels!)
    _arrow(ax, (bx - 0.5, 101.5), (bx - 0.5, 60.8), color=NEGATIVE, lw=1.2, ls='--', ms=7.2, rad=-0.16, z=6)
    ax.text(1.8, 81.2, 'Targeted\nfollow-up\n(resolve M2)', color=NEGATIVE, fontsize=5.55, fontweight='bold',
            ha='left', va='center', linespacing=1.15, zorder=7)

    _arrow(ax, (bx + bw + 0.5, 60.8), (bx + bw + 0.5, 101.5), color=CONFIRMED, lw=1.0, ms=6.8, rad=-0.16, z=6)
    ax.text(bx + bw + 4.4, 81.2, 'draft +\ncited\nspans', color=BLACK, fontsize=5.45,
            ha='left', va='center', linespacing=1.14, zorder=7)

    # Exit arrow from Critique approval -> Stage 4 Release Gate (cleanly separated at x = 105.8!)
    ax.plot([bx + bw + 0.3, 105.8, 105.8], [103.5, 103.5, 58.5], color=BLACK, lw=0.9, zorder=5)
    _arrow(ax, (105.8, 58.5), (109.2, 58.5), color=BLACK, lw=0.9, ms=6.5, z=6)
    ax.text(105.8, 96.5, 'exit', color=BLACK, fontsize=5.45, fontweight='bold', ha='center', va='center',
            bbox=dict(boxstyle='square,pad=0.14', fc='white', ec='none'), zorder=7)

    # --- b-RIGHT: Release Gate -> Multi-Domain Verified Database Table + Audit Trail (x = 109.5..181.5) ---
    dx, dw = 109.5, 72.0

    # 1. Release gate bar
    ax.add_patch(Rectangle((dx, 54.0), dw, 9.0, fc='white', ec=BLACK, lw=0.75, zorder=3))
    ax.text(dx + 2.0, 56.8, 'Release gate', color=BLACK, fontsize=6.4, fontweight='bold', ha='left', va='center', zorder=4)
    gate_items = [(dx + 19.5, 'DOI / PMID'), (dx + 37.0, 'Exact span'), (dx + 53.5, 'All M · X cleared')]
    for gx, glbl in gate_items:
        _sym_tick(ax, gx, 56.8, s=0.9, color=CONFIRMED)
        ax.text(gx + 2.0, 56.8, glbl, color=BLACK, fontsize=5.5, ha='left', va='center', zorder=4)
    ax.text(dx + 2.0, 60.8, 'Passes all checks → Released database  |  Otherwise → Audit trail',
            color=BLACK, fontsize=5.4, ha='left', va='center', zorder=4)

    _arrow(ax, (dx + dw / 2, 63.3), (dx + dw / 2, 66.2), color=CONFIRMED, lw=0.9, ms=6.0)

    # 2. REAL MULTI-DOMAIN RELEASED DATABASE TABLE (Booktabs Nature style, real frozen data!)
    ty_top = 67.8
    ax.text(dx, ty_top, 'Released database (Confirmed rows across domains)', color=CONFIRMED,
            fontsize=6.3, fontweight='bold', ha='left', va='center')
    # Booktabs top rule
    ax.plot([dx, dx + dw], [ty_top + 2.3, ty_top + 2.3], color=BLACK, lw=0.85, zorder=4)
    # Column headers
    c_ent, c_mol, c_rub, c_src = dx + 2.2, dx + 31.0, dx + 42.5, dx + 51.0
    hy = ty_top + 4.4
    ax.text(c_ent, hy, 'Entity (domain)', color=BLACK, fontsize=5.55, fontweight='bold', ha='left', va='center')
    ax.text(c_mol, hy, 'Structure', color=BLACK, fontsize=5.55, fontweight='bold', ha='center', va='center')
    ax.text(c_rub, hy, 'Rubric', color=BLACK, fontsize=5.55, fontweight='bold', ha='center', va='center')
    ax.text(c_src, hy, 'Verified citations', color=BLACK, fontsize=5.55, fontweight='bold', ha='left', va='center')
    ax.plot([dx, dx + dw], [hy + 2.0, hy + 2.0], color=BLACK, lw=0.5, zorder=4)

    # 3 real verified entries from frozen citation_instances.csv!
    db_rows = [
        ('2,4,6-Trichlorophenol', 'DBPs', DOMAIN_COLORS[0], 'Oc1c(Cl)cc(Cl)cc1Cl', 'C6H3Cl3O',
         '4 papers', '10.1038/s41598-024...'),
        ('5-Fluorouracil', 'Drugs', DOMAIN_COLORS[2], 'O=c1[nH]c(=O)c(F)c[nH]1', 'C4H3FN2O2',
         '18 papers', '10.1186/2050-6511...'),
        ('5-Hydroxytryptamine', 'Endog.', DOMAIN_COLORS[3], 'NCCc1c[nH]c2ccc(O)cc12', 'C10H12N2O',
         '11 papers', '10.3390/ph14020076'),
    ]
    for k, (ename, dom, dcol, smi, form, ncit, doi_short) in enumerate(db_rows):
        ry = hy + 5.6 + k * 7.2
        if k % 2 == 1:
            ax.add_patch(Rectangle((dx, ry - 3.4), dw, 6.8, fc=BG_TINT, ec='none', zorder=1))
        # Orthogonal domain accent bar on left edge
        ax.add_patch(Rectangle((dx, ry - 2.6), 1.1, 5.2, fc=dcol, ec='none', zorder=3))
        ax.text(c_ent, ry - 1.1, ename, color=BLACK, fontsize=5.6, fontweight='bold', ha='left', va='center', zorder=4)
        ax.text(c_ent, ry + 1.5, dom, color=dcol, fontsize=5.2, fontweight='bold', ha='left', va='center', zorder=4)

        # Real Kekulized RDKit 2D vector structure!
        draw_rdkit_molecule(
            ax, smi, cx=c_mol, cy=ry, box_w=12.6, box_h=6.2,
            bond_len_mm=1.42, lw=0.62, font_size=3.8, expected_formula=form, zorder=5,
        )

        # 3 crisp navy rubric-passed dots
        for dj in (-2.4, 0.0, 2.4):
            _dot_sup(ax, c_rub + dj, ry, r=0.82, z=5)

        ax.text(c_src, ry - 1.1, ncit, color=CONFIRMED, fontsize=5.45, fontweight='bold', ha='left', va='center', zorder=4)
        ax.text(c_src, ry + 1.5, doi_short, color=BLACK, fontsize=5.1, ha='left', va='center', zorder=4)

    # Booktabs bottom rule
    bot_rule_y = hy + 5.6 + 2 * 7.2 + 3.8
    ax.plot([dx, dx + dw], [bot_rule_y, bot_rule_y], color=BLACK, lw=0.85, zorder=4)

    # 3. Retained Non-Release Audit Trail (exact canonical names matching Fig. 3a!)
    ay = bot_rule_y + 3.4
    ax.text(dx, ay, 'Retained non-release audit trail (full provenance preserved)',
            color=BLACK, fontsize=5.8, fontweight='bold', ha='left', va='center')
    audit_grid = [
        (dx + 1.6, ay + 3.8, 'Suspected', 'unr'),
        (dx + 34.0, ay + 3.8, 'Insufficient Direct Evidence', 'unr'),
        (dx + 1.6, ay + 7.6, 'Explicit Negative Evidence', 'neg'),
        (dx + 34.0, ay + 7.6, 'Out of scope / class-level', 'neg'),
    ]
    for ax_i, ay_i, albl, kind in audit_grid:
        if kind == 'unr':
            _dot_unr(ax, ax_i, ay_i, r=0.95)
        else:
            _sym_neg(ax, ax_i, ay_i, r=0.88)
        ax.text(ax_i + 2.4, ay_i, albl, color=BLACK, fontsize=5.5, ha='left', va='center')

    # ========================================================================
    # BOTTOM SYMBOL KEY (pure black text, 100% explicit)
    # ========================================================================
    ky = 113.2
    ax.plot([2.0, W_MM - 2.0], [110.2, 110.2], color=RULE_LIGHT, lw=0.5)
    _dot_sup(ax, 4.0, ky, r=1.05)
    ax.text(6.6, ky, 'Supported / exclusion cleared', color=BLACK, fontsize=5.9, ha='left', va='center')
    _dot_unr(ax, 53.0, ky, r=1.05)
    ax.text(55.6, ky, 'Unresolved / follow-up needed', color=BLACK, fontsize=5.9, ha='left', va='center')
    _sym_neg(ax, 106.0, ky, r=0.95)
    ax.text(108.6, ky, 'Contradicted / out of scope', color=BLACK, fontsize=5.9, ha='left', va='center')

    return audit_and_save(c, 'Figure1')


if __name__ == '__main__':
    print(build_figure1())
