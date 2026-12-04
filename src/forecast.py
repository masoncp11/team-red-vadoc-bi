"""
Team RED - VADOC procurement BI
Step 4: predictive model. Four models train on Jul 2019 - Dec 2023, are tested on the
six held-out months Jan - Jun 2024 (MAPE), and the winner forecasts Jul - Dec 2024.
Uses cleaned spend without one-time rollups.
Usage:  python src/forecast.py   (run src/clean.py first)
"""
from pathlib import Path
import itertools
import numpy as np, pandas as pd

ROOT = Path(__file__).resolve().parents[1]
H = 6
GRID = np.round(np.arange(0.05, 1.0, 0.05), 2)


def holt_winters(y, a, b, g, h=0, L=12):
    y = np.asarray(y, float); lvl, tr = y[:L].mean(), (y[L:2 * L].mean() - y[:L].mean()) / L
    s, sse = list(y[:L] - lvl), 0.0
    for t in range(len(y)):
        f = lvl + tr + s[t % L]
        if t >= L: sse += (y[t] - f) ** 2
        prev = lvl; lvl = a * (y[t] - s[t % L]) + (1 - a) * (lvl + tr)
        tr = b * (lvl - prev) + (1 - b) * tr; s[t % L] = g * (y[t] - lvl) + (1 - g) * s[t % L]
    return sse, np.array([lvl + (k + 1) * tr + s[(len(y) + k) % L] for k in range(h)])


def linear(y, h):
    t = np.arange(len(y)); b, a = np.polyfit(t, y, 1); return a + b * np.arange(len(y), len(y) + h)


MODELS = {
    "Linear trend": linear,
    "12-month average": lambda y, h: np.repeat(np.mean(y[-12:]), h),
    "Holt-Winters": lambda y, h: holt_winters(y, *min(itertools.product(GRID, GRID, GRID), key=lambda p: holt_winters(y, *p)[0]), h=h)[1],
    "Same month last year": lambda y, h: np.asarray(y[-12:-12 + h], float),
}
mape = lambda a, f: float(np.mean(np.abs((a - f) / a)) * 100)


def main():
    df = pd.read_csv(ROOT / "data/processed/order_lines_clean.csv", low_memory=False)
    df = df[~df["rollup"]]
    months = pd.period_range(df["month"].min(), df["month"].max(), freq="M").astype(str)
    series = pd.DataFrame({"spend": df.groupby("month")["Line.Total"].sum(), "orders": df.groupby("month")["base_order"].nunique()}).reindex(months, fill_value=0)
    test, out = {}, pd.DataFrame(index=pd.period_range(pd.Period(months[-1]) + 1, periods=H, freq="M").astype(str))
    for col in ["spend", "orders"]:
        y = series[col].values.astype(float)
        errs = pd.Series({n: mape(y[-H:], f(y[:-H], H)) for n, f in MODELS.items()}).sort_values()
        test[col] = errs.round(1); best, e = errs.index[0], errs.iloc[0]
        fc = MODELS[best](y, H); out[col] = fc.round(0)
        if col == "spend": out["spend_low"], out["spend_high"] = (fc * (1 - e / 100)).round(0), (fc * (1 + e / 100)).round(0)
        print(f"{col}: best model = {best} ({e:.1f}% test error)")
    pd.DataFrame(test).to_csv(ROOT / "outputs/model_test_mape.csv"); out.to_csv(ROOT / "outputs/forecast_next_6_months.csv")
    print(pd.DataFrame(test), "\n", out, f"\nSix-month spend forecast: ${out['spend'].sum():,.0f} (range ${out['spend_low'].sum():,.0f} to ${out['spend_high'].sum():,.0f})")


if __name__ == "__main__":
    main()
