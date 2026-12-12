"""Tests for TGSLDC parser (uses local fixture if present)."""

from pathlib import Path

import pytest

from poweriq.parsers.tgsldc_parser import parse_tgsldc_xlsx


def test_parse_tgsldc_sample_if_exists():
    # Look for a sample file in common test fixture locations
    candidates = [
        Path("tests/fixtures/tgsldc_sample.xlsx"),
        Path("/tmp/tg_sldc_tests/2026_12.xlsx"),
    ]
    sample = None
    for c in candidates:
        if c.exists():
            sample = c
            break
    if sample is None:
        pytest.skip("No TGSLDC sample XLSX fixture found for test")

    result = parse_tgsldc_xlsx(sample)
    assert result.rows, "Expected at least one parsed row"
    first = result.rows[0]
    assert "observation_date" in first
    assert "energy_met_mu" in first
    assert first["energy_met_mu"] is None or isinstance(first["energy_met_mu"], float)
