from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_manifest(root: Path) -> dict[str, Any]:
    path = root / "manifest.json"
    if not path.exists():
        return {"files": {}}
    with path.open() as f:
        return json.load(f)


def save_manifest(root: Path, manifest: dict[str, Any]) -> None:
    path = root / "manifest.json"
    path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")


def update_manifest(
    root: Path,
    rel_path: Path,
    source_url: str,
    method: str,
    response_headers: dict[str, str] | None = None,
    csv_paths: list[Path] | None = None,
    text_paths: list[Path] | None = None,
) -> dict[str, Any]:
    abs_path = root / rel_path
    entry = {
        "source_url": source_url,
        "path": rel_path.as_posix(),
        "downloaded_at": utc_now(),
        "method": method,
        "bytes": abs_path.stat().st_size,
        "sha256": sha256_file(abs_path),
        "headers": response_headers or {},
        "csv_paths": [path.as_posix() for path in (csv_paths or [])],
        "text_paths": [path.as_posix() for path in (text_paths or [])],
    }

    manifest = load_manifest(root)
    manifest.setdefault("files", {})[rel_path.as_posix()] = entry
    save_manifest(root, manifest)
    return entry


def entries_by_source_url(root: Path) -> dict[str, dict[str, Any]]:
    manifest = load_manifest(root)
    return {
        entry["source_url"]: entry
        for entry in manifest.get("files", {}).values()
        if "source_url" in entry
    }
