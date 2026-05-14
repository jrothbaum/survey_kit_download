from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .catalog import load_catalog
from .download import DownloadError, WAFChallengeError, fetch_record
from .manifest import load_manifest, sha256_file


def _fetch(args: argparse.Namespace) -> int:
    root = Path(args.root).resolve()
    catalog = load_catalog(Path(args.catalog))
    wanted = set(args.id or [])
    if wanted:
        catalog = [record for record in catalog if record.get("id") in wanted]
    if not catalog:
        print("No catalog records selected.", file=sys.stderr)
        return 1

    failed = 0
    for record in catalog:
        try:
            entry = fetch_record(
                root=root,
                record=record,
                use_browser=args.browser,
                profile_dir=Path(args.profile_dir).expanduser() if args.profile_dir else None,
                force=args.force,
                write_csv=args.csv,
                write_text=args.text,
            )
            print(f"ok {entry['path']} {entry['method']} {entry['sha256']}")
            for csv_path in entry.get("csv_paths", []):
                print(f"csv {csv_path}")
            for text_path in entry.get("text_paths", []):
                print(f"text {text_path}")
        except WAFChallengeError as exc:
            failed += 1
            print(f"waf {record['source_url']} ({exc})", file=sys.stderr)
        except DownloadError as exc:
            failed += 1
            print(f"error {record['source_url']} ({exc})", file=sys.stderr)
    return 1 if failed else 0


def _verify(args: argparse.Namespace) -> int:
    root = Path(args.root).resolve()
    manifest = load_manifest(root)
    failed = 0
    for rel, entry in sorted(manifest.get("files", {}).items()):
        path = root / rel
        if not path.exists():
            failed += 1
            print(f"missing {rel}", file=sys.stderr)
            continue
        actual = sha256_file(path)
        if actual != entry.get("sha256"):
            failed += 1
            print(f"hash-mismatch {rel}", file=sys.stderr)
            continue
        print(f"ok {rel}")
    return 1 if failed else 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="survey-kit-download")
    parser.add_argument("--root", default=".", help="Raw data repository root")
    sub = parser.add_subparsers(dest="command", required=True)

    fetch = sub.add_parser("fetch", help="Fetch catalog records")
    fetch.add_argument("catalog", help="Path to catalog JSON")
    fetch.add_argument("--id", action="append", help="Only fetch a specific catalog id; may repeat")
    fetch.add_argument("--browser", action="store_true", help="Use Playwright when ordinary HTTP is blocked")
    fetch.add_argument("--profile-dir", help="Persistent browser profile directory")
    fetch.add_argument("--force", action="store_true", help="Download even if the file already exists")
    fetch.add_argument("--csv", action="store_true", help="Also export workbook sheets to CSV")
    fetch.add_argument("--text", action="store_true", help="Also extract PDF text with pdftotext")
    fetch.set_defaults(func=_fetch)

    verify = sub.add_parser("verify", help="Verify files recorded in manifest.json")
    verify.set_defaults(func=_verify)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
