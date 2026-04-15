#!/usr/bin/env python3
from __future__ import annotations

import argparse
import csv
import json
import shutil
import zipfile
from pathlib import Path


def parse_args():
    parser = argparse.ArgumentParser(
        description="Prepare Globo.com news clicks as a temporal pilot dataset."
    )
    parser.add_argument("--zip-path", required=True, help="Path to Globo.zip")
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


def build_items(zip_path: Path, items_csv: Path):
    rows_seen = 0
    kept = 0
    dropped_missing_created = 0

    with zipfile.ZipFile(zip_path) as zf, zf.open("articles_metadata.csv") as src, open(
        items_csv, "w", encoding="utf-8", newline=""
    ) as out:
        reader = csv.DictReader(line.decode("utf-8") for line in src)
        writer = csv.writer(out)
        writer.writerow(
            [
                "item_id",
                "publish_timestamp",
                "item_text",
                "category_id",
                "publisher_id",
                "words_count",
            ]
        )
        seen_ids = set()
        for row in reader:
            rows_seen += 1
            article_id = (row.get("article_id") or "").strip()
            created_at = (row.get("created_at_ts") or "").strip()
            if not article_id or not created_at:
                dropped_missing_created += 1
                continue
            if article_id in seen_ids:
                continue
            try:
                article_id_int = int(article_id)
                publish_ts = int(int(created_at) // 1000)
            except ValueError:
                dropped_missing_created += 1
                continue
            seen_ids.add(article_id)
            category_id = (row.get("category_id") or "").strip()
            publisher_id = (row.get("publisher_id") or "").strip()
            words_count = (row.get("words_count") or "").strip()
            item_text = " | ".join(
                tok
                for tok in [
                    f"category:{category_id}" if category_id else "",
                    f"publisher:{publisher_id}" if publisher_id else "",
                ]
                if tok
            )
            writer.writerow(
                [
                    str(article_id_int),
                    publish_ts,
                    item_text,
                    category_id,
                    publisher_id,
                    words_count,
                ]
            )
            kept += 1

    return {
        "article_rows_seen": int(rows_seen),
        "kept_items": int(kept),
        "dropped_missing_created_at_ts": int(dropped_missing_created),
    }


def build_interactions(zip_path: Path, interactions_csv: Path):
    rows_seen = 0
    kept = 0
    click_files_seen = 0

    with zipfile.ZipFile(zip_path) as zf, open(interactions_csv, "w", encoding="utf-8", newline="") as out:
        writer = csv.writer(out)
        writer.writerow(["user_id", "item_id", "timestamp", "rating", "split"])
        click_names = sorted(
            n for n in zf.namelist() if n.startswith("clicks/clicks/") and n.endswith(".csv")
        )
        for name in click_names:
            click_files_seen += 1
            with zf.open(name) as src:
                reader = csv.DictReader(line.decode("utf-8") for line in src)
                for row in reader:
                    rows_seen += 1
                    user_id = (row.get("user_id") or "").strip()
                    article_id = (row.get("click_article_id") or "").strip()
                    click_ts = (row.get("click_timestamp") or "").strip()
                    if not user_id or not article_id or not click_ts:
                        continue
                    try:
                        user_id_int = int(user_id)
                        article_id_int = int(article_id)
                        ts_int = int(int(click_ts) // 1000)
                    except ValueError:
                        continue
                    writer.writerow([str(user_id_int), str(article_id_int), ts_int, 1.0, "observed"])
                    kept += 1

    return {
        "click_rows_seen": int(rows_seen),
        "kept_interactions": int(kept),
        "click_files_seen": int(click_files_seen),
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
    summary_json = raw_root / "globo_temporal_prepare_summary.json"

    item_stats = build_items(zip_path, items_csv)
    inter_stats = build_interactions(zip_path, interactions_csv)

    payload = {
        "dataset_key": raw_root.name,
        "source_zip": str(zip_path),
        "raw_root": str(raw_root),
        "items_csv": str(items_csv),
        "interactions_csv": str(interactions_csv),
        "item_time_source": "articles_metadata.created_at_ts",
        "interaction_time_source": "clicks.click_timestamp",
        "age_source_warning": "Globo article age is anchored to created_at_ts from articles_metadata.csv, not first observed click time.",
        **item_stats,
        **inter_stats,
    }
    summary_json.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(payload, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
