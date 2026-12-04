"""
Team RED - VADOC procurement BI
Step 1: load both eVA files, run the validation checklist, and write the cleaned order-line table.

Cleaning rules (from our validation checklist):
  1. Ordered dates come in two formats (MM/DD/YYYY and YYYY-MM-DD). Both are parsed.
  2. Amended orders are saved again as -V2, -V3 ... and every line is restated.
     Only the latest version of each order line is kept (matched across both files).
  3. Any remaining single line of $1M or more is flagged as a one-time rollup
     (kept in spend reports, left out of the forecast).
  4. Vendor name spellings are merged (case and punctuation).
Fiscal years follow Virginia: July 1 to June 30 (FY2024 = Jul 2023 - Jun 2024).

Usage:  python src/clean.py
"""
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = [ROOT / "data/raw/PrisonSampled2024.csv", ROOT / "data/raw/PrisonSampled2025.csv"]
OUT = ROOT / "data/processed"
ROLLUP = 1_000_000
SWAM = ["SWAM.Minority", "SWAM.Woman", "SWAM.Small", "SWAM.Micro.Business"]


def load() -> pd.DataFrame:
    df = pd.concat([pd.read_csv(p, low_memory=False).assign(source_file=p.name) for p in RAW], ignore_index=True)
    df["ordered_date"] = pd.to_datetime(df["Ordered.Date"], format="mixed", errors="coerce")
    df["month"] = df["ordered_date"].dt.to_period("M").astype(str)
    df["fiscal_year"] = df["ordered_date"].dt.year + (df["ordered_date"].dt.month >= 7).astype(int)
    df["base_order"] = df["Order.."].str.replace(r"-V\d+$", "", regex=True)
    df["version"] = df["Order.."].str.extract(r"-V(\d+)$")[0].fillna(1).astype(int)
    latest = df.groupby(["base_order", "Order.Line.Number"])["version"].transform("max")
    df["superseded"] = df["version"] < latest
    df["rollup"] = (df["Line.Total"] >= ROLLUP) & ~df["superseded"]
    df["vendor"] = (df["Vendor.Name"].fillna("").str.upper()
                    .str.replace(r"[^A-Z0-9 ]", "", regex=True).str.replace(r"\s+", " ", regex=True).str.strip())
    df["swam_known"] = df[SWAM].notna().any(axis=1)
    df["swam_any"] = (df[SWAM].fillna(0) >= 1).any(axis=1)
    return df


def checklist(df: pd.DataFrame) -> pd.DataFrame:
    def per_file(g):
        d = g["Ordered.Date"].astype(str)
        return pd.Series({
            "rows": len(g),
            "ordered_date_usable_pct": round(g["ordered_date"].notna().mean() * 100, 1),
            "dates_mm_dd_yyyy": int(d.str.match(r"^\d{1,2}/\d{1,2}/\d{4}").sum()),
            "dates_yyyy_mm_dd": int(d.str.match(r"^\d{4}-\d{2}-\d{2}").sum()),
            "superseded_lines": int(g["superseded"].sum()),
            "superseded_spend": round(g.loc[g["superseded"], "Line.Total"].sum(), 2),
            "lines_over_1M": int((g["Line.Total"] >= ROLLUP).sum()),
            "requisition_date_pct": round(g["Requisition.Submitted.Date"].notna().mean() * 100, 1),
            "swam_filled_pct": round(g["swam_known"].mean() * 100, 1),
        })
    return df.groupby("source_file").apply(per_file).T


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    df = load()
    report = checklist(df)
    report.to_csv(OUT / "validation_checklist.csv")
    df[~df["superseded"]].to_csv(OUT / "order_lines_clean.csv", index=False)
    print(f"Rows loaded: {len(df):,}  ({df['month'].min()} to {df['month'].max()})\n")
    print(report.to_string(), "\n")
    print(f"Recorded spend:          ${df['Line.Total'].sum():>14,.0f}")
    print(f"- older amended copies:  ${df.loc[df.superseded, 'Line.Total'].sum():>14,.0f}  ({df.superseded.sum():,} lines)")
    print(f"= clean spend:           ${df.loc[~df.superseded, 'Line.Total'].sum():>14,.0f}")
    print(f"  one-time rollups:      ${df.loc[df.rollup, 'Line.Total'].sum():>14,.0f}  (kept in reports, left out of forecast)")
    print(f"Vendor spellings {df['Vendor.Name'].nunique():,} -> merged vendors {df.loc[~df.superseded, 'vendor'].nunique():,}")


if __name__ == "__main__":
    main()
