#!/usr/bin/env python3
"""
Bing Webmaster Tools - Top Pages Analysis

Comprehensive analysis of top performing pages with scoring and categorization.

Usage:
    # Full top pages report
    uv run --with bing-webmaster-tools,python-dotenv,pandas python top_pages.py \
        --site "https://example.com"

    # Sort by performance score
    uv run python top_pages.py \
        --site "https://example.com" --sort-by performance_score

    # Compare to previous period
    uv run python top_pages.py \
        --site "https://example.com" --compare-period

    # Export to CSV
    uv run python top_pages.py \
        --site "https://example.com" --output top_pages.csv
"""

import argparse
import asyncio
import json
import sys
import os
from datetime import datetime, timedelta
from typing import List, Dict, Optional

# Add scripts directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from utils import (
    load_api_key, get_site_url, add_common_args,
    calculate_performance_score, categorize_tier,
    format_number, format_percentage, format_position,
    truncate_url, print_table
)


async def get_page_stats(client, site_url: str):
    """Get page-level statistics."""
    try:
        stats = await client.traffic.get_page_stats(site_url)
        return stats
    except Exception as e:
        print(f"Error getting page stats: {e}")
        return None


def analyze_pages(stats) -> List[Dict]:
    """Analyze pages and add performance metrics."""
    if not stats:
        return []

    analyzed = []
    for page in stats:
        page_url = getattr(page, 'page', None) or getattr(page, 'url', 'Unknown')
        clicks = getattr(page, 'clicks', 0) or 0
        impressions = getattr(page, 'impressions', 0) or 0
        ctr = clicks / impressions if impressions > 0 else 0
        position = getattr(page, 'avg_click_position', 0) or getattr(page, 'position', 0) or 0

        score = calculate_performance_score(clicks, impressions, ctr, position)
        tier = categorize_tier(score)

        analyzed.append({
            'url': page_url,
            'clicks': clicks,
            'impressions': impressions,
            'ctr': ctr,
            'position': position,
            'performance_score': score,
            'tier': tier
        })

    return analyzed


def print_top_pages_report(pages: List[Dict], limit: int = 20, sort_by: str = 'clicks'):
    """Print formatted top pages report."""
    if not pages:
        print("\nNo page data available.")
        return

    # Sort pages
    sort_key = sort_by if sort_by in pages[0] else 'clicks'
    reverse = True
    if sort_by == 'position':
        reverse = False  # Lower position is better

    sorted_pages = sorted(pages, key=lambda x: x.get(sort_key, 0), reverse=reverse)[:limit]

    # Summary statistics
    total_clicks = sum(p['clicks'] for p in pages)
    total_impressions = sum(p['impressions'] for p in pages)
    avg_ctr = total_clicks / total_impressions if total_impressions > 0 else 0
    avg_position = sum(p['position'] for p in pages) / len(pages) if pages else 0

    print(f"\n📊 Top Pages Summary")
    print("=" * 70)
    print(f"  Total Pages: {len(pages)}")
    print(f"  Total Clicks: {format_number(total_clicks)}")
    print(f"  Total Impressions: {format_number(total_impressions)}")
    print(f"  Average CTR: {format_percentage(avg_ctr)}")
    print(f"  Average Position: {format_position(avg_position)}")

    # Tier breakdown
    tier_counts = {}
    for p in pages:
        tier = p['tier']
        tier_counts[tier] = tier_counts.get(tier, 0) + 1

    print(f"\n  📈 Performance Tiers:")
    for tier, count in sorted(tier_counts.items(), key=lambda x: x[1], reverse=True):
        pct = count / len(pages) * 100
        print(f"     {tier}: {count} ({pct:.1f}%)")

    # Top pages table
    print(f"\n📄 Top {limit} Pages (sorted by {sort_by})")
    print("-" * 70)

    headers = ["Page", "Score", "Tier", "Clicks", "Impr", "CTR", "Pos"]
    rows = []

    for p in sorted_pages:
        rows.append([
            truncate_url(p['url'], 35),
            f"{p['performance_score']:.1f}",
            p['tier'].split(' ')[0],  # Just the emoji
            format_number(p['clicks']),
            format_number(p['impressions']),
            format_percentage(p['ctr']),
            format_position(p['position'])
        ])

    print_table(headers, rows, ['l', 'r', 'c', 'r', 'r', 'r', 'r'])


async def export_to_csv(pages: List[Dict], output_path: str):
    """Export pages data to CSV."""
    try:
        import pandas as pd

        df = pd.DataFrame(pages)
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

    print(f"\n🏆 Bing Top Pages Analysis - {site_url}")
    print("=" * 70)

    async with BingWebmasterClient(api_key=api_key) as client:
        stats = await get_page_stats(client, site_url)

        if not stats:
            print("\nNo page data available.")
            return

        pages = analyze_pages(stats)

        if args.output:
            await export_to_csv(pages, args.output)
        elif args.json:
            print(json.dumps(pages, indent=2, default=str))
        else:
            print_top_pages_report(pages, args.limit, args.sort_by)

            # Show optimization opportunities
            if not args.no_tips:
                print(f"\n💡 Optimization Opportunities:")

                # Low CTR, high impressions
                low_ctr = [p for p in pages if p['impressions'] > 100 and p['ctr'] < 0.02]
                if low_ctr:
                    print(f"\n  🎯 Low CTR Pages (high impressions, CTR < 2%):")
                    for p in sorted(low_ctr, key=lambda x: x['impressions'], reverse=True)[:3]:
                        print(f"     - {truncate_url(p['url'], 50)}")
                        print(f"       {format_number(p['impressions'])} impr, {format_percentage(p['ctr'])} CTR")

                # Position 11-20 (quick wins)
                quick_wins = [p for p in pages if 10 < p['position'] <= 20 and p['impressions'] > 50]
                if quick_wins:
                    print(f"\n  ⚡ Quick Win Potential (position 11-20):")
                    for p in sorted(quick_wins, key=lambda x: x['impressions'], reverse=True)[:3]:
                        print(f"     - {truncate_url(p['url'], 50)}")
                        print(f"       Position {format_position(p['position'])}, {format_number(p['impressions'])} impr")


def main():
    parser = argparse.ArgumentParser(
        description='Bing Webmaster Tools - Top Pages Analysis'
    )
    add_common_args(parser)

    parser.add_argument(
        '--limit', type=int, default=20,
        help='Number of pages to show (default: 20)'
    )
    parser.add_argument(
        '--sort-by',
        choices=['clicks', 'impressions', 'ctr', 'position', 'performance_score'],
        default='clicks',
        help='Sort criteria (default: clicks)'
    )
    parser.add_argument(
        '--compare-period', action='store_true',
        help='Compare to previous period (not yet implemented)'
    )
    parser.add_argument(
        '--output', '-o',
        help='Export to CSV file'
    )
    parser.add_argument(
        '--json', action='store_true',
        help='Output raw JSON data'
    )
    parser.add_argument(
        '--no-tips', action='store_true',
        help='Hide optimization tips'
    )

    args = parser.parse_args()
    asyncio.run(main_async(args))


if __name__ == "__main__":
    main()
