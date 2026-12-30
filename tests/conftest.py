"""Shared pytest setup for the seckc-mhn-dashboard-api test suite.

Importing seckc_mhn_api.api_base starts the HPFeeds relay thread and opens a
MongoDB connection. Both degrade gracefully when their services are absent,
but we point the relay at a dead broker explicitly so tests never hang on
connect/retry behavior, and set a SECRET_KEY so the random-key warning path
doesn't pollute output.
"""
import json
import os
import sys
from pathlib import Path

import pytest

# Repo root on sys.path so `seckc_mhn_api` imports work regardless of cwd.
REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

# Dead broker: connection refused is instant, no retries hang the suite.
os.environ.setdefault("HPFEEDS_HOST", "127.0.0.1")
os.environ.setdefault("HPFEEDS_PORT", "1")
os.environ.setdefault("HPFEEDS_USER", "test")
os.environ.setdefault("HPFEEDS_SECRET", "test")
os.environ.setdefault("SECRET_KEY", "test-secret-key")
# No MongoDB in CI; stats controllers handle db=None.
os.environ.setdefault("MONGODB_HOST", "127.0.0.1")
os.environ.setdefault("MONGODB_PORT", "1")

FIXTURES_DIR = Path(__file__).resolve().parent / "fixtures"


@pytest.fixture(scope="session")
def fixtures_dir():
    return FIXTURES_DIR


@pytest.fixture(scope="session")
def load_jsonl():
    """Factory fixture: load a JSONL fixture file as a list of dicts."""
    def _load(name):
        path = FIXTURES_DIR / name
        events = []
        with open(path, "r", encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    events.append(json.loads(line))
        return events
    return _load