from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def load_catalog(path: Path) -> list[dict[str, Any]]:
    with path.open() as f:
        data = json.load(f)
    if isinstance(data, dict):
        records = data.get("files", [])
    else:
        records = data
    if not isinstance(records, list):
        raise ValueError(f"Catalog must contain a list of files: {path}")
    for record in records:
        if "source_url" not in record or "path" not in record:
            raise ValueError(f"Catalog record must include source_url and path: {record}")
    return records
