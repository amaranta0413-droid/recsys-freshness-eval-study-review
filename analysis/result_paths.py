import os
from pathlib import Path


ANALYSIS_ROOT = Path(__file__).resolve().parent
REPO_ROOT = ANALYSIS_ROOT.parent
TABLE_ROOT = REPO_ROOT / "tables"


def resolve_drive_root() -> Path:
    env_value = os.environ.get("RECSYS_IDEA4_DRIVE_ROOT")
    if not env_value:
        raise RuntimeError(
            "RECSYS_IDEA4_DRIVE_ROOT is not set. Point it to the root of the synced "
            "RecSys_Ideas_MVP directory before exporting paper tables."
        )
    return Path(env_value)


GDRIVE_ROOT = resolve_drive_root()

FRESHNESS_SCREENING_SUMMARY = (
    GDRIVE_ROOT / "reports" / "idea4_freshness_dataset_screening_summary.csv"
)
TEMPORAL_SCREENING_SUMMARY = (
    GDRIVE_ROOT / "reports" / "idea4_temporal_external_dataset_screening_summary.csv"
)
NEWS_EXTENSION_SCREENING_SUMMARY = (
    GDRIVE_ROOT
    / "deep_dive"
    / "idea4_news_extension_pilots_v1"
    / "results"
    / "news_extension_screening.csv"
)

ADRESSA_RUN_ROOT = GDRIVE_ROOT / "deep_dive" / "idea4_monotonic_mainline_v3"
STEAM_RUN_ROOT = (
    GDRIVE_ROOT / "deep_dive" / "idea4_monotonic_mainline_steam_strict1079_v1"
)
STEAM_XGB_ROOT = (
    GDRIVE_ROOT
    / "deep_dive"
    / "idea4_xgboost_ranker_baseline_v2"
    / "stage_outputs"
    / "steam_xgbrank_strict1079"
)

ADRESSA_LEARNABLE_PAIRWISE_SUMMARY = (
    ADRESSA_RUN_ROOT
    / "results"
    / "idea4_monotonic_mainline_learnable_ablation_pairwise_summary.csv"
)

STEAM_PER_SETTING_SUMMARY = (
    STEAM_RUN_ROOT
    / "results"
    / "idea4_monotonic_mainline_steam_strict1079_per_setting_summary.csv"
)
STEAM_SIGNIFICANCE = (
    STEAM_RUN_ROOT
    / "results"
    / "idea4_monotonic_mainline_steam_strict1079_significance.csv"
)
STEAM_MAIN_TABLE = (
    STEAM_RUN_ROOT
    / "results"
    / "idea4_monotonic_mainline_steam_strict1079_main_table.csv"
)
STEAM_XGB_TEST_AGGREGATED = (
    STEAM_XGB_ROOT / "test" / "steam_temporal_xgbrank_test_aggregated.csv"
)
