"""Static charts for the README, generated from the warehouse marts."""
from pathlib import Path

import duckdb
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
FIGS = ROOT / "reports" / "figures"


def main(db: Path = ROOT / "warehouse" / "retail.duckdb"):
    FIGS.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(db), read_only=True)

    kpi = con.execute("SELECT year_month, revenue, active_customers FROM marts.mart_monthly_kpis").df()
    kpi = kpi[kpi["year_month"] < "2011-12"]          # December 2011 is only 9 days
    fig, ax1 = plt.subplots(figsize=(9, 4))
    ax1.bar(kpi["year_month"], kpi["revenue"] / 1000, color="#2a6f97")
    ax1.set_ylabel("Revenue (k£)")
    ax2 = ax1.twinx()
    ax2.plot(kpi["year_month"], kpi["active_customers"], "o-", color="#e07a1f")
    ax2.set_ylabel("Active customers", color="#e07a1f")
    ax1.set_title("Monthly revenue and active customers (Dec 2010 – Nov 2011)")
    ax1.tick_params(axis="x", rotation=45)
    plt.tight_layout(); plt.savefig(FIGS / "monthly_revenue.png", dpi=150); plt.close()

    rfm = con.execute("""SELECT segment, count(*) AS customers, sum(monetary) AS revenue
                         FROM marts.mart_rfm GROUP BY segment ORDER BY revenue""").df()
    fig, axes = plt.subplots(1, 2, figsize=(10, 4), sharey=True)
    axes[0].barh(rfm["segment"], 100 * rfm["customers"] / rfm["customers"].sum(), color="#a9c5d9")
    axes[0].set_title("Share of customers (%)")
    axes[1].barh(rfm["segment"], 100 * rfm["revenue"] / rfm["revenue"].sum(), color="#2a6f97")
    axes[1].set_title("Share of revenue (%)")
    fig.suptitle("RFM segments: Champions are 26% of customers but 66% of revenue")
    plt.tight_layout(); plt.savefig(FIGS / "rfm_segments.png", dpi=150); plt.close()

    coh = con.execute("SELECT cohort_month, month_number, retention_rate FROM marts.mart_cohort_retention").df()
    piv = coh.pivot(index="cohort_month", columns="month_number", values="retention_rate")
    fig, ax = plt.subplots(figsize=(10, 5.5))
    im = ax.imshow(piv.values, cmap="Blues", vmin=0, vmax=0.6, aspect="auto")
    for (i, j), v in np.ndenumerate(piv.values):
        if not np.isnan(v):
            ax.text(j, i, f"{v:.0%}", ha="center", va="center", fontsize=7,
                    color="white" if v > 0.45 else "black")
    ax.set_xticks(range(piv.shape[1]), piv.columns)
    ax.set_yticks(range(piv.shape[0]), piv.index)
    ax.set_xlabel("Months since first purchase"); ax.set_ylabel("Cohort (first purchase month)")
    ax.set_title("Customer retention by monthly cohort")
    fig.colorbar(im, ax=ax, label="Retention rate")
    plt.tight_layout(); plt.savefig(FIGS / "cohort_retention.png", dpi=150); plt.close()
    print(f"Figures written to {FIGS}")


if __name__ == "__main__":
    main()
