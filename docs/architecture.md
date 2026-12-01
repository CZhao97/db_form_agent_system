# Architecture Overview

DB-Curator is a stateful multi-agent system for on-demand scientific database construction from natural-language curation requests. Rather than relying on static literature dumps or ungrounded single-turn LLM recall, DB-Curator compiles a user request into an explicit, swappable verification rubric and enforces provenance-bound verification on every retained entry.

## Workflow Stages

1. **Intent refinement** (`prompts/refinement_agent.md`, `db-curator refine`)
   Converts an open-ended scientific goal into a machine-actionable topic definition, mandatory inclusion criteria, explicit exclusion criteria, and a candidate verification query template.

2. **Dynamic literature construction** (`code/searching_tool.py`, `prompts/upper_stream_agent.md`)
   Retrieves primary full-text literature from online APIs (PubMed/PMC, Europe PMC, Semantic Scholar, and optional preprint sources) and optionally fuses results with a local offline PMC corpus. Retrieval is dynamic: topic searches, candidate aliases, and unresolved rubric predicates trigger targeted follow-up retrieval inside the active session.

3. **Candidate discovery, normalization, and ranking** (`code/chemical_ner_tool.py`, `code/compound_tool.py`, `code/candidate_ranking.py`, `prompts/query_generator_agent.md`)
   Extracts chemical mentions from harvested literature, resolves synonyms and structural identifiers (PubChem, RDKit, OPSIN/MeSH), ranks candidates by topic relevance, and builds a prioritized verification queue.

4. **Rubric-guided verification loop** (`code/agent_graph_v2.py`, `prompts/literature_agent.md`, `prompts/critique_agent.md`)
   Each candidate enters an iterative **Researcher–Critique** verification loop backed by in-session full-text indexing and dense/BM25 reranking (`code/fulltext_vector_tools.py`):
   - The **Researcher** (default: `google/gemini-2.5-flash`) investigates every rubric criterion, retrieves targeted full-text spans, resolves chemical identity, and synthesizes structured evidence records.
   - The **Critique** (default: `openai/gpt-5-mini`) audits every criterion independently against the frozen rubric, checks for identity drift or missing direct evidence, and either approves a terminal verdict or emits targeted follow-up queries for the next round.
   - Unresolved loops terminate cleanly once no-progress exhaustion or step budgets are reached, assigning an evidence-limited label (`Insufficient Direct Evidence`) instead of guessing.

## Verification Governance & Provenance Modules

- **`code/prompt_payloads.py`** — Constructs structured verification task payloads, rubric item extracts, Researcher follow-up messages, and Critique audit inputs.
- **`code/decision_contract.py`** — Executable directional decision contract requiring explicit criterion states (`supported`, `contradicted`, `unresolved`, `conflicting`), complete rubric coverage, and source-locatable quotes.
- **`code/evidence_state_memory.py`** — Candidate-local, versioned evidence memory so multi-round revisions preserve earlier cited records without silently dropping or merging verdicts.
- **`code/release_policy.py` & `code/criterion_certifier.py`** — Opt-in fixed-evidence certification checks that validate source-bound directional evidence against a frozen contract.
- **`code/result_labels.py` & `code/report_metrics.py`** — Canonical label normalization (`Confirmed`, `Suspected`, `Insufficient Direct Evidence`, `Explicit Negative Evidence`, `Out of scope or class-level only`) and operational run summaries.

## Adapting DB-Curator to a New Scientific Domain

DB-Curator separates domain knowledge from orchestration:
- Swap the **rubric** via `db-curator refine --query "..."` (or supply `--rubric-file`).
- Optionally swap the **entity recognizer** (`code/chemical_ner_tool.py`) and **identifier grounder** (`code/compound_tool.py`) when moving beyond small-molecule chemistry (for example, genes, proteins, materials, or pathogens).
