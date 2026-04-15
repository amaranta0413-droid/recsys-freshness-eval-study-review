# Data Guide

This repository does not include raw datasets, processed datasets, model checkpoints, or large cached artifacts.

Instead, the code reads data and experiment outputs from a synced `RecSys_Ideas_MVP` directory pointed to by:

```bash
export RECSYS_IDEA4_DRIVE_ROOT="/path/to/RecSys_Ideas_MVP"
```

The expected directory is the root that contains folders such as:

```text
RecSys_Ideas_MVP/
  datasets/
  deep_dive/
  reports/
```

## What Is Stored In Git

This repository only stores:

- checked-in notebooks for the final paper workflow
- data-preparation scripts for the datasets still referenced by those notebooks
- compact exported tables and figures used in the paper
- lightweight analysis utilities

## What Is Not Stored In Git

The following remain outside the repository:

- raw downloaded datasets
- processed interaction tables and item tables
- trained models
- cached tensors and validation/test caches
- full experimental run directories

## Dataset Sources Used In The Retained Workflow

### Screening datasets

These are screened for freshness suitability under the strict temporal protocol:

- MovieLens-1M
- MovieLens-25M
- Yelp 5-core
- Amazon 5-core category datasets
- KuaiRand-Pure
- MIND
- Adressa
- RetailRocket
- Steam

Not all of them are used in the final main comparison. Some are included only to support the screening study and the negative findings.

### Main catalog-like branch

- `Steam Temporal`

Expected raw files after preparation:

```text
datasets/raw/steam_temporal/
  interactions.csv
  items.csv
```

Source:

- https://cseweb.ucsd.edu/~jmcauley/datasets.html#steam_data

Preparation helper:

- `scripts/prepare_steam_temporal_data.py`

### Boundary-condition dataset

- `Adressa Temporal`

Expected raw files after preparation:

```text
datasets/raw/adressa_temporal/
  interactions.csv
```

Optional companion summary:

```text
datasets/raw/adressa_temporal/
  adressa_url_publish_summary.json
```

Source:

- https://reclab.idi.ntnu.no/dataset/

Preparation helper:

- `scripts/prepare_adressa_temporal_data.py`

### News-extension datasets

- `Globo Temporal`
- `EB-NeRD`

Expected raw files after preparation:

```text
datasets/raw/globo_temporal/
  items.csv
  interactions.csv

datasets/raw/ebnerd_large_temporal/
  items.csv
  interactions.csv
```

Optional preparation summaries:

```text
datasets/raw/globo_temporal/
  globo_temporal_prepare_summary.json

datasets/raw/ebnerd_large_temporal/
  ebnerd_temporal_prepare_summary.json
```

Sources:

- https://www.kaggle.com/datasets/gspmoreira/news-portal-user-interactions-by-globocom
- https://recsys.eb.dk/

Preparation helpers:

- `scripts/prepare_globo_temporal.py`
- `scripts/prepare_ebnerd_temporal.py`

Preparation notes:

- `Globo` uses `articles_metadata.created_at_ts` as the item publish-time anchor and `clicks.click_timestamp` as the interaction time.
- `EB-NeRD` uses `articles.published_time` as the item publish-time anchor and expands positive clicks from `article_ids_clicked` at `behaviors.impression_time`.
- The public `EB-NeRD demo` and `small` releases are useful for pilot screening but are too small for the current strict-evaluation threshold; the paper-level news extension uses the large release.

## Notebook Expectations

The retained notebooks assume the Drive-root structure used in Colab:

- `notebooks/01_screen_existing_datasets.ipynb`
- `notebooks/02_screen_temporal_datasets.ipynb`
- `notebooks/04_run_followup_pilots.ipynb`
- `notebooks/05_run_news_extension_pilots.ipynb`
- `notebooks/07_run_protocol_unification_experiments.ipynb`

They read and write under the synced root configured by `RECSYS_IDEA4_DRIVE_ROOT` or, in Colab, under `/content/drive/MyDrive/RecSys_Ideas_MVP`.

The final unification notebook writes the canonical final-paper outputs for:

- the strict `Steam` main-family rerun
- protocol-aligned XGBRanker summaries
- the compact final Steam comparison used by the paper

## Minimal Reproduction Path

For a lightweight reproduction of the paper tables:

1. prepare the synced `RecSys_Ideas_MVP` directory and set `RECSYS_IDEA4_DRIVE_ROOT`
2. ensure the required run outputs already exist under `deep_dive/`
3. run:

```bash
python analysis/export_paper_tables.py
```

This regenerates:

- `tables/table_dataset_screening.csv`
- `tables/table_steam_main_comparison.csv`
- `tables/table_steam_vs_contextual.csv`
- `tables/table_steam_significance_vs_contextual.csv`
- `tables/table_adressa_boundary_case.csv`
- `tables/fig_steam_main_results.png`

In the current final-paper state:

- `table_dataset_screening.csv` includes the later validated `Globo` and `EB-NeRD` news-extension cases
- `table_steam_main_comparison.csv` uses the strict1079 Steam protocol
- `table_steam_main_comparison.csv` and `fig_steam_main_results.png` include the transparent `XGBRanker` baseline

## Practical Note

If this repository is later made public, keep the same pattern:

- publish code, compact tables, and instructions
- do not mirror third-party raw datasets into Git
- link to the original dataset providers and describe the preparation steps instead
