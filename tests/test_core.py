"""Offline unit and CLI smoke tests for DB-Curator (no API keys or network required)."""
from __future__ import annotations

import hashlib
import json
import py_compile
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
CODE_DIR = REPO_ROOT / "code"
if str(CODE_DIR) not in sys.path:
    sys.path.insert(0, str(CODE_DIR))
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))


def _run_cli(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(REPO_ROOT / "db_curator.py"), *args],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        check=False,
    )


def test_cli_help_topics_doctor_and_dry_run():
    res_help = _run_cli("--help")
    assert res_help.returncode == 0
    assert "verify" in res_help.stdout
    assert "refine" in res_help.stdout

    res_topics = _run_cli("topics", "--json")
    assert res_topics.returncode == 0
    topics = json.loads(res_topics.stdout)
    assert set(topics.keys()) == {
        "dbp",
        "blood_exposome",
        "drug_compounds",
        "human_endogenous_metabolites",
        "microbial_natural_products",
    }

    res_doctor = _run_cli("doctor")
    assert res_doctor.returncode == 0
    assert "DB-Curator Environment Check" in res_doctor.stdout

    res_dry = _run_cli("verify", "--compound", "Chloroform", "--topic", "dbp", "--dry-run")
    assert res_dry.returncode == 0
    payload = json.loads(res_dry.stdout)
    assert payload["entity_name"] == "Chloroform"
    assert payload["domain"] == "dbp"

    rubric_path = REPO_ROOT / "examples" / "sample_rubric_dbp.json"
    res_rubric = _run_cli("verify", "--compound", "Chloroform", "--rubric-file", str(rubric_path), "--dry-run")
    assert res_rubric.returncode == 0
    rubric_payload = json.loads(res_rubric.stdout)
    assert rubric_payload["entity_name"] == "Chloroform"


def test_llm_config_provider_detection(monkeypatch: pytest.MonkeyPatch):
    import llm_config

    for key in (
        "LLM_PROVIDER",
        "LLM_BASE_URL",
        "OPENAI_BASE_URL",
        "OPENROUTER_API_KEY",
        "OPENAI_API_KEY",
        "GEMINI_API_KEY",
        "GOOGLE_API_KEY",
    ):
        monkeypatch.delenv(key, raising=False)

    assert llm_config.detect_llm_provider() == ("unconfigured", None, None)
    with pytest.raises(RuntimeError, match="No LLM API key found"):
        llm_config.build_chat_model("researcher")

    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-or-test")
    provider, key, base_url = llm_config.detect_llm_provider()
    assert provider == "openrouter"
    assert key == "sk-or-test"
    assert base_url == llm_config.OPENROUTER_BASE_URL

    monkeypatch.delenv("OPENROUTER_API_KEY")
    monkeypatch.setenv("OPENAI_API_KEY", "sk-openai-test")
    provider, key, base_url = llm_config.detect_llm_provider()
    assert provider == "openai"
    assert key == "sk-openai-test"
    assert base_url is None

    monkeypatch.delenv("OPENAI_API_KEY")
    monkeypatch.setenv("GEMINI_API_KEY", "gem-test")
    provider, key, base_url = llm_config.detect_llm_provider()
    assert provider == "gemini"
    assert key == "gem-test"
    assert base_url == llm_config.GEMINI_OPENAI_BASE_URL


def test_offline_retrieval_config_online_default(monkeypatch: pytest.MonkeyPatch):
    import offline_retrieval_config

    for key in (
        "OFFLINE_SQLITE_PATH",
        "OFFLINE_PAPER_DB",
        "OFFLINE_DOC_DIR",
        "OFFLINE_FULLTEXT_DIR",
        "OFFLINE_INDEX_PATH",
        "OFFLINE_FAISS_INDEX",
        "ENABLE_OFFLINE_VECTOR_SEARCH",
    ):
        monkeypatch.delenv(key, raising=False)

    kwargs = offline_retrieval_config.default_offline_search_kwargs()
    assert kwargs["offline_sqlite_path"] is None
    assert kwargs["offline_doc_dir"] is None
    assert kwargs["offline_index_path"] is None
    assert kwargs["enable_offline_vector_search"] is False

    monkeypatch.setenv("OFFLINE_SQLITE_PATH", "/tmp/example_sqlite")
    kwargs2 = offline_retrieval_config.default_offline_search_kwargs()
    assert kwargs2["offline_sqlite_path"] == "/tmp/example_sqlite"


def test_decision_contract_evidence_memory_and_release_policy():
    import decision_contract
    import evidence_state_memory
    import release_policy

    expected = [
        {"name": "entity_identity", "priority": "mandatory"},
        {"name": "formed_during_disinfection", "priority": "mandatory"},
    ]
    approved_payload = {
        "critique": {
            "checklist": [
                {"name": "entity_identity", "evidence_state": "supported", "evidence_ids": ["E1"]},
                {"name": "formed_during_disinfection", "evidence_state": "supported", "evidence_ids": ["E2"]},
            ]
        }
    }
    label, ok, _ = decision_contract.adjudicate(
        "Confirmed", "approve", "APPROVED", critique_payload=approved_payload, expected=expected
    )
    assert label == "Confirmed"
    assert ok is True

    # Missing evidence_ids must block Confirmed
    bad_payload = {
        "critique": {
            "checklist": [
                {"name": "entity_identity", "evidence_state": "supported", "evidence_ids": []},
                {"name": "formed_during_disinfection", "evidence_state": "supported", "evidence_ids": ["E2"]},
            ]
        }
    }
    label_bad, ok_bad, _ = decision_contract.adjudicate(
        "Confirmed", "approve", "APPROVED", critique_payload=bad_payload, expected=expected
    )
    assert label_bad == "Insufficient Direct Evidence"
    assert ok_bad is False

    assert decision_contract.quote_located(
        "Chloroform was formed during chlorination of drinking water.",
        "In this study, Chloroform was formed during chlorination of drinking water. Concentrations reached 45 ug/L.",
    )

    # Evidence state memory preserves records without fabricating verdicts
    task = {"entity_name": "Chloroform", "domain": "dbp"}
    mem = evidence_state_memory.update_memory(
        None,
        task,
        {
            "synthesis": {"claim": "Confirmed"},
            "evidence": [{"source_id": "S1", "quote": "Chloroform formed during chlorination."}],
        },
    )
    assert len(mem["records"]) == 1
    assert len(mem["reports"]) == 1

    # Self-contained criterion certifier via release_policy
    query = "Verify Chloroform as DBP"
    source_text = "Chloroform was formed during chlorination of raw surface water."
    packet = {
        "candidate_name": "Chloroform",
        "input_sha256": hashlib.sha256(query.encode()).hexdigest(),
        "contract": {
            "candidate_conflict": "clear",
            "criteria": [
                {"id": "c1", "role": "mandatory", "proposition": "Formed during disinfection"},
            ],
        },
        "assessments": [
            {
                "id": "c1",
                "evidence_state": "supported",
                "evidence": [
                    {
                        "source_id": "S1",
                        "direction": "supported",
                        "candidate_binding": "target",
                        "quote": "Chloroform was formed during chlorination",
                    }
                ],
            }
        ],
        "sources": {"S1": source_text},
    }
    report = {"query": query, "claim": "Confirmed", "final_adjudicated_claim": "Confirmed", "accepted": True}
    checked = release_policy.attach_release_check(report, "Chloroform", packet=packet)
    assert checked["release_check_status"] == "checked"
    assert checked["release_eligible"] is True
    assert release_policy.counts_as_confirmed(checked) is True


def test_result_labels_and_demo_backend():
    import result_labels
    from demo_backend.toy_pipeline import build_run, real_mini_run

    assert result_labels.normalize_claim_label("confirmed") == "Confirmed"
    assert result_labels.normalize_claim_label("Explicit Negative Evidence") == "Explicit Negative Evidence"
    assert result_labels.normalize_claim_label("") == "Insufficient Direct Evidence"

    run = build_run("Form a database of disinfection byproducts (DBPs).")
    assert "summary" in run and "candidates" in run and len(run["candidates"]) > 0
    mini = real_mini_run()
    assert "candidates" in mini and len(mini["candidates"]) > 0


def test_python_files_compile_and_are_portable():
    python_files = [
        REPO_ROOT / "db_curator.py",
        REPO_ROOT / "scripts" / "evaluate_generic_downstream.py",
        REPO_ROOT / "scripts" / "run_upper_topics.py",
        REPO_ROOT / "notebooks" / "e2e_agent_v2.py",
        REPO_ROOT / "notebooks" / "ner_results_viewer.py",
        *sorted((REPO_ROOT / "code").glob("*.py")),
        *sorted((REPO_ROOT / "demo_backend").glob("*.py")),
        *sorted((REPO_ROOT / "figures" / "v7").glob("*.py")),
    ]
    forbidden = ("/home/chen/", "/data/chen/", "laozc@student.ubc.ca")
    for path in python_files:
        if path.name == "searching_tool_back.py":
            continue
        py_compile.compile(str(path), doraise=True)
        text = path.read_text(encoding="utf-8")
        for token in forbidden:
            assert token not in text, f"Found hardcoded local token {token!r} in {path}"
