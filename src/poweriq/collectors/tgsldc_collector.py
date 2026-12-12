"""TGSLDC Power Supply Position downloader (public endpoint).

Downloads XLSX for a given date range. Raw files should be stored immutably under data/raw/electricity/tgsldc/.
"""

from __future__ import annotations

import hashlib
from datetime import datetime, timezone
from pathlib import Path

import requests


DEFAULT_URL = "https://tgsldc.in/power-supply-position/download"


def download_tgsldc_xlsx(
    from_date: str,
    to_date: str,
    out_dir: str | Path,
    timeout_s: int = 60,
    base_url: str = DEFAULT_URL,
) -> dict:
    """Download XLSX for range [from_date, to_date] (YYYY-MM-DD). Returns metadata dict."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    params = {"from": from_date, "to": to_date}
    resp = requests.get(base_url, params=params, timeout=timeout_s, headers={"User-Agent": "Telangana-PowerIQ-Research/0.1"})
    resp.raise_for_status()

    content_type = resp.headers.get("Content-Type", "")
    if "spreadsheetml" not in content_type and not resp.content.startswith(b"PK"):
        # xlsx is zip-based (PK), but be lenient; still warn via return
        pass

    fetched_at = datetime.now(timezone.utc).isoformat()
    safe_name = f"tgsldc_psp_{from_date}_to_{to_date}_{fetched_at.replace(':', '-')}.xlsx"
    out_path = out_dir / safe_name
    out_path.write_bytes(resp.content)

    sha256 = hashlib.sha256(resp.content).hexdigest()
    return {
        "path": str(out_path),
        "from": from_date,
        "to": to_date,
        "fetched_at_utc": fetched_at,
        "sha256": sha256,
        "content_type": content_type,
        "bytes": len(resp.content),
    }
