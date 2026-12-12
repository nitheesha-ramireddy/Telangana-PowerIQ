"""Tests for TGSLDC validation (synthetic fixtures)."""

from poweriq.validation.tgsldc_validation import validate_tgsldc_rows


def test_validate_ok_rows():
    rows = [
        {
            "observation_date": "2026-01-01",
            "energy_required_mu": 100.0,
            "energy_met_mu": 100.0,
            "energy_diff_mu": 0.0,
            "genco_thermal_mu": 50.0,
            "genco_hydel_mu": 10.0,
            "genco_total_mu": 60.0,
            "grand_total_mu": 100.0,
        },
        {
            "observation_date": "2026-01-02",
            "energy_required_mu": 101.0,
            "energy_met_mu": 101.0,
            "energy_diff_mu": 0.0,
            "genco_thermal_mu": 51.0,
            "genco_hydel_mu": 11.0,
            "genco_total_mu": 62.0,
            "grand_total_mu": 101.0,
        },
    ]
    rep = validate_tgsldc_rows(rows, requested_from="2026-01-01", requested_to="2026-01-02")
    assert rep["passed"] is True
    assert rep["row_count"] == 2
    assert rep["duplicates"] == []


def test_validate_duplicates_and_negative():
    rows = [
        {
            "observation_date": "2026-01-01",
            "energy_required_mu": -1.0,
            "energy_met_mu": 100.0,
            "energy_diff_mu": 0.0,
            "genco_thermal_mu": 50.0,
            "genco_hydel_mu": 10.0,
            "genco_total_mu": 60.0,
            "grand_total_mu": 100.0,
        },
        {
            "observation_date": "2026-01-01",
            "energy_required_mu": 100.0,
            "energy_met_mu": 100.0,
            "energy_diff_mu": 0.0,
            "genco_thermal_mu": 50.0,
            "genco_hydel_mu": 10.0,
            "genco_total_mu": 60.0,
            "grand_total_mu": 100.0,
        },
    ]
    rep = validate_tgsldc_rows(rows)
    assert rep["passed"] is False
    assert len(rep["duplicates"]) >= 1
    assert any("negative" in i for i in rep["issues"])
