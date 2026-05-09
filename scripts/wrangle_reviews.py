#!/usr/bin/env python3
"""Normalize LocalReviews TSV data into a clean CSV for app tooling."""

from __future__ import annotations

import argparse
import csv
import json
import re
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Iterable


DATE_RE = re.compile(r"\b(\d{1,2}/\d{1,2}/\d{2,4})\b")
PRICE_RE = re.compile(r"\$(\d+(?:\.\d{1,2})?)")


@dataclass
class Context:
    restaurant_name: str = ""
    review_date_raw: str = ""
    city_state_raw: str = ""


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--input",
        default="North Shore Roast Beef Sandwich Evaluation - Review Form.tsv",
        help="Input TSV file path",
    )
    parser.add_argument(
        "--output",
        default="data/processed/reviews_normalized.csv",
        help="Output CSV file path",
    )
    parser.add_argument(
        "--report",
        default="data/processed/wrangling_report.json",
        help="Data quality report JSON path",
    )
    return parser.parse_args()


def clean_text(value: str) -> str:
    return " ".join(value.replace("\xa0", " ").split())


def parse_date(raw: str) -> tuple[str, str]:
    matches = DATE_RE.findall(raw)
    if not matches:
        return "", raw

    parsed: list[datetime] = []
    for item in matches:
        parts = item.split("/")
        if len(parts[2]) == 2:
            item = f"{parts[0]}/{parts[1]}/20{parts[2]}"
        parsed.append(datetime.strptime(item, "%m/%d/%Y"))

    latest = max(parsed)
    notes = raw if len(matches) > 1 else ""
    return latest.strftime("%Y-%m-%d"), notes


def parse_price(raw: str) -> tuple[str, str]:
    match = PRICE_RE.search(raw)
    if not match:
        return "", raw
    return f"{float(match.group(1)):.2f}", ""


def parse_city_state(raw: str) -> tuple[str, str]:
    text = clean_text(raw)
    if not text:
        return "", ""
    parts = text.rsplit(" ", 1)
    if len(parts) == 2 and len(parts[1]) == 2:
        city = parts[0].title()
        state = parts[1].upper()
        return city, state
    return text.title(), ""


def slugify(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    return slug or "unknown"


def classify_size(sandwich_type: str) -> str:
    t = sandwich_type.lower()
    if "junior" in t or re.search(r"\bjr\b", t):
        return "junior"
    if "super" in t:
        return "super"
    if "large" in t:
        return "large"
    if t:
        return "regular"
    return "unknown"


def price_band(price: str) -> str:
    if not price:
        return "unknown"
    value = float(price)
    if value < 10:
        return "$"
    if value < 13:
        return "$$"
    return "$$$"


def normalize_rows(rows: Iterable[list[str]]) -> list[dict[str, str]]:
    context = Context()
    normalized: list[dict[str, str]] = []

    for row in rows:
        if len(row) < 19:
            row = row + [""] * (19 - len(row))
        row = [clean_text(cell) for cell in row]

        if not any(row):
            continue
        if row[0].lower().startswith("average price"):
            continue

        restaurant_name = row[0] or context.restaurant_name
        review_date_raw = row[1] or context.review_date_raw
        city_state_raw = row[3] or context.city_state_raw

        if not restaurant_name:
            continue

        context.restaurant_name = restaurant_name
        context.review_date_raw = review_date_raw
        context.city_state_raw = city_state_raw

        review_date, raw_date = parse_date(review_date_raw)
        city, state = parse_city_state(city_state_raw)
        parsed_price, raw_price = parse_price(row[4])

        sandwich_type = row[2]
        condiments = row[5]
        is_three_way = "true" if ("3 way" in sandwich_type.lower() or "3way" in sandwich_type.lower() or "3 way" in condiments.lower() or "3way" in condiments.lower()) else "false"

        record = {
            "review_id": "",
            "restaurant_name": restaurant_name,
            "city": city,
            "state": state,
            "review_date": review_date,
            "review_date_raw": raw_date,
            "reviewer": row[16],
            "sandwich_type": sandwich_type,
            "beef_size_class": classify_size(sandwich_type),
            "is_three_way": is_three_way,
            "price_usd": parsed_price,
            "price_band": price_band(parsed_price),
            "raw_price": raw_price,
            "overall_score_numeric": row[14],
            "overall_score_label": row[15],
            "value_score": row[18],
            "bread_type": row[8],
            "condiments": condiments,
            "beef_rareness": row[10],
            "packaging": row[12],
            "comments": row[13],
            "photo_ref": row[17],
            "weight_notes": row[6],
            "b2b_ratio_notes": row[7],
            "toast_notes": row[9],
            "condiment_spread_notes": row[11],
            "status": "approved",
            "created_at": "",
        }
        normalized.append(record)

    # Assign deterministic review IDs
    seen: dict[str, int] = {}
    for record in normalized:
        base = slugify(record["restaurant_name"])
        seen[base] = seen.get(base, 0) + 1
        record["review_id"] = f"{base}-{seen[base]:03d}"

    return normalized


def build_report(records: list[dict[str, str]]) -> dict[str, object]:
    total = len(records)
    def missing(field: str) -> int:
        return sum(1 for r in records if not r.get(field))

    by_reviewer: dict[str, int] = {}
    for r in records:
        reviewer = r.get("reviewer") or "unknown"
        by_reviewer[reviewer] = by_reviewer.get(reviewer, 0) + 1

    return {
        "total_reviews": total,
        "missing": {
            "review_date": missing("review_date"),
            "price_usd": missing("price_usd"),
            "overall_score_numeric": missing("overall_score_numeric"),
            "reviewer": missing("reviewer"),
            "city": missing("city"),
        },
        "review_count_by_reviewer": by_reviewer,
    }


def main() -> None:
    args = parse_args()
    input_path = Path(args.input)
    output_path = Path(args.output)
    report_path = Path(args.report)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with input_path.open("r", encoding="utf-8-sig", newline="") as fh:
        all_rows = list(csv.reader(fh, delimiter="\t"))

    data_rows = all_rows[2:]
    normalized = normalize_rows(data_rows)

    fieldnames = list(normalized[0].keys()) if normalized else []
    with output_path.open("w", encoding="utf-8", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(normalized)

    report_path.parent.mkdir(parents=True, exist_ok=True)
    report = build_report(normalized)
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")

    print(f"Wrote {len(normalized)} normalized reviews to {output_path}")
    print(f"Wrote wrangling report to {report_path}")


if __name__ == "__main__":
    main()
