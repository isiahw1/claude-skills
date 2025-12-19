#!/usr/bin/env python3
"""
Bing Webmaster Tools - URL Submission

Submit URLs for indexing - a key Bing-specific feature not available in GSC.

Usage:
    # Submit a single URL
    uv run --with bing-webmaster-tools,python-dotenv python url_submission.py \
        --site "https://example.com" submit "https://example.com/new-page"

    # Submit multiple URLs from file
    uv run python url_submission.py \
        --site "https://example.com" batch urls.txt

    # Check submission quota
    uv run python url_submission.py \
        --site "https://example.com" quota

    # Get submission history
    uv run python url_submission.py \
        --site "https://example.com" history
"""

import argparse
import asyncio
import json
import sys
import os
from pathlib import Path
from typing import List

# Add scripts directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from utils import load_api_key, get_site_url, add_common_args, format_number, get_settings


async def submit_url(client, site_url: str, url: str) -> bool:
    """Submit a single URL for indexing."""
    try:
        await client.submission.submit_url(site_url, url)
        return True
    except Exception as e:
        print(f"Error submitting URL: {e}")
        return False


async def submit_url_batch(client, site_url: str, urls: List[str]) -> dict:
    """Submit multiple URLs for indexing."""
    results = {
        'submitted': 0,
        'failed': 0,
        'errors': []
    }

    try:
        # Try batch submission first
        await client.submission.submit_url_batch(site_url, urls)
        results['submitted'] = len(urls)
    except AttributeError:
        # Fallback to individual submissions if batch not available
        for url in urls:
            try:
                await client.submission.submit_url(site_url, url)
                results['submitted'] += 1
            except Exception as e:
                results['failed'] += 1
                results['errors'].append({'url': url, 'error': str(e)})
    except Exception as e:
        print(f"Batch submission error: {e}")
        # Fallback to individual
        for url in urls:
            try:
                await client.submission.submit_url(site_url, url)
                results['submitted'] += 1
            except Exception as e2:
                results['failed'] += 1
                results['errors'].append({'url': url, 'error': str(e2)})

    return results


async def get_quota(client, site_url: str) -> dict:
    """Get URL submission quota information."""
    try:
        quota = await client.submission.get_url_submission_quota(site_url)
        return quota
    except Exception as e:
        print(f"Error getting quota: {e}")
        return None


async def main_async(args):
    """Main async function."""
    from bing_webmaster_tools import BingWebmasterClient

    settings = get_settings(args.api_key)
    site_url = get_site_url(args.site)

    if not site_url:
        print("❌ Site URL required. Use --site or set BING_SITE_URL env var.")
        return

    print(f"\n🔗 Bing URL Submission - {site_url}")
    print("=" * 60)

    async with BingWebmasterClient(settings) as client:

        if args.command == 'submit':
            if not args.url:
                print("❌ URL required for submit command.")
                return

            print(f"\n  Submitting: {args.url}")

            if await submit_url(client, site_url, args.url):
                print(f"\n  ✅ URL submitted successfully!")
                print(f"     Bingbot will crawl this URL soon.")

                # Show remaining quota
                quota = await get_quota(client, site_url)
                if quota:
                    remaining = getattr(quota, 'daily_quota', 0) - getattr(quota, 'monthly_quota_used', 0)
                    if hasattr(quota, 'daily_remaining'):
                        remaining = quota.daily_remaining
                    print(f"     Remaining daily quota: {remaining}")
            else:
                print(f"\n  ❌ Failed to submit URL.")

        elif args.command == 'batch':
            if not args.file:
                print("❌ File path required for batch command.")
                return

            file_path = Path(args.file)
            if not file_path.exists():
                print(f"❌ File not found: {args.file}")
                return

            # Read URLs from file
            urls = []
            with open(file_path, 'r') as f:
                for line in f:
                    url = line.strip()
                    if url and not url.startswith('#'):
                        urls.append(url)

            if not urls:
                print("❌ No URLs found in file.")
                return

            # Check quota first
            quota = await get_quota(client, site_url)
            if quota:
                remaining = getattr(quota, 'daily_remaining', None)
                if remaining is None:
                    daily = getattr(quota, 'daily_quota', 0)
                    used = getattr(quota, 'daily_used', 0)
                    remaining = daily - used

                if remaining < len(urls):
                    print(f"\n  ⚠️  Warning: Only {remaining} submissions remaining today.")
                    print(f"     Attempting to submit {len(urls)} URLs.")
                    if not args.force:
                        confirm = input("  Continue anyway? (y/N): ")
                        if confirm.lower() != 'y':
                            print("  Cancelled.")
                            return

            print(f"\n  Submitting {len(urls)} URLs...")

            results = await submit_url_batch(client, site_url, urls)

            print(f"\n  📊 Results:")
            print(f"     ✅ Submitted: {results['submitted']}")
            print(f"     ❌ Failed: {results['failed']}")

            if results['errors']:
                print(f"\n  ⚠️  Errors:")
                for error in results['errors'][:5]:  # Show first 5
                    print(f"     - {error['url']}: {error['error']}")
                if len(results['errors']) > 5:
                    print(f"     ... and {len(results['errors']) - 5} more")

        elif args.command == 'quota':
            quota = await get_quota(client, site_url)

            if not quota:
                print("\n  Unable to retrieve quota information.")
                return

            if args.json:
                data = quota.__dict__ if hasattr(quota, '__dict__') else str(quota)
                print(json.dumps(data, indent=2, default=str))
                return

            print(f"\n  📊 URL Submission Quota")
            print(f"  " + "-" * 40)

            # Try different attribute names
            daily_quota = getattr(quota, 'daily_quota', None) or getattr(quota, 'dailyQuota', 0)
            daily_used = getattr(quota, 'daily_used', None) or getattr(quota, 'dailyUsed', 0)
            monthly_quota = getattr(quota, 'monthly_quota', None) or getattr(quota, 'monthlyQuota', 0)
            monthly_used = getattr(quota, 'monthly_used', None) or getattr(quota, 'monthlyUsed', 0)

            daily_remaining = daily_quota - daily_used if daily_quota else 0
            monthly_remaining = monthly_quota - monthly_used if monthly_quota else 0

            print(f"\n  📅 Daily Quota:")
            print(f"     Total: {format_number(daily_quota)}")
            print(f"     Used: {format_number(daily_used)}")
            print(f"     Remaining: {format_number(daily_remaining)}")

            if monthly_quota:
                print(f"\n  📆 Monthly Quota:")
                print(f"     Total: {format_number(monthly_quota)}")
                print(f"     Used: {format_number(monthly_used)}")
                print(f"     Remaining: {format_number(monthly_remaining)}")

            # Usage bar
            if daily_quota > 0:
                usage_pct = (daily_used / daily_quota) * 100
                bar_filled = int(usage_pct / 5)
                bar = "█" * bar_filled + "░" * (20 - bar_filled)
                print(f"\n  Usage: [{bar}] {usage_pct:.1f}%")

        elif args.command == 'history':
            # Note: History might not be directly available via API
            # This is a placeholder for when/if that endpoint exists
            print("\n  📜 Submission history is not directly available via API.")
            print("     Check Bing Webmaster Tools dashboard for submission history.")

        else:
            # Show quota by default
            quota = await get_quota(client, site_url)
            if quota:
                daily_remaining = getattr(quota, 'daily_remaining', None)
                if daily_remaining is None:
                    daily = getattr(quota, 'daily_quota', 0)
                    used = getattr(quota, 'daily_used', 0)
                    daily_remaining = daily - used
                print(f"\n  Remaining daily quota: {format_number(daily_remaining)}")
            print("\n  Use 'submit', 'batch', or 'quota' commands.")


def main():
    parser = argparse.ArgumentParser(
        description='Bing Webmaster Tools - URL Submission'
    )
    add_common_args(parser)

    subparsers = parser.add_subparsers(dest='command', help='Commands')

    # Submit command
    submit_parser = subparsers.add_parser('submit', help='Submit a single URL')
    submit_parser.add_argument('url', help='URL to submit')

    # Batch command
    batch_parser = subparsers.add_parser('batch', help='Submit URLs from file')
    batch_parser.add_argument('file', help='File with URLs (one per line)')
    batch_parser.add_argument('--force', action='store_true', help='Skip quota warning')

    # Quota command
    quota_parser = subparsers.add_parser('quota', help='Check submission quota')
    quota_parser.add_argument('--json', action='store_true', help='Output as JSON')

    # History command
    subparsers.add_parser('history', help='View submission history')

    args = parser.parse_args()

    # Set defaults for optional attributes
    if not hasattr(args, 'url'):
        args.url = None
    if not hasattr(args, 'file'):
        args.file = None

    asyncio.run(main_async(args))


if __name__ == "__main__":
    main()
