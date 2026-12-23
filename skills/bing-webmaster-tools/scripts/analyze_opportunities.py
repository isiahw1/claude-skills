#!/usr/bin/env python3
"""
Bing Webmaster Tools - Content Optimization Opportunities

Usage:
    uv run analyze_opportunities.py --site "https://example.com"
    uv run analyze_opportunities.py --site "https://example.com" --output opportunities.csv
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
    low_ctr,
    parse_args,
    positive_int,
    print_json,
    print_table,
    quick_wins,
    run,
    truncate_url,
    within_days,
    write_csv,
)

COLUMNS = [
    "category",
    "url_or_keyword",
    "impressions",
    "clicks",
    "ctr",
    "position",
    "priority",
    "recommendation",
]


def opportunity(category, name, row, high, recommendation):
    return {
        "category": category,
        "url_or_keyword": name,
        "impressions": row["impressions"],
        "clicks": row["clicks"],
        "ctr": row["ctr"],
        "position": row["position"],
        "priority": "high" if high else "medium",
        "recommendation": recommendation,
    }


def find_low_ctr(pages):
    return [
        opportunity(
            "low_ctr",
            r["page"],
            r,
            r["impressions"] > 500,
            "Improve the title tag and meta description to raise CTR",
        )
        for r in low_ctr(pages)
    ]


def find_quick_wins(pages):
    return [
        opportunity(
            "quick_win",
            r["page"],
            r,
            r["position"] < 15,
            f"Improve content and links to move from position {r['position']:.0f} to page 1",
        )
        for r in quick_wins(pages)
    ]


def find_keywords(queries):
    rows = [r for r in queries if r["impressions"] > 100 and (r["position"] or 0) > 10]
    return [
        opportunity(
            "keyword",
            r["query"],
            r,
            r["impressions"] > 500,
            f'Create or optimize content for "{r["query"][:50]}"',
        )
        for r in sorted(rows, key=lambda r: r["impressions"], reverse=True)
    ]


def print_section(title, label, items):
    if not items:
        return
    print(f"\n{title}")
    print("-" * 60)
    print_table(
        [label, "Impressions", "CTR", "Position", "Priority"],
        [
            [
                truncate_url(o["url_or_keyword"], 45),
                format_number(o["impressions"]),
                format_percentage(o["ctr"]),
                format_position(o["position"]),
                o["priority"].upper(),
            ]
            for o in items[:10]
        ],
        ["l", "r", "r", "r", "c"],
    )


def main():
    parser = argparse.ArgumentParser(
        description="Bing Webmaster Tools - Content Optimization Opportunities",
        parents=[common_parser()],
    )
    parser.add_argument("--days", type=positive_int, help="Days back (default: all available)")
    parser.add_argument("--output", "-o", help="Export to CSV file")
    parser.add_argument("--json", action="store_true", help="Output JSON")
    args = parse_args(parser)
    site = get_site_url(args)
    client = get_client(args)

    pages = aggregate_stats(
        within_days(client.get("GetPageStats", siteUrl=site), args.days), "page"
    )
    queries = aggregate_stats(
        within_days(client.get("GetQueryStats", siteUrl=site), args.days), "query"
    )
    ctr_items, win_items, keyword_items = (
        find_low_ctr(pages),
        find_quick_wins(pages),
        find_keywords(queries),
    )
    everything = ctr_items + win_items + keyword_items

    if args.output:
        write_csv(everything, args.output, COLUMNS)
        return
    if args.json:
        print_json(
            {
                "low_ctr": ctr_items[:20],
                "quick_wins": win_items[:20],
                "keywords": keyword_items[:20],
            }
        )
        return

    print(f"\n📈 Bing Content Optimization Analysis - {site}")
    print("=" * 60)
    print(f"  Analyzed: {len(pages)} pages, {len(queries)} keywords")
    print(f"  Total Opportunities: {len(everything)}")
    print(f"  High Priority: {sum(o['priority'] == 'high' for o in everything)}")
    print(
        f"  Categories: CTR ({len(ctr_items)}), Quick Wins ({len(win_items)}), "
        f"Keywords ({len(keyword_items)})"
    )
    print_section("🎯 Low CTR (improve titles/descriptions)", "Page", ctr_items)
    print_section("⚡ Quick Wins (move to page 1)", "Page", win_items)
    print_section("🔑 Keywords (create/optimize content)", "Keyword", keyword_items)


if __name__ == "__main__":
    run(main)
