"""
Empirical production reach analysis for the multimodal video pipeline.
Computes heavy-tail concentration (Gini), serial autocorrelation in log-views,
12-hour post-viral halo spillover regimes, and publication-ready charts.
"""

import os
import sys
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker

CSV_PATH = sys.argv[1] if len(sys.argv) > 1 else "stats_tiktok.csv"
OUT_DIR = "docs"
BREAKOUT_THRESHOLD = 100_000
HALO_WINDOW_HOURS = 12


def compute_gini(values: np.ndarray) -> float:
    """Compute the Gini coefficient for a non-negative 1D array."""
    v = np.sort(np.asarray(values, dtype=float))
    n = len(v)
    if n == 0 or v.sum() == 0:
        return 0.0
    idx = np.arange(1, n + 1)
    return float(np.sum((2 * idx - n - 1) * v) / (n * np.sum(v)))


def assign_halo_regime(df: pd.DataFrame) -> pd.Series:
    """Classify each clip into breakout outlier, 12h halo window, or organic baseline."""
    breakout_times = df.loc[df["visitas"] >= BREAKOUT_THRESHOLD, "fecha"].tolist()

    def _classify(row):
        if row["visitas"] >= BREAKOUT_THRESHOLD:
            return "breakout_outlier"
        for bt in breakout_times:
            diff_h = (row["fecha"] - bt).total_seconds() / 3600.0
            if 0 < diff_h <= HALO_WINDOW_HOURS:
                return "halo_12h_window"
        return "organic_baseline"

    return df.apply(_classify, axis=1)


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    df = pd.read_csv(CSV_PATH)
    df["fecha"] = pd.to_datetime(df["fecha"])
    df = df.sort_values("fecha").reset_index(drop=True)

    views = df["visitas"].astype(float).values
    n = len(df)
    total_views = int(views.sum())
    total_likes = int(df["likes"].sum())
    median_views = float(np.median(views))
    mean_views = float(np.mean(views))
    p90_views = float(np.percentile(views, 90))
    top3_sum = int(np.sort(views)[-3:].sum())
    top3_pct = (top3_sum / total_views) * 100 if total_views else 0.0
    gini = compute_gini(views)

    log_views = pd.Series(np.log10(np.clip(views, 1, None)))
    lag1_r = float(log_views.autocorr(lag=1))
    lag2_r = float(log_views.autocorr(lag=2))

    df["regime"] = assign_halo_regime(df)

    print("=== EMPIRICAL SUMMARY ===")
    print(f"Published clips:  {n}")
    print(f"Total views:      {total_views:,}")
    print(f"Total likes:      {total_likes:,} ({total_likes / total_views * 100:.2f}%)")
    print(f"Median / Mean:    {median_views:,.0f} / {mean_views:,.0f} ({mean_views / median_views:.1f}x)")
    print(f"90th percentile:  {p90_views:,.0f}")
    print(f"Top 3 share:      {top3_sum:,} ({top3_pct:.1f}%)")
    print(f"Gini index:       {gini:.3f}")
    print(f"Log10 autocorr:   lag-1 r={lag1_r:.3f}, lag-2 r={lag2_r:.3f}\n")
    print("=== REGIME BREAKDOWN (12H HALO) ===")
    print(df.groupby("regime")["visitas"].agg(["count", "median", "mean", "min", "max"]))

    plt.rcParams.update({
        "figure.facecolor": "#FFFFFF",
        "axes.facecolor": "#F8FAFC",
        "axes.edgecolor": "#CBD5E1",
        "axes.grid": True,
        "grid.color": "#E2E8F0",
        "grid.linestyle": "--",
        "grid.alpha": 0.8,
        "font.size": 10,
    })

    # Chart 1: Heavy-tailed distribution (log10 scale)
    fig, ax = plt.subplots(figsize=(9.5, 5.2), dpi=240)
    bins = np.linspace(2.0, np.ceil(log_views.max() * 2) / 2, 16)
    ax.hist(log_views, bins=bins, color="#334155", edgecolor="#FFFFFF", linewidth=1.1, alpha=0.92)
    ax.axvline(np.log10(median_views), color="#0284C7", linestyle="--", linewidth=2,
               label=f"Median: {median_views:,.0f} views")
    ax.axvline(np.log10(mean_views), color="#EA580C", linestyle="-", linewidth=2,
               label=f"Mean: {mean_views:,.0f} views ({mean_views / median_views:.1f}x median)")
    ax.set_xticks([2, 3, 4, 5, 6])
    ax.set_xticklabels(["100", "1k", "10k", "100k", "1M"])
    ax.set_xlabel("Views per Clip (Logarithmic Scale)", fontweight="bold", labelpad=8)
    ax.set_ylabel("Number of Published Clips", fontweight="bold", labelpad=8)
    ax.set_title(f"Empirical Reach Distribution in Production (N = {n} Clips)",
                 fontsize=13, fontweight="bold", pad=14, color="#0F172A")
    ax.text(
        0.97, 0.72,
        f"Total reach: {total_views:,} views\nTop 3 clips = {top3_pct:.1f}% of total reach\nGini = {gini:.2f} (heavy-tailed)",
        transform=ax.transAxes, ha="right", va="top",
        bbox=dict(boxstyle="round,pad=0.5", facecolor="#FFFFFF", edgecolor="#CBD5E1"),
        fontsize=9.5, color="#1E293B",
    )
    ax.legend(frameon=True, facecolor="#FFFFFF", edgecolor="#CBD5E1", loc="upper right")
    plt.tight_layout()
    plt.savefig(os.path.join(OUT_DIR, "views_distribution.png"), dpi=240)
    plt.close()

    # Chart 2: Cumulative reach & breakout outliers (clean Y-axis ticks)
    df["cum_views"] = df["visitas"].cumsum()
    fig, ax = plt.subplots(figsize=(9.5, 5.2), dpi=240)
    ax.plot(df["fecha"], df["cum_views"], color="#0F172A", linewidth=2.4, label="Cumulative views")
    ax.fill_between(df["fecha"], df["cum_views"], color="#0284C7", alpha=0.12)

    outliers = df[df["visitas"] >= BREAKOUT_THRESHOLD]
    ax.scatter(outliers["fecha"], outliers["cum_views"], color="#EA580C", s=65, zorder=5,
               label="Breakout outliers (≥100k views)")
    for _, row in outliers.iterrows():
        ax.annotate(
            f"+{row['visitas'] / 1000:.0f}k",
            (row["fecha"], row["cum_views"]),
            textcoords="offset points", xytext=(-12, 10),
            fontsize=9, fontweight="bold", color="#C2410C",
        )

    ax.set_ylim(0, 2_050_000)
    ax.set_yticks([0, 500_000, 1_000_000, 1_500_000, 2_000_000])
    ax.yaxis.set_major_formatter(
        ticker.FuncFormatter(lambda x, _: f"{x / 1e6:.1f}M" if x >= 1e6 else f"{x / 1e3:.0f}k")
    )
    ax.set_xlabel("Publication Date", fontweight="bold", labelpad=8)
    ax.set_ylabel("Cumulative Views", fontweight="bold", labelpad=8)
    ax.set_title("Cumulative Reach of the Automated Pipeline (Week 1 → Week 2+)",
                 fontsize=13, fontweight="bold", pad=14, color="#0F172A")
    fig.autofmt_xdate(rotation=25)
    ax.legend(frameon=True, facecolor="#FFFFFF", edgecolor="#CBD5E1", loc="upper left")
    plt.tight_layout()
    plt.savefig(os.path.join(OUT_DIR, "cumulative_reach.png"), dpi=240)
    plt.close()


if __name__ == "__main__":
    main()