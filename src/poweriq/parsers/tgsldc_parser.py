"""Parse TGSLDC Power Supply Position XLSX exports (observed layout).

This parser targets the observed workbook structure (header rows 1-2, data from row 3).
If the layout changes, parsing should fail loudly.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path
from typing import Any

from openpyxl import load_workbook


@dataclass
class TGSLDCParseResult:
    rows: list[dict[str, Any]]
    sheet_name: str
    source_file: str


def parse_tgsldc_xlsx(path: str | Path) -> TGSLDCParseResult:
    """Parse a TGSLDC PSP XLSX file into normalized row dicts (daily, state-level)."""
    p = Path(path)
    wb = load_workbook(p, data_only=True)
    if not wb.sheetnames:
        raise ValueError(f"No sheets found in {p}")
    sheet_name = wb.sheetnames[0]
    ws = wb[sheet_name]

    rows: list[dict[str, Any]] = []
    # Data starts at row 3 based on observed files
    for r in range(3, ws.max_row + 1):
        sl = ws.cell(r, 1).value
        d = ws.cell(r, 2).value
        if d is None or (isinstance(d, str) and not d.strip()):
            continue
        # Parse date
        if isinstance(d, datetime):
            obs_date = d.date()
        elif isinstance(d, date):
            obs_date = d
        else:
            # try dd-mm-yyyy
            obs_date = datetime.strptime(str(d).strip(), "%d-%m-%Y").date()

        def num(c: int) -> float | None:
            v = ws.cell(r, c).value
            if v is None or v == "":
                return None
            try:
                return float(v)
            except (TypeError, ValueError):
                return None

        row = {
            "observation_date": obs_date.isoformat(),
            "energy_required_mu": num(3),
            "energy_met_mu": num(4),
            "energy_diff_mu": num(5),
            "genco_thermal_mu": num(6),
            "genco_hydel_mu": num(7),
            "genco_total_mu": num(8),
            "src_singareni_mu": num(9),
            "src_cgs_purchased_mu": num(10),
            "src_ipps_gas_mu": num(11),
            "src_nces_others_mu": num(12),
            "src_tg_share_apists_mu": num(13),
            "grand_total_mu": num(14),
            "reversible_pump_consumption_mu": num(15),
            "demand_unrestricted_peak_mw": num(16),
            "demand_deficit_surplus_mw": num(17),
        }
        rows.append(row)

    return TGSLDCParseResult(rows=rows, sheet_name=sheet_name, source_file=str(p))
