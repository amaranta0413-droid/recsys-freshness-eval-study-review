#!/usr/bin/env python3
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd


REPO_ROOT = Path(__file__).resolve().parent.parent
TABLE_ROOT = REPO_ROOT / "tables"
INPUT_PATH = TABLE_ROOT / "table_steam_main_comparison.csv"
OUTPUT_PATH = TABLE_ROOT / "fig_steam_main_results.png"


METHOD_ORDER = ["base", "heuristic", "literature", "xgb", "monotonic", "contextual"]
METHOD_LABELS = {
    "base": "base",
    "heuristic": "heur.",
    "literature": "ref.",
    "xgb": "xgb",
    "monotonic": "mono.",
    "contextual": "ctx.",
}
METHOD_COLORS = {
    "base": "#8a8a8a",
    "heuristic": "#c7c7c7",
    "literature": "#d07a53",
    "xgb": "#9467bd",
    "monotonic": "#2f5b8f",
    "contextual": "#3f7748",
}


def load_plot_frame() -> pd.DataFrame:
    df = pd.read_csv(INPUT_PATH)

    selected_rows = {
        "base": df[df["policy_name"] == "base"].iloc[0],
        "heuristic": df[df["policy_name"] == "ageq_sqrt_local_l0p30"].iloc[0],
        "literature": df[df["policy_name"] == "tfrom_age_uniform"].iloc[0],
        "xgb": df[df["policy_name"] == "xgbrank_rankndcg"].iloc[0],
        "monotonic": df[df["policy_name"] == "learnable_global_selected"].iloc[0],
        "contextual": df[df["policy_name"] == "contextual_hybrid_mlp_f0p05_h32"].iloc[0],
    }

    plot_df = pd.DataFrame(
        [
            {
                "method": key,
                "ndcg@20": float(row["ndcg@20_mean"]),
                "recall@20": float(row["recall@20_mean"]),
                "fresh_target_recall@20": float(row["new_item_recall@20_mean"]),
            }
            for key, row in selected_rows.items()
        ]
    )
    plot_df["method"] = pd.Categorical(
        plot_df["method"], categories=METHOD_ORDER, ordered=True
    )
    return plot_df.sort_values("method").reset_index(drop=True)
def make_figure() -> Path:
    plot_df = load_plot_frame()

    metrics = [
        ("ndcg@20", "NDCG@20"),
        ("recall@20", "Recall@20"),
        ("fresh_target_recall@20", "Fresh-target Recall@20"),
    ]

    fig, axes = plt.subplots(1, 3, figsize=(12.0, 4.4))
    x = range(len(METHOD_ORDER))
    colors = [METHOD_COLORS[m] for m in METHOD_ORDER]

    for ax, (metric_key, title) in zip(axes, metrics):
        values = plot_df[metric_key].tolist()
        bars = ax.bar(x, values, color=colors, width=0.68, edgecolor="white", linewidth=0.6)

        for bar, value in zip(bars, values):
            ax.text(
                bar.get_x() + bar.get_width() / 2,
                value + (0.008 if metric_key == "ndcg@20" else 0.012),
                f"{value:.3f}",
                ha="center",
                va="bottom",
                fontsize=10,
                color="#333333",
            )

        ax.set_title(title, fontsize=15, pad=9)
        ax.set_xticks(list(x))
        ax.set_xticklabels([METHOD_LABELS[m] for m in METHOD_ORDER], fontsize=11)
        ax.grid(axis="y", alpha=0.22)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.tick_params(axis="y", labelsize=11)

        ax.set_ylim(0.0, 0.60 if metric_key == "ndcg@20" else 1.02)

    fig.tight_layout(w_pad=2.0)
    fig.savefig(OUTPUT_PATH, dpi=220, bbox_inches="tight")
    plt.close(fig)
    return OUTPUT_PATH


if __name__ == "__main__":
    path = make_figure()
    print(path)
