# Manuscript Figure Generation (`v7`)

This folder contains the finalized Matplotlib + RDKit scripts used to render all 9 manuscript figures (Main Figures 1–6 and Supplementary Figures 2–4) with automated bounding-box overlap and typography QA.

## Quick Start

Install figure dependencies:

```bash
pip install -e ".[figures]"
```

### Generate Figure 1 (self-contained, no external data required)

```bash
python figures/v7/fig1_v7.py
```

### Generate All 9 Figures (with Zenodo source data)

Download and extract the archived source data from [Zenodo (`10.5281/zenodo.24126210`)](https://doi.org/10.5281/zenodo.24126210), then run:

```bash
DB_CURATOR_DATA_DIR=/path/to/zenodo_archive \
DB_CURATOR_FIGURES_OUT=./figures/output \
python figures/v7/build_v7.py
```

Outputs are saved in `.pdf`, `.svg`, 300-dpi `.png`, and 600-dpi LZW `.tiff` formats alongside `LAYOUT_QA_v7.json`.
