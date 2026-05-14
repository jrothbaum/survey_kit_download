from __future__ import annotations

import io
import re
import subprocess
from pathlib import Path

import polars as pl


def slug(text: str) -> str:
    text = re.sub(r"[^a-zA-Z0-9]+", "_", text.strip().lower())
    return re.sub(r"_+", "_", text).strip("_") or "sheet"


def csv_dir_for_raw_path(raw_path: Path) -> Path:
    return Path("csv") / raw_path.parent.relative_to("data") / raw_path.stem


def text_dir_for_raw_path(raw_path: Path) -> Path:
    return Path("text") / raw_path.parent.relative_to("data")


def pdf_to_text(root: Path, raw_rel_path: Path) -> list[Path]:
    raw_path = root / raw_rel_path
    out_rel = text_dir_for_raw_path(raw_rel_path) / f"{raw_path.stem}.txt"
    out_path = root / out_rel
    out_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        subprocess.run(
            ["pdftotext", "-layout", raw_path.as_posix(), out_path.as_posix()],
            check=True,
            capture_output=True,
            text=True,
        )
    except FileNotFoundError as exc:
        raise RuntimeError("pdftotext is required to extract PDF text.") from exc
    except subprocess.CalledProcessError as exc:
        raise RuntimeError(f"pdftotext failed for {raw_rel_path}: {exc.stderr}") from exc
    return [out_rel]


def workbook_to_csvs(root: Path, raw_rel_path: Path) -> list[Path]:
    raw_path = root / raw_rel_path
    source = raw_path
    if raw_path.suffix.lower() == ".xls" and raw_path.read_bytes().startswith(b"PK"):
        source = io.BytesIO(raw_path.read_bytes())
    sheets = pl.read_excel(source, sheet_id=0, has_header=False, raise_if_empty=False)
    if isinstance(sheets, pl.DataFrame):
        sheets = {"sheet1": sheets}

    out_dir = root / csv_dir_for_raw_path(raw_rel_path)
    out_dir.mkdir(parents=True, exist_ok=True)
    out_paths: list[Path] = []
    for sheet_name, df in sheets.items():
        out_rel = csv_dir_for_raw_path(raw_rel_path) / f"{slug(str(sheet_name))}.csv"
        df.write_csv(root / out_rel)
        out_paths.append(out_rel)
    return out_paths
