"""Build complete v7 figure suite (Figs. 1-6 + SI Figs. 2-4) with strict layout & zero-grey-text QA."""
from __future__ import annotations

import json
from pathlib import Path

from theme_v7 import OUT_DIR
from fig1_v7 import build_figure1
from fig2_fig3_v7 import build_figure2, build_figure3
from fig4_fig5_v7 import build_figure4, build_figure5
from fig6_si_v7 import (
    build_figure6,
    build_supplementary_cost,
    build_supplementary_profiles,
    build_supplementary_runtime,
)


def main() -> None:
    builders = [
        build_figure1,
        build_figure2,
        build_figure3,
        build_figure4,
        build_figure5,
        build_figure6,
        build_supplementary_cost,
        build_supplementary_runtime,
        build_supplementary_profiles,
    ]
    reports = []
    for fn in builders:
        rep = fn()
        reports.append(rep)
        print(
            f"{rep['figure']:22s} {rep['size_mm'][0]:5.1f}x{rep['size_mm'][1]:5.1f} mm | "
            f"overlaps={rep['overlaps']} oob={rep['oob']} grey={rep['grey_texts']} glyphs={rep['missing_glyphs']}"
        )
        for p in rep['overlap_pairs']:
            print('   OVERLAP:', p)
        for t in rep['oob_texts']:
            print('   OOB:', t)
        for g in rep['grey_items']:
            print('   GREY:', g)
        for w in rep['glyph_warnings']:
            print('   GLYPH:', w)

    (OUT_DIR / 'LAYOUT_QA_v7.json').write_text(json.dumps(reports, indent=2) + '\n')


if __name__ == '__main__':
    main()
