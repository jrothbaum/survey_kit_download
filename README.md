# survey-kit-download

Raw-file acquisition helper for `survey-kit-data`.

This repository is intentionally narrow: it downloads unedited source files, stores
them under `data/`, and records provenance in `manifest.json`. It does not parse,
reshape, or validate dataset contents. `survey-kit-data` can later use this folder
as a raw-file mirror when an agency blocks ordinary HTTP downloads.

## Usage

Install with browser support:

```bash
pip install -e ".[browser]"
playwright install chromium
```

Fetch the HHS TANF catalog:

```bash
survey-kit-download fetch catalog/hhs_tanf.json --browser
```

Also export workbook sheets as CSV:

```bash
survey-kit-download fetch catalog/hhs_tanf.json --browser --csv
```

Verify files against the manifest:

```bash
survey-kit-download verify
```

The manifest maps official `source_url` values to local raw files and includes
download timestamp, method, byte size, SHA-256 hash, response headers where
available, and any generated CSV sheet paths.
