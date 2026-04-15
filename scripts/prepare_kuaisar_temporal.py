#!/usr/bin/env python3
from __future__ import annotations

import argparse
import csv
import json
import shutil
import zipfile
from pathlib import Path

import pandas as pd


def parse_args():
    parser = argparse.ArgumentParser(
        description="Prepare KuaiSAR recommendation interactions as a temporal pilot dataset."
    )
    parser.add_argument("--zip-path", required=True, help="Path to KuaiSAR.zip")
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


def build_interactions(zip_path: Path, interactions_csv: Path):
    kept = 0
    rows_seen = 0
    used_items: set[int] = set()
    click_counts = {"clicked_rows": 0, "non_clicked_rows": 0}

    with zipfile.ZipFile(zip_path) as zf, zf.open("KuaiSAR_final/rec_inter.csv") as src, open(
        interactions_csv, "w", encoding="utf-8", newline=""
    ) as out:
        writer = csv.writer(out)
        writer.writerow(
            [
                "user_id",
                "item_id",
                "timestamp",
                "rating",
                "click",
                "duration_ms",
                "playing_time",
            ]
        )
        chunk_iter = pd.read_csv(src, chunksize=2_000_000)
        for chunk in chunk_iter:
            rows_seen += int(len(chunk))
            chunk = chunk.dropna(subset=["user_id", "item_id", "timestamp", "click"]).copy()
            chunk["user_id"] = pd.to_numeric(chunk["user_id"], errors="coerce").astype("Int64")
            chunk["item_id"] = pd.to_numeric(chunk["item_id"], errors="coerce").astype("Int64")
            chunk["timestamp"] = pd.to_numeric(chunk["timestamp"], errors="coerce")
            chunk["click"] = pd.to_numeric(chunk["click"], errors="coerce").fillna(0).astype(int)
            chunk["duration_ms"] = pd.to_numeric(chunk.get("duration_ms"), errors="coerce").fillna(0.0)
            chunk["playing_time"] = pd.to_numeric(chunk.get("playing_time"), errors="coerce").fillna(0.0)
            chunk = chunk.dropna(subset=["user_id", "item_id", "timestamp"]).copy()

            click_counts["clicked_rows"] += int((chunk["click"] > 0).sum())
            click_counts["non_clicked_rows"] += int((chunk["click"] <= 0).sum())

            chunk = chunk[chunk["click"] > 0].copy()
            if chunk.empty:
                continue
            chunk["timestamp"] = (chunk["timestamp"] // 1000).astype("Int64")
            chunk = chunk.dropna(subset=["timestamp"])
            for row in chunk.itertuples(index=False):
                item_id = int(row.item_id)
                used_items.add(item_id)
                writer.writerow(
                    [
                        str(int(row.user_id)),
                        str(item_id),
                        int(row.timestamp),
                        1.0,
                        int(row.click),
                        float(row.duration_ms),
                        float(row.playing_time),
                    ]
                )
            kept += int(len(chunk))

    return {
        "rec_rows_seen": int(rows_seen),
        "kept_interactions": int(kept),
        "used_items_after_click_filter": int(len(used_items)),
        **click_counts,
    }, used_items


def build_items(zip_path: Path, items_csv: Path, used_items: set[int]):
    kept = 0
    rows_seen = 0
    skipped_unused = 0
    skipped_invalid_time = 0

    with zipfile.ZipFile(zip_path) as zf, zf.open("KuaiSAR_final/item_features.csv") as src, open(
        items_csv, "w", encoding="utf-8", newline=""
    ) as out:
        writer = csv.writer(out)
        writer.writerow(
            [
                "item_id",
                "publish_timestamp",
                "item_text",
                "item_type",
                "upload_time_raw",
                "upload_type",
            ]
        )
        chunk_iter = pd.read_csv(src, chunksize=1_000_000)
        for chunk in chunk_iter:
            rows_seen += int(len(chunk))
            chunk = chunk.dropna(subset=["item_id", "upload_time"]).copy()
            chunk["item_id"] = pd.to_numeric(chunk["item_id"], errors="coerce").astype("Int64")
            chunk = chunk.dropna(subset=["item_id"])
            chunk["item_id_int"] = chunk["item_id"].astype(int)
            before_used_filter = int(len(chunk))
            chunk = chunk[chunk["item_id_int"].isin(used_items)].copy()
            skipped_unused += int(before_used_filter - len(chunk))
            if chunk.empty:
                continue
            upload_raw = chunk["upload_time"].astype(str).str.strip()
            valid_mask = (
                upload_raw.ne("")
                & upload_raw.ne("UNKNOWN")
                & upload_raw.ne("1970-01-01")
                & upload_raw.ne("1970/01/01")
            )
            before_time_filter = int(len(chunk))
            chunk = chunk[valid_mask].copy()
            chunk["upload_dt"] = pd.to_datetime(chunk["upload_time"], errors="coerce", utc=True)
            chunk = chunk.dropna(subset=["upload_dt"]).copy()
            chunk["publish_timestamp"] = (
                chunk["upload_dt"].astype("int64") // 10**9
            ).astype("Int64")
            chunk = chunk.dropna(subset=["publish_timestamp"])
            skipped_invalid_time += int(before_time_filter - len(chunk))
            chunk = chunk.drop_duplicates(subset=["item_id_int"], keep="first")
            for row in chunk.itertuples(index=False):
                caption = "" if pd.isna(row.caption) else str(row.caption)
                writer.writerow(
                    [
                        str(int(row.item_id_int)),
                        int(row.publish_timestamp),
                        caption,
                        "" if pd.isna(row.item_type) else str(row.item_type),
                        str(row.upload_time),
                        "" if pd.isna(row.upload_type) else str(row.upload_type),
                    ]
                )
            kept += int(len(chunk))

    used_count = int(len(used_items))
    return {
        "item_rows_seen": int(rows_seen),
        "kept_items": int(kept),
        "missing_items_after_click_filter": int(max(used_count - kept, 0)),
        "unused_item_feature_rows_filtered": int(skipped_unused),
        "invalid_upload_time_rows_filtered": int(skipped_invalid_time),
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
    summary_json = raw_root / "kuaisar_temporal_prepare_summary.json"

    inter_stats, used_items = build_interactions(zip_path, interactions_csv)
    item_stats = build_items(zip_path, items_csv, used_items)

    payload = {
        "dataset_key": "kuaisar_temporal",
        "source_zip": str(zip_path),
        "raw_root": str(raw_root),
        "items_csv": str(items_csv),
        "interactions_csv": str(interactions_csv),
        "interaction_time_source": "rec_inter.timestamp where click == 1",
        "item_time_source": "item_features.upload_time",
        "age_source_warning": "Upload times with placeholder values such as 1970-01-01 or UNKNOWN are dropped; only clicked recommendation interactions are retained as positives.",
        **inter_stats,
        **item_stats,
    }
    summary_json.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(payload, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
