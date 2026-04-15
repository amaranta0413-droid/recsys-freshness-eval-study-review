#!/usr/bin/env python3
from __future__ import annotations

import argparse
import csv
import json
import re
import shutil
import zipfile
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd


YEAR_PATTERN = re.compile(r"\((\d{4})\)(?:\s*\([A-Za-z]+\))?\s*$")


def parse_args():
    parser = argparse.ArgumentParser(
        description="Prepare MovieLens 32M as a temporal pilot dataset using release-year proxies."
    )
    parser.add_argument("--zip-path", required=True, help="Path to ml-32m.zip")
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


def release_year_to_timestamp(year: int) -> int:
    return int(datetime(year, 1, 1, tzinfo=timezone.utc).timestamp())


def parse_release_year(title: str) -> int | None:
    if not title:
        return None
    match = YEAR_PATTERN.search(str(title).strip())
    if not match:
        return None
    year = int(match.group(1))
    if year < 1870 or year > 2100:
        return None
    return year


def build_items(zip_path: Path, items_csv: Path):
    kept = 0
    missing_year = 0
    rows_seen = 0

    with zipfile.ZipFile(zip_path) as zf, zf.open("ml-32m/movies.csv") as src, open(
        items_csv, "w", encoding="utf-8", newline=""
    ) as out:
        reader = csv.DictReader((line.decode("utf-8", errors="replace") for line in src))
        writer = csv.writer(out)
        writer.writerow(
            [
                "item_id",
                "publish_timestamp",
                "item_text",
                "title",
                "genres",
                "release_year",
                "age_source_note",
            ]
        )
        for row in reader:
            rows_seen += 1
            item_id = row.get("movieId")
            title = row.get("title") or ""
            genres = row.get("genres") or ""
            year = parse_release_year(title)
            if not item_id or year is None:
                missing_year += 1
                continue
            publish_ts = release_year_to_timestamp(year)
            item_text = title if genres == "(no genres listed)" else f"{title} | {genres}"
            writer.writerow(
                [
                    str(item_id),
                    int(publish_ts),
                    item_text,
                    title,
                    genres,
                    int(year),
                    "release_year_proxy_from_title",
                ]
            )
            kept += 1

    return {
        "movie_rows_seen": int(rows_seen),
        "kept_items": int(kept),
        "missing_release_year_rows": int(missing_year),
    }


def build_interactions(zip_path: Path, interactions_csv: Path):
    kept = 0
    rows_seen = 0

    with zipfile.ZipFile(zip_path) as zf, zf.open("ml-32m/ratings.csv") as src, open(
        interactions_csv, "w", encoding="utf-8", newline=""
    ) as out:
        chunk_iter = pd.read_csv(src, chunksize=2_000_000)
        writer = csv.writer(out)
        writer.writerow(["user_id", "item_id", "timestamp", "rating"])
        for chunk in chunk_iter:
            rows_seen += int(len(chunk))
            chunk = chunk.dropna(subset=["userId", "movieId", "rating", "timestamp"]).copy()
            chunk["userId"] = pd.to_numeric(chunk["userId"], errors="coerce").astype("Int64")
            chunk["movieId"] = pd.to_numeric(chunk["movieId"], errors="coerce").astype("Int64")
            chunk["rating"] = pd.to_numeric(chunk["rating"], errors="coerce")
            chunk["timestamp"] = pd.to_numeric(chunk["timestamp"], errors="coerce").astype("Int64")
            chunk = chunk.dropna(subset=["userId", "movieId", "rating", "timestamp"])
            for row in chunk.itertuples(index=False):
                writer.writerow(
                    [
                        str(int(row.userId)),
                        str(int(row.movieId)),
                        int(row.timestamp),
                        float(row.rating),
                    ]
                )
            kept += int(len(chunk))

    return {
        "rating_rows_seen": int(rows_seen),
        "kept_interactions": int(kept),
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
    summary_json = raw_root / "movielens_32m_temporal_prepare_summary.json"

    item_stats = build_items(zip_path, items_csv)
    inter_stats = build_interactions(zip_path, interactions_csv)

    payload = {
        "dataset_key": "movielens_32m_temporal",
        "source_zip": str(zip_path),
        "raw_root": str(raw_root),
        "items_csv": str(items_csv),
        "interactions_csv": str(interactions_csv),
        "interaction_time_source": "ratings.timestamp",
        "item_time_source": "movies.title_release_year_proxy",
        "age_source_warning": "Item age is approximated using the release year parsed from the movie title; month/day granularity is not available in the official 32M CSV.",
        **item_stats,
        **inter_stats,
    }
    summary_json.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(payload, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
