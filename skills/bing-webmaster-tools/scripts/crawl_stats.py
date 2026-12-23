#!/usr/bin/env python3
"""
Bing Webmaster Tools - Crawl Statistics

Bingbot crawl activity and crawl issues.

Usage:
    uv run crawl_stats.py --site "https://example.com"
    uv run crawl_stats.py --site "https://example.com" errors
    uv run crawl_stats.py --site "https://example.com" daily
    uv run crawl_stats.py --site "https://example.com" --output crawl_stats.csv
"""

import argparse
from collections import Counter

from utils import (
    common_parser,
    format_number,
    get_client,
    get_site_url,
    parse_args,
    positive_int,
    print_json,
    print_table,
    run,
    truncate_url,
    within_days,
    write_csv,
)

# Bit flags in the `Issues` field of GetCrawlIssues.
ISSUE_FLAGS = {
    1: "301 redirect",
    2: "302 redirect",
    4: "4xx error",
    8: "5xx error",
    16: "Blocked by robots.txt",
    32: "Contains malware",
    64: "Important URL blocked by robots.txt",
    128: "DNS error",
    256: "Timeout",
}
SUMMED = [
    "CrawledPages",
    "CrawlErrors",
    "Code2xx",
    "Code301",
    "Code302",
    "Code4xx",
    "Code5xx",
    "AllOtherCodes",
    "BlockedByRobotsTxt",
    "ConnectionTimeout",
    "DnsFailures",
    "ContainsMalware",
]
LATEST = ["InIndex", "InLinks"]  # running totals, not daily counts
COLUMNS = ["Date", *SUMMED, *LATEST]


def get_crawl_stats(client, site, days=None):
    rows = within_days(client.get("GetCrawlStats", siteUrl=site), days)
    return sorted(rows, key=lambda r: r.get("Date") or "")


def summarize(rows):
    summary = {name: sum(r.get(name) or 0 for r in rows) for name in SUMMED}
    summary.update({name: rows[-1].get(name, 0) if rows else 0 for name in LATEST})
    summary["days"] = len(rows)
    return summary


def get_crawl_issues(client, site):
    issues = client.get("GetCrawlIssues", siteUrl=site)
    for item in issues:
        flags = item.get("Issues") or 0
        item["IssueNames"] = [name for bit, name in ISSUE_FLAGS.items() if flags & bit]
    return issues


def print_overview(rows):
    if not rows:
        print("\n  No crawl data in this period.")
        return
    summary = summarize(rows)
    print(f"\n  🕷️  Crawl Overview ({rows[0]['Date']} to {rows[-1]['Date']})")
    print("  " + "-" * 40)
    for name, value in summary.items():
        if name == "days":
            continue
        note = " (latest)" if name in LATEST else ""
        print(f"     {name}{note}: {format_number(value)}")
    if summary["days"]:
        average = summary["CrawledPages"] // summary["days"]
        print(f"     Avg Pages/Day: {format_number(average)}")


def print_daily(rows, limit=14):
    if not rows:
        print("\n  No daily crawl data in this period.")
        return
    print("\n  📅 Daily Crawl Activity")
    print("  " + "-" * 40)
    print_table(
        ["Date", "Crawled", "Errors", "2xx", "4xx", "5xx", "In Index"],
        [
            [r["Date"]]
            + [
                format_number(r.get(name) or 0)
                for name in (
                    "CrawledPages",
                    "CrawlErrors",
                    "Code2xx",
                    "Code4xx",
                    "Code5xx",
                    "InIndex",
                )
            ]
            for r in reversed(rows[-limit:])
        ],
    )


def print_issues(issues):
    if not issues:
        print("\n  ✅ Bing reports no crawl issues.")
        return
    print(f"\n  ❌ Crawl Issues ({len(issues)} URLs)")
    print("  " + "-" * 40)
    counts = Counter(name for item in issues for name in item["IssueNames"] or ["Other"])
    print_table(["Issue", "URLs"], [[k, format_number(v)] for k, v in counts.most_common()])
    print("\n  📄 Sample URLs:")
    for item in issues[:10]:
        print(f"     [{item.get('HttpCode')}] {truncate_url(item['Url'], 70)}")
    if len(issues) > 10:
        print(f"     ... and {len(issues) - 10} more")


def main():
    common = common_parser()
    common.add_argument("--days", type=positive_int, help="Days back (default: all available)")
    common.add_argument("--output", "-o", help="Export to CSV file")
    common.add_argument("--json", action="store_true", help="Output JSON")
    common.add_argument("--no-tips", action="store_true", help="Hide tips")

    parser = argparse.ArgumentParser(
        description="Bing Webmaster Tools - Crawl Statistics", parents=[common]
    )
    subparsers = parser.add_subparsers(dest="command")
    subparsers.add_parser("errors", help="Show crawl issues", parents=[common])
    subparsers.add_parser("daily", help="Show daily crawl activity", parents=[common])
    args = parse_args(parser, days=None, output=None, json=False, no_tips=False)
    site = get_site_url(args)
    client = get_client(args)

    if args.command == "errors":
        rows = get_crawl_issues(client, site)
        columns = ["Url", "HttpCode", "Issues", "IssueNames", "InLinks"]
    else:
        rows = get_crawl_stats(client, site, args.days)
        columns = COLUMNS

    if args.output:
        write_csv(rows, args.output, columns)
        return
    if args.json:
        print_json(rows)
        return

    print(f"\n🕷️  Bing Crawl Statistics - {site}")
    print("=" * 60)
    if args.command == "errors":
        print_issues(rows)
    elif args.command == "daily":
        print_daily(rows)
    else:
        print_overview(rows)
        if len(rows) > 1:
            print_daily(rows)
        if not args.no_tips:
            print("\n  💡 Use 'errors' for crawl issues, 'daily' for the day-by-day table.")


if __name__ == "__main__":
    run(main)
