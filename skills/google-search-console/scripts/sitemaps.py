#!/usr/bin/env python3
"""
Google Search Console - Sitemap Management

Full sitemap management: list, submit, delete, and monitor sitemap status.

Usage:
    # List all sitemaps
    uv run --with google-api-python-client,google-auth python sitemaps.py \
        --site "https://example.com/" --key-file service_account.json list

    # Submit a new sitemap
    uv run python sitemaps.py \
        --site "https://example.com/" --key-file service_account.json \
        submit https://example.com/sitemap.xml

    # Delete a sitemap
    uv run python sitemaps.py \
        --site "https://example.com/" --key-file service_account.json \
        delete https://example.com/old-sitemap.xml

    # Get detailed sitemap info
    uv run python sitemaps.py \
        --site "https://example.com/" --key-file service_account.json \
        get https://example.com/sitemap.xml

    # Check sitemap health (all sitemaps)
    uv run python sitemaps.py \
        --site "https://example.com/" --key-file service_account.json health
"""

import argparse
from datetime import datetime
from typing import Dict, List, Optional
import json
import sys
import os

# Add scripts directory to path for utils import
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from google.oauth2 import service_account
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build

from utils import load_credentials


def list_sitemaps(service, site_url: str) -> List[Dict]:
    """List all sitemaps for a site."""
    response = service.sitemaps().list(siteUrl=site_url).execute()
    return response.get('sitemap', [])


def get_sitemap(service, site_url: str, sitemap_url: str) -> Dict:
    """Get details for a specific sitemap."""
    return service.sitemaps().get(siteUrl=site_url, feedpath=sitemap_url).execute()


def submit_sitemap(service, site_url: str, sitemap_url: str) -> bool:
    """Submit a sitemap for crawling."""
    try:
        service.sitemaps().submit(siteUrl=site_url, feedpath=sitemap_url).execute()
        return True
    except Exception as e:
        print(f"Error submitting sitemap: {e}")
        return False


def delete_sitemap(service, site_url: str, sitemap_url: str) -> bool:
    """Delete a sitemap."""
    try:
        service.sitemaps().delete(siteUrl=site_url, feedpath=sitemap_url).execute()
        return True
    except Exception as e:
        print(f"Error deleting sitemap: {e}")
        return False


def format_sitemap_info(sitemap: Dict) -> str:
    """Format sitemap information for display."""
    lines = []
    lines.append(f"  Path: {sitemap.get('path', 'N/A')}")
    lines.append(f"  Type: {sitemap.get('type', 'N/A')}")
    lines.append(f"  Last Downloaded: {sitemap.get('lastDownloaded', 'Never')}")
    lines.append(f"  Last Submitted: {sitemap.get('lastSubmitted', 'Never')}")

    # Warnings
    warnings = sitemap.get('warnings', 0)
    errors = sitemap.get('errors', 0)
    if warnings > 0 or errors > 0:
        lines.append(f"  ⚠️  Warnings: {warnings}, Errors: {errors}")
    else:
        lines.append(f"  ✅ No warnings or errors")

    # Is pending
    is_pending = sitemap.get('isPending', False)
    if is_pending:
        lines.append(f"  ⏳ Status: Pending processing")

    # Is sitemaps index
    is_index = sitemap.get('isSitemapsIndex', False)
    if is_index:
        lines.append(f"  📁 Type: Sitemap Index")

    # Contents breakdown
    contents = sitemap.get('contents', [])
    if contents:
        lines.append(f"  📄 Contents:")
        for content in contents:
            content_type = content.get('type', 'unknown')
            submitted = content.get('submitted', 0)
            indexed = content.get('indexed', 0)
            lines.append(f"      {content_type}: {indexed:,} indexed / {submitted:,} submitted")

    return '\n'.join(lines)


def check_sitemap_health(sitemaps: List[Dict]) -> Dict:
    """Analyze sitemap health and return summary."""
    health = {
        'total_sitemaps': len(sitemaps),
        'healthy': 0,
        'with_warnings': 0,
        'with_errors': 0,
        'pending': 0,
        'total_urls_submitted': 0,
        'total_urls_indexed': 0,
        'issues': []
    }

    for sitemap in sitemaps:
        warnings = sitemap.get('warnings', 0)
        errors = sitemap.get('errors', 0)
        is_pending = sitemap.get('isPending', False)

        if is_pending:
            health['pending'] += 1
        elif errors > 0:
            health['with_errors'] += 1
            health['issues'].append({
                'path': sitemap.get('path'),
                'type': 'error',
                'count': errors
            })
        elif warnings > 0:
            health['with_warnings'] += 1
            health['issues'].append({
                'path': sitemap.get('path'),
                'type': 'warning',
                'count': warnings
            })
        else:
            health['healthy'] += 1

        # Sum up URLs
        for content in sitemap.get('contents', []):
            health['total_urls_submitted'] += content.get('submitted', 0)
            health['total_urls_indexed'] += content.get('indexed', 0)

    # Calculate index rate
    if health['total_urls_submitted'] > 0:
        health['index_rate'] = round(
            health['total_urls_indexed'] / health['total_urls_submitted'] * 100, 1
        )
    else:
        health['index_rate'] = 0

    return health


def main():
    parser = argparse.ArgumentParser(description='Manage Google Search Console Sitemaps')

    # Required arguments
    parser.add_argument('--site', required=True, help='Site URL (e.g., https://example.com/ or sc-domain:example.com)')

    # Authentication (one required)
    auth_group = parser.add_mutually_exclusive_group(required=True)
    auth_group.add_argument('--key-file', help='Service account JSON key file')
    auth_group.add_argument('--credentials', help='OAuth credentials file (from auth.py)')

    # Subcommands
    subparsers = parser.add_subparsers(dest='command', help='Commands')

    # List sitemaps
    list_parser = subparsers.add_parser('list', help='List all sitemaps')
    list_parser.add_argument('--json', action='store_true', help='Output as JSON')

    # Get sitemap details
    get_parser = subparsers.add_parser('get', help='Get sitemap details')
    get_parser.add_argument('sitemap_url', help='Sitemap URL')
    get_parser.add_argument('--json', action='store_true', help='Output as JSON')

    # Submit sitemap
    submit_parser = subparsers.add_parser('submit', help='Submit a sitemap')
    submit_parser.add_argument('sitemap_url', help='Sitemap URL to submit')

    # Delete sitemap
    delete_parser = subparsers.add_parser('delete', help='Delete a sitemap')
    delete_parser.add_argument('sitemap_url', help='Sitemap URL to delete')
    delete_parser.add_argument('--force', action='store_true', help='Skip confirmation')

    # Health check
    health_parser = subparsers.add_parser('health', help='Check sitemap health')
    health_parser.add_argument('--json', action='store_true', help='Output as JSON')

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        return

    # Authenticate
    auth_type = "service account" if args.key_file else "OAuth"
    print(f"Authenticating with {auth_type}...")
    credentials = load_credentials(
        key_file=args.key_file,
        credentials_file=args.credentials
    )

    service = build('webmasters', 'v3', credentials=credentials)

    print(f"\n🗺️  Sitemap Management - {args.site}")
    print("=" * 60)

    # Execute command
    if args.command == 'list':
        sitemaps = list_sitemaps(service, args.site)

        if not sitemaps:
            print("\nNo sitemaps found.")
            return

        if args.json:
            print(json.dumps(sitemaps, indent=2))
            return

        print(f"\nFound {len(sitemaps)} sitemap(s):\n")
        for i, sitemap in enumerate(sitemaps, 1):
            print(f"📄 Sitemap #{i}")
            print(format_sitemap_info(sitemap))
            print()

    elif args.command == 'get':
        try:
            sitemap = get_sitemap(service, args.site, args.sitemap_url)

            if args.json:
                print(json.dumps(sitemap, indent=2))
                return

            print(f"\n📄 Sitemap Details")
            print(format_sitemap_info(sitemap))

        except Exception as e:
            print(f"\n❌ Error getting sitemap: {e}")

    elif args.command == 'submit':
        print(f"\nSubmitting sitemap: {args.sitemap_url}")

        if submit_sitemap(service, args.site, args.sitemap_url):
            print(f"✅ Sitemap submitted successfully!")
            print(f"   Note: It may take some time for Google to process the sitemap.")
        else:
            print(f"❌ Failed to submit sitemap.")

    elif args.command == 'delete':
        if not args.force:
            confirm = input(f"\n⚠️  Are you sure you want to delete {args.sitemap_url}? (y/N): ")
            if confirm.lower() != 'y':
                print("Cancelled.")
                return

        print(f"\nDeleting sitemap: {args.sitemap_url}")

        if delete_sitemap(service, args.site, args.sitemap_url):
            print(f"✅ Sitemap deleted successfully!")
        else:
            print(f"❌ Failed to delete sitemap.")

    elif args.command == 'health':
        sitemaps = list_sitemaps(service, args.site)

        if not sitemaps:
            print("\nNo sitemaps found.")
            return

        health = check_sitemap_health(sitemaps)

        if args.json:
            print(json.dumps(health, indent=2))
            return

        print(f"\n📊 Sitemap Health Report")
        print("-" * 40)
        print(f"   Total Sitemaps: {health['total_sitemaps']}")
        print(f"   ✅ Healthy: {health['healthy']}")
        print(f"   ⚠️  With Warnings: {health['with_warnings']}")
        print(f"   ❌ With Errors: {health['with_errors']}")
        print(f"   ⏳ Pending: {health['pending']}")
        print()
        print(f"📄 URL Statistics")
        print("-" * 40)
        print(f"   URLs Submitted: {health['total_urls_submitted']:,}")
        print(f"   URLs Indexed: {health['total_urls_indexed']:,}")
        print(f"   Index Rate: {health['index_rate']}%")

        if health['issues']:
            print(f"\n⚠️  Issues Found:")
            for issue in health['issues']:
                icon = "❌" if issue['type'] == 'error' else "⚠️"
                print(f"   {icon} {issue['path']}: {issue['count']} {issue['type']}(s)")

        # Recommendations
        print(f"\n💡 Recommendations:")
        if health['index_rate'] < 80:
            print(f"   - Index rate is below 80%. Review non-indexed URLs.")
        if health['with_errors'] > 0:
            print(f"   - Fix sitemap errors to ensure proper crawling.")
        if health['pending'] > 0:
            print(f"   - Some sitemaps are still pending. Check back later.")
        if health['healthy'] == health['total_sitemaps']:
            print(f"   - All sitemaps are healthy! 🎉")


if __name__ == "__main__":
    main()
