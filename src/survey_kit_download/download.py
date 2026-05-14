from __future__ import annotations

from pathlib import Path
from typing import Any

import requests

from .extract import pdf_to_text, workbook_to_csvs
from .manifest import update_manifest

HEADERS = {
    "User-Agent": "Mozilla/5.0",
    "Accept": "text/html,application/xhtml+xml,application/vnd.ms-excel,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet,*/*",
    "Accept-Language": "en-US,en;q=0.9",
}


class DownloadError(RuntimeError):
    pass


class WAFChallengeError(DownloadError):
    pass


def download_with_requests(source_url: str) -> tuple[bytes, dict[str, str]]:
    response = requests.get(source_url, headers=HEADERS, timeout=180, allow_redirects=True)
    headers = dict(response.headers)
    if headers.get("x-amzn-waf-action") == "challenge":
        raise WAFChallengeError(f"AWS WAF challenge for {source_url}")
    response.raise_for_status()
    content_type = headers.get("content-type", "").lower()
    if content_type.startswith("text/html"):
        raise DownloadError(f"Expected a source file but received HTML from {source_url}")
    return response.content, headers


def download_with_browser(source_url: str, dest_path: Path, profile_dir: Path | None = None) -> None:
    try:
        from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
        from playwright.sync_api import sync_playwright
    except ImportError as exc:
        raise DownloadError("Install browser support with `pip install -e '.[browser]'`.") from exc

    dest_path.parent.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        if profile_dir is None:
            browser = p.chromium.launch(headless=False)
            context = browser.new_context(accept_downloads=True)
            close_browser = browser.close
        else:
            profile_dir.mkdir(parents=True, exist_ok=True)
            context = p.chromium.launch_persistent_context(
                profile_dir.as_posix(),
                headless=False,
                accept_downloads=True,
            )
            close_browser = context.close

        page = context.new_page()
        try:
            with page.expect_download(timeout=120_000) as download_info:
                try:
                    page.goto(source_url, wait_until="domcontentloaded", timeout=120_000)
                except Exception as exc:
                    if "Download is starting" not in str(exc):
                        raise
            download = download_info.value
            download.save_as(dest_path.as_posix())
        except PlaywrightTimeoutError as exc:
            raise DownloadError(f"Browser did not receive a download for {source_url}") from exc
        finally:
            close_browser()


def fetch_record(
    root: Path,
    record: dict[str, Any],
    use_browser: bool = False,
    profile_dir: Path | None = None,
    force: bool = False,
    write_csv: bool = False,
    write_text: bool = False,
) -> dict[str, Any]:
    source_url = str(record["source_url"])
    rel_path = Path(str(record["path"]))
    dest_path = root / rel_path

    if dest_path.exists() and not force:
        csv_paths = workbook_to_csvs(root, rel_path) if write_csv else None
        text_paths = pdf_to_text(root, rel_path) if write_text and rel_path.suffix.lower() == ".pdf" else None
        return update_manifest(root, rel_path, source_url, method="existing", csv_paths=csv_paths, text_paths=text_paths)

    dest_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        content, headers = download_with_requests(source_url)
        dest_path.write_bytes(content)
        csv_paths = workbook_to_csvs(root, rel_path) if write_csv else None
        text_paths = pdf_to_text(root, rel_path) if write_text and rel_path.suffix.lower() == ".pdf" else None
        return update_manifest(
            root,
            rel_path,
            source_url,
            method="requests",
            response_headers=headers,
            csv_paths=csv_paths,
            text_paths=text_paths,
        )
    except WAFChallengeError:
        if not use_browser:
            raise

    download_with_browser(source_url, dest_path, profile_dir=profile_dir)
    csv_paths = workbook_to_csvs(root, rel_path) if write_csv else None
    text_paths = pdf_to_text(root, rel_path) if write_text and rel_path.suffix.lower() == ".pdf" else None
    return update_manifest(root, rel_path, source_url, method="playwright", csv_paths=csv_paths, text_paths=text_paths)
