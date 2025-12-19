#!/usr/bin/env python3
"""
Bing Webmaster Tools - Backlink Analysis

Analyze inbound links to your site - a Bing-specific feature not in GSC.

Usage:
    # Get backlink overview
    uv run --with bing-webmaster-tools,python-dotenv python backlinks.py \
        --site "https://example.com"

    # List all backlinks
    uv run python backlinks.py \
        --site "https://example.com" list

    # Get backlinks to specific page
    uv run python backlinks.py \
        --site "https://example.com" page "https://example.com/popular-page"

    # Export to CSV
    uv run python backlinks.py \
        --site "https://example.com" --output backlinks.csv
"""

import argparse
import asyncio
import json
import sys
import os
from typing import List, Dict, Optional
from collections import Counter

# Add scripts directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from utils import (
    load_api_key, get_site_url, add_common_args,
    format_number, truncate_url, print_table
)


async def get_link_counts(client, site_url: str):
    """Get backlink counts overview."""
    try:
        counts = await client.links.get_link_counts(site_url)
        return counts
    except AttributeError:
        try:
            # Try alternative method
            counts = await client.traffic.get_link_counts(site_url)
            return counts
        except Exception:
            pass
    except Exception as e:
        print(f"Error getting link counts: {e}")
    return None


async def get_inbound_links(client, site_url: str, page_url: str = None):
    """Get inbound link details."""
    try:
        if page_url:
            links = await client.links.get_inbound_links(site_url, page=page_url)
        else:
            links = await client.links.get_inbound_links(site_url)
        return links
    except AttributeError:
        try:
            # Try alternative
            links = await client.traffic.get_inbound_links(site_url)
            return links
        except Exception:
            pass
    except Exception as e:
        print(f"Error getting inbound links: {e}")
    return None


def print_backlink_overview(counts):
    """Print backlink counts overview."""
    if not counts:
        print("\n  No backlink data available.")
        print("  Note: Backlink data may take time to populate for new sites.")
        return

    print(f"\n  🔗 Backlink Overview")
    print(f"  " + "-" * 40)

    # Handle different response formats
    if hasattr(counts, '__dict__'):
        for attr in ['all_inbound_count', 'index_inbound_count', 'inbound_link_count',
                     'linking_domains', 'total_links']:
            value = getattr(counts, attr, None)
            if value is not None:
                label = attr.replace('_', ' ').title()
                print(f"     {label}: {format_number(value)}")
    elif isinstance(counts, dict):
        for key, value in counts.items():
            if isinstance(value, (int, float)):
                label = key.replace('_', ' ').title()
                print(f"     {label}: {format_number(int(value))}")
    else:
        print(f"     Data: {counts}")


def analyze_backlinks(links) -> Dict:
    """Analyze backlinks and return summary."""
    if not links:
        return {'total': 0, 'domains': [], 'anchors': []}

    analysis = {
        'total': len(links) if isinstance(links, list) else 1,
        'domains': [],
        'anchors': [],
        'pages': []
    }

    if not isinstance(links, list):
        links = [links]

    # Count linking domains
    domain_counts = Counter()
    anchor_counts = Counter()

    for link in links:
        source_url = getattr(link, 'source_url', None) or getattr(link, 'url', '')

        # Extract domain
        if source_url:
            try:
                from urllib.parse import urlparse
                domain = urlparse(source_url).netloc
                domain_counts[domain] += 1
            except Exception:
                pass

        # Count anchor text
        anchor = getattr(link, 'anchor_text', None) or getattr(link, 'anchor', '')
        if anchor:
            anchor_counts[anchor] += 1

    analysis['domains'] = domain_counts.most_common(20)
    analysis['anchors'] = anchor_counts.most_common(20)

    return analysis


def print_backlinks_list(links, limit: int = 50):
    """Print backlinks list."""
    if not links:
        print("\n  No backlink data available.")
        return

    if not isinstance(links, list):
        links = [links]

    print(f"\n  🔗 Backlinks ({len(links)} total)")
    print(f"  " + "-" * 60)

    headers = ["Source URL", "Target Page", "Anchor Text"]
    rows = []

    for link in links[:limit]:
        source = getattr(link, 'source_url', None) or getattr(link, 'url', 'N/A')
        target = getattr(link, 'target_url', None) or getattr(link, 'page', 'N/A')
        anchor = getattr(link, 'anchor_text', None) or getattr(link, 'anchor', '-')

        rows.append([
            truncate_url(source, 30),
            truncate_url(target, 25),
            anchor[:20] if anchor else '-'
        ])

    print_table(headers, rows, ['l', 'l', 'l'])

    if len(links) > limit:
        print(f"\n     ... and {len(links) - limit} more backlinks")


def print_backlink_analysis(analysis: Dict):
    """Print backlink analysis."""
    print(f"\n  📊 Backlink Analysis")
    print(f"  " + "-" * 40)
    print(f"     Total Backlinks: {format_number(analysis['total'])}")
    print(f"     Unique Domains: {len(analysis['domains'])}")

    if analysis['domains']:
        print(f"\n  🌐 Top Linking Domains:")
        for domain, count in analysis['domains'][:10]:
            print(f"     {count:>4}  {domain}")

    if analysis['anchors']:
        print(f"\n  📝 Top Anchor Texts:")
        for anchor, count in analysis['anchors'][:10]:
            display = anchor[:40] if anchor else '(no anchor)'
            print(f"     {count:>4}  {display}")


async def export_to_csv(links, output_path: str):
    """Export backlinks to CSV."""
    try:
        import pandas as pd

        if not links:
            print("No data to export.")
            return

        if not isinstance(links, list):
            links = [links]

        data = []
        for link in links:
            row = {}
            for attr in dir(link):
                if not attr.startswith('_'):
                    value = getattr(link, attr)
                    if not callable(value):
                        row[attr] = value
            data.append(row)

        df = pd.DataFrame(data)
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

    print(f"\n🔗 Bing Backlink Analysis - {site_url}")
    print("=" * 60)

    async with BingWebmasterClient(api_key=api_key) as client:

        if args.command == 'list':
            links = await get_inbound_links(client, site_url)

            if args.output:
                await export_to_csv(links, args.output)
            elif args.json and links:
                data = [l.__dict__ if hasattr(l, '__dict__') else str(l)
                        for l in (links if isinstance(links, list) else [links])]
                print(json.dumps(data, indent=2, default=str))
            else:
                print_backlinks_list(links, args.limit)

                # Also show analysis
                analysis = analyze_backlinks(links)
                print_backlink_analysis(analysis)

        elif args.command == 'page':
            if not args.page_url:
                print("❌ Page URL required for page command.")
                return

            links = await get_inbound_links(client, site_url, args.page_url)

            if args.output:
                await export_to_csv(links, args.output)
            elif args.json and links:
                data = [l.__dict__ if hasattr(l, '__dict__') else str(l)
                        for l in (links if isinstance(links, list) else [links])]
                print(json.dumps(data, indent=2, default=str))
            else:
                print(f"\n  Backlinks to: {args.page_url}")
                print_backlinks_list(links, args.limit)

        else:
            # Default: overview
            counts = await get_link_counts(client, site_url)

            if args.json and counts:
                data = counts.__dict__ if hasattr(counts, '__dict__') else str(counts)
                print(json.dumps(data, indent=2, default=str))
            else:
                print_backlink_overview(counts)

                # Also get sample backlinks for analysis
                links = await get_inbound_links(client, site_url)
                if links:
                    analysis = analyze_backlinks(links)
                    print_backlink_analysis(analysis)

                # Tips
                if not args.no_tips:
                    print(f"\n  💡 Tips:")
                    print(f"     - Use 'list' command for full backlink list")
                    print(f"     - Use 'page <url>' to see backlinks to specific page")
                    print(f"     - Export with --output for detailed analysis")


def main():
    parser = argparse.ArgumentParser(
        description='Bing Webmaster Tools - Backlink Analysis'
    )
    add_common_args(parser)

    subparsers = parser.add_subparsers(dest='command', help='Commands')

    # List command
    list_parser = subparsers.add_parser('list', help='List all backlinks')
    list_parser.add_argument('--json', action='store_true', help='Output as JSON')
    list_parser.add_argument('--limit', type=int, default=50, help='Max backlinks to show')

    # Page command
    page_parser = subparsers.add_parser('page', help='Backlinks to specific page')
    page_parser.add_argument('page_url', help='Target page URL')
    page_parser.add_argument('--json', action='store_true', help='Output as JSON')
    page_parser.add_argument('--limit', type=int, default=50, help='Max backlinks to show')

    parser.add_argument(
        '--output', '-o',
        help='Export to CSV file'
    )
    parser.add_argument(
        '--json', action='store_true',
        help='Output raw JSON data'
    )
    parser.add_argument(
        '--limit', type=int, default=50,
        help='Max items to show (default: 50)'
    )
    parser.add_argument(
        '--no-tips', action='store_true',
        help='Hide tips'
    )

    args = parser.parse_args()

    # Set default for page_url
    if not hasattr(args, 'page_url'):
        args.page_url = None

    asyncio.run(main_async(args))


if __name__ == "__main__":
    main()
