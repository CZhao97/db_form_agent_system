import sys
import os
import pandas as pd
import csv
import uuid
import time
import argparse
import json
import re
from pathlib import Path
from dotenv import load_dotenv
import multiprocessing as mp
from threading import Lock

# --- SETUP PATHS ---
repo_root = Path(__file__).resolve().parents[1]
current_dir = str(repo_root)
code_dir = str(repo_root / "code")
notebooks_dir = str(repo_root / "notebooks")

for path in (code_dir, notebooks_dir, current_dir):
    if path not in sys.path:
        sys.path.append(path)

load_dotenv()


def _safe_slug(value: str) -> str:
    text = str(value or "").strip().lower()
    text = re.sub(r"[^a-z0-9]+", "_", text).strip("_")
    return text[:120] or "item"


def _write_compound_log(compound_log_dir: str | None, summary_row: dict, report: dict) -> None:
    if not compound_log_dir:
        return
    out_dir = Path(compound_log_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    compound_name = summary_row.get("IUPAC name") or report.get("input_compound") or "compound"
    path = out_dir / f"{_safe_slug(str(compound_name))}.json"
    payload = {
        "compound_name": compound_name,
        "summary_row": summary_row,
        "report": report,
    }
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=True), encoding="utf-8")


def _normalize_entity_name(value: str | None) -> str:
    if not value or not isinstance(value, str):
        return ""
    return re.sub(r"[^a-z0-9]+", "", value.lower())


def _normalize_entity_synonyms(values, primary_name: str | None = None) -> list[str]:
    normalized_primary = _normalize_entity_name(primary_name)
    if not isinstance(values, list):
        return []
    deduped: list[str] = []
    seen: set[str] = set()
    for value in values:
        if not isinstance(value, str):
            continue
        item = value.strip()
        normalized_item = _normalize_entity_name(item)
        if not item or not normalized_item:
            continue
        if normalized_item == normalized_primary or normalized_item in seen:
            continue
        seen.add(normalized_item)
        deduped.append(item)
    return deduped


def _parse_alias_values(value) -> list[str]:
    if value is None:
        return []
    if isinstance(value, list):
        return [str(v).strip() for v in value if str(v).strip()]
    text = str(value).strip()
    if not text:
        return []
    try:
        parsed = json.loads(text)
        if isinstance(parsed, list):
            return [str(v).strip() for v in parsed if str(v).strip()]
    except Exception:
        pass
    parts = re.split(r"[;|]", text)
    return [part.strip() for part in parts if part.strip()]


def _extract_input_aliases(row: dict, primary_name: str) -> list[str]:
    alias_candidates: list[str] = []
    for key in ("common_name", "Common name", "IUPAC name", "compound_name", "compound", "synonyms"):
        if key not in row:
            continue
        value = row.get(key)
        if key == "synonyms":
            alias_candidates.extend(_parse_alias_values(value))
        else:
            text = str(value or "").strip()
            if text:
                alias_candidates.append(text)
    return _normalize_entity_synonyms(alias_candidates, primary_name=primary_name)


def _is_search_safe_synonym(value: str | None) -> bool:
    if not isinstance(value, str):
        return False
    text = value.strip()
    if len(text) < 4 or len(text) > 120:
        return False
    if any(ch in text for ch in "[]{};"):
        return False
    lowered = text.lower()
    blocked_fragments = (
        "usp", "jp18", "jan", "who-dd", "hsdb", "mart.", "mi]", "hpus",
        "first grade", "purum", "puriss", "%",
    )
    if any(fragment in lowered for fragment in blocked_fragments):
        return False
    upper = text.upper()
    blocked_prefixes = (
        "CAS-", "CAS ", "CHEBI:", "CHEBI", "CHEMBL", "DTXSID", "DTXCID",
        "NCGC", "SCHEMBL", "UNII-", "UNII", "HSDB", "CCRIS", "MFCD",
        "EINECS", "REFCHEM", "TOX21_", "NCI-", "NSC ", "NSC", "WLN:",
    )
    if upper.startswith(blocked_prefixes):
        return False
    if re.fullmatch(r"[A-Z0-9._:-]{4,20}", text):
        return False
    if re.fullmatch(r"s\d{4,}", lowered):
        return False
    if re.fullmatch(r"\d{2,7}-\d{2}-\d", text):
        return False
    return True


def _lookup_compound_synonyms(compound_name: str) -> list[str]:
    if not isinstance(compound_name, str) or not compound_name.strip():
        return []
    try:
        from compound_tool import CompoundDatabaseTool
    except Exception:
        return []
    try:
        raw = CompoundDatabaseTool()._run(compound_name=compound_name.strip())
        parsed = json.loads(raw) if isinstance(raw, str) else raw
        if not isinstance(parsed, dict):
            return []
        synonym_candidates: list[str] = []
        primary = parsed.get("primary")
        if isinstance(primary, dict):
            primary_name = primary.get("name")
            if isinstance(primary_name, str) and primary_name.strip():
                synonym_candidates.append(primary_name.strip())
        synonym_candidates.extend(parsed.get("synonyms") or [])
        normalized = _normalize_entity_synonyms(synonym_candidates, primary_name=compound_name.strip())
        return [item for item in normalized if _is_search_safe_synonym(item)]
    except Exception:
        return []


def get_refined_definition(
    original_query: str,
    user_definition: str = "",
    max_rounds: int = 3,
) -> str:
    try:
        from e2e_agent_v2 import REFINEMENT_PROMPT, refinement_model
        from langchain_core.messages import HumanMessage, SystemMessage
        from prompt_payloads import build_definition_confirmation_payload
    except ImportError:
        return ""

    messages = [SystemMessage(content=REFINEMENT_PROMPT), HumanMessage(content=original_query)]
    definition_sent = False
    for _ in range(max_rounds):
        response = refinement_model.invoke(messages)
        content = response.content or ""
        messages.append(response)

        final_def = ""
        final_payload = ""
        try:
            match = re.search(r"\{[\s\S]*\}", content)
            if match:
                data = json.loads(match.group(0))
                final_def = data.get("final_definition") or ""
                if final_def:
                    final_payload = json.dumps(data, ensure_ascii=False)
        except Exception:
            pass

        if not final_def and ("final_definition" in content.lower() or "final definition" in content.lower()):
            final_def = content.strip()

        if final_def:
            return final_payload or final_def

        if user_definition and not definition_sent:
            messages.append(HumanMessage(content=user_definition))
            definition_sent = True
            continue

        messages.append(HumanMessage(content=build_definition_confirmation_payload()))

    return ""


def _append_csv_row(path: str, fieldnames: list[str], row: dict) -> None:
    file_exists = os.path.exists(path)
    needs_header = True
    if file_exists:
        try:
            needs_header = os.path.getsize(path) == 0
        except OSError:
            needs_header = True
    with open(path, "a", encoding="utf-8", newline="") as csvfile:
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        if needs_header:
            writer.writeheader()
        writer.writerow(row)


def _extract_ground_truth_label(row: dict) -> str:
    for key in [
        "ground_truth_label",
        "ground_truth",
        "label",
        "expected_label",
        "expected",
        "benchmark_label",
        "gt_label",
        "claim",
    ]:
        value = row.get(key)
        if value is not None and str(value).strip():
            return str(value).strip()
    return ""


def _build_summary_row(name: str, domain: str, report: dict) -> dict:
    from result_labels import extract_report_claim, normalize_claim_label
    from report_metrics import summarize_report_metrics

    rubric = report.get("rubric") if isinstance(report, dict) else {}
    criteria = []
    if isinstance(rubric, dict):
        criteria = rubric.get("criteria") or []
    evidence_json = json.dumps(report.get("evidence") or [], ensure_ascii=True)
    raw_claim = str(report.get("claim") or "").strip()
    raw_researcher_claim = str(report.get("researcher_claim") or report.get("claim") or "").strip()
    raw_first_researcher_claim = str(report.get("first_researcher_claim") or report.get("researcher_claim") or report.get("claim") or "").strip()
    raw_final_claim = str(report.get("final_adjudicated_claim") or report.get("claim") or "").strip()
    final_claim = extract_report_claim(report)
    researcher_claim = normalize_claim_label(raw_researcher_claim)
    first_researcher_claim = normalize_claim_label(raw_first_researcher_claim)
    metrics = summarize_report_metrics(report)
    return {
        "IUPAC name": name,
        "domain": domain,
        "config_tag": report.get("config_tag") or "",
        "search_mode_tag": report.get("search_mode_tag") or "",
        "model_tag": report.get("model_tag") or "",
        "ground_truth_label": report.get("ground_truth_label") or "",
        "input_row_json": json.dumps(report.get("input_row") or {}, ensure_ascii=True),
        "query": report.get("query") or "",
        "claim": raw_claim,
        "researcher_claim": raw_researcher_claim,
        "first_researcher_claim": raw_first_researcher_claim,
        "final_adjudicated_claim": raw_final_claim,
        "normalized_claim": final_claim,
        "normalized_researcher_claim": researcher_claim,
        "normalized_first_researcher_claim": first_researcher_claim,
        "normalized_final_adjudicated_claim": final_claim,
        "explanation": report.get("explanation") or report.get("reasoning") or "",
        "critique_decision": report.get("critique_decision") or "",
        "stop_reason": report.get("stop_reason") or "",
        "accepted": report.get("accepted") if report.get("accepted") is not None else "",
        "agreement_status": report.get("agreement_status") or "",
        "final_status": report.get("final_status") or "",
        "overall_score": rubric.get("overall_score") if isinstance(rubric, dict) else "",
        "confidence_score": report.get("confidence_score") if report.get("confidence_score") is not None else "",
        "criteria_json": json.dumps(criteria, ensure_ascii=True),
        "evidence_json": evidence_json,
        "first_researcher_json": report.get("first_researcher_json") or "",
        "first_researcher_evidence_json": json.dumps(report.get("first_researcher_evidence") or [], ensure_ascii=True),
        "papers_analyzed": metrics.get("papers_analyzed") if metrics.get("papers_analyzed") is not None else "",
        "raw_evidence_items": metrics.get("raw_evidence_items") if metrics.get("raw_evidence_items") is not None else "",
        "index_paper_count": metrics.get("index_paper_count") if metrics.get("index_paper_count") is not None else "",
        "retrieved_paper_count": metrics.get("retrieved_paper_count") if metrics.get("retrieved_paper_count") is not None else "",
        "evidence_count": metrics.get("evidence_count") if metrics.get("evidence_count") is not None else "",
        "final_evidence_count": metrics.get("final_evidence_count") if metrics.get("final_evidence_count") is not None else "",
        "evidence_depth": metrics.get("evidence_depth") if metrics.get("evidence_depth") is not None else "",
        "supporting_source_count": metrics.get("supporting_source_count") if metrics.get("supporting_source_count") is not None else "",
        "final_supporting_source_count": metrics.get("final_supporting_source_count") if metrics.get("final_supporting_source_count") is not None else "",
        "iteration_count": report.get("iteration_count") if report.get("iteration_count") is not None else "",
        "stop_history_json": json.dumps(report.get("stop_history") or [], ensure_ascii=True),
        "claim_history_json": json.dumps(report.get("claim_history") or [], ensure_ascii=True),
        "started_at": report.get("started_at") or "",
        "ended_at": report.get("ended_at") or "",
        "duration_sec": report.get("duration_sec") if report.get("duration_sec") is not None else "",
        "tokens_used": metrics.get("tokens_used") if metrics.get("tokens_used") is not None else "",
        "cost_usd": metrics.get("cost_usd") if metrics.get("cost_usd") is not None else "",
        "results_dir": report.get("results_dir") or "",
    }


def evaluate_compound(
    compound_name: str,
    *,
    domain: str,
    original_query_template: str,
    refined_definition: str,
    input_aliases: list[str] | None = None,
    base_results_dir: str = "../searching_results",
) -> dict:
    if not isinstance(compound_name, str) or not compound_name.strip():
        return {
            "input_compound": str(compound_name),
            "agent_verdict": "Skipped (Empty)",
            "normalized_prediction": "N/A",
            "session_dir": "",
            "report": {},
        }

    try:
        from e2e_agent_v2 import downstream_driver, HumanMessage
        from prompt_payloads import build_verification_task_payload
        from result_labels import extract_report_claim
    except ImportError as e:
        return {
            "input_compound": compound_name,
            "agent_verdict": "Error",
            "normalized_prediction": f"Import Error: {e}",
            "session_dir": "",
            "report": {},
        }

    session_id = f"eval_{domain}_{uuid.uuid4().hex[:8]}"
    session_dir = os.path.abspath(os.path.join(base_results_dir, f"{domain}_eval_{session_id}"))
    os.makedirs(session_dir, exist_ok=True)

    from prompt_payloads import (
        build_verification_task_payload,
        extract_verification_query_template,
        materialize_verification_query,
    )

    search_name = compound_name
    synonyms = _lookup_compound_synonyms(compound_name)
    merged_synonyms: list[str] = []
    seen: set[str] = set()
    for item in [*(input_aliases or []), *synonyms, compound_name]:
        text = str(item or "").strip()
        if not text:
            continue
        key = text.casefold()
        if key == search_name.casefold() or key in seen:
            continue
        seen.add(key)
        merged_synonyms.append(text)
    verification_template = extract_verification_query_template(refined_definition)
    query_text = build_verification_task_payload(
        entity_name=search_name,
        original_query=materialize_verification_query(
            entity_name=compound_name,
            template=verification_template,
            fallback_query=original_query_template.format(compound=compound_name),
        ),
        refined_definition=refined_definition,
        entity_synonyms=merged_synonyms,
        domain=domain,
    )

    initial_state = {
        "messages": [HumanMessage(content=query_text)],
        "original_query": query_text,
        "search_session_dir": session_dir,
        "stop_history": [],
        "last_researcher_json": None,
        "last_critique_json": None,
        "claim_history": [],
        "confidence_history": [],
        "consecutive_no_new_evidence": 0,
        "consecutive_tool_unavailable": 0,
    }

    start_ts = time.time()
    start_iso = time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(start_ts))
    try:
        result = downstream_driver(initial_state)
        report = (result.get("final_reports") or [{}])[0]
        claim = extract_report_claim(report)
        prediction = claim
        results_dir = report.get("results_dir") or session_dir
    except Exception as e:
        claim = "Error"
        prediction = "Error"
        results_dir = session_dir
        report = {
            "query": query_text,
            "claim": claim,
            "critique_decision": "",
            "stop_reason": "ERROR",
            "rubric": {},
            "evidence": [],
            "results_dir": results_dir,
            "tokens_used": "",
            "cost_usd": "",
            "explanation": str(e),
        }

    end_ts = time.time()
    report["started_at"] = start_iso
    report["ended_at"] = time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(end_ts))
    report["duration_sec"] = round(end_ts - start_ts, 3)

    return {
        "input_compound": compound_name,
        "agent_verdict": claim,
        "normalized_prediction": prediction,
        "session_dir": results_dir,
        "papers_analyzed": report.get("papers_analyzed", 0),
        "tokens_used": report.get("tokens_used", 0),
        "cost_usd": report.get("cost_usd", 0.0),
        "report": report,
    }


def process_one_safe(args_tuple):
    compound, original_row, run_dir, domain, original_query_template, refined_definition = args_tuple
    try:
        from langchain_community.callbacks import get_openai_callback
        input_aliases = _extract_input_aliases(original_row, compound)
        with get_openai_callback() as cb:
            res = evaluate_compound(
                compound,
                domain=domain,
                original_query_template=original_query_template,
                refined_definition=refined_definition,
                input_aliases=input_aliases,
                base_results_dir=run_dir,
            )
        res["tokens_used"] = cb.total_tokens
        res["cost_usd"] = round(cb.total_cost, 6)
        original_row.update(res)
        return original_row
    except Exception as e:
        error_report = {
            "query": f"Error before evaluation for '{compound}'.",
            "claim": "Error",
            "critique_decision": "",
            "stop_reason": "ERROR",
            "rubric": {},
            "evidence": [],
            "results_dir": "",
            "tokens_used": "",
            "cost_usd": "",
            "explanation": str(e),
        }
        original_row.update({
            "input_compound": compound,
            "agent_verdict": "Error",
            "normalized_prediction": "Error",
            "session_dir": "",
            "report": error_report,
        })
        return original_row


def _detect_name_column(df: pd.DataFrame, explicit: str = "") -> str:
    if explicit and explicit in df.columns:
        return explicit
    for col in ["IUPAC name", "compound_name", "compound", "Common name"]:
        if col in df.columns:
            return col
    raise ValueError(f"Could not detect compound-name column. Columns: {df.columns.tolist()}")


def main():
    try:
        mp.set_start_method("spawn", force=True)
    except RuntimeError:
        pass

    parser = argparse.ArgumentParser(description="Generic downstream evaluator")
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--domain", required=True)
    parser.add_argument("--refinement-query", required=True)
    parser.add_argument("--user-definition", default="")
    parser.add_argument("--refined-definition-file", default="")
    parser.add_argument("--query-template", default="According to the topic definition and rubric, decide whether '{compound}' belongs to this topic.")
    parser.add_argument("--name-column", default="")
    parser.add_argument("--config-tag", default="full_verification_loop")
    parser.add_argument("--search-mode-tag", default="hybrid")
    parser.add_argument("--model-tag", default="")
    parser.add_argument("--compound-log-dir", default="")
    parser.add_argument("--results-dir", default="", help="Base directory for per-compound search artifacts (defaults to DB_CURATOR_RESULTS_DIR or ./runs).")
    parser.add_argument("--max-tasks-per-child", type=int, default=8)
    parser.add_argument("--resume", action="store_true", help="Skip compounds already present in the output CSV.")
    args = parser.parse_args()

    if args.input.endswith(".csv"):
        df = pd.read_csv(args.input)
    else:
        df = pd.read_excel(args.input)

    name_col = _detect_name_column(df, args.name_column)
    refined_definition = ""
    if args.refined_definition_file.strip():
        refined_path = Path(args.refined_definition_file).expanduser()
        if refined_path.exists():
            refined_definition = refined_path.read_text(encoding="utf-8").strip()
            print(f"Using precomputed refined definition from {refined_path}.")
        else:
            print(f"Warning: refined definition file not found: {refined_path}")
    if not refined_definition:
        refined_definition = get_refined_definition(args.refinement_query, user_definition=args.user_definition)
    if not refined_definition:
        refined_definition = args.user_definition or args.refinement_query

    summary_fields = [
        "IUPAC name",
        "domain",
        "config_tag",
        "search_mode_tag",
        "model_tag",
        "ground_truth_label",
        "input_row_json",
        "query",
        "claim",
        "researcher_claim",
        "first_researcher_claim",
        "final_adjudicated_claim",
        "normalized_claim",
        "normalized_researcher_claim",
        "normalized_first_researcher_claim",
        "normalized_final_adjudicated_claim",
        "explanation",
        "critique_decision",
        "stop_reason",
        "accepted",
        "agreement_status",
        "final_status",
        "overall_score",
        "confidence_score",
        "criteria_json",
        "evidence_json",
        "first_researcher_json",
        "first_researcher_evidence_json",
        "papers_analyzed",
        "raw_evidence_items",
        "index_paper_count",
        "retrieved_paper_count",
        "evidence_count",
        "final_evidence_count",
        "evidence_depth",
        "supporting_source_count",
        "final_supporting_source_count",
        "iteration_count",
        "stop_history_json",
        "claim_history_json",
        "started_at",
        "ended_at",
        "duration_sec",
        "tokens_used",
        "cost_usd",
        "results_dir",
    ]

    run_timestamp = time.strftime("%Y%m%d_%H%M%S")
    results_root = (
        args.results_dir.strip()
        or os.environ.get("DB_CURATOR_RESULTS_DIR", "").strip()
        or str(repo_root / "runs")
    )
    run_dir = os.path.abspath(os.path.join(results_root, f"{args.domain}_eval_run_{run_timestamp}"))
    os.makedirs(run_dir, exist_ok=True)

    completed_names: set[str] = set()
    if args.resume and os.path.exists(args.output) and os.path.getsize(args.output) > 0:
        try:
            done_df = pd.read_csv(args.output)
            if "IUPAC name" in done_df.columns:
                completed_names = {
                    _normalize_entity_name(str(value))
                    for value in done_df["IUPAC name"].dropna().astype(str)
                    if _normalize_entity_name(str(value))
                }
            print(f"Resume enabled: found {len(completed_names)} completed compounds in {args.output}.")
        except Exception as exc:
            print(f"Warning: could not read existing output for resume: {exc}")

    tasks = []
    for _, row in df.iterrows():
        compound = str(row[name_col]).strip()
        if not compound:
            continue
        if args.resume and _normalize_entity_name(compound) in completed_names:
            continue
        tasks.append((compound, row.to_dict(), run_dir, args.domain, args.query_template, refined_definition))

    print(f"Prepared {len(tasks)} pending compounds for domain={args.domain} config={args.config_tag}.")

    for task in tasks:
        result_row = process_one_safe(task)
        report = result_row.get("report") or {}
        compound_name = result_row.get(name_col) or result_row.get("input_compound") or ""
        report["config_tag"] = args.config_tag
        report["search_mode_tag"] = args.search_mode_tag
        report["model_tag"] = args.model_tag
        report["ground_truth_label"] = _extract_ground_truth_label(result_row)
        report["input_row"] = {k: v for k, v in result_row.items() if k not in {"report", "input_row"}}
        summary_row = _build_summary_row(compound_name, args.domain, report)
        _append_csv_row(args.output, summary_fields, summary_row)
        _write_compound_log(args.compound_log_dir or None, summary_row, report)
        print(json.dumps({"compound": compound_name, "claim": summary_row["claim"]}, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
