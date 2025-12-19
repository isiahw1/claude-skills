#!/usr/bin/env python3
"""
Bing Webmaster Tools - Search Analytics

Query Bing search performance data including clicks, impressions, CTR, and position.

Usage:
    # Get traffic stats for last 30 days
    uv run --with bing-webmaster-tools,python-dotenv,pandas python search_analytics.py \
        --site "https://example.com" --days 30

    # Get keyword breakdown
    uv run python search_analytics.py \
        --site "https://example.com" --days 30 --breakdown keyword

    # Export to CSV
    uv run python search_analytics.py \
        --site "https://example.com" --days 30 --output traffic.csv
"""

import argparse
import asyncio
import json
import sys
import os
from datetime import datetime, timedelta
from typing import Optional

# Add scripts directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from utils import (
    load_api_key, get_site_url, add_common_args, get_date_range,
    format_number, format_percentage, format_position, print_table
)


async def get_traffic_stats(client, site_url: str, days: int = 30):
    """Get rank and traffic statistics."""
    try:
        stats = await client.traffic.get_rank_and_traffic_stats(site_url)
        return stats
    except Exception as e:
        print(f"Error getting traffic stats: {e}")
        return None


async def get_query_stats(client, site_url: str, days: int = 30):
    """Get keyword/query statistics."""
    try:
        stats = await client.traffic.get_query_stats(site_url)
        return stats
    except Exception as e:
        print(f"Error getting query stats: {e}")
        return None


async def get_page_stats(client, site_url: str, days: int = 30):
    """Get page-level statistics."""
    try:
        stats = await client.traffic.get_page_stats(site_url)
        return stats
    except Exception as e:
        print(f"Error getting page stats: {e}")
        return None


def print_summary(stats, title: str = "Traffic Summary"):
    """Print a summary of traffic stats."""
    print(f"\n📊 {title}")
    print("=" * 60)

    if not stats:
        print("No data available.")
        return

    # Handle different response formats
    if isinstance(stats, list):
        total_clicks = sum(getattr(s, 'clicks', 0) or 0 for s in stats)
        total_impressions = sum(getattr(s, 'impressions', 0) or 0 for s in stats)
        avg_ctr = total_clicks / total_impressions if total_impressions > 0 else 0
        avg_position = sum(getattr(s, 'avg_click_position', 0) or 0 for s in stats) / len(stats) if stats else 0

        print(f"\n  📈 Total Clicks: {format_number(total_clicks)}")
        print(f"  👁️  Total Impressions: {format_number(total_impressions)}")
        print(f"  🎯 Average CTR: {format_percentage(avg_ctr)}")
        print(f"  📍 Average Position: {format_position(avg_position)}")
        print(f"\n  📅 Data points: {len(stats)}")
    else:
        # Single stats object
        clicks = getattr(stats, 'clicks', 0) or 0
        impressions = getattr(stats, 'impressions', 0) or 0
        ctr = clicks / impressions if impressions > 0 else 0

        print(f"\n  📈 Clicks: {format_number(clicks)}")
        print(f"  👁️  Impressions: {format_number(impressions)}")
        print(f"  🎯 CTR: {format_percentage(ctr)}")


def print_keyword_breakdown(stats):
    """Print keyword breakdown table."""
    if not stats:
        print("\nNo keyword data available.")
        return

    print("\n🔑 Top Keywords")
    print("-" * 60)

    # Sort by impressions
    sorted_stats = sorted(
        stats,
        key=lambda x: getattr(x, 'impressions', 0) or 0,
        reverse=True
    )[:20]

    headers = ["Keyword", "Clicks", "Impressions", "CTR", "Position"]
    rows = []

    for s in sorted_stats:
        query = getattr(s, 'query', 'N/A')
        clicks = getattr(s, 'clicks', 0) or 0
        impressions = getattr(s, 'impressions', 0) or 0
        ctr = clicks / impressions if impressions > 0 else 0
        position = getattr(s, 'avg_click_position', 0) or 0

        # Truncate long keywords
        if len(query) > 40:
            query = query[:37] + "..."

        rows.append([
            query,
            format_number(clicks),
            format_number(impressions),
            format_percentage(ctr),
            format_position(position)
        ])

    print_table(headers, rows, ['l', 'r', 'r', 'r', 'r'])


def print_page_breakdown(stats):
    """Print page breakdown table."""
    if not stats:
        print("\nNo page data available.")
        return

    print("\n📄 Top Pages")
    print("-" * 60)

    # Sort by clicks
    sorted_stats = sorted(
        stats,
        key=lambda x: getattr(x, 'clicks', 0) or 0,
        reverse=True
    )[:20]

    headers = ["Page", "Clicks", "Impressions", "CTR"]
    rows = []

    for s in sorted_stats:
        page = getattr(s, 'page', 'N/A')
        clicks = getattr(s, 'clicks', 0) or 0
        impressions = getattr(s, 'impressions', 0) or 0
        ctr = clicks / impressions if impressions > 0 else 0

        # Truncate long URLs
        if len(page) > 50:
            page = "..." + page[-47:]

        rows.append([
            page,
            format_number(clicks),
            format_number(impressions),
            format_percentage(ctr)
        ])

    print_table(headers, rows, ['l', 'r', 'r', 'r'])


async def export_to_csv(stats, output_path: str, breakdown_type: str = 'traffic'):
    """Export stats to CSV file."""
    try:
        import pandas as pd

        if not stats:
            print("No data to export.")
            return

        # Convert to list of dicts
        data = []
        for s in stats if isinstance(stats, list) else [stats]:
            row = {}
            for attr in dir(s):
                if not attr.startswith('_'):
                    value = getattr(s, attr)
                    if not callable(value):
                        row[attr] = value
            data.append(row)

        df = pd.DataFrame(data)
        df.to_csv(output_path, index=False)
        print(f"\n✅ Data exported to {output_path}")
        print(f"   Rows: {len(df)}")

    except ImportError:
        print("\n❌ pandas required for CSV export. Install with: pip install pandas")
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

    print(f"\n🔍 Bing Search Analytics - {site_url}")
    print(f"   Period: Last {args.days} days")
    print("=" * 60)

    async with BingWebmasterClient(api_key=api_key) as client:
        if args.breakdown == 'keyword':
            stats = await get_query_stats(client, site_url, args.days)
            if args.output:
                await export_to_csv(stats, args.output, 'keyword')
            else:
                print_summary(stats, "Keyword Performance")
                print_keyword_breakdown(stats)

        elif args.breakdown == 'page':
            stats = await get_page_stats(client, site_url, args.days)
            if args.output:
                await export_to_csv(stats, args.output, 'page')
            else:
                print_summary(stats, "Page Performance")
                print_page_breakdown(stats)

        else:
            # Default: overall traffic
            stats = await get_traffic_stats(client, site_url, args.days)
            if args.output:
                await export_to_csv(stats, args.output, 'traffic')
            else:
                print_summary(stats)

                # Also show top keywords
                if not args.json:
                    query_stats = await get_query_stats(client, site_url, args.days)
                    print_keyword_breakdown(query_stats)

        if args.json:
            # Output raw JSON
            if stats:
                import json
                data = [s.__dict__ if hasattr(s, '__dict__') else s for s in (stats if isinstance(stats, list) else [stats])]
                print(json.dumps(data, indent=2, default=str))


def main():
    parser = argparse.ArgumentParser(
        description='Bing Webmaster Tools - Search Analytics'
    )
    add_common_args(parser)

    parser.add_argument(
        '--days', type=int, default=30,
        help='Number of days to analyze (default: 30)'
    )
    parser.add_argument(
        '--breakdown', choices=['traffic', 'keyword', 'page'],
        default='traffic',
        help='Type of breakdown (default: traffic)'
    )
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
