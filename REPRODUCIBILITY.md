# Reproducibility

This repository supports a lightweight but traceable reproduction workflow for the paper:

> *When Does Freshness-Aware Reranking Work? A Strict Temporal Evaluation Study*

The goal is not to mirror every raw artifact in Git. Instead, the repository keeps:

- checked-in notebooks for the final paper workflow
- selected data-preparation scripts
- compact exported tables and figures
- instructions for replaying the final paper-facing pipeline from a synced artifact directory

Large datasets, processed data, model checkpoints, caches, and full experimental outputs remain outside Git.

## 1. Reproduction Scope

The repository supports two levels of reproduction.

### Level A: Paper-table regeneration

This is the fastest path and is sufficient for checking the numbers reported in the paper.

It requires:

- a synced `RecSys_Ideas_MVP` artifact root
- the completed run outputs already present under that root
- the environment variable:

```bash
export RECSYS_IDEA4_DRIVE_ROOT="/path/to/RecSys_Ideas_MVP"
```

Then run:

```bash
python analysis/export_paper_tables.py
```

This regenerates the compact paper artifacts in `tables/`.

### Level B: Canonical pipeline rerun

This path reruns the final paper-facing notebooks.

It requires:

- access to the third-party datasets
- prepared raw tables for the temporal datasets still used by the final paper
- a writable artifact root mounted in Colab or available locally

## 2. Artifact Layout

The code expects a root directory with this high-level structure:

```text
RecSys_Ideas_MVP/
  datasets/
  deep_dive/
  reports/
```

Within that root:

- `datasets/raw/` stores prepared raw interaction and item tables
- `deep_dive/` stores run outputs, cached tensors, checkpoints, and summaries
- `reports/` stores screening summaries and recommendation JSON files

## 3. Canonical Execution Order

The intended execution order is:

1. `notebooks/01_screen_existing_datasets.ipynb`
2. `notebooks/02_screen_temporal_datasets.ipynb`
3. `notebooks/04_run_followup_pilots.ipynb`
4. `notebooks/05_run_news_extension_pilots.ipynb`
5. `notebooks/07_run_protocol_unification_experiments.ipynb`
6. `python analysis/export_paper_tables.py`

This order matches the final paper logic:

1. establish a strict temporal screening protocol
2. identify valid freshness benchmarks
3. run the follow-up pilots that support the retained-pair interpretation
4. run the news-extension pilots for Globo and EB-NeRD
5. run the final strict-protocol unification experiment, including XGBRanker, used by the final Steam tables
6. export compact summary tables and figures

## 4. Dataset Preparation

See `DATA.md` for dataset sources and raw-file expectations.

The included preparation scripts are:

- `scripts/prepare_steam_temporal_data.py`
- `scripts/prepare_adressa_temporal_data.py`
- `scripts/prepare_movielens_32m_temporal.py`
- `scripts/prepare_kuaisar_temporal.py`
- `scripts/prepare_globo_temporal.py`
- `scripts/prepare_ebnerd_temporal.py`

These cover the datasets still referenced by the remaining notebooks.

## 5. Main Result Files Kept In Git

The paper-facing compact outputs are:

- `tables/table_dataset_screening.csv`
- `tables/table_steam_main_comparison.csv`
- `tables/table_steam_vs_contextual.csv`
- `tables/table_steam_significance_vs_contextual.csv`
- `tables/table_adressa_boundary_case.csv`
- `tables/fig_steam_main_results.png`

These are derived from larger run outputs stored under `deep_dive/`.

## 6. Drive-Backed Outputs Expected By The Final Workflow

The remaining notebooks rely on Drive-backed outputs such as:

- screening summaries for the original candidate datasets
- Steam literature-sweep diagnostics and Adressa finer-bin sanity checks
- news-extension screening summaries for Globo and EB-NeRD
- the canonical `Steam strict1079` main-family rerun
- protocol-aligned XGBRanker summaries for Steam and the retained news datasets

The exact Drive-side filenames are intentionally not mirrored in full inside Git; they remain implementation details tied to the synced artifact root.

## 7. What Is Expected To Match Exactly

The following should match exactly when replayed from the same artifact root:

- exported CSV tables in `tables/`
- the strict1079 Steam comparison table
- the compact significance summary for Steam monotonic vs contextual
- the compact Adressa boundary-case summary
- the final Steam main figure

Minor variation is possible only if the underlying artifact root has been replaced by a newer run.

## 8. What Is Not Reproduced Inside Git

This repository intentionally does not reproduce the following inside Git:

- raw downloaded archives
- full processed datasets
- model checkpoints
- intermediate cache files
- full per-user metric dumps

These artifacts are large and are kept in synced external storage.

## 9. Practical Verification Checklist

Before treating a run as paper-consistent, verify:

1. `RECSYS_IDEA4_DRIVE_ROOT` points to the intended artifact root
2. the five retained notebooks correspond to the current repository version
3. the expected `deep_dive/` run directories already exist when regenerating tables
4. `python analysis/export_paper_tables.py` completes successfully
5. the regenerated `tables/` files match the current repository state
