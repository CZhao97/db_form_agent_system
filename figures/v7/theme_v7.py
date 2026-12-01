"""Nature Machine Intelligence v7 visual theme, orthogonal palettes, chemistry draw, and QA."""
from __future__ import annotations

import csv
import json
import math
import os
import warnings
from pathlib import Path
from typing import Iterable, Sequence

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import to_rgb
from matplotlib.font_manager import FontProperties
from matplotlib.patches import FancyBboxPatch, Circle, Polygon, Rectangle
from matplotlib.text import Text
import numpy as np

from rdkit import Chem
from rdkit.Chem import AllChem, rdMolDescriptors

# ---------------------------------------------------------------- Paths
_REPO_ROOT = Path(__file__).resolve().parents[2]
_ENV_DATA = os.environ.get('DB_CURATOR_DATA_DIR', '').strip()
if _ENV_DATA:
    MS = Path(_ENV_DATA).expanduser().resolve()
elif (_REPO_ROOT / 'deliverables' / 'nmi_rewrite_20261026' / 'manuscript' / 'figure_generation' / 'source_data').exists():
    MS = _REPO_ROOT / 'deliverables' / 'nmi_rewrite_20261026' / 'manuscript'
elif (_REPO_ROOT / 'manuscript' / 'figure_generation' / 'source_data').exists():
    MS = _REPO_ROOT / 'manuscript'
else:
    MS = _REPO_ROOT / 'data'

FG_DATA = MS / 'figure_generation/source_data'
STORY_DATA = FG_DATA / 'story_panels'
TABLE1_DATA = FG_DATA / 'merged_table1'
SD = MS / 'source_data'
OUT_DIR = Path(
    os.environ.get('DB_CURATOR_FIGURES_OUT', str(_REPO_ROOT / 'figures' / 'output'))
).expanduser().resolve()
OUT_DIR.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------- Geometry
W_MM = 183.0  # Nature double-column width in mm
MM_TO_IN = 1.0 / 25.4

# ---------------------------------------------------------------- Orthogonal Palettes
# Pure black for ALL primary & secondary text (ZERO grey text rule!)
BLACK = '#000000'
RULE_LIGHT = '#D0D5DC'   # Structural hairline dividers / card borders only (never text)
RULE_MED = '#8C96A3'     # Dashed guide lines only (never text)
BG_TINT = '#F5F7FA'      # Subtle neutral card tint
BG_WARM = '#FBF6EE'      # Subtle Critique tint
BG_ALERT = '#FDF3F2'     # Subtle unresolved/negative tint

# Channel 1: 5 Chemical Domains (mutually distinct, CVD-safe, orthogonal to Outcome hues)
TOPICS = [
    'dbp',
    'blood_exposome',
    'drug_compounds',
    'human_endogenous_metabolites',
    'microbial_natural_products',
]
SHORT_NAMES = ['DBPs', 'Blood', 'Drugs', 'Endog.', 'Micro. NP']
MED_NAMES = ['DBPs', 'Blood exposome', 'Drugs', 'Endogenous', 'Microbial NP']
LONG_NAMES = [
    'Disinfection by-products',
    'Blood exposome',
    'Drugs',
    'Endogenous metabolites',
    'Microbial natural products',
]
DOMAIN_COLORS = [
    '#00798C',  # DBPs: Deep Teal
    '#D4821A',  # Blood exposome: Warm Ochre
    '#2A8C55',  # Drugs: Botanical Green
    '#735399',  # Endogenous metabolites: Plum Violet
    '#8C5A3C',  # Microbial NP: Umber Bronze
]
DOMAIN_MAP = dict(zip(TOPICS, DOMAIN_COLORS))

# Channel 2: Verification / Rubric States (strictly orthogonal to Domain hues!)
CONFIRMED = '#1D3E6E'    # Deep Navy Ink (Confirmed / Supported / Researcher)
SUSPECTED = '#8BAFD6'    # Soft Steel Sky (Suspected)
INSUFFICIENT = '#DCE0E6' # Cool Light Slate fill (Insufficient Direct Evidence)
NEGATIVE = '#C0392B'     # Brick Crimson (Explicit Negative / Contradicted / Mismatch)
OUT_SCOPE = '#EBA79E'    # Pale Coral (Out of scope or class-level only)
CRITIQUE = '#A66D12'     # Deep Ochre-Bronze (Critique / Unresolved follow-up accent)

OUTCOME_SPEC = [
    ('Confirmed', 'Confirmed', CONFIRMED),
    ('Suspected', 'Suspected', SUSPECTED),
    ('Insufficient Direct Evidence', 'Insufficient Direct Evidence', INSUFFICIENT),
    ('Explicit Negative Evidence', 'Explicit Negative Evidence', NEGATIVE),
    ('Out of scope or class-level only', 'Out of scope or class-level only', OUT_SCOPE),
]


def tint(hex_color: str, strength: float) -> tuple[float, float, float]:
    """Mix color toward white; strength=1 is full color, 0 is pure white."""
    r, g, b = to_rgb(hex_color)
    return (1.0 - strength * (1.0 - r), 1.0 - strength * (1.0 - g), 1.0 - strength * (1.0 - b))


def apply_nature_style() -> None:
    """Classic pre-GPT Nature print aesthetic: pure #000000 ink, L-axes, outward ticks."""
    plt.rcParams.update({
        'font.family': 'sans-serif',
        'font.sans-serif': ['Liberation Sans', 'Arial', 'Helvetica', 'Nimbus Sans', 'DejaVu Sans'],
        'font.size': 7.5,
        'axes.labelsize': 8.0,
        'axes.titlesize': 8.0,
        'xtick.labelsize': 7.2,
        'ytick.labelsize': 7.2,
        'legend.fontsize': 7.2,
        'axes.linewidth': 0.7,
        'axes.edgecolor': BLACK,
        'axes.labelcolor': BLACK,
        'text.color': BLACK,
        'xtick.color': BLACK,
        'ytick.color': BLACK,
        'xtick.direction': 'out',
        'ytick.direction': 'out',
        'xtick.major.width': 0.7,
        'ytick.major.width': 0.7,
        'xtick.major.size': 3.0,
        'ytick.major.size': 3.0,
        'xtick.major.pad': 2.5,
        'ytick.major.pad': 2.5,
        'axes.labelpad': 3.5,
        'axes.spines.top': False,
        'axes.spines.right': False,
        'axes.grid': False,
        'legend.frameon': False,
        'svg.fonttype': 'none',
        'pdf.fonttype': 42,
        'ps.fonttype': 42,
        'savefig.facecolor': 'white',
        'figure.facecolor': 'white',
        'mathtext.default': 'regular',
    })


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))


def wilson_ci(k: int, n: int, z: float = 1.959963984540054) -> tuple[float, float, float]:
    """Return (p, low, high) as percentages [0, 100]."""
    p = k / n
    denom = 1.0 + z * z / n
    center = (p + z * z / (2.0 * n)) / denom
    half = z * math.sqrt((p * (1.0 - p) + z * z / (4.0 * n)) / n) / denom
    return 100.0 * p, 100.0 * max(0.0, center - half), 100.0 * min(1.0, center + half)


def cohen_kappa(tp: int, fp: int, fn: int, tn: int) -> float:
    n = tp + fp + fn + tn
    po = (tp + tn) / n
    pe = ((tp + fp) * (tp + fn) + (fn + tn) * (fp + tn)) / (n * n)
    return (po - pe) / (1.0 - pe)


class MMCanvas:
    """Precise millimetre canvas from top-left origin (Nature double-column = 183 mm)."""

    def __init__(self, height_mm: float, width_mm: float = W_MM):
        self.w = width_mm
        self.h = height_mm
        self.fig = plt.figure(figsize=(width_mm * MM_TO_IN, height_mm * MM_TO_IN), dpi=300)

    def ax(self, x: float, y: float, w: float, h: float):
        return self.fig.add_axes([x / self.w, (self.h - y - h) / self.h, w / self.w, h / self.h])

    def full_ax(self):
        ax = self.ax(0, 0, self.w, self.h)
        ax.set(xlim=(0, self.w), ylim=(self.h, 0))
        ax.axis('off')
        return ax

    def text(self, x: float, y: float, s: str, **kw):
        kw.setdefault('color', BLACK)
        kw.setdefault('va', 'baseline')
        return self.fig.text(x / self.w, (self.h - y) / self.h, s, **kw)

    def panel_letter(self, x: float, y: float, letter: str):
        """Classic Nature bold lowercase panel letter, pure black."""
        return self.text(x, y, letter, fontsize=9.5, fontweight='bold', color=BLACK, va='top', ha='left')


def style_classic_ax(ax, left: bool = True, bottom: bool = True) -> None:
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    ax.spines['left'].set_visible(left)
    ax.spines['bottom'].set_visible(bottom)
    for sp in ('left', 'bottom'):
        ax.spines[sp].set_color(BLACK)
        ax.spines[sp].set_linewidth(0.7)
    ax.tick_params(colors=BLACK, direction='out', width=0.7, length=3.0)
    if not left:
        ax.tick_params(axis='y', length=0)
    if not bottom:
        ax.tick_params(axis='x', length=0)


def _is_faded_grey(color) -> bool:
    """Detect washed-out neutral grey text (forbidden under zero-grey-text rule)."""
    try:
        r, g, b = to_rgb(color)
    except Exception:
        return False
    # White text on dark fills is allowed; pure/near black is allowed; chromatic colors are allowed.
    if max(r, g, b) < 0.08:
        return False  # black
    if min(r, g, b) > 0.94:
        return False  # white (on dark bars/badges)
    spread = max(r, g, b) - min(r, g, b)
    return spread < 0.08  # neutral mid-grey!


def audit_and_save(canvas: MMCanvas, name: str, out_dir: Path = OUT_DIR) -> dict:
    """Save PDF/SVG/PNG/TIFF and run strict QA: 0 overlaps, 0 OOB, 0 grey text, 0 missing glyphs."""
    fig = canvas.fig
    missing_glyphs = []
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter('always')
        fig.canvas.draw()
        renderer = fig.canvas.get_renderer()
        texts = [t for t in fig.findobj(Text) if t.get_visible() and t.get_text().strip()]
        boxes = [Text.get_window_extent(t, renderer) for t in texts]

        overlaps, oob, small, grey_texts = [], [], [], []
        for i, b in enumerate(boxes):
            txt = texts[i].get_text().replace('\n', ' ')
            if b.x0 < -1.0 or b.y0 < -1.0 or b.x1 > fig.bbox.width + 1.0 or b.y1 > fig.bbox.height + 1.0:
                oob.append(txt)
            if texts[i].get_fontsize() < 5.5:
                small.append((txt, texts[i].get_fontsize()))
            if _is_faded_grey(texts[i].get_color()):
                grey_texts.append((txt, texts[i].get_color()))
            for j in range(i + 1, len(boxes)):
                q = boxes[j]
                ox = min(b.x1, q.x1) - max(b.x0, q.x0)
                oy = min(b.y1, q.y1) - max(b.y0, q.y0)
                if ox > 1.5 and oy > 1.5:
                    overlaps.append([txt, texts[j].get_text().replace('\n', ' ')])

        out_dir.mkdir(parents=True, exist_ok=True)
        for ext in ('pdf', 'svg', 'png', 'tiff'):
            kw = {'dpi': 600 if ext == 'tiff' else 300, 'facecolor': 'white'}
            if ext == 'tiff':
                kw['pil_kwargs'] = {'compression': 'tiff_lzw'}
            fig.savefig(out_dir / f'{name}.{ext}', **kw)
        for w in caught:
            msg = str(w.message)
            if 'Glyph' in msg or 'missing from font' in msg:
                missing_glyphs.append(msg)

    plt.close(fig)
    report = {
        'figure': name,
        'size_mm': [canvas.w, canvas.h],
        'overlaps': len(overlaps),
        'overlap_pairs': overlaps,
        'oob': len(oob),
        'oob_texts': oob,
        'grey_texts': len(grey_texts),
        'grey_items': grey_texts,
        'small_texts': small,
        'missing_glyphs': len(missing_glyphs),
        'glyph_warnings': missing_glyphs,
    }
    return report


# ---------------------------------------------------------------- Vector Chemistry Drawing
ATOM_COLORS = {
    'O': '#B52B27',  # Crisp ChemDraw crimson-red
    'N': '#1D3E6E',  # Crisp deep navy
    'P': '#A65E12',  # Crisp amber-ochre
    'S': '#8C7010',
    'Cl': '#2A8C55',
    'F': '#2A8C55',
}


def draw_rdkit_molecule(
    ax,
    smiles: str,
    cx: float,
    cy: float,
    box_w: float,
    box_h: float,
    bond_len_mm: float | None = None,
    lw: float = 0.95,
    font_size: float = 6.3,
    rotate_deg: float = 0.0,
    expected_formula: str | None = None,
    zorder: int = 5,
) -> str:
    """Draw a Kekulized RDKit 2D vector structure cleanly into an mm-coordinate axis (y-down)."""
    mol = Chem.MolFromSmiles(smiles)
    assert mol is not None, f'Invalid SMILES: {smiles}'
    formula = rdMolDescriptors.CalcMolFormula(mol)
    if expected_formula is not None:
        assert formula == expected_formula, f'Formula mismatch: {formula} != {expected_formula}'
    Chem.Kekulize(mol, clearAromaticFlags=True)
    AllChem.Compute2DCoords(mol)
    conf = mol.GetConformer()

    pts = np.array([[conf.GetAtomPosition(i).x, conf.GetAtomPosition(i).y] for i in range(mol.GetNumAtoms())])
    if rotate_deg:
        th = math.radians(rotate_deg)
        R = np.array([[math.cos(th), -math.sin(th)], [math.sin(th), math.cos(th)]])
        pts = pts @ R.T
    # Flip y for y-down canvas
    pts[:, 1] = -pts[:, 1]

    # Measure native median bond length
    blens = []
    for b in mol.GetBonds():
        p0, p1 = pts[b.GetBeginAtomIdx()], pts[b.GetEndAtomIdx()]
        blens.append(float(np.linalg.norm(p1 - p0)))
    nat_blen = float(np.median(blens)) if blens else 1.5

    # Compute scale: respect target uniform bond_len_mm, capped to fit box_w x box_h
    span_x = max(pts[:, 0].max() - pts[:, 0].min(), 1e-3)
    span_y = max(pts[:, 1].max() - pts[:, 1].min(), 1e-3)
    fit_scale = min((box_w * 0.86) / span_x, (box_h * 0.84) / span_y)
    if bond_len_mm is not None:
        scale = min(fit_scale, bond_len_mm / nat_blen)
    else:
        scale = fit_scale

    pts = (pts - 0.5 * (pts.min(axis=0) + pts.max(axis=0))) * scale
    pts[:, 0] += cx
    pts[:, 1] += cy

    # Identify ring centroids for inner double-bond offset direction
    ring_info = mol.GetRingInfo().AtomRings()
    ring_centers = [pts[list(r)].mean(axis=0) for r in ring_info]

    # Heteroatom masks
    atom_labels = {}
    for atom in mol.GetAtoms():
        idx = atom.GetIdx()
        sym = atom.GetSymbol()
        if sym != 'C':
            nh = atom.GetTotalNumHs()
            if nh == 0:
                lbl = sym
            elif nh == 1:
                lbl = f'{sym}H'
            else:
                lbl = f'{sym}H$_{{{nh}}}$'
            atom_labels[idx] = (lbl, ATOM_COLORS.get(sym, BLACK))

    # Draw bonds
    dbl_offset = max(0.55, 0.17 * nat_blen * scale)
    for bond in mol.GetBonds():
        i, j = bond.GetBeginAtomIdx(), bond.GetEndAtomIdx()
        p0, p1 = pts[i].copy(), pts[j].copy()
        vec = p1 - p0
        L = float(np.linalg.norm(vec))
        if L < 1e-6:
            continue
        u = vec / L
        n = np.array([-u[1], u[0]])

        # Trim near heteroatom labels
        trim0 = 1.45 if i in atom_labels else 0.0
        trim1 = 1.45 if j in atom_labels else 0.0
        q0 = p0 + u * min(trim0, L * 0.38)
        q1 = p1 - u * min(trim1, L * 0.38)

        btype = bond.GetBondType()
        if btype == Chem.rdchem.BondType.DOUBLE:
            # Check if inside a ring to offset inward
            in_ring = bond.IsInRing()
            if in_ring and ring_centers:
                mid = 0.5 * (p0 + p1)
                rc = min(ring_centers, key=lambda c: np.linalg.norm(c - mid))
                if np.dot(rc - mid, n) < 0:
                    n = -n
                ax.plot([q0[0], q1[0]], [q0[1], q1[1]], color=BLACK, lw=lw, solid_capstyle='round', zorder=zorder)
                s0 = p0 + u * max(trim0, L * 0.14) + n * dbl_offset
                s1 = p1 - u * max(trim1, L * 0.14) + n * dbl_offset
                ax.plot([s0[0], s1[0]], [s0[1], s1[1]], color=BLACK, lw=lw * 0.88, solid_capstyle='round', zorder=zorder)
            else:
                off = n * (dbl_offset * 0.52)
                ax.plot([q0[0] + off[0], q1[0] + off[0]], [q0[1] + off[1], q1[1] + off[1]],
                        color=BLACK, lw=lw * 0.92, solid_capstyle='round', zorder=zorder)
                ax.plot([q0[0] - off[0], q1[0] - off[0]], [q0[1] - off[1], q1[1] - off[1]],
                        color=BLACK, lw=lw * 0.92, solid_capstyle='round', zorder=zorder)
        else:
            ax.plot([q0[0], q1[0]], [q0[1], q1[1]], color=BLACK, lw=lw, solid_capstyle='round', zorder=zorder)

    # Draw heteroatom labels with clean white knockout
    for idx, (lbl, col) in atom_labels.items():
        x, y = pts[idx]
        ax.text(
            x, y, lbl, color=col, fontsize=font_size, fontweight='normal',
            ha='center', va='center', zorder=zorder + 2,
            bbox=dict(boxstyle='square,pad=0.04', fc='white', ec='none'),
        )
    return formula


def draw_pc_lipid_with_diff(
    ax,
    x0: float,
    y0: float,
    w: float,
    h: float,
    lw: float = 0.92,
    font_size: float = 6.0,
    zorder: int = 5,
) -> None:
    """Draw LipidMAPS-style PC(20:2(11Z,14Z)/20:1(11Z)) + aligned sn-1 structural diff vs cited 20:3(8Z,11Z,14Z).

    Coordinates are in mm (y-down). Bond length and stroke match draw_rdkit_molecule.
    """
    # Exact 20-carbon fatty acyl chain generator right-to-left from C1 (ester carbonyl) to C20 (omega methyl)
    dx = 1.20   # horizontal zig-zag step per C-C bond (fits comfortably inside 56 mm plate)
    dy = 0.65   # vertical zig-zag amplitude
    c1_x = x0 + w * 0.54
    sn1_y = y0 + h * 0.24
    sn2_y = y0 + h * 0.49

    def chain_coords(start_x: float, base_y: float, n_carbons: int = 20):
        # C1 at index 0, C2 at 1, ..., C20 at 19 (going left)
        xs = [start_x - k * dx for k in range(n_carbons)]
        ys = [base_y + (dy if k % 2 == 1 else 0.0) for k in range(n_carbons)]
        return xs, ys

    def draw_acyl(xs, ys, double_bonds: Sequence[int], highlight_bond: int | None = None,
                  highlight_color: str = NEGATIVE, draw_ester: bool = True, carbonyl_up: bool = True):
        # Bonds k -> k+1 correspond to C(k+1)-C(k+2); e.g. 11Z is C11=C12 -> k=10
        for k in range(len(xs) - 1):
            p0 = np.array([xs[k], ys[k]])
            p1 = np.array([xs[k + 1], ys[k + 1]])
            col = highlight_color if (highlight_bond is not None and k == highlight_bond) else BLACK
            width = lw * 1.45 if (highlight_bond is not None and k == highlight_bond) else lw
            ax.plot([p0[0], p1[0]], [p0[1], p1[1]], color=col, lw=width, solid_capstyle='round', zorder=zorder)
            if (k + 1) in double_bonds:
                vec = p1 - p0
                L = float(np.linalg.norm(vec))
                u = vec / L
                n = np.array([-u[1], u[0]])
                # Offset slightly downward/inward consistently
                if n[1] < 0:
                    n = -n
                s0 = p0 + u * (L * 0.14) + n * 0.48
                s1 = p1 - u * (L * 0.14) + n * 0.48
                ax.plot([s0[0], s1[0]], [s0[1], s1[1]], color=col, lw=width * 0.88,
                        solid_capstyle='round', zorder=zorder)
        if draw_ester:
            # C1=O carbonyl
            sgn = -1.0 if carbonyl_up else 1.0
            cx, cy = xs[0], ys[0]
            oy = cy + sgn * 3.1
            ax.plot([cx - 0.25, cx - 0.25], [cy, oy], color=BLACK, lw=lw * 0.88, zorder=zorder)
            ax.plot([cx + 0.25, cx + 0.25], [cy, oy], color=BLACK, lw=lw * 0.88, zorder=zorder)
            ax.text(cx, oy + sgn * 1.15, 'O', color=ATOM_COLORS['O'], fontsize=font_size,
                    ha='center', va='center', zorder=zorder + 2,
                    bbox=dict(boxstyle='square,pad=0.03', fc='white', ec='none'))

    # 1. Main target molecule: PC(20:2(11Z,14Z)/20:1(11Z))
    xs1, ys1 = chain_coords(c1_x, sn1_y, 20)
    xs2, ys2 = chain_coords(c1_x, sn2_y, 20)
    # sn-1: 20:2(11Z,14Z) -> double bonds at C11=C12 (11) and C14=C15 (14); highlight saturated C8-C9 (k=7)
    draw_acyl(xs1, ys1, double_bonds=(11, 14), highlight_bond=7, highlight_color=NEGATIVE, carbonyl_up=True)
    # sn-2: 20:1(11Z) -> double bond at C11=C12 (11)
    draw_acyl(xs2, ys2, double_bonds=(11,), carbonyl_up=False)

    # Glycerol backbone + phosphocholine headgroup (kept well inside card bounds)
    ox1_x, ox1_y = c1_x + 2.2, sn1_y + 0.6
    g1_x, g1_y = ox1_x + 2.0, sn1_y + 1.3
    ox2_x, ox2_y = c1_x + 2.2, sn2_y
    g2_x, g2_y = g1_x, sn2_y
    g3_x, g3_y = g1_x, sn2_y + 4.8

    # Ester O connectors
    ax.plot([xs1[0], ox1_x, g1_x], [ys1[0], ox1_y, g1_y], color=BLACK, lw=lw, solid_capstyle='round', zorder=zorder)
    ax.plot([xs2[0], ox2_x, g2_x], [ys2[0], ox2_y, g2_y], color=BLACK, lw=lw, solid_capstyle='round', zorder=zorder)
    ax.plot([g1_x, g2_x, g3_x], [g1_y, g2_y, g3_y], color=BLACK, lw=lw, solid_capstyle='round', zorder=zorder)
    for ox, oy in [(ox1_x, ox1_y), (ox2_x, ox2_y)]:
        ax.text(ox, oy, 'O', color=ATOM_COLORS['O'], fontsize=font_size - 0.2, ha='center', va='center',
                zorder=zorder + 2, bbox=dict(boxstyle='square,pad=0.03', fc='white', ec='none'))

    # Phosphate + choline
    op_x, op_y = g3_x + 2.2, g3_y
    p_x, p_y = op_x + 2.6, g3_y
    ax.plot([g3_x, op_x, p_x], [g3_y, op_y, p_y], color=BLACK, lw=lw, zorder=zorder)
    ax.plot([p_x - 0.20, p_x - 0.20], [p_y - 1.0, p_y - 2.9], color=BLACK, lw=lw * 0.85, zorder=zorder)
    ax.plot([p_x + 0.20, p_x + 0.20], [p_y - 1.0, p_y - 2.9], color=BLACK, lw=lw * 0.85, zorder=zorder)
    ax.plot([p_x, p_x], [p_y + 1.0, p_y + 2.9], color=BLACK, lw=lw * 0.85, zorder=zorder)
    ch_x = p_x + 2.2
    ax.plot([p_x + 1.0, ch_x], [p_y, p_y], color=BLACK, lw=lw, zorder=zorder)

    ax.text(op_x, op_y, 'O', color=ATOM_COLORS['O'], fontsize=font_size - 0.2, ha='center', va='center',
            zorder=zorder + 2, bbox=dict(boxstyle='square,pad=0.03', fc='white', ec='none'))
    ax.text(p_x, p_y, 'P', color=ATOM_COLORS['P'], fontsize=font_size - 0.2, fontweight='bold', ha='center', va='center',
            zorder=zorder + 2, bbox=dict(boxstyle='square,pad=0.03', fc='white', ec='none'))
    ax.text(p_x, p_y - 3.9, 'O', color=ATOM_COLORS['O'], fontsize=font_size - 0.4, ha='center', va='center', zorder=zorder + 2)
    ax.text(p_x, p_y + 4.0, r'O$^-$', color=ATOM_COLORS['O'], fontsize=font_size - 0.4, ha='center', va='center', zorder=zorder + 2)
    ax.text(ch_x + 0.2, p_y, r'O–Choline$^+$', color=BLACK, fontsize=font_size - 0.5, ha='left', va='center', zorder=zorder + 2)

    # Highlight box around C8-C9 on sn-1 (clear of C1=O carbonyl!)
    c8_mid_x = 0.5 * (xs1[7] + xs1[8])
    c8_mid_y = 0.5 * (ys1[7] + ys1[8])
    ax.add_patch(FancyBboxPatch((c8_mid_x - 1.8, c8_mid_y - 1.4), 3.6, 2.8,
                                boxstyle='round,pad=0,rounding_size=0.7',
                                fc=tint(NEGATIVE, 0.14), ec=NEGATIVE, lw=0.75, zorder=zorder - 1))
    ax.text(c8_mid_x - 2.2, sn1_y - 2.8, 'C8–C9 (no 8Z)', color=NEGATIVE,
            fontsize=5.7, fontweight='bold', ha='center', va='bottom', zorder=zorder + 3)

    # Chain annotations (pure black, completely clear of alignment line!)
    ax.text(xs1[-1], sn1_y + 3.0, 'sn-1: 20:2(11Z,14Z)', color=BLACK, fontsize=5.5, ha='left', va='top',
            bbox=dict(boxstyle='square,pad=0.08', fc='white', ec='none'), zorder=zorder + 1)
    ax.text(xs2[-1], sn2_y + 2.5, 'sn-2: 20:1(11Z)', color=BLACK, fontsize=5.5, ha='left', va='top')

    # 2. Mini structural-diff strip directly underneath showing Cited PC(20:3(8Z,11Z,14Z)) sn-1 chain!
    diff_y = y0 + h * 0.78
    ax.plot([x0 + 1.5, x0 + w - 1.5], [diff_y - 4.3, diff_y - 4.3], color=RULE_LIGHT, lw=0.5, ls='--')
    ax.text(x0 + 2.0, diff_y - 3.2, 'Cited [c1] sn-1: 20:3(8Z,11Z,14Z)', color=NEGATIVE,
            fontsize=5.6, fontweight='bold', ha='left', va='top')
    sub_xs = xs1[5:16]
    sub_ys = [diff_y + 1.9 + (dy if (k + 5) % 2 == 1 else 0.0) for k in range(len(sub_xs))]
    for idx in range(len(sub_xs) - 1):
        c_num = idx + 6
        p0 = np.array([sub_xs[idx], sub_ys[idx]])
        p1 = np.array([sub_xs[idx + 1], sub_ys[idx + 1]])
        is_8z = (c_num == 8)
        col = NEGATIVE if is_8z else BLACK
        w_line = lw * 1.35 if is_8z else lw * 0.85
        ax.plot([p0[0], p1[0]], [p0[1], p1[1]], color=col, lw=w_line, solid_capstyle='round', zorder=zorder)
        if c_num in (8, 11, 14):
            vec = p1 - p0
            L = float(np.linalg.norm(vec))
            u = vec / L
            n = np.array([-u[1], u[0]])
            if n[1] < 0:
                n = -n
            s0 = p0 + u * (L * 0.14) + n * 0.45
            s1 = p1 - u * (L * 0.14) + n * 0.45
            ax.plot([s0[0], s1[0]], [s0[1], s1[1]], color=col, lw=w_line * 0.9,
                    solid_capstyle='round', zorder=zorder)
    ax.plot([c8_mid_x, c8_mid_x], [c8_mid_y + 1.6, diff_y + 0.7], color=NEGATIVE, lw=0.65, ls=':', zorder=zorder - 2)
    ax.add_patch(FancyBboxPatch((c8_mid_x - 1.8, diff_y + 0.8), 3.6, 2.7,
                                boxstyle='round,pad=0,rounding_size=0.7',
                                fc=tint(NEGATIVE, 0.14), ec=NEGATIVE, lw=0.75, zorder=zorder - 1))
    ax.text(sub_xs[0] + 1.5, diff_y + 2.2, 'extra 8Z double bond', color=NEGATIVE,
            fontsize=5.5, fontweight='bold', ha='left', va='center')
