"""Read-only service for district electrical-connection profile (2023-24)."""

from __future__ import annotations

import json
from copy import deepcopy
from pathlib import Path
from typing import Any

_SUPPORTED_REPORTING_YEARS = {"2023-24"}
_DEFAULT_REPORTING_YEAR = "2023-24"
_DATA_FILE = Path(__file__).resolve().parents[2] / "data" / "district_connection_profile_2023_24.json"


def _load_data() -> dict[str, Any]:
    if not _DATA_FILE.exists():
        raise FileNotFoundError(f"District profile data artifact not found: {_DATA_FILE.name}")
    with _DATA_FILE.open("r", encoding="utf-8") as f:
        data = json.load(f)
    _validate_data(data)
    return data


def _validate_data(data: dict[str, Any]) -> None:
    if not isinstance(data, dict):
        raise RuntimeError("District profile data artifact is invalid")
    rows = data.get("rows")
    if not isinstance(rows, list) or len(rows) != 32:
        raise RuntimeError("District profile data artifact must contain exactly 32 source rows")
    seen: set[str] = set()
    merged_count = 0
    for row in rows:
        if not isinstance(row, dict):
            raise RuntimeError("District profile data artifact contains an invalid row")
        name = row.get("source_district_name")
        if not isinstance(name, str) or not name.strip():
            raise RuntimeError("District profile row missing source_district_name")
        key = name.strip().lower()
        if key in seen:
            raise RuntimeError(f"Duplicate district profile row: {name}")
        seen.add(key)
        if key == "mulugu":
            raise RuntimeError("District profile data must not contain a separate Mulugu row")
        for field in ("domestic_pct", "agricultural_pct", "industrial_other_pct"):
            val = row.get(field)
            if not isinstance(val, (int, float)) or isinstance(val, bool):
                raise RuntimeError(f"District profile row {name} has invalid {field}")
            if val < 0 or val > 100:
                raise RuntimeError(f"District profile row {name} has out-of-range {field}")
        row_sum = row.get("row_sum_pct")
        if not isinstance(row_sum, (int, float)) or isinstance(row_sum, bool):
            raise RuntimeError(f"District profile row {name} has invalid row_sum_pct")
        if row_sum < 99.0 or row_sum > 101.0:
            raise RuntimeError(f"District profile row {name} has out-of-range row_sum_pct")
        if row.get("is_merged_source_row") is True:
            merged_count += 1
            merged = row.get("merged_districts")
            if not isinstance(merged, list) or not merged:
                raise RuntimeError(f"Merged district profile row {name} missing merged_districts")
    if merged_count != 1:
        raise RuntimeError("District profile data artifact must contain exactly 1 merged source row")
    if data.get("reporting_year") != "2023-24":
        raise RuntimeError("District profile data artifact reporting_year must be 2023-24")


class DistrictProfileService:
    def __init__(self, data_file: Path | None = None) -> None:
        self._data_file = data_file or _DATA_FILE
        self._cache: dict[str, Any] | None = None

    def _get_data(self) -> dict[str, Any]:
        if self._cache is None:
            if self._data_file != _DATA_FILE:
                # test/override path: load & validate directly
                if not self._data_file.exists():
                    raise FileNotFoundError(f"District profile data artifact not found: {self._data_file.name}")
                with self._data_file.open("r", encoding="utf-8") as f:
                    data = json.load(f)
                _validate_data(data)
                self._cache = data
            else:
                self._cache = _load_data()
        return deepcopy(self._cache)

    def get_connection_profile(self, reporting_year: str | None = None) -> dict[str, Any]:
        year = reporting_year or _DEFAULT_REPORTING_YEAR
        if year not in _SUPPORTED_REPORTING_YEARS:
            if year == "2021-22":
                raise ValueError(
                    "reporting_year '2021-22' is not available: dataset requires manual visual review (NEEDS_MANUAL_REVIEW)."
                )
            supported = ", ".join(sorted(_SUPPORTED_REPORTING_YEARS))
            raise ValueError(f"Unsupported reporting_year '{year}'. Supported reporting_year: {supported}.")
        return self._get_data()
