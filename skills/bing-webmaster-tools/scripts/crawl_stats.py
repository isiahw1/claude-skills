#!/usr/bin/env python3
"""
Bing Webmaster Tools - Crawl Statistics

Monitor Bingbot crawling activity, errors, and performance.
This is a Bing-specific feature not available in Google Search Console.

Usage:
    # Get crawl stats overview
    uv run --with bing-webmaster-tools,python-dotenv python crawl_stats.py \
        --site "https://example.com"

    # Get crawl errors
    uv run python crawl_stats.py \
        --site "https://example.com" errors

    # Get daily crawl activity
    uv run python crawl_stats.py \
        --site "https://example.com" daily

    # Export to CSV
    uv run python crawl_stats.py \
        --site "https://example.com" --output crawl_stats.csv
"""

import argparse
import asyncio
import json
import sys
import os
from typing import List, Dict, Optional

# Add scripts directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from utils import (
    load_api_key, get_site_url, add_common_args,
    format_number, print_table
)


async def get_crawl_stats(client, site_url: str):
    """Get crawl statistics."""
    try:
        stats = await client.crawl.get_crawl_stats(site_url)
        return stats
    except AttributeError:
        # Try alternative method names
        try:
            stats = await client.traffic.get_crawl_stats(site_url)
            return stats
        except Exception:
            pass
    except Exception as e:
        print(f"Error getting crawl stats: {e}")
    return None


async def get_crawl_errors(client, site_url: str):
    """Get crawl errors."""
    try:
        # Try different possible method names
        errors = await client.crawl.get_crawl_issues(site_url)
        return errors
    except AttributeError:
        try:
            errors = await client.url_info.get_url_info(site_url)
            return errors
        except Exception:
            pass
    except Exception as e:
        print(f"Error getting crawl errors: {e}")
    return None


def print_crawl_overview(stats):
    """Print crawl statistics overview."""
    if not stats:
        print("\n  No crawl data available.")
        print("  Note: Crawl stats may take time to populate for new sites.")
        return

    print(f"\n  🕷️  Crawl Overview")
    print(f"  " + "-" * 40)

    # Handle both list and single object responses
    if isinstance(stats, list):
        total_crawled = sum(getattr(s, 'pages_crawled', 0) or 0 for s in stats)
        total_errors = sum(getattr(s, 'crawl_errors', 0) or 0 for s in stats)
        data_points = len(stats)

        print(f"     Total Pages Crawled: {format_number(total_crawled)}")
        print(f"     Total Crawl Errors: {format_number(total_errors)}")
        print(f"     Data Points: {data_points}")

        if data_points > 0:
            avg_crawled = total_crawled / data_points
            print(f"     Avg Pages/Day: {format_number(int(avg_crawled))}")
    else:
        # Single stats object
        for attr in ['pages_crawled', 'crawl_errors', 'avg_download_time',
                     'total_pages', 'blocked_pages', 'other_codes']:
            value = getattr(stats, attr, None)
            if value is not None:
                label = attr.replace('_', ' ').title()
                if 'time' in attr.lower():
                    print(f"     {label}: {value}ms")
                else:
                    print(f"     {label}: {format_number(value)}")


def print_crawl_errors(errors):
    """Print crawl errors table."""
    if not errors:
        print("\n  ✅ No crawl errors found!")
        return

    print(f"\n  ❌ Crawl Errors")
    print(f"  " + "-" * 40)

    if isinstance(errors, list):
        # Group by error type
        error_counts = {}
        for e in errors:
            error_type = getattr(e, 'error_type', None) or getattr(e, 'http_code', 'Unknown')
            error_counts[error_type] = error_counts.get(error_type, 0) + 1

        headers = ["Error Type", "Count"]
        rows = [[str(k), format_number(v)] for k, v in sorted(error_counts.items(), key=lambda x: x[1], reverse=True)]
        print_table(headers, rows, ['l', 'r'])

        # Show sample URLs for top errors
        print(f"\n  📄 Sample Error URLs:")
        shown = 0
        for e in errors[:10]:
            url = getattr(e, 'url', None)
            error_type = getattr(e, 'error_type', None) or getattr(e, 'http_code', 'Unknown')
            if url:
                print(f"     [{error_type}] {url[:60]}...")
                shown += 1
        if len(errors) > shown:
            print(f"     ... and {len(errors) - shown} more")
    else:
        print(f"     Error data: {errors}")


def print_daily_crawl(stats):
    """Print daily crawl activity."""
    if not stats or not isinstance(stats, list):
        print("\n  No daily crawl data available.")
        return

    print(f"\n  📅 Daily Crawl Activity")
    print(f"  " + "-" * 40)

    headers = ["Date", "Pages Crawled", "Errors", "Avg Time (ms)"]
    rows = []

    for s in sorted(stats, key=lambda x: getattr(x, 'date', ''), reverse=True)[:14]:
        date = getattr(s, 'date', 'N/A')
        crawled = getattr(s, 'pages_crawled', 0) or 0
        errors = getattr(s, 'crawl_errors', 0) or 0
        avg_time = getattr(s, 'avg_download_time', 0) or 0

        if isinstance(date, str) and len(date) > 10:
            date = date[:10]

        rows.append([
            date,
            format_number(crawled),
            format_number(errors),
            format_number(int(avg_time))
        ])

    print_table(headers, rows, ['l', 'r', 'r', 'r'])


async def export_to_csv(stats, output_path: str):
    """Export crawl stats to CSV."""
    try:
        import pandas as pd

        if not stats:
            print("No data to export.")
            return

        if isinstance(stats, list):
            data = []
            for s in stats:
                row = {}
                for attr in dir(s):
                    if not attr.startswith('_'):
                        value = getattr(s, attr)
                        if not callable(value):
                            row[attr] = value
                data.append(row)
            df = pd.DataFrame(data)
        else:
            df = pd.DataFrame([stats.__dict__ if hasattr(stats, '__dict__') else {'data': str(stats)}])

        df.to_csv(output_path, index=False)
        print(f"\n✅ Data exported to {output_path}")
        print(f"   Rows: {len(df)}")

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

    print(f"\n🕷️  Bing Crawl Statistics - {site_url}")
    print("=" * 60)

    async with BingWebmasterClient(api_key=api_key) as client:

        if args.command == 'errors':
            errors = await get_crawl_errors(client, site_url)

            if args.json and errors:
                data = [e.__dict__ if hasattr(e, '__dict__') else str(e)
                        for e in (errors if isinstance(errors, list) else [errors])]
                print(json.dumps(data, indent=2, default=str))
            else:
                print_crawl_errors(errors)

        elif args.command == 'daily':
            stats = await get_crawl_stats(client, site_url)

            if args.output:
                await export_to_csv(stats, args.output)
            elif args.json and stats:
                data = [s.__dict__ if hasattr(s, '__dict__') else str(s)
                        for s in (stats if isinstance(stats, list) else [stats])]
                print(json.dumps(data, indent=2, default=str))
            else:
                print_daily_crawl(stats)

        else:
            # Default: overview
            stats = await get_crawl_stats(client, site_url)

            if args.output:
                await export_to_csv(stats, args.output)
            elif args.json and stats:
                data = [s.__dict__ if hasattr(s, '__dict__') else str(s)
                        for s in (stats if isinstance(stats, list) else [stats])]
                print(json.dumps(data, indent=2, default=str))
            else:
                print_crawl_overview(stats)

                # Also show daily if available
                if isinstance(stats, list) and len(stats) > 1:
                    print_daily_crawl(stats)

                # Tips
                if not args.no_tips:
                    print(f"\n  💡 Tips:")
                    print(f"     - Use 'errors' command to see crawl issues")
                    print(f"     - Use 'daily' command for day-by-day breakdown")
                    print(f"     - Check blocked resources in Bing Webmaster dashboard")


def main():
    parser = argparse.ArgumentParser(
        description='Bing Webmaster Tools - Crawl Statistics'
    )
    add_common_args(parser)

    subparsers = parser.add_subparsers(dest='command', help='Commands')

    # Errors command
    errors_parser = subparsers.add_parser('errors', help='Show crawl errors')
    errors_parser.add_argument('--json', action='store_true', help='Output as JSON')

    # Daily command
    daily_parser = subparsers.add_parser('daily', help='Show daily crawl activity')
    daily_parser.add_argument('--json', action='store_true', help='Output as JSON')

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
        help='Hide tips'
    )

    args = parser.parse_args()
    asyncio.run(main_async(args))


if __name__ == "__main__":
    main()
