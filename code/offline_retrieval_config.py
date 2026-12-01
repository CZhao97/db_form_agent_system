"""Environment-driven offline corpus configuration for DB-Curator.

Defaults to online-only retrieval when offline corpus paths are unset so the
pipeline runs out of the box without requiring the 6.3M-article local corpus.
Set OFFLINE_SQLITE_PATH, OFFLINE_DOC_DIR, and/or OFFLINE_INDEX_PATH to enable
hybrid offline + online retrieval.
"""
from __future__ import annotations

import os
from typing import Any, Dict, Optional


def _first_env(*keys: str) -> Optional[str]:
    for key in keys:
        value = os.environ.get(key, "").strip()
        if value:
            return value
    return None


DEFAULT_OFFLINE_SQLITE_PATH: Optional[str] = _first_env("OFFLINE_SQLITE_PATH", "OFFLINE_PAPER_DB")
DEFAULT_OFFLINE_DOC_DIR: Optional[str] = _first_env("OFFLINE_DOC_DIR", "OFFLINE_FULLTEXT_DIR")
DEFAULT_OFFLINE_INDEX_PATH: Optional[str] = _first_env("OFFLINE_INDEX_PATH", "OFFLINE_FAISS_INDEX")
DEFAULT_ENABLE_OFFLINE_VECTOR_SEARCH: bool = (
    os.environ.get("ENABLE_OFFLINE_VECTOR_SEARCH", "0").strip().lower() in {"1", "true", "yes", "on"}
)


def default_offline_search_kwargs() -> Dict[str, Any]:
    """Return offline retrieval kwargs for FullTextJournalSearchTool.

    Re-reads environment variables dynamically so changes after import (or via
    CLI flags) take effect cleanly.
    """
    sqlite_path = _first_env("OFFLINE_SQLITE_PATH", "OFFLINE_PAPER_DB")
    doc_dir = _first_env("OFFLINE_DOC_DIR", "OFFLINE_FULLTEXT_DIR")
    index_path = _first_env("OFFLINE_INDEX_PATH", "OFFLINE_FAISS_INDEX")
    enable_vector = (
        os.environ.get("ENABLE_OFFLINE_VECTOR_SEARCH", "0").strip().lower()
        in {"1", "true", "yes", "on"}
    )
    return {
        "offline_sqlite_path": sqlite_path,
        "offline_doc_dir": doc_dir,
        "offline_index_path": index_path,
        "enable_offline_vector_search": enable_vector,
    }
