# Data & Code Availability

## Associated Manuscript & Zenodo Archive

- **Code repository:** https://github.com/CZhao97/db_form_agent_system
- **Archived benchmark & study data (Zenodo):** https://doi.org/10.5281/zenodo.24126210

## What Is Included in This GitHub Repository

- Core multi-agent verification, retrieval, grounding, ranking, decision-contract, and certification code (`code/`).
- Exact system prompt templates for all five agent roles (`prompts/`).
- Unified command-line interface (`db_curator.py`) and packaging metadata (`pyproject.toml`, `requirements.txt`).
- End-to-end and batch runners (`notebooks/e2e_agent_v2.py`, `scripts/evaluate_generic_downstream.py`, `scripts/run_upper_topics.py`).
- Interactive browser demo and optional FastAPI demo backend (`demo/`, `demo_backend/`).
- Final manuscript figure-generation scripts (`figures/v7/`).
- Example topic definitions, sample rubric, and sample verification input (`examples/`).
- Automated unit and CLI smoke tests (`tests/`).

## What Is Distributed via Zenodo (Not Committed to Git)

To keep the repository lightweight and respect publisher copyrights, large runtime artifacts and study datasets are archived externally at [Zenodo (`10.5281/zenodo.24126210`)](https://doi.org/10.5281/zenodo.24126210) rather than committed to git:

- Constructed DB-Curator databases across all five evaluation domains (1,000 retained entries and 7,689 verified citations: disinfection by-products, human blood exposome, drugs, human endogenous metabolites, and microbial natural products).
- Benchmark candidate tables and verification outputs across 1,887 evaluated candidates.
- Expert manual audit sheets, citation-verification logs, and component ablation / model-swap records.
- Figure source-data tables required to regenerate Main Figures 2–6 and Supplementary Figures 2–4 using `figures/v7/build_v7.py`.
- Raw downloaded PDFs, local caches, FAISS vector stores, and optional offline PMC SQLite/LanceDB shards are excluded from git.

## Reproducing Manuscript Figures

After downloading and extracting the Zenodo data archive:

```bash
pip install -e ".[figures]"
DB_CURATOR_DATA_DIR=/path/to/extracted_zenodo_archive python figures/v7/build_v7.py
```

Note that `figures/v7/fig1_v7.py` (the workflow schematic and verified 3-domain preview) is self-contained and runs without external data files.
