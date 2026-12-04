"""
Team RED - VADOC procurement BI
Step 3: vendor risk tiers with k-means clustering (k = 3).
Features per vendor (20+ order lines): log10 share of spend, and problem rate
(share of order lines Canceled, Amended, or stuck in Receiving). Both standardized.
Deterministic start: points at the low, middle and high end of the summed features.
Usage:  python src/vendor_tiers.py   (run src/clean.py first)
"""
from pathlib import Path
import numpy as np, pandas as pd

ROOT = Path(__file__).resolve().parents[1]


def kmeans(Z, k=3):
    order = np.argsort(Z.sum(1), kind="stable")
    C = Z[order[np.floor(np.arange(k) * (len(Z) - 1) / (k - 1)).astype(int)]].copy()
    for _ in range(100):
        lab = ((Z[:, None, :] - C[None]) ** 2).sum(2).argmin(1)
        C2 = np.array([Z[lab == j].mean(0) for j in range(k)])
        if np.array_equal(C2, C): break
        C = C2
    return lab, C


def main():
    df = pd.read_csv(ROOT / "data/processed/order_lines_clean.csv", low_memory=False)
    total = df["Line.Total"].sum()
    st = df["Order.Status"]
    v = df.assign(c=st.eq("Canceled"), a=st.eq("Amended"), s=st.eq("Receiving")).groupby("vendor").agg(
        spend=("Line.Total", "sum"), lines=("Line.Total", "size"), canceled=("c", "mean"), amended=("a", "mean"), stuck=("s", "mean"), swam=("swam_any", "max"))
    v["share_pct"] = v["spend"] / total * 100
    v["problem_rate"] = v[["canceled", "amended", "stuck"]].sum(axis=1)
    sc = v[v["lines"] >= 20].copy()
    X = np.c_[np.log10(sc["share_pct"]), sc["problem_rate"]]
    lab, C = kmeans((X - X.mean(0)) / X.std(0))
    cent = C * X.std(0) + X.mean(0)
    hi = int(np.argmax(cent[:, 1])); rest = sorted([j for j in range(3) if j != hi], key=lambda j: -cent[j, 0])
    names = {hi: "High risk", rest[0]: "Key supplier", rest[1]: "Low risk"}
    sc["tier"] = [names[l] for l in lab]
    v["tier"] = sc["tier"].reindex(v.index).fillna("Too few orders")
    v.sort_values("spend", ascending=False).to_csv(ROOT / "outputs/vendor_risk_tiers.csv")
    print(v.groupby("tier").agg(vendors=("spend", "size"), spend_share_pct=("share_pct", "sum")).round(1))


if __name__ == "__main__":
    main()
