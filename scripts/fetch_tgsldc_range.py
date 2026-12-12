#!/usr/bin/env python3
"""Fetch TGSLDC PSP XLSX for a date range and store under data/raw/electricity/tgsldc/."""

import argparse
from pathlib import Path

from poweriq.collectors.tgsldc_collector import download_tgsldc_xlsx


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--from", dest="from_date", required=True, help="YYYY-MM-DD")
    ap.add_argument("--to", dest="to_date", required=True, help="YYYY-MM-DD")
    ap.add_argument("--out", dest="out_dir", default="data/raw/electricity/tgsldc", help="Output dir")
    args = ap.parse_args()

    meta = download_tgsldc_xlsx(args.from_date, args.to_date, Path(args.out_dir))
    print(meta)


if __name__ == "__main__":
    main()
