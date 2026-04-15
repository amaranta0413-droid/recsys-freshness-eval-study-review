#!/usr/bin/env python3
from __future__ import annotations

import argparse
import ast
import csv
import gzip
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import urlretrieve


REVIEWS_URL = "https://mcauleylab.ucsd.edu/public_datasets/data/steam/australian_user_reviews.json.gz"
GAMES_URL = "https://cseweb.ucsd.edu/~wckang/steam_games.json.gz"


def parse_args():
    parser = argparse.ArgumentParser(description="Download and prepare Steam temporal dataset from review timestamps and game release dates.")
    parser.add_argument("--raw-root", required=True, help="Target raw dataset directory, e.g. .../datasets/raw/steam_temporal")
    parser.add_argument("--force-download", action="store_true")
    return parser.parse_args()


def ensure_dir(path: Path) -> Path:
    path.mkdir(parents=True, exist_ok=True)
    return path


def maybe_download(url: str, path: Path, force: bool = False):
    if path.exists() and not force:
        return
    tmp = path.with_suffix(path.suffix + ".tmp")
    if tmp.exists():
        tmp.unlink()
    urlretrieve(url, tmp)
    tmp.replace(path)


def parse_release_date(text: str) -> int | None:
    if not text:
        return None
    text = str(text).strip()
    for fmt in ("%Y-%m-%d", "%b %d, %Y", "%d %b, %Y", "%b %Y", "%Y"):
        try:
            dt = datetime.strptime(text, fmt)
            if fmt == "%b %Y":
                dt = dt.replace(day=1)
            if fmt == "%Y":
                dt = dt.replace(month=1, day=1)
            dt = dt.replace(tzinfo=timezone.utc)
            return int(dt.timestamp())
        except Exception:
            continue
    return None


POSTED_PATTERNS = [
    re.compile(r"Posted\s+([A-Za-z]+\s+\d{1,2},\s+\d{4})\.?"),
    re.compile(r"Posted:\s+([A-Za-z]+\s+\d{1,2},\s+\d{4})"),
]


def parse_posted_date(text: str) -> int | None:
    if not text:
        return None
    text = str(text).strip()
    for pat in POSTED_PATTERNS:
        m = pat.search(text)
        if m:
            text = m.group(1)
            break
    try:
        dt = datetime.strptime(text, "%B %d, %Y").replace(tzinfo=timezone.utc)
        return int(dt.timestamp())
    except Exception:
        return None


def build_items(games_gz: Path, items_csv: Path):
    kept = 0
    skipped = 0
    with gzip.open(games_gz, "rt", encoding="utf-8", errors="replace") as f, open(items_csv, "w", encoding="utf-8", newline="") as out:
        writer = csv.writer(out)
        writer.writerow(["item_id", "publish_timestamp", "item_text", "app_name", "release_date_raw"])
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                obj = ast.literal_eval(line)
            except Exception:
                skipped += 1
                continue
            item_id = obj.get("id")
            release_date_raw = obj.get("release_date")
            publish_ts = parse_release_date(release_date_raw)
            if not item_id or publish_ts is None:
                skipped += 1
                continue
            title = obj.get("title") or obj.get("app_name") or ""
            writer.writerow([str(item_id), int(publish_ts), str(title), str(obj.get("app_name") or ""), str(release_date_raw)])
            kept += 1
    return {"kept_items": kept, "skipped_game_rows": skipped}


def build_interactions(reviews_gz: Path, interactions_csv: Path):
    kept = 0
    skipped = 0
    with gzip.open(reviews_gz, "rt", encoding="utf-8", errors="replace") as f, open(interactions_csv, "w", encoding="utf-8", newline="") as out:
        writer = csv.writer(out)
        writer.writerow(["user_id", "item_id", "timestamp", "rating", "recommend", "posted_raw"])
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                obj = ast.literal_eval(line)
            except Exception:
                skipped += 1
                continue
            user_id = obj.get("user_id")
            reviews = obj.get("reviews") or []
            if not user_id or not isinstance(reviews, list):
                skipped += 1
                continue
            for review in reviews:
                item_id = review.get("item_id")
                ts = parse_posted_date(review.get("posted"))
                if not item_id or ts is None:
                    continue
                recommend = review.get("recommend")
                rating = 1.0 if recommend is True else 0.0
                writer.writerow([str(user_id), str(item_id), int(ts), rating, str(recommend), str(review.get("posted") or "")])
                kept += 1
    return {"kept_interactions": kept, "skipped_review_rows": skipped}


def main():
    args = parse_args()
    raw_root = ensure_dir(Path(args.raw_root).expanduser().resolve())
    reviews_gz = raw_root / "australian_user_reviews.json.gz"
    games_gz = raw_root / "steam_games.json.gz"
    items_csv = raw_root / "items.csv"
    interactions_csv = raw_root / "interactions.csv"
    summary_json = raw_root / "steam_temporal_prepare_summary.json"

    maybe_download(REVIEWS_URL, reviews_gz, force=args.force_download)
    maybe_download(GAMES_URL, games_gz, force=args.force_download)

    item_stats = build_items(games_gz, items_csv)
    inter_stats = build_interactions(reviews_gz, interactions_csv)

    payload = {
        "raw_root": str(raw_root),
        "reviews_gz": str(reviews_gz),
        "games_gz": str(games_gz),
        "items_csv": str(items_csv),
        "interactions_csv": str(interactions_csv),
        "review_time_source": "review.posted",
        "item_time_source": "game.release_date",
        **item_stats,
        **inter_stats,
    }
    summary_json.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(payload, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
