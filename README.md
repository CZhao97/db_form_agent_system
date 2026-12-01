# DB-Curator

**On-demand scientific database construction through rubric-guided deep research**

[![Zenodo Data](https://img.shields.io/badge/Zenodo-10.5281%2Fzenodo.24126210-1D3E6E)](https://doi.org/10.5281/zenodo.24126210)
[![License: MIT](https://img.shields.io/badge/License-MIT-2A8C55.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-00798C.svg)](pyproject.toml)

DB-Curator is a multi-agent system that converts an open-ended scientific curation request into an auditable, literature-grounded database. It compiles natural-language scope definitions into a machine-actionable verification rubric, builds a dynamic full-text literature set, extracts and normalizes candidate entities, and verifies every retained entry through an iterative **Researcher–Critique** loop with source-bound citations.

Across five chemistry and biomedicine domains (disinfection by-products, human blood exposome, drugs, human endogenous metabolites, and microbial natural products), DB-Curator constructed **1,000 retained entries** backed by **7,689 verified citations** (**96.4%** expert-audited precision, **99.2%** processed-pool recall) and achieved **91.5%** benchmark agreement across **1,887** evaluated candidates.

![DB-Curator Architecture and Multi-Domain Output](docs/assets/overview.png)

---

## Quick Start

### 1. Install

```bash
git clone https://github.com/CZhao97/db_form_agent_system.git
cd db_form_agent_system

python -m venv .venv
source .venv/bin/activate

# Install core CLI, verification, and literature retrieval dependencies
pip install -e .
# Or install directly from requirements.txt:
# pip install -r requirements.txt
```

Optional extras can be installed as needed:

```bash
pip install -e ".[retrieval]"  # FAISS, sentence-transformers, Docling PDF parsing
pip install -e ".[ner]"        # Flair + PyTorch + RDKit for end-to-end discovery
pip install -e ".[demo]"       # FastAPI + Uvicorn interactive demo backend
pip install -e ".[figures]"    # Matplotlib + RDKit manuscript figure generation
pip install -e ".[offline]"    # LanceDB + APSW optional offline PMC corpus tools
pip install -e ".[all]"        # Everything (including pytest)
```

### 2. Configure API Keys

```bash
cp .env.example .env
```

Add **one** LLM provider key to `.env` (never commit `.env`):
- **OpenRouter (recommended, matches manuscript defaults):** `OPENROUTER_API_KEY` — runs `google/gemini-2.5-flash` (Researcher/Refinement) and `openai/gpt-5-mini` (Critique).
- **Direct OpenAI / OpenAI-compatible server:** `OPENAI_API_KEY` (plus optional `LLM_BASE_URL`).
- **Direct Google Gemini:** `GEMINI_API_KEY` (or `GOOGLE_API_KEY`).

Optional literature keys (`NCBI_API_KEY`, `NCBI_EMAIL`, `S2_API_KEY`) raise PubMed and Semantic Scholar rate limits. Online-only retrieval works out of the box with **no local offline corpus required**.

### 3. Verify Your Environment

```bash
db-curator doctor
# Or without editable install:
python db_curator.py doctor
```

---

## Common Workflows

### Inspect the 5 Built-in Benchmark Topics

```bash
db-curator topics
```

| Topic Key | Short Domain Alias | Scope |
| :--- | :--- | :--- |
| `dbp` | `dbp` | Disinfection by-products formed during water disinfection/oxidation |
| `blood_exposome` | `blood` | Exogenous/environmentally modulated chemicals in human blood |
| `drug_compounds` | `drug` | Active pharmaceutical substances (excluding dosage forms & brands) |
| `human_endogenous_metabolites` | `endogenous_metabolite` | Human host-produced small-molecule metabolites |
| `microbial_natural_products` | `microbial_natural_product` | Microorganism-produced secondary metabolites with structural evidence |

### Draft a Verification Rubric for Any Domain

```bash
# Non-interactive refinement from a built-in topic or custom definition
db-curator refine \
  --query "Form a database of disinfection byproducts (DBPs)." \
  --topic dbp \
  -o runs/dbp_rubric.json

# Interactive refinement for a new topic
db-curator refine \
  --query "Form a database of per- and polyfluoroalkyl substances (PFAS) detected in drinking water." \
  --interactive \
  -o runs/pfas_rubric.json
```

### Verify a Single Chemical Candidate

Works out of the box in online-only mode (PubMed/PMC, Europe PMC, Semantic Scholar, PubChem):

```bash
# Preview the exact structured task payload without calling any LLM
db-curator verify --compound "Chloroform" --topic dbp --dry-run

# Run Researcher-Critique verification with full provenance output
db-curator verify \
  --compound "Chloroform" \
  --topic dbp \
  --online-only \
  -o runs/chloroform_report.json

# Verify against a custom rubric JSON produced by `db-curator refine`
db-curator verify \
  --compound "Chloroform" \
  --rubric-file examples/sample_rubric_dbp.json \
  --online-only \
  -o runs/chloroform_custom.json
```

### Verify a Batch CSV/Excel Table of Candidates

```bash
db-curator verify-batch \
  --input examples/sample_candidates.csv \
  --topic dbp \
  --output runs/sample_dbp_results.csv \
  --workers 2 \
  --online-only \
  --resume
```

### Run End-to-End Open-Ended Database Construction

Runs all stages (Intent Refinement → Dynamic Literature Harvesting → Chemical NER → Candidate Ranking → Parallel Verification; requires `.[ner,retrieval]`):

```bash
db-curator construct \
  --topic dbp \
  --target-papers 100 \
  --target-confirmed 20 \
  --max-concurrency 4 \
  --online-only
```

---

## Interactive Web Demo

Explore a pre-recorded DB-Curator walkthrough (no API keys or GPU required), inspect rubric predicate states and cited evidence cards, or upload your own run JSON:

```bash
db-curator demo --port 8000
```

Then open `http://127.0.0.1:8000/demo/`. If `fastapi` and `uvicorn` are installed (`pip install -e ".[demo]"`), `db-curator demo` automatically starts the local FastAPI demo backend; otherwise it serves the static browser demo (`--static`). See [demo/README.md](demo/README.md) for details.

---

## Configuration & Optional Offline Corpus

All runtime settings are configured via environment variables (see [.env.example](.env.example)):

| Variable | Purpose | Default |
| :--- | :--- | :--- |
| `OPENROUTER_API_KEY` | Primary LLM key (supports Gemini + GPT models via one key) | — |
| `OPENAI_API_KEY` / `GEMINI_API_KEY` | Direct provider alternatives | — |
| `RESEARCH_MODEL_NAME` | Researcher agent model | `google/gemini-2.5-flash` |
| `CRITIQUE_MODEL_NAME` | Critique agent model | `openai/gpt-5-mini` |
| `NCBI_API_KEY` / `NCBI_EMAIL` | Higher PubMed/PMC rate limits & polite User-Agent | Unauthenticated |
| `S2_API_KEY` | Semantic Scholar Graph API key | Unauthenticated |
| `DB_CURATOR_RESULTS_DIR` | Directory for verification sessions and downloaded assets | `./runs` |
| `OFFLINE_SQLITE_PATH`, `OFFLINE_DOC_DIR`, `OFFLINE_INDEX_PATH` | Optional local PMC corpus for hybrid retrieval | Unset (online-only) |

See [docs/offline_corpus.md](docs/offline_corpus.md) for building and attaching an optional local PMC corpus.

---

## Repository Layout

```text
db_form_agent_system/
├── db_curator.py               # Unified CLI entrypoint (`db-curator`)
├── code/                       # Core multi-agent graph, retrieval, NER, grounding, and verification governance
│   ├── agent_graph_v2.py       # Researcher-Critique LangGraph verification workflow
│   ├── llm_config.py           # Provider-agnostic LLM configuration (OpenRouter, OpenAI, Gemini, custom)
│   ├── searching_tool.py       # Dynamic full-text retrieval (PubMed/PMC, Europe PMC, S2, optional offline)
│   ├── fulltext_vector_tools.py# In-session chunking, FAISS indexing, BM25/dense reranking
│   ├── chemical_ner_tool.py    # Chemical NER + MeSH/PubChem normalization
│   ├── compound_tool.py        # Chemical identity grounding (PubChem, RDKit, OPSIN)
│   ├── candidate_ranking.py    # Relevance scoring & verification queue prioritization
│   ├── prompt_payloads.py      # Structured rubric & round-to-round payload builders
│   ├── decision_contract.py    # Directional criterion-state contract & quote verification
│   ├── evidence_state_memory.py# Versioned candidate-local evidence memory
│   ├── release_policy.py       # Additive fixed-evidence certification policy
│   ├── criterion_certifier.py  # Standalone fixed-evidence criterion certifier
│   ├── topic_configs.py        # Built-in definitions for the 5 benchmark domains
│   └── offline_retrieval_config.py # Environment-driven offline corpus configuration
├── prompts/                    # System prompts for Refinement, Discovery, Query Gen, Researcher, and Critique
├── notebooks/
│   ├── e2e_agent_v2.py         # Full end-to-end orchestration graph
│   └── ner_results_viewer.py   # NER output loader/formatter used by e2e_agent_v2
├── scripts/
│   ├── evaluate_generic_downstream.py # Batch candidate verification runner
│   └── run_upper_topics.py     # Multi-topic upper-stream discovery runner
├── demo/ & demo_backend/       # Interactive web demo and optional FastAPI backend
├── figures/v7/                 # Final manuscript figure-generation scripts (Main Figs. 1–6, SI Figs. 2–4)
├── examples/                   # Sample topics, rubric JSON, and candidate CSV
├── docs/                       # Architecture, data availability, offline corpus guides, overview figure
├── tests/                      # Automated unit and CLI smoke tests
├── pyproject.toml              # Package metadata and optional extras
├── requirements.txt            # Core Python dependencies
├── .env.example                # Environment variable template
├── CITATION.cff                # Machine-readable citation metadata
└── LICENSE                     # MIT License
```

---

## Manuscript Data & Figure Reproduction

Full benchmark inputs, constructed databases across all 5 domains, expert audits, and figure source data are archived on Zenodo:

- **Zenodo Archive:** https://doi.org/10.5281/zenodo.24126210
- **Data details:** [docs/data_availability.md](docs/data_availability.md)
- **Figure scripts:** [figures/README.md](figures/README.md)

To regenerate Figure 1 immediately (no external data needed):

```bash
pip install -e ".[figures]"
python figures/v7/fig1_v7.py
```

To regenerate all 9 manuscript figures using the downloaded Zenodo archive:

```bash
DB_CURATOR_DATA_DIR=/path/to/extracted_zenodo_archive python figures/v7/build_v7.py
```

---

## Running Tests

Offline unit and CLI tests require no API keys or network access:

```bash
pip install -e ".[dev]"
pytest
```

---

## Citation

If you use DB-Curator in your research, please cite:

```bibtex
@article{zhao2026dbcurator,
  title   = {DB-Curator: on-demand scientific database construction through rubric-guided deep research},
  author  = {Zhao, Chen and Liu, Botao and Li, Xiaoxiao and Huan, Tao},
  year    = {2026},
  url     = {https://github.com/CZhao97/db_form_agent_system},
  note    = {Zenodo data archive: https://doi.org/10.5281/zenodo.24126210}
}
```

See also [CITATION.cff](CITATION.cff).

## License

Released under the [MIT License](LICENSE).
