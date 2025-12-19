#!/usr/bin/env python3
"""
Bing Webmaster Tools - Content Optimization Opportunities

Find pages with optimization potential based on traffic patterns.

Usage:
    # Generate opportunities report
    uv run --with bing-webmaster-tools,python-dotenv,pandas python analyze_opportunities.py \
        --site "https://example.com"

    # Export to CSV
    uv run python analyze_opportunities.py \
        --site "https://example.com" --output opportunities.csv
"""

import argparse
import asyncio
import json
import sys
import os
from typing import List, Dict

# Add scripts directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from utils import (
    load_api_key, get_site_url, add_common_args,
    calculate_performance_score, categorize_tier,
    format_number, format_percentage, format_position,
    truncate_url, print_table
)


async def get_traffic_data(client, site_url: str):
    """Get traffic data for analysis."""
    page_stats = None
    query_stats = None

    try:
        page_stats = await client.traffic.get_page_stats(site_url)
    except Exception as e:
        print(f"Warning: Could not get page stats: {e}")

    try:
        query_stats = await client.traffic.get_query_stats(site_url)
    except Exception as e:
        print(f"Warning: Could not get query stats: {e}")

    return page_stats, query_stats


def find_low_ctr_opportunities(page_stats) -> List[Dict]:
    """
    Find pages with high impressions but low CTR.
    These are candidates for title/meta description optimization.
    """
    opportunities = []

    if not page_stats:
        return opportunities

    for page in page_stats:
        impressions = getattr(page, 'impressions', 0) or 0
        clicks = getattr(page, 'clicks', 0) or 0
        ctr = clicks / impressions if impressions > 0 else 0
        position = getattr(page, 'avg_click_position', 0) or 0
        url = getattr(page, 'page', None) or getattr(page, 'url', 'Unknown')

        # High impressions (>100), low CTR (<2%), decent position (<20)
        if impressions > 100 and ctr < 0.02 and position < 20:
            opportunities.append({
                'type': 'low_ctr',
                'url': url,
                'impressions': impressions,
                'clicks': clicks,
                'ctr': ctr,
                'position': position,
                'priority': 'high' if impressions > 500 else 'medium',
                'recommendation': 'Improve title tag and meta description to increase CTR'
            })

    return sorted(opportunities, key=lambda x: x['impressions'], reverse=True)


def find_quick_win_opportunities(page_stats) -> List[Dict]:
    """
    Find pages ranking position 11-20 with good impressions.
    These are "quick wins" - small improvements could move them to page 1.
    """
    opportunities = []

    if not page_stats:
        return opportunities

    for page in page_stats:
        impressions = getattr(page, 'impressions', 0) or 0
        clicks = getattr(page, 'clicks', 0) or 0
        ctr = clicks / impressions if impressions > 0 else 0
        position = getattr(page, 'avg_click_position', 0) or 0
        url = getattr(page, 'page', None) or getattr(page, 'url', 'Unknown')

        # Position 11-20, decent impressions (>50)
        if 10 < position <= 20 and impressions > 50:
            opportunities.append({
                'type': 'quick_win',
                'url': url,
                'impressions': impressions,
                'clicks': clicks,
                'ctr': ctr,
                'position': position,
                'priority': 'high' if position < 15 else 'medium',
                'recommendation': f'Improve content/backlinks to move from position {position:.0f} to page 1'
            })

    return sorted(opportunities, key=lambda x: x['position'])


def find_keyword_opportunities(query_stats) -> List[Dict]:
    """
    Find keywords with ranking potential.
    """
    opportunities = []

    if not query_stats:
        return opportunities

    for query in query_stats:
        impressions = getattr(query, 'impressions', 0) or 0
        clicks = getattr(query, 'clicks', 0) or 0
        position = getattr(query, 'avg_click_position', 0) or 0
        keyword = getattr(query, 'query', None) or getattr(query, 'keyword', 'Unknown')

        # High impressions, not in top 10
        if impressions > 100 and position > 10:
            opportunities.append({
                'type': 'keyword',
                'keyword': keyword,
                'impressions': impressions,
                'clicks': clicks,
                'position': position,
                'priority': 'high' if impressions > 500 else 'medium',
                'recommendation': f'Create/optimize content for "{keyword[:50]}"'
            })

    return sorted(opportunities, key=lambda x: x['impressions'], reverse=True)


def print_opportunities_report(
    low_ctr: List[Dict],
    quick_wins: List[Dict],
    keywords: List[Dict]
):
    """Print formatted opportunities report."""

    total_opps = len(low_ctr) + len(quick_wins) + len(keywords)
    high_priority = sum(1 for o in low_ctr + quick_wins + keywords if o.get('priority') == 'high')

    print(f"\n📈 Optimization Opportunities Summary")
    print("=" * 60)
    print(f"  Total Opportunities: {total_opps}")
    print(f"  High Priority: {high_priority}")
    print(f"  Categories: CTR ({len(low_ctr)}), Quick Wins ({len(quick_wins)}), Keywords ({len(keywords)})")

    # Low CTR opportunities
    if low_ctr:
        print(f"\n🎯 Low CTR Opportunities (improve titles/descriptions)")
        print("-" * 60)
        headers = ["Page", "Impressions", "CTR", "Position", "Priority"]
        rows = []
        for o in low_ctr[:10]:
            rows.append([
                truncate_url(o['url'], 35),
                format_number(o['impressions']),
                format_percentage(o['ctr']),
                format_position(o['position']),
                o['priority'].upper()
            ])
        print_table(headers, rows, ['l', 'r', 'r', 'r', 'c'])

    # Quick win opportunities
    if quick_wins:
        print(f"\n⚡ Quick Win Opportunities (move to page 1)")
        print("-" * 60)
        headers = ["Page", "Position", "Impressions", "Priority"]
        rows = []
        for o in quick_wins[:10]:
            rows.append([
                truncate_url(o['url'], 40),
                format_position(o['position']),
                format_number(o['impressions']),
                o['priority'].upper()
            ])
        print_table(headers, rows, ['l', 'r', 'r', 'c'])

    # Keyword opportunities
    if keywords:
        print(f"\n🔑 Keyword Opportunities (create/optimize content)")
        print("-" * 60)
        headers = ["Keyword", "Position", "Impressions", "Priority"]
        rows = []
        for o in keywords[:10]:
            keyword = o['keyword'][:35] + "..." if len(o['keyword']) > 35 else o['keyword']
            rows.append([
                keyword,
                format_position(o['position']),
                format_number(o['impressions']),
                o['priority'].upper()
            ])
        print_table(headers, rows, ['l', 'r', 'r', 'c'])

    # Action items
    print(f"\n✅ Recommended Actions:")
    if low_ctr:
        print(f"  1. Review and improve title tags for top {min(5, len(low_ctr))} low-CTR pages")
    if quick_wins:
        print(f"  2. Add internal links and content to {min(5, len(quick_wins))} quick-win pages")
    if keywords:
        print(f"  3. Create or optimize content for top {min(5, len(keywords))} keyword opportunities")


async def export_opportunities(
    low_ctr: List[Dict],
    quick_wins: List[Dict],
    keywords: List[Dict],
    output_path: str
):
    """Export all opportunities to CSV."""
    try:
        import pandas as pd

        # Combine all opportunities
        all_opps = []

        for o in low_ctr:
            all_opps.append({
                'category': 'low_ctr',
                'url_or_keyword': o['url'],
                'impressions': o['impressions'],
                'clicks': o['clicks'],
                'ctr': o['ctr'],
                'position': o['position'],
                'priority': o['priority'],
                'recommendation': o['recommendation']
            })

        for o in quick_wins:
            all_opps.append({
                'category': 'quick_win',
                'url_or_keyword': o['url'],
                'impressions': o['impressions'],
                'clicks': o['clicks'],
                'ctr': o['ctr'],
                'position': o['position'],
                'priority': o['priority'],
                'recommendation': o['recommendation']
            })

        for o in keywords:
            all_opps.append({
                'category': 'keyword',
                'url_or_keyword': o['keyword'],
                'impressions': o['impressions'],
                'clicks': o['clicks'],
                'ctr': 0,
                'position': o['position'],
                'priority': o['priority'],
                'recommendation': o['recommendation']
            })

        df = pd.DataFrame(all_opps)
        df.to_csv(output_path, index=False)
        print(f"\n✅ Opportunities exported to {output_path}")
        print(f"   Total rows: {len(df)}")

    except ImportError:
        print("\n❌ pandas required for CSV export.")
    except Exception as e:
        print(f"\n❌ Error exporting: {e}")


async def main_async(args):
    """Main async function."""
    from bing_webmaster_tools import BingWebmasterClient

    api_key = load_api_key(args.api_key)
    site_url = get_site_url(args.site)

    if not site_url:
        print("❌ Site URL required. Use --site or set BING_SITE_URL env var.")
        return

    print(f"\n📈 Bing Content Optimization Analysis - {site_url}")
    print("=" * 60)

    async with BingWebmasterClient(api_key=api_key) as client:
        print("\n  Fetching traffic data...")
        page_stats, query_stats = await get_traffic_data(client, site_url)

        if not page_stats and not query_stats:
            print("\n  No traffic data available for analysis.")
            return

        print("  Analyzing opportunities...")

        low_ctr = find_low_ctr_opportunities(page_stats) if page_stats else []
        quick_wins = find_quick_win_opportunities(page_stats) if page_stats else []
        keywords = find_keyword_opportunities(query_stats) if query_stats else []

        if args.output:
            await export_opportunities(low_ctr, quick_wins, keywords, args.output)
        elif args.json:
            data = {
                'low_ctr': low_ctr[:20],
                'quick_wins': quick_wins[:20],
                'keywords': keywords[:20]
            }
            print(json.dumps(data, indent=2, default=str))
        else:
            print_opportunities_report(low_ctr, quick_wins, keywords)


def main():
    parser = argparse.ArgumentParser(
        description='Bing Webmaster Tools - Content Optimization Opportunities'
    )
    add_common_args(parser)

    parser.add_argument(
        '--output', '-o',
        help='Export to CSV file'
    )
    parser.add_argument(
        '--json', action='store_true',
        help='Output raw JSON data'
    )

    args = parser.parse_args()
    asyncio.run(main_async(args))


if __name__ == "__main__":
    main()
