from pathlib import Path

# Project root — resolves relative to this file regardless of cwd or launch context
_PKG_ROOT = Path(__file__).resolve().parent.parent.parent

# ChromaDB persistent store — all phases use this path
DB_PATH = _PKG_ROOT / "data" / "chroma_db"

# Chunking parameters (locked decisions from CONTEXT.md)
CHUNK_TARGET_TOKENS = 512
CHUNK_OVERLAP_TOKENS = 50
CHUNK_MIN_TOKENS = 20
CHUNK_MAX_NON_ASCII_RATIO = 0.30

# Web crawl parameters (locked decisions)
CRAWL_MAX_DEPTH = 2
CRAWL_MAX_PAGES = 50

# Sparse-content threshold for JS-rendered page detection
CRAWL_MIN_WORDS_PER_PAGE = 50

# Identity SQLite store — persists approved company identity versions
IDENTITY_DB_PATH = _PKG_ROOT / "data" / "identity.db"

# LLM config file (env-var + file pattern; shared with Phase 3)
CONFIG_PATH = _PKG_ROOT / "data" / "config.json"

# SQLite response cache for market data fetchers
CACHE_DB_PATH = _PKG_ROOT / "data" / "fetch_cache.db"
