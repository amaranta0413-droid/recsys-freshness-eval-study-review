#!/usr/bin/env python3
from __future__ import annotations

import argparse
import csv
import io
import json
import shutil
import zipfile
from pathlib import Path

import pandas as pd
import pyarrow.parquet as pq


def parse_args():
    parser = argparse.ArgumentParser(
        description="Prepare EB-NeRD as a temporal pilot dataset."
    )
    parser.add_argument("--zip-path", required=True, help="Path to ebnerd_demo.zip, ebnerd_small.zip, or ebnerd_large.zip")
    parser.add_argument("--raw-root", required=True, help="Target raw dataset directory")
    parser.add_argument(
        "--copy-archive",
        action="store_true",
        help="Also copy the source zip into raw-root for provenance",
    )
    return parser.parse_args()


def ensure_dir(path: Path) -> Path:
    path.mkdir(parents=True, exist_ok=True)
    return path


def maybe_copy(src: Path, dst: Path):
    if dst.exists() and dst.stat().st_size == src.stat().st_size:
        return
    tmp = dst.with_suffix(dst.suffix + ".tmp")
    if tmp.exists():
        tmp.unlink()
    shutil.copy2(src, tmp)
    tmp.replace(dst)


def normalize_text(*parts: object) -> str:
    toks = []
    for part in parts:
        if part is None or pd.isna(part):
            continue
        s = str(part).strip()
        if s:
            toks.append(s)
    return " | ".join(toks)


def build_items(zip_path: Path, items_csv: Path):
    kept = 0
    rows_seen = 0
    dropped_missing_publish_time = 0

    with zipfile.ZipFile(zip_path) as zf, zf.open("articles.parquet") as src:
        articles = pd.read_parquet(src)

    rows_seen = int(len(articles))
    articles = articles.dropna(subset=["article_id", "published_time"]).copy()
    dropped_missing_publish_time = int(rows_seen - len(articles))
    articles["article_id"] = pd.to_numeric(articles["article_id"], errors="coerce").astype("Int64")
    articles["published_time"] = pd.to_datetime(articles["published_time"], errors="coerce", utc=True)
    articles = articles.dropna(subset=["article_id", "published_time"]).copy()
    articles = articles.drop_duplicates(subset=["article_id"], keep="first")
    articles["publish_timestamp"] = articles["published_time"].map(
        lambda ts: int(pd.Timestamp(ts).timestamp())
    ).astype("Int64")

    with open(items_csv, "w", encoding="utf-8", newline="") as out:
        writer = csv.writer(out)
        writer.writerow(
            [
                "item_id",
                "publish_timestamp",
                "item_text",
                "title",
                "subtitle",
                "article_type",
                "category_str",
            ]
        )
        for row in articles.itertuples(index=False):
            writer.writerow(
                [
                    str(int(row.article_id)),
                    int(row.publish_timestamp),
                    normalize_text(
                        getattr(row, "title", None),
                        getattr(row, "subtitle", None),
                        getattr(row, "category_str", None),
                    ),
                    "" if pd.isna(getattr(row, "title", None)) else str(getattr(row, "title")),
                    "" if pd.isna(getattr(row, "subtitle", None)) else str(getattr(row, "subtitle")),
                    "" if pd.isna(getattr(row, "article_type", None)) else str(getattr(row, "article_type")),
                    "" if pd.isna(getattr(row, "category_str", None)) else str(getattr(row, "category_str")),
                ]
            )
            kept += 1

    return {
        "article_rows_seen": int(rows_seen),
        "kept_items": int(kept),
        "dropped_missing_publish_time": int(dropped_missing_publish_time),
    }


def build_interactions(zip_path: Path, interactions_csv: Path):
    kept = 0
    rows_seen = 0
    clicked_events = 0

    with open(interactions_csv, "w", encoding="utf-8", newline="") as out:
        writer = csv.writer(out)
        writer.writerow(["user_id", "item_id", "timestamp", "rating", "split"])

        with zipfile.ZipFile(zip_path) as zf:
            for split_name in ["train", "validation"]:
                with zf.open(f"{split_name}/behaviors.parquet") as src:
                    data = src.read()
                parquet = pq.ParquetFile(io.BytesIO(data))
                for rg_idx in range(parquet.metadata.num_row_groups):
                    table = parquet.read_row_group(
                        rg_idx,
                        columns=["user_id", "impression_time", "article_ids_clicked"],
                    )
                    df = table.to_pandas()
                    rows_seen += int(len(df))
                    if len(df) == 0:
                        continue
                    df = df.dropna(subset=["user_id", "impression_time", "article_ids_clicked"]).copy()
                    if len(df) == 0:
                        continue
                    df["clicked_len"] = df["article_ids_clicked"].map(
                        lambda x: len(x) if x is not None else 0
                    )
                    df = df[df["clicked_len"] > 0].copy()
                    if len(df) == 0:
                        continue
                    df = df[["user_id", "impression_time", "article_ids_clicked"]].explode(
                        "article_ids_clicked"
                    )
                    df = df.dropna(subset=["article_ids_clicked"]).copy()
                    if len(df) == 0:
                        continue
                    df["user_id"] = pd.to_numeric(df["user_id"], errors="coerce").astype("Int64")
                    df["item_id"] = pd.to_numeric(df["article_ids_clicked"], errors="coerce").astype("Int64")
                    df["timestamp"] = pd.to_datetime(
                        df["impression_time"], errors="coerce", utc=True
                    ).map(lambda ts: int(pd.Timestamp(ts).timestamp()) if not pd.isna(ts) else pd.NA)
                    df = df.dropna(subset=["user_id", "item_id", "timestamp"]).copy()
                    if len(df) == 0:
                        continue
                    for row in df[["user_id", "item_id", "timestamp"]].itertuples(index=False):
                        writer.writerow([str(int(row.user_id)), str(int(row.item_id)), int(row.timestamp), 1.0, split_name])
                    n = int(len(df))
                    kept += n
                    clicked_events += n

    return {
        "behavior_rows_seen": int(rows_seen),
        "kept_interactions": int(kept),
        "clicked_events_written": int(clicked_events),
    }


def main():
    args = parse_args()
    zip_path = Path(args.zip_path).expanduser().resolve()
    raw_root = ensure_dir(Path(args.raw_root).expanduser().resolve())
    if not zip_path.exists():
        raise FileNotFoundError(f"Missing zip: {zip_path}")

    if args.copy_archive:
        maybe_copy(zip_path, raw_root / zip_path.name)

    items_csv = raw_root / "items.csv"
    interactions_csv = raw_root / "interactions.csv"
    summary_json = raw_root / "ebnerd_temporal_prepare_summary.json"

    item_stats = build_items(zip_path, items_csv)
    inter_stats = build_interactions(zip_path, interactions_csv)

    payload = {
        "dataset_key": raw_root.name,
        "source_zip": str(zip_path),
        "raw_root": str(raw_root),
        "items_csv": str(items_csv),
        "interactions_csv": str(interactions_csv),
        "interaction_time_source": "behaviors.impression_time for clicked articles",
        "item_time_source": "articles.published_time",
        "age_source_warning": "The official EB-NeRD release provides article published_time directly; interactions are positive clicks expanded from article_ids_clicked at impression_time.",
        **item_stats,
        **inter_stats,
    }
    summary_json.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(payload, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
