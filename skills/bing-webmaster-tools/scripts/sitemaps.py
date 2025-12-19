#!/usr/bin/env python3
"""
Bing Webmaster Tools - Sitemap Management

Full sitemap lifecycle: list, submit, delete, and monitor status.

Usage:
    # List all sitemaps
    uv run --with bing-webmaster-tools,python-dotenv python sitemaps.py \
        --site "https://example.com" list

    # Submit a new sitemap
    uv run python sitemaps.py \
        --site "https://example.com" submit "https://example.com/sitemap.xml"

    # Delete a sitemap
    uv run python sitemaps.py \
        --site "https://example.com" delete "https://example.com/old-sitemap.xml"

    # Check sitemap health
    uv run python sitemaps.py \
        --site "https://example.com" health
"""

import argparse
import asyncio
import json
import sys
import os
from typing import List, Dict, Optional

# Add scripts directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from utils import load_api_key, get_site_url, add_common_args, get_settings, format_number


async def list_sitemaps(client, site_url: str):
    """List all sitemaps/feeds for a site."""
    try:
        # Bing API calls sitemaps "feeds"
        feeds = await client.submission.get_feeds(site_url)
        return feeds
    except Exception as e:
        print(f"Error listing sitemaps: {e}")
        return []


async def submit_sitemap(client, site_url: str, sitemap_url: str) -> bool:
    """Submit a sitemap/feed for crawling."""
    try:
        # Bing API uses submit_feed for sitemaps
        await client.submission.submit_feed(site_url, sitemap_url)
        return True
    except Exception as e:
        print(f"Error submitting sitemap: {e}")
        return False


async def delete_sitemap(client, site_url: str, sitemap_url: str) -> bool:
    """Delete a sitemap/feed."""
    try:
        # Bing API uses remove_feed for sitemaps
        await client.submission.remove_feed(site_url, sitemap_url)
        return True
    except Exception as e:
        print(f"Error deleting sitemap: {e}")
        return False


def format_sitemap_info(sitemap) -> str:
    """Format sitemap/feed information for display."""
    lines = []

    # URL
    url = getattr(sitemap, 'url', None) or getattr(sitemap, 'sitemap_url', 'N/A')
    lines.append(f"  📄 URL: {url}")

    # Feed type
    feed_type = getattr(sitemap, 'feed_type', None)
    if feed_type:
        lines.append(f"  📋 Type: {feed_type}")

    # Submitted date (Bing uses 'submitted' not 'last_submitted')
    submitted = getattr(sitemap, 'submitted', None) or getattr(sitemap, 'last_submitted', None)
    if submitted:
        lines.append(f"  📅 Submitted: {submitted}")

    # Last crawled
    last_crawled = getattr(sitemap, 'last_crawled', None)
    if last_crawled:
        lines.append(f"  🕷️  Last Crawled: {last_crawled}")

    # URL counts (Bing uses 'url_count')
    url_count = getattr(sitemap, 'url_count', 0) or getattr(sitemap, 'submitted_count', 0) or 0
    if url_count:
        lines.append(f"  📊 URLs in Feed: {format_number(url_count)}")

    # Status
    status = getattr(sitemap, 'status', None)
    if status:
        status_icon = "✅" if status == 'Success' else "⚠️"
        lines.append(f"  {status_icon} Status: {status}")

    # Errors/warnings (if available)
    errors = getattr(sitemap, 'errors', 0) or 0
    warnings = getattr(sitemap, 'warnings', 0) or 0
    if errors > 0 or warnings > 0:
        lines.append(f"  ⚠️  Errors: {errors}, Warnings: {warnings}")

    return '\n'.join(lines)


def check_sitemap_health(sitemaps) -> Dict:
    """Analyze sitemap health and return summary."""
    health = {
        'total_sitemaps': len(sitemaps) if sitemaps else 0,
        'healthy': 0,
        'with_warnings': 0,
        'with_errors': 0,
        'total_urls': 0,
        'issues': []
    }

    if not sitemaps:
        return health

    for sitemap in sitemaps:
        errors = getattr(sitemap, 'errors', 0) or 0
        warnings = getattr(sitemap, 'warnings', 0) or 0
        url_count = getattr(sitemap, 'submitted_count', 0) or getattr(sitemap, 'url_count', 0) or 0
        sitemap_url = getattr(sitemap, 'url', None) or getattr(sitemap, 'sitemap_url', 'Unknown')

        health['total_urls'] += url_count

        if errors > 0:
            health['with_errors'] += 1
            health['issues'].append({
                'url': sitemap_url,
                'type': 'error',
                'count': errors
            })
        elif warnings > 0:
            health['with_warnings'] += 1
            health['issues'].append({
                'url': sitemap_url,
                'type': 'warning',
                'count': warnings
            })
        else:
            health['healthy'] += 1

    return health


async def main_async(args):
    """Main async function."""
    from bing_webmaster_tools import BingWebmasterClient

    settings = get_settings(args.api_key)
    site_url = get_site_url(args.site)

    if not site_url:
        print("❌ Site URL required. Use --site or set BING_SITE_URL env var.")
        return

    print(f"\n🗺️  Bing Sitemap Management - {site_url}")
    print("=" * 60)

    async with BingWebmasterClient(settings) as client:

        if args.command == 'list':
            sitemaps = await list_sitemaps(client, site_url)

            if not sitemaps:
                print("\n  No sitemaps found.")
                return

            if args.json:
                data = [s.__dict__ if hasattr(s, '__dict__') else str(s) for s in sitemaps]
                print(json.dumps(data, indent=2, default=str))
                return

            print(f"\n  Found {len(sitemaps)} sitemap(s):\n")
            for i, sitemap in enumerate(sitemaps, 1):
                print(f"\n  Sitemap #{i}")
                print(format_sitemap_info(sitemap))

        elif args.command == 'submit':
            if not args.sitemap_url:
                print("❌ Sitemap URL required for submit command.")
                return

            print(f"\n  Submitting: {args.sitemap_url}")

            if await submit_sitemap(client, site_url, args.sitemap_url):
                print(f"\n  ✅ Sitemap submitted successfully!")
                print(f"     Note: It may take some time for Bing to process.")
            else:
                print(f"\n  ❌ Failed to submit sitemap.")

        elif args.command == 'delete':
            if not args.sitemap_url:
                print("❌ Sitemap URL required for delete command.")
                return

            if not args.force:
                confirm = input(f"\n  ⚠️  Delete {args.sitemap_url}? (y/N): ")
                if confirm.lower() != 'y':
                    print("  Cancelled.")
                    return

            print(f"\n  Deleting: {args.sitemap_url}")

            if await delete_sitemap(client, site_url, args.sitemap_url):
                print(f"\n  ✅ Sitemap deleted successfully!")
            else:
                print(f"\n  ❌ Failed to delete sitemap.")

        elif args.command == 'health':
            sitemaps = await list_sitemaps(client, site_url)

            if not sitemaps:
                print("\n  No sitemaps found.")
                return

            health = check_sitemap_health(sitemaps)

            if args.json:
                print(json.dumps(health, indent=2))
                return

            print(f"\n  📊 Sitemap Health Report")
            print(f"  " + "-" * 40)
            print(f"     Total Sitemaps: {health['total_sitemaps']}")
            print(f"     ✅ Healthy: {health['healthy']}")
            print(f"     ⚠️  With Warnings: {health['with_warnings']}")
            print(f"     ❌ With Errors: {health['with_errors']}")
            print(f"\n  📄 Total URLs: {format_number(health['total_urls'])}")

            if health['issues']:
                print(f"\n  ⚠️  Issues Found:")
                for issue in health['issues']:
                    icon = "❌" if issue['type'] == 'error' else "⚠️"
                    print(f"     {icon} {issue['url']}: {issue['count']} {issue['type']}(s)")

            # Recommendations
            print(f"\n  💡 Recommendations:")
            if health['with_errors'] > 0:
                print(f"     - Fix sitemap errors to ensure proper crawling.")
            if health['with_warnings'] > 0:
                print(f"     - Review warnings for potential issues.")
            if health['healthy'] == health['total_sitemaps']:
                print(f"     - All sitemaps are healthy! 🎉")

        else:
            # Default to list
            sitemaps = await list_sitemaps(client, site_url)
            if sitemaps:
                print(f"\n  Found {len(sitemaps)} sitemap(s). Use 'list' for details.")
            else:
                print("\n  No sitemaps found.")


def main():
    parser = argparse.ArgumentParser(
        description='Bing Webmaster Tools - Sitemap Management'
    )
    add_common_args(parser)

    subparsers = parser.add_subparsers(dest='command', help='Commands')

    # List command
    list_parser = subparsers.add_parser('list', help='List all sitemaps')
    list_parser.add_argument('--json', action='store_true', help='Output as JSON')

    # Submit command
    submit_parser = subparsers.add_parser('submit', help='Submit a sitemap')
    submit_parser.add_argument('sitemap_url', help='Sitemap URL to submit')

    # Delete command
    delete_parser = subparsers.add_parser('delete', help='Delete a sitemap')
    delete_parser.add_argument('sitemap_url', help='Sitemap URL to delete')
    delete_parser.add_argument('--force', action='store_true', help='Skip confirmation')

    # Health command
    health_parser = subparsers.add_parser('health', help='Check sitemap health')
    health_parser.add_argument('--json', action='store_true', help='Output as JSON')

    args = parser.parse_args()

    # Handle sitemap_url for commands that need it
    if not hasattr(args, 'sitemap_url'):
        args.sitemap_url = None

    asyncio.run(main_async(args))


if __name__ == "__main__":
    main()
