#!/usr/bin/env python3
"""DB-Curator unified command-line interface.

Provides out-of-the-box access to:
  - `doctor`       Check environment, dependencies, LLM keys, and optional offline paths
  - `topics`       Inspect the five built-in manuscript benchmark topics and definitions
  - `refine`       Draft a machine-actionable verification rubric from a natural-language query
  - `verify`       Verify a single chemical entity via the Researcher-Critique loop
  - `verify-batch` Verify a CSV/Excel table of candidates under a topic or rubric
  - `construct`    Run the full end-to-end discovery + verification pipeline
  - `demo`         Launch the interactive web demo locally
"""
from __future__ import annotations

import argparse
import importlib.metadata
import importlib.util
import json
import os
import re
import subprocess
import sys
import time
import uuid
from pathlib import Path
from typing import Any, Optional

REPO_ROOT = Path(__file__).resolve().parent
CODE_DIR = REPO_ROOT / "code"
NOTEBOOKS_DIR = REPO_ROOT / "notebooks"
PROMPTS_DIR = REPO_ROOT / "prompts"

for _p in (str(CODE_DIR), str(REPO_ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

try:
    from dotenv import load_dotenv
    load_dotenv(REPO_ROOT / ".env")
except Exception:
    pass


def _load_module_status(module_name: str, dist_name: Optional[str] = None) -> tuple[bool, str]:
    spec = importlib.util.find_spec(module_name)
    if spec is None:
        return False, "not installed"
    for candidate in (dist_name, module_name, module_name.replace("_", "-")):
        if not candidate:
            continue
        try:
            return True, importlib.metadata.version(candidate)
        except importlib.metadata.PackageNotFoundError:
            continue
    return True, "installed"


def cmd_doctor(args: argparse.Namespace) -> int:
    """Check runtime readiness, packages, LLM provider, and literature API settings."""
    from llm_config import detect_llm_provider, resolve_model_name
    from offline_retrieval_config import default_offline_search_kwargs

    print("DB-Curator Environment Check")
    print("=" * 60)
    print(f"Python       : {sys.version.split()[0]} ({sys.executable})")
    print(f"Repository   : {REPO_ROOT}")

    provider, api_key, base_url = detect_llm_provider()
    print("\nLLM Configuration")
    print("-" * 60)
    print(f"Provider     : {provider}")
    print(f"API key      : {'configured' if api_key else 'MISSING (set OPENROUTER_API_KEY, OPENAI_API_KEY, or GEMINI_API_KEY)'}")
    if base_url:
        print(f"Base URL     : {base_url}")
    print(f"Researcher   : {resolve_model_name('researcher')}")
    print(f"Critique     : {resolve_model_name('critique')}")
    print(f"Refinement   : {resolve_model_name('refinement')}")

    print("\nLiterature & Tracing APIs (Optional)")
    print("-" * 60)
    ncbi_key = bool(os.environ.get("NCBI_API_KEY", "").strip())
    ncbi_email = os.environ.get("NCBI_EMAIL", "").strip()
    s2_key = bool(os.environ.get("S2_API_KEY", "").strip() or os.environ.get("SEMANTIC_SCHOLAR_API_KEY", "").strip())
    ls_key = bool(os.environ.get("LANGCHAIN_API_KEY", "").strip())
    print(f"NCBI_API_KEY : {'configured' if ncbi_key else 'not set (PubMed uses 3 req/s default)'}")
    print(f"NCBI_EMAIL   : {ncbi_email or 'not set (recommended for Entrez / Unpaywall)'}")
    print(f"S2_API_KEY   : {'configured' if s2_key else 'not set (Semantic Scholar uses unauthenticated rate limit)'}")
    print(f"LangSmith    : {'configured' if ls_key else 'disabled'}")

    offline = default_offline_search_kwargs()
    print("\nOffline Corpus (Optional — online-only mode works without this)")
    print("-" * 60)
    for key in ("offline_sqlite_path", "offline_doc_dir", "offline_index_path"):
        val = offline.get(key)
        if val:
            exists = Path(val).exists()
            print(f"{key:20s}: {val} ({'found' if exists else 'NOT FOUND'})")
        else:
            print(f"{key:20s}: unset (online-only)")

    core_pkgs = [
        ("langgraph", "langgraph", "langgraph"),
        ("langchain_core", "langchain-core", "langchain-core"),
        ("langchain_openai", "langchain-openai", "langchain-openai"),
        ("pydantic", "pydantic", "pydantic"),
        ("dotenv", "python-dotenv", "python-dotenv"),
        ("requests", "requests", "requests"),
        ("bs4", "beautifulsoup4", "beautifulsoup4"),
        ("Bio", "biopython", "biopython"),
    ]
    optional_pkgs = [
        ("rdkit", "rdkit", "rdkit (structure normalization & figures)"),
        ("pubchempy", "PubChemPy", "pubchempy (PubChem grounding)"),
        ("faiss", "faiss-cpu", "faiss-cpu (in-session vector retrieval)"),
        ("sentence_transformers", "sentence-transformers", "sentence-transformers (dense ranking/reranking)"),
        ("flair", "flair", "flair (upper-stream chemical NER)"),
        ("torch", "torch", "torch (NER/reranker acceleration)"),
        ("docling", "docling", "docling (PDF parsing)"),
        ("lancedb", "lancedb", "lancedb (optional offline vector index)"),
        ("fastapi", "fastapi", "fastapi (interactive web demo backend)"),
        ("matplotlib", "matplotlib", "matplotlib (manuscript figure generation)"),
    ]

    print("\nCore Packages")
    print("-" * 60)
    missing_core = []
    for mod, dist, label in core_pkgs:
        ok, info = _load_module_status(mod, dist)
        status = f"OK ({info})" if ok else "MISSING"
        print(f"  {label:24s} {status}")
        if not ok:
            missing_core.append(label)

    print("\nOptional Packages")
    print("-" * 60)
    for mod, dist, label in optional_pkgs:
        ok, info = _load_module_status(mod, dist)
        status = f"OK ({info})" if ok else "not installed"
        print(f"  {label:46s} {status}")

    print("\nSummary")
    print("-" * 60)
    ready_verify = (not missing_core) and bool(api_key)
    if ready_verify:
        print("Ready to run `db-curator refine` and `db-curator verify` (online mode).")
    else:
        if missing_core:
            print(f"Missing core packages: {', '.join(missing_core)}. Install with `pip install -r requirements.txt`.")
        if not api_key:
            print("No LLM API key detected. Copy `.env.example` to `.env` and add OPENROUTER_API_KEY, OPENAI_API_KEY, or GEMINI_API_KEY.")

    if args.strict and not ready_verify:
        return 1
    return 0


def cmd_topics(args: argparse.Namespace) -> int:
    """List built-in manuscript benchmark topics and definitions."""
    from topic_configs import TOPIC_CONFIGS

    if args.json:
        payload = {
            key: {
                "domain": cfg["domain"],
                "default_query": cfg["default_query"],
                "user_definition": cfg["user_definition"],
            }
            for key, cfg in TOPIC_CONFIGS.items()
        }
        print(json.dumps(payload, indent=2, ensure_ascii=False))
        return 0

    print("Built-in DB-Curator Benchmark Topics")
    print("=" * 72)
    for key, cfg in TOPIC_CONFIGS.items():
        print(f"\n[{key}]  (domain alias: {cfg['domain']})")
        print(f"  Query     : {cfg['default_query']}")
        print(f"  Definition: {cfg['user_definition']}")
    return 0


def _resolve_query_and_definition(args: argparse.Namespace) -> tuple[str, str, str]:
    """Return (domain, query, definition_or_rubric_text)."""
    from topic_configs import resolve_topic_config

    domain = "custom"
    query = (getattr(args, "query", None) or "").strip()
    definition = (getattr(args, "definition", None) or "").strip()

    topic_name = (getattr(args, "topic", None) or "").strip()
    if topic_name:
        cfg = resolve_topic_config(topic_name)
        domain = cfg["domain"]
        if not query:
            query = cfg["default_query"]
        if not definition:
            definition = cfg["user_definition"]

    rubric_file = (getattr(args, "rubric_file", None) or "").strip()
    if rubric_file:
        rubric_path = Path(rubric_file).expanduser().resolve()
        if not rubric_path.exists():
            raise FileNotFoundError(f"Rubric file not found: {rubric_path}")
        definition = rubric_path.read_text(encoding="utf-8").strip()

    if not query and definition:
        query = f"Form a database matching this definition: {definition}"
    if not query:
        raise ValueError("Provide --topic, --query, --definition, or --rubric-file.")
    return domain, query, definition


def _extract_json_object(text: str) -> Optional[dict[str, Any]]:
    raw = (text or "").strip()
    if not raw:
        return None
    try:
        parsed = json.loads(raw)
        if isinstance(parsed, dict):
            return parsed
    except Exception:
        pass
    match = re.search(r"\{[\s\S]*\}", raw)
    if match:
        try:
            parsed = json.loads(match.group(0))
            if isinstance(parsed, dict):
                return parsed
        except Exception:
            pass
    return None


def cmd_refine(args: argparse.Namespace) -> int:
    """Draft a machine-actionable verification rubric from a topic query."""
    from langchain_core.messages import HumanMessage, SystemMessage
    from llm_config import build_chat_model
    from prompt_payloads import build_definition_confirmation_payload, build_refinement_request

    _, query, user_definition = _resolve_query_and_definition(args)
    prompt_path = PROMPTS_DIR / "refinement_agent.md"
    system_prompt = prompt_path.read_text(encoding="utf-8")

    model = build_chat_model("refinement", model_name=args.model, temperature=0.0)
    messages = [
        SystemMessage(content=system_prompt),
        HumanMessage(content=build_refinement_request(query)),
    ]

    definition_sent = False
    final_data: Optional[dict[str, Any]] = None
    last_content = ""

    for round_idx in range(1, args.max_rounds + 1):
        response = model.invoke(messages)
        last_content = (response.content or "").strip()
        messages.append(response)

        parsed = _extract_json_object(last_content)
        if parsed and parsed.get("final_definition"):
            final_data = parsed
            break

        if args.interactive:
            print(f"\n--- Refinement Agent (round {round_idx}) ---")
            print(last_content)
            reply = input("\nYour clarification (or press Enter to confirm): ").strip()
            messages.append(HumanMessage(content=reply or build_definition_confirmation_payload()))
        else:
            if user_definition and not definition_sent:
                messages.append(HumanMessage(content=user_definition))
                definition_sent = True
            else:
                messages.append(HumanMessage(content=build_definition_confirmation_payload()))

    output_payload: Any = final_data if final_data is not None else {"raw_response": last_content}
    rendered = json.dumps(output_payload, indent=2, ensure_ascii=False)

    if args.output:
        out_path = Path(args.output).expanduser().resolve()
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(rendered + "\n", encoding="utf-8")
        print(f"Saved refined rubric to {out_path}")
    else:
        print(rendered)
    return 0


def cmd_verify(args: argparse.Namespace) -> int:
    """Verify a single chemical candidate via the Researcher-Critique loop."""
    from prompt_payloads import (
        build_verification_task_payload,
        extract_verification_query_template,
        materialize_verification_query,
    )

    domain, query, refined_definition = _resolve_query_and_definition(args)
    compound = args.compound.strip()
    if not compound:
        raise ValueError("--compound must be non-empty.")

    synonyms = [s.strip() for s in (args.synonyms or "").split(",") if s.strip()]
    verification_template = extract_verification_query_template(refined_definition)
    fallback_query = (
        f"According to the topic definition and rubric, decide whether '{compound}' belongs to this topic."
    )
    task_payload = build_verification_task_payload(
        entity_name=compound,
        original_query=materialize_verification_query(
            entity_name=compound,
            template=verification_template,
            fallback_query=fallback_query,
        ),
        refined_definition=refined_definition or query,
        entity_synonyms=synonyms,
        domain=domain,
    )

    if args.dry_run:
        print(task_payload)
        return 0

    from langchain_core.messages import HumanMessage
    from agent_graph_v2 import build_agent, determine_final_claim
    from result_labels import normalize_claim_label

    results_root = Path(
        args.results_dir
        or os.environ.get("DB_CURATOR_RESULTS_DIR", "").strip()
        or str(REPO_ROOT / "runs")
    ).expanduser().resolve()
    slug = re.sub(r"[^a-z0-9]+", "_", compound.lower()).strip("_")[:60] or "candidate"
    run_id = f"verify_{domain}_{slug}_{time.strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:6]}"
    session_dir = results_root / run_id
    session_dir.mkdir(parents=True, exist_ok=True)

    include_offline = False if args.online_only else None
    app = build_agent(
        results_base_dir=str(session_dir),
        research_model_name=args.research_model,
        critique_model_name=args.critique_model,
        include_offline_search=include_offline,
        min_date=args.min_date,
        max_date=args.max_date,
    )

    initial_state = {
        "messages": [HumanMessage(content=task_payload)],
        "original_query": task_payload,
        "search_session_dir": str(session_dir),
        "prior_critique_json": None,
        "stop_history": [],
        "consecutive_no_new_evidence": 0,
        "consecutive_tool_unavailable": 0,
        "last_researcher_json": None,
        "last_critique_json": None,
        "claim_history": [],
    }
    config = {
        "configurable": {"thread_id": run_id, "search_session_dir": str(session_dir)},
        "recursion_limit": args.max_steps,
    }

    t0 = time.time()
    final_state = app.invoke(initial_state, config=config)
    elapsed = round(time.time() - t0, 2)

    raw_claim = determine_final_claim(final_state.get("messages", []))
    researcher_obj = _extract_json_object(final_state.get("last_researcher_json") or "")
    critique_obj = _extract_json_object(final_state.get("last_critique_json") or "")
    stop_history = final_state.get("stop_history") or []
    stop_reason = (stop_history[-1].get("stop_reason") if stop_history else None) or (
        critique_obj.get("stop_reason") if isinstance(critique_obj, dict) else None
    )

    report = {
        "compound": compound,
        "domain": domain,
        "claim": raw_claim,
        "normalized_claim": normalize_claim_label(raw_claim),
        "stop_reason": stop_reason,
        "duration_sec": elapsed,
        "session_dir": str(session_dir),
        "claim_history": final_state.get("claim_history") or [],
        "stop_history": stop_history,
        "researcher_report": researcher_obj,
        "critique_report": critique_obj,
    }

    rendered = json.dumps(report, indent=2, ensure_ascii=False)
    out_path = Path(args.output).expanduser().resolve() if args.output else (session_dir / "verification_report.json")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(rendered + "\n", encoding="utf-8")

    print(f"\nCompound         : {compound}")
    print(f"Domain           : {domain}")
    print(f"Verdict          : {report['normalized_claim']}")
    print(f"Stop reason      : {report['stop_reason'] or 'N/A'}")
    print(f"Duration         : {elapsed}s")
    print(f"Session artifacts: {session_dir}")
    print(f"Report saved to  : {out_path}")
    return 0


def cmd_verify_batch(args: argparse.Namespace) -> int:
    """Verify a CSV/Excel table of candidate compounds using scripts/evaluate_generic_downstream.py."""
    domain, query, definition = _resolve_query_and_definition(args)
    script_path = REPO_ROOT / "scripts" / "evaluate_generic_downstream.py"
    if not script_path.exists():
        raise FileNotFoundError(f"Batch verification script not found: {script_path}")

    cmd = [
        sys.executable,
        str(script_path),
        "--input",
        str(Path(args.input).expanduser().resolve()),
        "--output",
        str(Path(args.output).expanduser().resolve()),
        "--domain",
        domain,
        "--refinement-query",
        query,
        "--workers",
        str(args.workers),
    ]
    if args.rubric_file:
        cmd.extend(["--refined-definition-file", str(Path(args.rubric_file).expanduser().resolve())])
    elif definition:
        cmd.extend(["--user-definition", definition])
    if args.name_column:
        cmd.extend(["--name-column", args.name_column])
    if args.results_dir:
        cmd.extend(["--results-dir", str(Path(args.results_dir).expanduser().resolve())])
    if args.compound_log_dir:
        cmd.extend(["--compound-log-dir", str(Path(args.compound_log_dir).expanduser().resolve())])
    if args.resume:
        cmd.append("--resume")

    env = os.environ.copy()
    if args.online_only:
        env["INCLUDE_OFFLINE_SEARCH"] = "False"
    return subprocess.call(cmd, env=env)


def cmd_construct(args: argparse.Namespace) -> int:
    """Run the full end-to-end DB-Curator workflow (refinement -> discovery -> verification)."""
    _, query, _ = _resolve_query_and_definition(args)
    if args.results_dir:
        os.environ["DB_CURATOR_RESULTS_DIR"] = str(Path(args.results_dir).expanduser().resolve())
    if args.online_only:
        os.environ["INCLUDE_OFFLINE_SEARCH"] = "False"
    if args.target_papers:
        os.environ["TARGET_PAPERS"] = str(args.target_papers)
        os.environ["SEARCH_LIMIT"] = str(args.target_papers)

    if str(NOTEBOOKS_DIR) not in sys.path:
        sys.path.insert(0, str(NOTEBOOKS_DIR))

    import e2e_agent_v2

    e2e_agent_v2.run_full_pipeline(
        original_query=query,
        max_concurrency=args.max_concurrency,
        target_confirmed_count=args.target_confirmed,
        middle_batch_size=args.batch_size,
        score_threshold=args.score_threshold,
    )
    return 0


def cmd_demo(args: argparse.Namespace) -> int:
    """Launch the local interactive DB-Curator web demo."""
    demo_dir = REPO_ROOT / "demo"
    if not demo_dir.exists():
        raise FileNotFoundError(f"Demo directory not found: {demo_dir}")

    use_backend = args.backend
    if use_backend is None:
        has_fastapi, _ = _load_module_status("fastapi")
        has_uvicorn, _ = _load_module_status("uvicorn")
        use_backend = has_fastapi and has_uvicorn and (REPO_ROOT / "demo_backend" / "app.py").exists()

    if use_backend:
        print(f"Starting DB-Curator interactive demo (FastAPI backend) at http://{args.host}:{args.port}/demo/")
        return subprocess.call(
            [
                sys.executable,
                "-m",
                "uvicorn",
                "demo_backend.app:app",
                "--host",
                args.host,
                "--port",
                str(args.port),
            ],
            cwd=str(REPO_ROOT),
        )

    print(f"Starting DB-Curator static web demo at http://{args.host}:{args.port}/demo/")
    return subprocess.call(
        [sys.executable, "-m", "http.server", str(args.port), "--bind", args.host],
        cwd=str(REPO_ROOT),
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="db-curator",
        description="DB-Curator: on-demand scientific database construction through rubric-guided deep research.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_doc = sub.add_parser("doctor", help="Inspect Python dependencies, LLM keys, and optional offline paths.")
    p_doc.add_argument("--strict", action="store_true", help="Exit with code 1 if core packages or LLM keys are missing.")
    p_doc.set_defaults(func=cmd_doctor)

    p_top = sub.add_parser("topics", help="List the five manuscript benchmark topics and definitions.")
    p_top.add_argument("--json", action="store_true", help="Print topics as JSON.")
    p_top.set_defaults(func=cmd_topics)

    p_ref = sub.add_parser("refine", help="Convert an open-ended curation goal into a structured rubric.")
    p_ref.add_argument("--topic", help="Built-in topic key or domain alias (see `db-curator topics`).")
    p_ref.add_argument("--query", help="Natural-language database curation request.")
    p_ref.add_argument("--definition", help="Optional domain definition to resolve ambiguities non-interactively.")
    p_ref.add_argument("--rubric-file", help="Optional existing definition/rubric file.")
    p_ref.add_argument("--model", help="Override refinement model name.")
    p_ref.add_argument("--max-rounds", type=int, default=3, help="Maximum refinement turns (default: 3).")
    p_ref.add_argument("--interactive", action="store_true", help="Prompt interactively for clarifications.")
    p_ref.add_argument("-o", "--output", help="Write rubric JSON to this file instead of stdout.")
    p_ref.set_defaults(func=cmd_refine)

    p_ver = sub.add_parser("verify", help="Verify a single chemical candidate through the Researcher-Critique loop.")
    p_ver.add_argument("--compound", required=True, help="Candidate chemical name (IUPAC or common name).")
    p_ver.add_argument("--topic", help="Built-in benchmark topic key (e.g., dbp, blood_exposome, drug_compounds).")
    p_ver.add_argument("--query", help="Custom curation goal.")
    p_ver.add_argument("--definition", help="Custom inclusion/exclusion definition.")
    p_ver.add_argument("--rubric-file", help="Path to a rubric JSON/text file produced by `db-curator refine`.")
    p_ver.add_argument("--synonyms", default="", help="Optional comma-separated candidate synonyms.")
    p_ver.add_argument("--research-model", help="Override Researcher LLM model.")
    p_ver.add_argument("--critique-model", help="Override Critique LLM model.")
    p_ver.add_argument("--min-date", default="1970", help="Minimum publication year/date (default: 1970).")
    p_ver.add_argument("--max-date", default=None, help="Maximum publication year/date.")
    p_ver.add_argument("--max-steps", type=int, default=60, help="LangGraph recursion limit (default: 60).")
    p_ver.add_argument("--online-only", action="store_true", help="Force online literature retrieval only.")
    p_ver.add_argument("--results-dir", help="Directory for session search artifacts (default: ./runs).")
    p_ver.add_argument("-o", "--output", help="Output JSON report path.")
    p_ver.add_argument("--dry-run", action="store_true", help="Print the verification task payload without calling LLMs.")
    p_ver.set_defaults(func=cmd_verify)

    p_bat = sub.add_parser("verify-batch", help="Verify a CSV/Excel table of candidate compounds.")
    p_bat.add_argument("--input", required=True, help="Input CSV or XLSX file containing candidate names.")
    p_bat.add_argument("--output", required=True, help="Output summary CSV file.")
    p_bat.add_argument("--topic", help="Built-in benchmark topic key or domain alias.")
    p_bat.add_argument("--query", help="Custom curation goal.")
    p_bat.add_argument("--definition", help="Custom domain definition.")
    p_bat.add_argument("--rubric-file", help="Path to a precomputed rubric file.")
    p_bat.add_argument("--name-column", default="", help="Column name containing compounds (auto-detected if omitted).")
    p_bat.add_argument("--workers", type=int, default=2, help="Number of worker processes (default: 2).")
    p_bat.add_argument("--results-dir", default="", help="Base directory for retrieved papers and indexes.")
    p_bat.add_argument("--compound-log-dir", default="", help="Optional folder for per-compound JSON reports.")
    p_bat.add_argument("--online-only", action="store_true", help="Force online literature retrieval only.")
    p_bat.add_argument("--resume", action="store_true", help="Skip compounds already present in --output.")
    p_bat.set_defaults(func=cmd_verify_batch)

    p_con = sub.add_parser("construct", help="Run full open-ended database construction (discovery + verification).")
    p_con.add_argument("--topic", help="Built-in topic key or domain alias.")
    p_con.add_argument("--query", help="Natural-language database curation request.")
    p_con.add_argument("--target-papers", type=int, default=200, help="Target upper-stream papers to harvest (default: 200).")
    p_con.add_argument("--target-confirmed", type=int, default=20, help="Target confirmed entries to collect (default: 20).")
    p_con.add_argument("--batch-size", type=int, default=25, help="Candidate batch size per wave (default: 25).")
    p_con.add_argument("--score-threshold", type=float, default=0.7, help="Minimum relevance threshold (default: 0.7).")
    p_con.add_argument("--max-concurrency", type=int, default=4, help="Parallel verification workers (default: 4).")
    p_con.add_argument("--online-only", action="store_true", help="Force online literature retrieval only.")
    p_con.add_argument("--results-dir", help="Directory for run outputs (default: ./runs).")
    p_con.set_defaults(func=cmd_construct)

    p_demo = sub.add_parser("demo", help="Launch the local interactive DB-Curator web demo.")
    p_demo.add_argument("--host", default="127.0.0.1", help="Bind host (default: 127.0.0.1).")
    p_demo.add_argument("--port", type=int, default=8000, help="Bind port (default: 8000).")
    mode_group = p_demo.add_mutually_exclusive_group()
    mode_group.add_argument("--backend", dest="backend", action="store_true", default=None, help="Serve via FastAPI backend.")
    mode_group.add_argument("--static", dest="backend", action="store_false", help="Serve static browser-only demo.")
    p_demo.set_defaults(func=cmd_demo)

    return parser


def main(argv: Optional[list[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.func(args))
    except KeyboardInterrupt:
        print("\nInterrupted.", file=sys.stderr)
        return 130
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
