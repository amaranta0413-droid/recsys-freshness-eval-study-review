#!/usr/bin/env python3
import json
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

from plot_steam_main_figure import make_figure
from result_paths import (
    ADRESSA_LEARNABLE_PAIRWISE_SUMMARY,
    FRESHNESS_SCREENING_SUMMARY,
    NEWS_EXTENSION_SCREENING_SUMMARY,
    REPO_ROOT,
    STEAM_MAIN_TABLE,
    STEAM_PER_SETTING_SUMMARY,
    STEAM_SIGNIFICANCE,
    STEAM_XGB_TEST_AGGREGATED,
    TABLE_ROOT,
    TEMPORAL_SCREENING_SUMMARY,
)


def ensure_dir(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)


def export_dataset_screening() -> Path:
    fresh = pd.read_csv(FRESHNESS_SCREENING_SUMMARY)
    temporal = pd.read_csv(TEMPORAL_SCREENING_SUMMARY)
    news_ext = pd.read_csv(NEWS_EXTENSION_SCREENING_SUMMARY)

    fresh = fresh[
        [
            "dataset_key",
            "test_fresh_target_rate_1m",
            "test_fresh_target_rate_3m",
            "test_eval_rows",
        ]
    ].copy()
    fresh["source_track"] = "amazon_and_existing"
    fresh["test_relaxed_unseen_target_rate"] = pd.NA
    fresh["keep_for_short_paper"] = False

    temporal = temporal[
        [
            "dataset_key",
            "test_fresh_target_rate_1m",
            "test_fresh_target_rate_3m",
            "test_eval_rows",
            "test_relaxed_unseen_target_rate",
        ]
    ].copy()
    temporal["source_track"] = "external_temporal"
    temporal["keep_for_short_paper"] = temporal["dataset_key"].isin(
        ["steam_temporal", "adressa_temporal"]
    )

    news_ext = news_ext[
        [
            "dataset_key",
            "test_fresh_target_rate_1m",
            "test_fresh_target_rate_3m",
            "test_eval_rows",
            "test_relaxed_unseen_target_rate",
        ]
    ].copy()
    news_ext["source_track"] = "news_extension"
    news_ext["keep_for_short_paper"] = news_ext["dataset_key"].isin(
        ["globo_temporal", "ebnerd_large_temporal"]
    )

    out = pd.concat([fresh, temporal, news_ext], ignore_index=True, sort=False)
    out = out.sort_values(
        ["keep_for_short_paper", "test_fresh_target_rate_1m", "test_eval_rows"],
        ascending=[False, False, False],
    ).reset_index(drop=True)

    path = TABLE_ROOT / "table_dataset_screening.csv"
    out.to_csv(path, index=False)
    return path


def export_steam_comparison() -> Path:
    df = pd.read_csv(STEAM_MAIN_TABLE)
    xgb = pd.read_csv(STEAM_XGB_TEST_AGGREGATED)
    df = df[df["setting_name"] == "steam_temporal__mf"].copy()

    selected = [
        ("base", df[df["policy_name"] == "base"].iloc[0]),
        ("ageq_sqrt_local_l0p30", df[df["policy_name"] == "ageq_sqrt_local_l0p30"].iloc[0]),
        ("tfrom_age_uniform", df[df["policy_name"] == "tfrom_age_uniform"].iloc[0]),
        ("xgbrank_rankndcg", xgb.iloc[0]),
        ("learnable_global_selected", df[df["policy_name"] == "learnable_global_selected"].iloc[0]),
        ("contextual_hybrid_mlp_f0p05_h32", df[df["policy_name"] == "contextual_hybrid_mlp_f0p05_h32"].iloc[0]),
    ]

    rows = []
    for policy_name, row in selected:
        rows.append(
            {
                "policy_name": policy_name,
                "family": row["family"],
                "group": row["group"],
                "ndcg@20_mean": float(row["ndcg@20_mean"]),
                "recall@20_mean": float(row["recall@20_mean"]),
                "new_item_recall@20_mean": float(row["new_item_recall@20_mean"]),
                "TEP_cv_mean": float(row["TEP_cv_mean"]),
            }
        )
    out = pd.DataFrame(rows)
    path = TABLE_ROOT / "table_steam_main_comparison.csv"
    out.to_csv(path, index=False)
    return path


def export_steam_vs_contextual() -> Path:
    df = pd.read_csv(STEAM_PER_SETTING_SUMMARY)
    df = df[df["setting_name"] == "steam_temporal__mf"].copy()
    cols = [
        "setting_name",
        "monotonic_ndcg@20",
        "contextual_ndcg@20",
        "monotonic_fresh",
        "contextual_fresh",
        "monotonic_tep",
        "contextual_tep",
        "monotonic_ndcg_minus_contextual",
        "monotonic_fresh_minus_contextual",
        "monotonic_tep_minus_contextual",
    ]
    out = df[cols].copy()
    path = TABLE_ROOT / "table_steam_vs_contextual.csv"
    out.to_csv(path, index=False)
    return path


def export_steam_significance() -> Path:
    df = pd.read_csv(STEAM_SIGNIFICANCE)
    df = df[
        (df["dataset_key"] == "steam_temporal")
        & (df["right_role"] == "contextual_reference")
    ].copy()
    cols = ["metric", "observed_diff", "ci_low", "ci_high", "p_bootstrap"]
    out = df[cols].copy()
    path = TABLE_ROOT / "table_steam_significance_vs_contextual.csv"
    out.to_csv(path, index=False)
    return path


def export_adressa_boundary_case() -> Path:
    df = pd.read_csv(ADRESSA_LEARNABLE_PAIRWISE_SUMMARY)
    df = df[df["setting_name"] == "adressa_temporal__mf"].copy()
    path = TABLE_ROOT / "table_adressa_boundary_case.csv"
    df.to_csv(path, index=False)
    return path


def export_steam_figure() -> Path:
    return make_figure()


def export_manifest(paths: list[Path]) -> Path:
    payload = {
        "paper_positioning": "evaluation_study",
        "exported_tables": [str(p.relative_to(REPO_ROOT)) for p in paths],
    }
    path = TABLE_ROOT / "export_manifest.json"
    with open(path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    return path


def export_screening_figure() -> Path:
    df = pd.read_csv(TABLE_ROOT / "table_dataset_screening.csv")
    keep = df[df["keep_for_short_paper"] == True].copy()
    reject = df[df["keep_for_short_paper"] != True].copy()

    def weighted_rate(frame: pd.DataFrame, col: str) -> float:
        if len(frame) == 0:
            return 0.0
        w = frame["test_eval_rows"].fillna(0).astype(float)
        v = frame[col].fillna(0).astype(float)
        return float((v * w).sum() / w.sum()) if float(w.sum()) > 0 else 0.0

    plot_df = pd.DataFrame(
        {
            "group": [
                f"kept\n(n={len(keep)})",
                f"kept\n(n={len(keep)})",
                f"rejected\n(n={len(reject)})",
                f"rejected\n(n={len(reject)})",
            ],
            "window": ["1m", "3m", "1m", "3m"],
            "rate": [
                weighted_rate(keep, "test_fresh_target_rate_1m"),
                weighted_rate(keep, "test_fresh_target_rate_3m"),
                weighted_rate(reject, "test_fresh_target_rate_1m"),
                weighted_rate(reject, "test_fresh_target_rate_3m"),
            ],
        }
    )

    fig, ax = plt.subplots(figsize=(5.2, 3.0))
    colors = ["#1f77b4", "#5fa2dd", "#d62728", "#f28e8b"]
    ax.bar(range(len(plot_df)), plot_df["rate"], color=colors, width=0.7)
    ax.set_xticks(range(len(plot_df)))
    ax.set_xticklabels(
        [f"{g}\n{w}" for g, w in zip(plot_df["group"], plot_df["window"])], fontsize=9
    )
    ax.set_ylabel("Fresh-target rate", fontsize=10)
    ax.set_title("Strict temporal screening sharply reduces valid freshness benchmarks", fontsize=10)
    ax.set_ylim(0.0, max(0.8, float(plot_df["rate"].max()) + 0.08))
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(axis="y", alpha=0.25)
    for idx, rate in enumerate(plot_df["rate"]):
        ax.text(idx, rate + 0.01, f"{rate:.3f}", ha="center", va="bottom", fontsize=8)
    fig.tight_layout()

    path = TABLE_ROOT / "fig_screening_keep_vs_reject.png"
    fig.savefig(path, dpi=200, bbox_inches="tight")
    plt.close(fig)
    return path


def main() -> None:
    ensure_dir(TABLE_ROOT)
    paths = [
        export_dataset_screening(),
        export_steam_comparison(),
        export_steam_vs_contextual(),
        export_steam_significance(),
        export_adressa_boundary_case(),
        export_screening_figure(),
        export_steam_figure(),
    ]
    manifest = export_manifest(paths)
    print("Exported:")
    for path in paths + [manifest]:
        print(path)


if __name__ == "__main__":
    main()
