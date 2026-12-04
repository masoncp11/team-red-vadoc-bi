"""
Team RED - VADOC procurement BI
Step 2: standard and compliance reports from the RFP, built on the cleaned table.
  - Total spend by fiscal year + fiscal year comparison (avg spend per order line)
  - Spend by NIGP commodity category
  - % of spend to SWAM-certified suppliers by fiscal year and by agency (entity code)
Usage:  python src/reports.py   (run src/clean.py first)
"""
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"


def main():
    OUT.mkdir(exist_ok=True)
    df = pd.read_csv(ROOT / "data/processed/order_lines_clean.csv", low_memory=False)
    reg = df[~df["rollup"]]
    fy = df.groupby("fiscal_year").agg(spend=("Line.Total", "sum"), orders=("base_order", "nunique"), order_lines=("Line.Total", "size"))
    fy["avg_per_line_excl_rollup"] = reg.groupby("fiscal_year")["Line.Total"].mean().round(0)
    fy["avg_per_line_change_pct"] = (fy["avg_per_line_excl_rollup"].pct_change() * 100).round(1)
    fy.to_csv(OUT / "spend_by_fiscal_year.csv")

    cat = df.groupby("NIGP.Description")["Line.Total"].agg(["sum", "size"]).sort_values("sum", ascending=False)
    cat.columns = ["spend", "order_lines"]; cat["share_pct"] = (cat["spend"] / cat["spend"].sum() * 100).round(2)
    cat.to_csv(OUT / "spend_by_category.csv")

    known = df[df["swam_known"]]
    def swam(g): return pd.Series({"swam_spend": g.loc[g["swam_any"], "Line.Total"].sum(), "spend_with_swam_data": g["Line.Total"].sum()})
    sw = known.groupby(["Entity.Code", "fiscal_year"]).apply(swam)
    sw["swam_pct"] = (sw["swam_spend"] / sw["spend_with_swam_data"] * 100).round(1)
    cov = known.groupby(["Entity.Code", "fiscal_year"])["Line.Total"].sum() / df.groupby(["Entity.Code", "fiscal_year"])["Line.Total"].sum()
    sw["swam_data_coverage_pct"] = (cov * 100).round(1)
    sw.to_csv(OUT / "swam_compliance_by_agency_and_fiscal_year.csv")

    pd.options.display.float_format = "{:,.1f}".format
    print("Spend by fiscal year\n", fy, "\n\nSWAM compliance by agency and fiscal year\n", sw, "\n\nTop categories\n", cat.head(8))


if __name__ == "__main__":
    main()
