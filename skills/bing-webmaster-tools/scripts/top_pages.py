#!/usr/bin/env python3
"""
Bing Webmaster Tools - Top Pages Analysis

Top pages with a performance score and tier.

Usage:
    uv run top_pages.py --site "https://example.com"
    uv run top_pages.py --site "https://example.com" --sort-by performance_score
    uv run top_pages.py --site "https://example.com" --days 28 --compare-period
    uv run top_pages.py --site "https://example.com" --output top_pages.csv
"""

import argparse
from collections import Counter
from datetime import date, timedelta

from utils import (
    aggregate_stats,
    calculate_performance_score,
    categorize_tier,
    common_parser,
    format_number,
    format_percentage,
    format_position,
    get_client,
    get_site_url,
    low_ctr,
    parse_args,
    positive_int,
    print_json,
    print_table,
    quick_wins,
    run,
    totals_of,
    truncate_url,
    within_days,
    write_csv,
)

COLUMNS = [
    "page",
    "clicks",
    "impressions",
    "ctr",
    "position",
    "click_position",
    "performance_score",
    "tier",
]
CHANGE_COLUMNS = ["clicks_change", "impressions_change"]


def analyze_pages(rows):
    pages = aggregate_stats(rows, "page")
    for page in pages:
        score = calculate_performance_score(
            page["clicks"], page["impressions"], page["ctr"], page["position"]
        )
        page["performance_score"] = score
        page["tier"] = categorize_tier(score)
    return pages


def add_changes(pages, rows, days):
    """Change against the `days` before the current window."""
    start = (date.today() - timedelta(days=days)).isoformat()
    earlier = [r for r in within_days(rows, days * 2) if r["Date"] < start]
    before = {p["page"]: p for p in aggregate_stats(earlier, "page")}
    for page in pages:
        old = before.get(page["page"], {})
        for field in ("clicks", "impressions"):
            page[f"{field}_change"] = page[field] - old.get(field, 0)


def sort_pages(pages, sort_by):
    if sort_by == "position":  # lower is better; unknown goes last
        return sorted(pages, key=lambda p: p["position"] or float("inf"))
    return sorted(pages, key=lambda p: (p[sort_by], p["impressions"]), reverse=True)


def print_report(pages, limit, sort_by, compare):
    totals = totals_of(pages)
    print("\n📊 Top Pages Summary")
    print("=" * 70)
    print(f"  Total Pages: {len(pages)}")
    print(f"  Total Clicks: {format_number(totals['clicks'])}")
    print(f"  Total Impressions: {format_number(totals['impressions'])}")
    print(f"  Average CTR: {format_percentage(totals['ctr'])}")

    print("\n  📈 Performance Tiers:")
    for tier, count in Counter(p["tier"] for p in pages).most_common():
        print(f"     {tier}: {count} ({count / len(pages) * 100:.1f}%)")

    print(f"\n📄 Top {limit} Pages (sorted by {sort_by})")
    print("-" * 70)
    headers = ["Page", "Score", "Tier", "Clicks", "Impr", "CTR", "Pos"]
    if compare:
        headers += ["Clicks Δ", "Impr Δ"]
    rows = []
    for p in sort_pages(pages, sort_by)[:limit]:
        row = [
            truncate_url(p["page"], 45),
            f"{p['performance_score']:.1f}",
            p["tier"].split(" ")[0],
            format_number(p["clicks"]),
            format_number(p["impressions"]),
            format_percentage(p["ctr"]),
            format_position(p["position"]),
        ]
        if compare:
            row += [f"{p[c]:+,}" for c in CHANGE_COLUMNS]
        rows.append(row)
    print_table(headers, rows, ["l", "r", "c"] + ["r"] * (len(headers) - 3))


def print_tips(pages):
    for title, found in (
        ("🎯 Low CTR Pages (CTR < 2%)", low_ctr(pages)),
        ("⚡ Quick Win Potential (position 11-20)", quick_wins(pages)),
    ):
        if not found:
            continue
        print(f"\n  {title}:")
        for p in found[:3]:
            print(f"     - {truncate_url(p['page'], 60)}")
            print(
                f"       {format_number(p['impressions'])} impr, "
                f"{format_percentage(p['ctr'])} CTR, position {format_position(p['position'])}"
            )


def main():
    parser = argparse.ArgumentParser(
        description="Bing Webmaster Tools - Top Pages Analysis", parents=[common_parser()]
    )
    parser.add_argument("--days", type=positive_int, help="Days back (default: all available)")
    parser.add_argument("--limit", type=positive_int, default=20, help="Pages to show")
    parser.add_argument(
        "--sort-by",
        choices=["clicks", "impressions", "ctr", "position", "performance_score"],
        default="clicks",
    )
    parser.add_argument(
        "--compare-period",
        action="store_true",
        help="Compare with the period before (of --days, default 28)",
    )
    parser.add_argument("--output", "-o", help="Export to CSV file")
    parser.add_argument("--json", action="store_true", help="Output JSON")
    parser.add_argument("--no-tips", action="store_true", help="Hide optimization tips")
    args = parse_args(parser)
    site = get_site_url(args)
    days = args.days or (28 if args.compare_period else None)

    raw = get_client(args).get("GetPageStats", siteUrl=site)
    pages = analyze_pages(within_days(raw, days))
    if args.compare_period:
        add_changes(pages, raw, days)

    columns = COLUMNS + (CHANGE_COLUMNS if args.compare_period else [])
    if args.output:
        write_csv(sort_pages(pages, args.sort_by), args.output, columns)
        return
    if args.json:
        print_json(sort_pages(pages, args.sort_by))
        return

    print(f"\n🏆 Bing Top Pages Analysis - {site}")
    print(f"   Period: {f'last {days} days' if days else 'all available data'}")
    if not pages:
        print("\nNo page data in this period.")
        return
    print_report(pages, args.limit, args.sort_by, args.compare_period)
    if not args.no_tips:
        print_tips(pages)


if __name__ == "__main__":
    run(main)
