# Online-Only vs. Hybrid Offline Corpus Retrieval

DB-Curator runs **online-only by default** with zero local corpus setup. In online-only mode, `FullTextJournalSearchTool` retrieves primary literature dynamically from PubMed/PMC, Europe PMC, Semantic Scholar, and optional preprint APIs, caches resolved full texts locally in `.cache/fulltext/`, and builds per-candidate FAISS/BM25 indexes in the session directory.

## When to Add a Local Offline Corpus

For large-scale batch construction (hundreds to thousands of candidates), pairing online APIs with a local mirror of open-access PubMed Central (PMC) full texts reduces API rate-limit pressure and increases full-text hit rates. In the manuscript benchmarks, DB-Curator used a hybrid setup combining online retrieval with an indexed corpus of 6.3M PMC articles.

## Configuring Hybrid Retrieval

Set any combination of the following environment variables in `.env`:

```bash
# Path to a SQLite FTS metadata/shard directory or file
OFFLINE_SQLITE_PATH=/path/to/offline_docs_shards

# Directory containing extracted PMC full-text files
OFFLINE_DOC_DIR=/path/to/pmc_extracted_text

# Optional LanceDB vector index directory
OFFLINE_INDEX_PATH=/path/to/pmc_lancedb_index
ENABLE_OFFLINE_VECTOR_SEARCH=0
OFFLINE_EMBEDDING_MODEL=BAAI/bge-small-en-v1.5
```

Once `OFFLINE_SQLITE_PATH` or `OFFLINE_INDEX_PATH` is set and exists on disk, DB-Curator automatically enables hybrid retrieval. You can force online-only retrieval on any run by passing `--online-only` to `db-curator verify`, `db-curator verify-batch`, or `db-curator construct` (or setting `INCLUDE_OFFLINE_SEARCH=False`).

## Building an Offline Index from Local PMC Texts

If you have extracted PMC Open Access XML/text files locally, install the offline extras and run `code/build_offline_db.py`:

```bash
pip install -e ".[offline]"
export OFFLINE_DOC_DIR=/path/to/pmc_extracted_text
export OFFLINE_INDEX_PATH=/path/to/pmc_lancedb_index
python code/build_offline_db.py
```

See `code/pmc_bulk_extractor.py`, `code/build_offline_db.py`, and `code/search_offline_db.py` for corpus extraction and inspection helpers.
