#!/usr/bin/env python3
"""
Bing Webmaster Tools - Search Analytics

Clicks, impressions, CTR and position from Bing search.

Traffic is daily and has no position. Keyword and page data come in weekly
buckets, so --days keeps the buckets dated inside the window.

Usage:
    uv run search_analytics.py --site "https://example.com" --days 30
    uv run search_analytics.py --site "https://example.com" --breakdown keyword
    uv run search_analytics.py --site "https://example.com" --output traffic.csv
"""

import argparse

from utils import (
    aggregate_stats,
    common_parser,
    format_number,
    format_percentage,
    format_position,
    get_client,
    get_site_url,
    parse_args,
    positive_int,
    print_json,
    print_table,
    run,
    totals_of,
    truncate_url,
    within_days,
    write_csv,
)

BREAKDOWNS = {
    "keyword": ("GetQueryStats", "query", "🔑 Top Keywords", "impressions"),
    "page": ("GetPageStats", "page", "📄 Top Pages", "clicks"),
}
COLUMNS = ["clicks", "impressions", "ctr", "position", "click_position"]


def fetch_breakdown(client, site, breakdown, days):
    method, label, _, sort_by = BREAKDOWNS[breakdown]
    rows = within_days(client.get(method, siteUrl=site), days)
    return sorted(
        aggregate_stats(rows, label),
        key=lambda r: (r[sort_by], r["impressions"]),
        reverse=True,
    )


def print_summary(rows, title):
    totals = totals_of(rows)
    print(f"\n📊 {title}")
    print("=" * 60)
    print(f"  📈 Total Clicks: {format_number(totals['clicks'])}")
    print(f"  👁️  Total Impressions: {format_number(totals['impressions'])}")
    print(f"  🎯 Average CTR: {format_percentage(totals['ctr'])}")


def print_breakdown(rows, breakdown, limit):
    _, label, title, _ = BREAKDOWNS[breakdown]
    print(f"\n{title}")
    print("-" * 60)
    if not rows:
        print("No data in this period.")
        return
    table = []
    for row in rows[:limit]:
        name = row[label]
        if label == "page":
            name = truncate_url(name, 50)
        elif len(name) > 40:
            name = name[:37] + "..."
        table.append(
            [
                name,
                format_number(row["clicks"]),
                format_number(row["impressions"]),
                format_percentage(row["ctr"]),
                format_position(row["position"]),
            ]
        )
    print_table([label.title(), "Clicks", "Impressions", "CTR", "Position"], table)


def main():
    parser = argparse.ArgumentParser(
        description="Bing Webmaster Tools - Search Analytics", parents=[common_parser()]
    )
    parser.add_argument("--days", type=positive_int, default=30, help="Days back (default: 30)")
    parser.add_argument("--breakdown", choices=["traffic", "keyword", "page"], default="traffic")
    parser.add_argument("--limit", type=positive_int, default=20, help="Rows to show")
    parser.add_argument("--output", "-o", help="Export to CSV file")
    parser.add_argument("--json", action="store_true", help="Output JSON")
    args = parse_args(parser)
    site = get_site_url(args)
    client = get_client(args)

    if args.breakdown == "traffic":
        rows = within_days(client.get("GetRankAndTrafficStats", siteUrl=site), args.days)
        columns = ["Date", "Clicks", "Impressions"]
    else:
        rows = fetch_breakdown(client, site, args.breakdown, args.days)
        columns = [BREAKDOWNS[args.breakdown][1], *COLUMNS]

    if args.output:
        write_csv(rows, args.output, columns)
        return
    if args.json:
        print_json(rows)
        return

    print(f"\n🔍 Bing Search Analytics - {site}")
    print(f"   Period: last {args.days} days")
    if args.breakdown == "traffic":
        print_summary(rows, "Traffic Summary")
        print(f"  📅 Days with data: {len(rows)}")
        keywords = fetch_breakdown(client, site, "keyword", args.days)
        print_breakdown(keywords, "keyword", args.limit)
    else:
        print_summary(rows, f"{args.breakdown.title()} Performance")
        print_breakdown(rows, args.breakdown, args.limit)


if __name__ == "__main__":
    run(main)
