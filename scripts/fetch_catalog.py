"""Download the live model catalogue for scripts/supported_models.py.

Reads the public API v2 catalogue as a customer sees it, with any valid workspace API key:

    OMNIA_API_KEY=... python3 scripts/fetch_catalog.py catalog.json

Writes {"fetched_at", "providers", "models": {"stt"|"llm"|"tts": {...}}}.
"""

import json
import os
import sys
import urllib.parse
import urllib.request
from datetime import datetime, timezone

BASE = os.environ.get("OMNIA_API_BASE", "https://api.omnia-voice.com").rstrip("/")


def get(path: str, **query: str) -> object:
    url = f"{BASE}/api/v2/catalog/{path}"
    if query:
        url += "?" + urllib.parse.urlencode(query)
    request = urllib.request.Request(
        url,
        headers={"X-API-Key": os.environ["OMNIA_API_KEY"], "Accept": "application/json", "User-Agent": "docs-catalog-sync"},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


def main() -> None:
    out = {
        "fetched_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "providers": get("providers"),
        "models": {kind: get("providers/omnia/models", kind=kind) for kind in ("stt", "llm", "tts")},
    }
    for kind, listing in out["models"].items():
        if not listing.get("models"):
            sys.exit(f"no {kind} models in the catalogue: refusing to write an empty page")
    with open(sys.argv[1], "w") as f:
        json.dump(out, f, indent=2)


if __name__ == "__main__":
    main()
