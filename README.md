# Anonymous Review Artifact

This repository is a review-only anonymous artifact bundle for the paper:

> *When Does Freshness-Aware Reranking Work? A Strict Temporal Evaluation Study*

It contains the paper-facing code, sanitized notebooks, compact exported tables,
and reproduction notes needed for anonymous review.

## What Was Kept

- final paper-facing notebooks, with all outputs stripped
- data-preparation scripts for the datasets still used by the paper
- paper export utilities
- compact CSV tables and final figures used in the paper
- reproduction and data-layout notes

## What Was Removed

- notebook execution outputs
- local cache files, checkpoints, and external artifacts
- any `.git/` history from the working repository

## Quick Start

1. Create or mount an artifact root containing the expected external data and run outputs.
2. Set:

```bash
export RECSYS_IDEA4_DRIVE_ROOT="/path/to/RecSys_Ideas_MVP"
```

3. Regenerate the checked-in paper tables:

```bash
python analysis/export_paper_tables.py
```

For the full workflow and dataset layout, see `REPRODUCIBILITY.md` and `DATA.md`.

---

# Freshness-Aware Recommendation Under Strict Temporal Evaluation

This repository keeps the minimal open-source code and compact result summaries needed to support the RecSys short paper:

> *When Does Freshness-Aware Reranking Work? A Strict Temporal Evaluation Study*

It is intentionally slimmed down to the final paper-facing workflow. Legacy intermediate notebooks and non-paper figures have been removed from the public repo.

## Paper positioning

This is an evaluation study, not a universal method-victory paper.

The main message is:

- many recent freshness-aware papers may be unknowingly evaluating on datasets that contain almost no fresh targets under strict temporal splits
- once strict temporal evaluation is enforced, dataset suitability and domain dynamics materially change which method family appears strongest

## What is included

- `notebooks/`
  - seven sanitized Colab notebooks covering screening, follow-up pilots, news extensions, supplementary audits, and the final strict-protocol unification rerun
- `scripts/`
  - temporal data-preparation helpers for the datasets still used by the final paper workflow
- `analysis/`
  - Drive-backed result-path configuration and paper-table export utilities
- `tables/`
  - compact CSV tables and the final Steam figure used in the paper

## Repository structure

```text
notebooks/
scripts/
analysis/
tables/
requirements.txt
README.md
REPRODUCIBILITY.md
DATA.md
```

## Canonical workflow

The final paper-facing workflow is:

1. define a strict temporal evaluation protocol
2. screen candidate datasets for freshness suitability
3. run follow-up pilots for the retained-pair interpretation
4. extend the retained news evidence with Globo and EB-NeRD
5. run the final strict-protocol unification experiment, including XGBRanker, to produce the canonical Steam comparison
6. export compact paper tables and figures

## Main notebooks

- `notebooks/01_screen_existing_datasets.ipynb`
- `notebooks/02_screen_temporal_datasets.ipynb`
- `notebooks/04_run_followup_pilots.ipynb`
- `notebooks/05_run_news_extension_pilots.ipynb`
- `notebooks/07_run_protocol_unification_experiments.ipynb`

The earlier standalone Steam main-experiment notebook and standalone XGB notebook were removed because their functionality is superseded by the final strict-protocol unification workflow.

## Main scripts

- `scripts/prepare_steam_temporal_data.py`
- `scripts/prepare_adressa_temporal_data.py`
- `scripts/prepare_movielens_32m_temporal.py`
- `scripts/prepare_kuaisar_temporal.py`
- `scripts/prepare_globo_temporal.py`
- `scripts/prepare_ebnerd_temporal.py`
- `analysis/export_paper_tables.py`
- `analysis/plot_steam_main_figure.py`

## Final compact evidence kept in Git

- `tables/table_dataset_screening.csv`
- `tables/table_steam_main_comparison.csv`
- `tables/table_steam_vs_contextual.csv`
- `tables/table_steam_significance_vs_contextual.csv`
- `tables/table_adressa_boundary_case.csv`
- `tables/fig_steam_main_results.png`

These are derived from larger Drive-backed run directories and are the compact results most directly tied to the final paper.

## Data and artifact locations

This repository does not store large raw datasets.

Instead, scripts read experiment outputs from a synced `RecSys_Ideas_MVP` directory pointed to by:

```bash
export RECSYS_IDEA4_DRIVE_ROOT="/path/to/RecSys_Ideas_MVP"
```

See also:

- `DATA.md` for dataset sources and expected raw-file layout
- `REPRODUCIBILITY.md` for the formal reproduction scope and execution order

## Reproducing the paper tables

From the repository root:

```bash
python analysis/export_paper_tables.py
```

This regenerates the compact paper-facing outputs in `tables/`.

## Notes

- `Steam` now uses the strict1079 protocol as the canonical catalog-like comparison branch for the final paper tables.
- `Adressa` is retained as a boundary-condition / failure-mode case study.
- `Globo` and `EB-NeRD` are the additional high-dynamic news extensions with trustworthy publish-time metadata.
- `XGBRanker` is included through the final strict-protocol unification workflow as a strong transparent tree-based baseline.
- Large intermediate artifacts remain on Drive rather than in Git.
- Some underlying run directories still use the legacy internal label `idea4`; this is only a historical experiment identifier, not part of the paper terminology.
