#!/usr/bin/env python3
"""
Bing Webmaster Tools - Comprehensive SEO Report

Usage:
    uv run comprehensive_report.py --site "https://example.com"
    uv run comprehensive_report.py --site "https://example.com" --output-dir ./bing_report/
"""

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

import backlinks
import crawl_stats
import sitemaps
from utils import (
    BingError,
    aggregate_stats,
    common_parser,
    format_number,
    format_percentage,
    format_position,
    get_client,
    get_quota,
    get_site_url,
    low_ctr,
    parse_args,
    positive_int,
    print_json,
    run,
    totals_of,
    truncate_url,
    within_days,
    write_csv,
)

# CSV file per section, with its columns.
STAT_COLUMNS = ["clicks", "impressions", "ctr", "position", "click_position"]
EXPORTS = {
    "traffic": ("traffic.csv", ["Date", "Clicks", "Impressions"]),
    "pages": ("pages.csv", ["page", *STAT_COLUMNS]),
    "queries": ("keywords.csv", ["query", *STAT_COLUMNS]),
    "sitemaps": (
        "sitemaps.csv",
        ["Url", "Type", "Status", "Submitted", "LastCrawled", "UrlCount", "FileSize"],
    ),
    "crawl_stats": ("crawl_stats.csv", crawl_stats.COLUMNS),
    "crawl_issues": ("crawl_issues.csv", ["Url", "HttpCode", "IssueNames", "InLinks"]),
    "linked_pages": ("linked_pages.csv", ["Url", "Count"]),
}


def gather(client, site, days):
    """Fetch every section. A failed section is None and listed in `errors`."""

    def stats(method, label):
        rows = within_days(client.get(method, siteUrl=site), days)
        items = aggregate_stats(rows, label)
        return sorted(items, key=lambda r: (r["clicks"], r["impressions"]), reverse=True)

    sections = {
        "traffic": lambda: within_days(client.get("GetRankAndTrafficStats", siteUrl=site), days),
        "pages": lambda: stats("GetPageStats", "page"),
        "queries": lambda: stats("GetQueryStats", "query"),
        "sitemaps": lambda: sitemaps.list_sitemaps(client, site),
        "crawl_stats": lambda: crawl_stats.get_crawl_stats(client, site, days),
        "crawl_issues": lambda: crawl_stats.get_crawl_issues(client, site),
        "linked_pages": lambda: backlinks.get_linked_pages(client, site),
        "submission_quota": lambda: get_quota(client, site),
    }
    data = {
        "site_url": site,
        "generated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "days": days,
        "errors": {},
    }
    for name, fetch in sections.items():
        try:
            data[name] = fetch()
        except BingError as error:
            data[name] = None
            data["errors"][name] = str(error)
            print(f"⚠️  {name}: {error}", file=sys.stderr)
    return data


def recommendations(data):
    found = []
    pages = low_ctr(data["pages"] or [])
    if pages:
        found.append(f"📝 {len(pages)} pages have low CTR - improve titles/descriptions")
    broken = [s for s in data["sitemaps"] or [] if s.get("Status") != "Success"]
    if broken:
        found.append(f"🗺️ {len(broken)} sitemap(s) are not in Success state")
    if data["sitemaps"] == []:
        found.append("🗺️ No sitemap submitted")
    if data["crawl_issues"]:
        found.append(f"🕷️ {len(data['crawl_issues'])} URLs have crawl issues")
    return found


def summarize(data):
    """Totals and row counts for summary.json."""
    summary = {k: data[k] for k in ("site_url", "generated_at", "days", "errors")}
    summary["rows"] = {name: None if data[name] is None else len(data[name]) for name in EXPORTS}
    summary["traffic_totals"] = None if data["traffic"] is None else totals_of(data["traffic"])
    summary["crawl_totals"] = (
        None if data["crawl_stats"] is None else crawl_stats.summarize(data["crawl_stats"])
    )
    summary["submission_quota_remaining"] = data["submission_quota"]
    summary["recommendations"] = recommendations(data)
    return summary


def export_report(data, output_dir):
    """One CSV per section that has rows, plus summary.json."""
    path = Path(output_dir)
    path.mkdir(parents=True, exist_ok=True)
    (path / "summary.json").write_text(
        json.dumps(summarize(data), indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print(f"Wrote {path / 'summary.json'}")
    for name, (filename, columns) in EXPORTS.items():
        if data[name]:
            write_csv(data[name], path / filename, columns)
        else:
            # Do not leave an earlier run's file looking like today's data.
            (path / filename).unlink(missing_ok=True)
            reason = "failed" if data[name] is None else "has no data"
            print(f"Skipped {filename}: {name} {reason}")


def heading(title):
    print(f"\n{title}")
    print("-" * 50)


def print_report(data):
    days = data["days"]
    print("\n" + "=" * 70)
    print("  📊 BING WEBMASTER TOOLS - COMPREHENSIVE SEO REPORT")
    print("=" * 70)
    print(f"  Site: {data['site_url']}")
    print(f"  Generated: {data['generated_at']}")
    print(f"  Period: {f'last {days} days' if days else 'all available data'}")

    def section(name, title, show):
        heading(title)
        if data[name] is None:
            print("  Request failed.")
        elif not data[name]:
            print("  No data.")
        else:
            show(data[name])

    def show_traffic(rows):
        totals = totals_of(rows)
        print(f"  Total Clicks: {format_number(totals['clicks'])}")
        print(f"  Total Impressions: {format_number(totals['impressions'])}")
        print(f"  Average CTR: {format_percentage(totals['ctr'])}")

    def show_stats(label):
        def show(rows):
            for number, row in enumerate(rows[:10], 1):
                name = row[label]
                if label == "page":
                    name = truncate_url(name, 60)
                print(f"  {number}. {name}")
                print(
                    f"     Pos: {format_position(row['position'])} | "
                    f"Clicks: {format_number(row['clicks'])} | "
                    f"Impr: {format_number(row['impressions'])}"
                )

        return show

    def show_sitemaps(rows):
        health = sitemaps.check_health(rows)
        print(f"  Total Sitemaps: {health['total_sitemaps']}")
        print(f"  Total URLs: {format_number(health['total_urls'])}")
        print(f"  Healthy: {health['healthy']} | Needs Attention: {health['needs_attention']}")

    def show_crawl(rows):
        totals = crawl_stats.summarize(rows)
        for name in ("CrawledPages", "CrawlErrors", "Code4xx", "Code5xx", "InIndex", "InLinks"):
            print(f"  {name}: {format_number(totals[name])}")

    def show_issues(rows):
        print(f"  URLs with issues: {format_number(len(rows))}")

    def show_links(rows):
        print(f"  Linked pages: {format_number(len(rows))}")
        print(f"  Inbound links: {format_number(sum(r['Count'] for r in rows))}")

    def show_quota(quota):
        print(f"  Remaining today: {format_number(quota['DailyQuota'])}")
        print(f"  Remaining this month: {format_number(quota['MonthlyQuota'])}")

    section("traffic", "📈 TRAFFIC SUMMARY", show_traffic)
    section("pages", "📄 TOP PAGES", show_stats("page"))
    section("queries", "🔑 TOP KEYWORDS", show_stats("query"))
    section("sitemaps", "🗺️ SITEMAPS", show_sitemaps)
    section("crawl_stats", "🕷️ CRAWL STATISTICS", show_crawl)
    section("crawl_issues", "⚠️ CRAWL ISSUES", show_issues)
    section("linked_pages", "🔗 BACKLINKS", show_links)
    section("submission_quota", "📤 URL SUBMISSION QUOTA", show_quota)

    heading("💡 KEY INSIGHTS & RECOMMENDATIONS")
    for item in recommendations(data) or ["No immediate action items identified."]:
        print(f"  {item}")


def main():
    parser = argparse.ArgumentParser(
        description="Bing Webmaster Tools - Comprehensive SEO Report", parents=[common_parser()]
    )
    parser.add_argument("--days", type=positive_int, help="Days back (default: all available)")
    parser.add_argument("--output-dir", "-o", help="Export report to a directory")
    parser.add_argument("--json", action="store_true", help="Output JSON")
    args = parse_args(parser)

    data = gather(get_client(args), get_site_url(args), args.days)
    if args.output_dir:
        export_report(data, args.output_dir)
    elif args.json:
        print_json(data)
    else:
        print_report(data)
    return 1 if data["errors"] else 0


if __name__ == "__main__":
    run(main)
