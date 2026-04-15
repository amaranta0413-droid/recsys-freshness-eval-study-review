#!/usr/bin/env python3
from __future__ import annotations

import argparse
import csv
import json
import re
import tarfile
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit


DATE_IN_URL = re.compile(r"/(20\d{2})/(0[1-9]|1[0-2])/([0-3]\d)/")


def parse_args():
    parser = argparse.ArgumentParser(
        description="Build Adressa interactions.csv from extracted daily JSON logs using publishtime when available."
    )
    parser.add_argument("--raw-root", required=True)
    parser.add_argument("--archive", default=None)
    parser.add_argument("--min-days", type=int, default=1)
    return parser.parse_args()


def normalize_url(url: str) -> str:
    parts = urlsplit(str(url).strip())
    return urlunsplit((parts.scheme.lower(), parts.netloc.lower(), parts.path, "", ""))


def publish_ts_from_url(url: str) -> int | None:
    m = DATE_IN_URL.search(url)
    if not m:
        return None
    year, month, day = map(int, m.groups())
    dt = datetime(year, month, day, 0, 0, 0, tzinfo=timezone.utc)
    return int(dt.timestamp())


def normalize_document_id(row: dict) -> str | None:
    for key in ("id", "canonicalUrl", "url"):
        value = row.get(key)
        if not value:
            continue
        value = str(value).strip()
        if not value or value == "profile":
            continue
        if key in {"canonicalUrl", "url"}:
            value = normalize_url(value)
            if value.rstrip("/") in {
                "http://adressa.no",
                "https://adressa.no",
                "http://www.adressa.no",
                "https://www.adressa.no",
            }:
                continue
        return value
    return None


def parse_publish_ts(row: dict) -> tuple[int | None, str]:
    raw = row.get("publishtime") or row.get("publish_time")
    if raw:
        text = str(raw).strip()
        try:
            if text.endswith("Z"):
                dt = datetime.fromisoformat(text.replace("Z", "+00:00"))
            else:
                dt = datetime.fromisoformat(text)
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            return int(dt.timestamp()), "publishtime"
        except Exception:
            pass
    for key in ("canonicalUrl", "url"):
        value = row.get(key)
        if value:
            ts = publish_ts_from_url(normalize_url(str(value)))
            if ts is not None:
                return ts, "url_date_fallback"
    return None, "missing"


def iter_daily_files(raw_root: Path):
    for p in sorted(raw_root.iterdir()):
        if p.is_file() and p.name.isdigit() and len(p.name) == 8:
            yield p


def iter_archive_daily_members(archive_path: Path):
    with tarfile.open(archive_path, "r:gz") as tf:
        for member in tf:
            leaf = member.name.split("/")[-1]
            if member.isfile() and leaf.isdigit() and len(leaf) == 8:
                fh = tf.extractfile(member)
                if fh is None:
                    continue
                yield leaf, fh


def main():
    args = parse_args()
    raw_root = Path(args.raw_root).expanduser().resolve()
    if not raw_root.exists():
        raise FileNotFoundError(raw_root)
    archive_path = Path(args.archive).expanduser().resolve() if args.archive else None
    if archive_path is not None and not archive_path.exists():
        raise FileNotFoundError(archive_path)

    interactions_path = raw_root / "interactions.csv"
    summary_path = raw_root / "adressa_url_publish_summary.json"

    kept = 0
    skipped_no_url = 0
    skipped_no_publish = 0
    skipped_no_user = 0
    skipped_homepage = 0
    publish_from_field = 0
    publish_from_url = 0
    sample_urls = []
    kept_days = []

    if archive_path is None:
        day_files = list(iter_daily_files(raw_root))
        if len(day_files) < args.min_days:
            raise RuntimeError(f"Expected at least {args.min_days} daily files in {raw_root}, found {len(day_files)}")
        source_mode = "raw_daily_files"
        daily_streams = ((daily.name, open(daily, "rb")) for daily in day_files)
    else:
        source_mode = "archive_stream"
        daily_streams = iter_archive_daily_members(archive_path)

    with open(interactions_path, "w", encoding="utf-8", newline="") as out:
        writer = csv.writer(out)
        writer.writerow(["userId", "documentId", "time", "publishtime", "url", "title"])

        seen_days = 0
        for day_name, daily_fh in daily_streams:
            seen_days += 1
            kept_days.append(day_name)
            with daily_fh:
                for raw_line in daily_fh:
                    try:
                        line = raw_line.decode("utf-8", errors="replace") if isinstance(raw_line, (bytes, bytearray)) else raw_line
                        obj = json.loads(line)
                    except Exception:
                        continue
                    if obj.get("id") == "profile":
                        continue
                    user_id = obj.get("userId")
                    ts = obj.get("time")
                    if not user_id or ts is None:
                        skipped_no_user += 1
                        continue
                    document_id = normalize_document_id(obj)
                    if not document_id:
                        skipped_no_url += 1
                        continue
                    norm_url = normalize_url(obj.get("canonicalUrl") or obj.get("url") or "")
                    if not norm_url or norm_url.rstrip("/") in {
                        "http://adressa.no",
                        "https://adressa.no",
                        "http://www.adressa.no",
                        "https://www.adressa.no",
                    }:
                        skipped_homepage += 1
                        continue
                    publish_ts, publish_source = parse_publish_ts(obj)
                    if publish_ts is None:
                        skipped_no_publish += 1
                        continue
                    if publish_source == "publishtime":
                        publish_from_field += 1
                    elif publish_source == "url_date_fallback":
                        publish_from_url += 1
                    writer.writerow([
                        str(user_id),
                        str(document_id),
                        int(ts),
                        int(publish_ts),
                        norm_url,
                        str(obj.get("title") or ""),
                    ])
                    kept += 1
                    if len(sample_urls) < 5:
                        sample_urls.append(
                            {
                                "documentId": str(document_id),
                                "url": norm_url,
                                "publish_source": publish_source,
                            }
                        )

        if seen_days < args.min_days:
            raise RuntimeError(f"Expected at least {args.min_days} daily files, found {seen_days}")

    payload = {
        "raw_root": str(raw_root),
        "source_mode": source_mode,
        "archive_path": str(archive_path) if archive_path is not None else None,
        "daily_files_seen": len(kept_days),
        "daily_files_used": kept_days,
        "interactions_csv": str(interactions_path),
        "kept_rows": kept,
        "skipped_no_user": skipped_no_user,
        "skipped_no_url": skipped_no_url,
        "skipped_homepage_or_root_url": skipped_homepage,
        "skipped_no_publish_time": skipped_no_publish,
        "publish_rows_from_publishtime": publish_from_field,
        "publish_rows_from_url_fallback": publish_from_url,
        "sample_urls": sample_urls,
        "publish_time_source": "publishtime_or_url_fallback",
    }
    summary_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

    print(json.dumps(payload, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
