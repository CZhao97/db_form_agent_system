#!/usr/bin/env python3
import argparse
import json
import os
import re
import sys
import time
from pathlib import Path

from langchain_core.messages import HumanMessage, SystemMessage


REPO_ROOT = Path(__file__).resolve().parents[1]
NOTEBOOKS_DIR = REPO_ROOT / "notebooks"
if str(NOTEBOOKS_DIR) not in sys.path:
    sys.path.insert(0, str(NOTEBOOKS_DIR))

import e2e_agent_v2 as e2e_agent  # noqa: E402
from e2e_agent_v2 import BASE_RESULTS_DIR, MAX_ITERATIONS_E2E, REFINEMENT_PROMPT, refinement_model  # noqa: E402
from prompt_payloads import build_definition_confirmation_payload, build_upper_stream_request  # noqa: E402


def _slugify(text: str, max_len: int = 80) -> str:
    cleaned = "".join(ch.lower() if ch.isalnum() else "_" for ch in text.strip())
    while "__" in cleaned:
        cleaned = cleaned.replace("__", "_")
    cleaned = cleaned.strip("_")
    return cleaned[:max_len] or "topic"


def _extract_final_output(messages) -> dict:
    if not messages:
        return {}
    content = getattr(messages[-1], "content", "") or ""
    try:
        return json.loads(content)
    except Exception:
        pass
    start = content.find("{")
    end = content.rfind("}")
    if start != -1 and end != -1 and end > start:
        try:
            return json.loads(content[start:end + 1])
        except Exception:
            pass
    return {"raw_output": content}


def _load_topics(args) -> list[dict]:
    topics: list[dict] = []
    if args.query:
        topics.append({"original_query": args.query.strip(), "refined_definition": None})
    if args.topics_file:
        for line in Path(args.topics_file).read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            try:
                parsed = json.loads(line)
            except Exception:
                parsed = None
            if isinstance(parsed, dict):
                original_query = str(parsed.get("original_query") or parsed.get("query") or "").strip()
                user_definition = parsed.get("user_definition")
                if isinstance(user_definition, str):
                    user_definition = user_definition.strip() or None
                else:
                    user_definition = None
                refined_definition = parsed.get("refined_definition")
                if isinstance(refined_definition, str):
                    refined_definition = refined_definition.strip() or None
                else:
                    refined_definition = None
                if original_query:
                    topics.append({
                        "original_query": original_query,
                        "user_definition": user_definition,
                        "refined_definition": refined_definition,
                    })
            else:
                topics.append({
                    "original_query": line,
                    "user_definition": None,
                    "refined_definition": None,
                })
    deduped: list[dict] = []
    seen: set[str] = set()
    for topic in topics:
        key = json.dumps(topic, sort_keys=True, ensure_ascii=False).casefold()
        if key in seen:
            continue
        seen.add(key)
        deduped.append(topic)
    return deduped


def run_topic(topic: dict, root_run_dir: Path, target_papers: int, search_limit: int) -> dict:
    original_query = topic["original_query"]
    user_definition = topic.get("user_definition")
    refined_definition = topic.get("refined_definition")
    verification_query_template = topic.get("verification_query_template")
    ts = time.strftime("%Y%m%d_%H%M%S")
    topic_slug = _slugify(original_query)
    topic_dir = root_run_dir / f"{ts}_{topic_slug}"
    literature_dir = topic_dir / "literature_searching"
    literature_dir.mkdir(parents=True, exist_ok=True)

    os.environ["TARGET_PAPERS"] = str(target_papers)
    os.environ["SEARCH_LIMIT"] = str(search_limit)
    os.environ["LANGCHAIN_PROJECT"] = f"Upper Stream - {topic_slug} - {ts}"

    app = e2e_agent.full_app
    thread_id = f"upper_{topic_slug}_{ts}"
    config = {
        "configurable": {
            "thread_id": thread_id,
            "search_session_dir": str(literature_dir),
        },
        "recursion_limit": MAX_ITERATIONS_E2E,
        "max_concurrency": 1,
    }

    if not refined_definition and user_definition:
        messages = [
            SystemMessage(content=REFINEMENT_PROMPT),
            HumanMessage(content=original_query),
        ]
        definition_sent = False
        for _ in range(3):
            response = refinement_model.invoke(messages)
            content = response.content or ""
            messages.append(response)
            final_def = ""
            try:
                match = re.search(r"\{[\s\S]*\}", content)
                if match:
                    data = json.loads(match.group(0))
                    final_def = data.get("final_definition") or ""
                    raw_template = data.get("verification_query_template")
                    if isinstance(raw_template, str) and raw_template.strip():
                        verification_query_template = raw_template.strip()
            except Exception:
                pass
            if not final_def and ("final_definition" in content.lower() or "final definition" in content.lower()):
                final_def = content.strip()
            if final_def:
                refined_definition = final_def
                break
            if user_definition and not definition_sent:
                messages.append(HumanMessage(content=user_definition))
                definition_sent = True
                continue
            messages.append(HumanMessage(content=build_definition_confirmation_payload()))

    if refined_definition:
        upper_input = build_upper_stream_request(original_query, refined_definition)
        initial_messages = [HumanMessage(content=upper_input)]
        is_satisfied = True
    else:
        initial_messages = [HumanMessage(content=original_query)]
        is_satisfied = False

    initial_state = {
        "messages": initial_messages,
        "original_query": original_query,
        "search_session_dir": str(literature_dir),
        "iteration_count": 0,
        "downstream_states": [],
        "downstream_configs": [],
        "refined_definition": refined_definition,
        "refinement_messages": [
            SystemMessage(content=REFINEMENT_PROMPT),
            HumanMessage(content=f"User Query: {original_query}")
        ],
        "is_satisfied": is_satisfied,
        "final_reports": [],
    }

    print(f"\n=== Running upper-stream extraction for topic ===\n{original_query}\n")
    if refined_definition:
        print("Refined rubric provided; skipping refinement step and passing it directly to upper-stream.")
    print(f"Run dir: {topic_dir}")

    final_state = app.invoke(initial_state, config=config, interrupt_before=["downstream_batch"])
    payload = _extract_final_output(final_state.get("messages", []))

    summary = {
        "topic": original_query,
        "user_definition": user_definition,
        "refined_definition": refined_definition,
        "verification_query_template": verification_query_template,
        "run_dir": str(topic_dir),
        "literature_dir": str(literature_dir),
        "results_file": payload.get("results_file"),
        "agent_output": payload,
        "downstream_query_count": len(final_state.get("downstream_states", []) or []),
    }

    (topic_dir / "upper_stream_state.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description="Run upper-stream candidate extraction for one or more topics.")
    parser.add_argument("--query", type=str, help="Single topic/query to run.")
    parser.add_argument("--topics-file", type=str, help="Text file with one topic per line.")
    parser.add_argument("--output-root", type=str, default=None, help="Root directory for run outputs.")
    parser.add_argument("--target-papers", type=int, default=4000)
    parser.add_argument("--search-limit", type=int, default=4000)
    args = parser.parse_args()

    topics = _load_topics(args)
    if not topics:
        raise SystemExit("Provide --query or --topics-file.")

    output_root = Path(args.output_root) if args.output_root else Path(BASE_RESULTS_DIR) / "upper_topics_runs"
    output_root.mkdir(parents=True, exist_ok=True)

    all_results = []
    for topic in topics:
        result = run_topic(
            topic=topic,
            root_run_dir=output_root,
            target_papers=args.target_papers,
            search_limit=args.search_limit,
        )
        all_results.append(result)

    manifest_path = output_root / f"manifest_{time.strftime('%Y%m%d_%H%M%S')}.json"
    manifest_path.write_text(json.dumps(all_results, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nSaved manifest to {manifest_path}")


if __name__ == "__main__":
    main()
