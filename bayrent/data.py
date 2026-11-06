"""Load the authored rental sample corpus from JSON."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

CORPUS_PATH = Path(__file__).resolve().parents[1] / "data" / "listings.json"


def load_listings() -> list[dict[str, Any]]:
    """Read listing records from the project corpus file."""
    with CORPUS_PATH.open(encoding="utf-8") as corpus_file:
        listings = json.load(corpus_file)
    if not isinstance(listings, list):
        raise ValueError(f"Expected a JSON array in {CORPUS_PATH}")
    return listings


LISTINGS = load_listings()
