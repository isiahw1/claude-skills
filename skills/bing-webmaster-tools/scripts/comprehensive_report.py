#!/usr/bin/env python3
"""
Bing Webmaster Tools - Comprehensive SEO Report

Generate an all-in-one SEO report using all available Bing API endpoints.

Usage:
    # Generate full report
    uv run --with bing-webmaster-tools,python-dotenv,pandas python comprehensive_report.py \
        --site "https://example.com"

    # Export to directory
    uv run python comprehensive_report.py \
        --site "https://example.com" --output-dir ./bing_report/
"""

import argparse
import asyncio
import json
import sys
import os
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, Optional

# Add scripts directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from utils import (
    load_api_key, get_site_url, add_common_args, get_settings,
    calculate_performance_score, categorize_tier,
    format_number, format_percentage, format_position,
    truncate_url
)


async def gather_all_data(client, site_url: str) -> Dict[str, Any]:
    """Gather data from all API endpoints."""
    data = {
        'site_url': site_url,
        'generated_at': datetime.now().isoformat(),
        'traffic': None,
        'pages': None,
        'queries': None,
        'sitemaps': None,
        'crawl_stats': None,
        'backlinks': None,
        'submission_quota': None
    }

    print("\n  📊 Gathering data...")

    # Traffic stats
    try:
        print("     - Traffic stats...")
        data['traffic'] = await client.traffic.get_rank_and_traffic_stats(site_url)
    except Exception as e:
        print(f"     ⚠️ Traffic stats: {e}")

    # Page stats
    try:
        print("     - Page stats...")
        data['pages'] = await client.traffic.get_page_stats(site_url)
    except Exception as e:
        print(f"     ⚠️ Page stats: {e}")

    # Query stats
    try:
        print("     - Query stats...")
        data['queries'] = await client.traffic.get_query_stats(site_url)
    except Exception as e:
        print(f"     ⚠️ Query stats: {e}")

    # Sitemaps (called "feeds" in Bing API)
    try:
        print("     - Sitemaps...")
        data['sitemaps'] = await client.submission.get_feeds(site_url)
    except Exception as e:
        print(f"     ⚠️ Sitemaps: {e}")

    # Crawl stats (using crawling service)
    try:
        print("     - Crawl stats...")
        data['crawl_stats'] = await client.crawling.get_crawl_stats(site_url)
    except Exception as e:
        print(f"     ⚠️ Crawl stats: {e}")

    # Backlinks
    try:
        print("     - Backlinks...")
        data['backlinks'] = await client.links.get_link_counts(site_url)
    except AttributeError:
        try:
            data['backlinks'] = await client.traffic.get_link_counts(site_url)
        except Exception as e:
            print(f"     ⚠️ Backlinks: {e}")
    except Exception as e:
        print(f"     ⚠️ Backlinks: {e}")

    # URL submission quota
    try:
        print("     - Submission quota...")
        data['submission_quota'] = await client.submission.get_url_submission_quota(site_url)
    except Exception as e:
        print(f"     ⚠️ Submission quota: {e}")

    return data


def print_comprehensive_report(data: Dict[str, Any]):
    """Print formatted comprehensive report."""

    print(f"\n{'='*70}")
    print(f"  📊 BING WEBMASTER TOOLS - COMPREHENSIVE SEO REPORT")
    print(f"{'='*70}")
    print(f"  Site: {data['site_url']}")
    print(f"  Generated: {data['generated_at'][:19]}")
    print(f"{'='*70}")

    # --- Traffic Summary ---
    print(f"\n📈 TRAFFIC SUMMARY")
    print("-" * 50)

    traffic = data.get('traffic')
    if traffic:
        if isinstance(traffic, list):
            total_clicks = sum(getattr(t, 'clicks', 0) or 0 for t in traffic)
            total_impressions = sum(getattr(t, 'impressions', 0) or 0 for t in traffic)
        else:
            total_clicks = getattr(traffic, 'clicks', 0) or 0
            total_impressions = getattr(traffic, 'impressions', 0) or 0

        avg_ctr = total_clicks / total_impressions if total_impressions > 0 else 0

        print(f"  Total Clicks: {format_number(total_clicks)}")
        print(f"  Total Impressions: {format_number(total_impressions)}")
        print(f"  Average CTR: {format_percentage(avg_ctr)}")
    else:
        print("  No traffic data available.")

    # --- Top Pages ---
    print(f"\n📄 TOP PAGES")
    print("-" * 50)

    pages = data.get('pages')
    if pages and isinstance(pages, list):
        sorted_pages = sorted(pages, key=lambda x: getattr(x, 'clicks', 0) or 0, reverse=True)[:10]

        for i, page in enumerate(sorted_pages, 1):
            url = getattr(page, 'page', None) or getattr(page, 'url', 'Unknown')
            clicks = getattr(page, 'clicks', 0) or 0
            impressions = getattr(page, 'impressions', 0) or 0
            ctr = clicks / impressions if impressions > 0 else 0

            print(f"  {i}. {truncate_url(url, 45)}")
            print(f"     Clicks: {format_number(clicks)} | Impr: {format_number(impressions)} | CTR: {format_percentage(ctr)}")
    else:
        print("  No page data available.")

    # --- Top Keywords ---
    print(f"\n🔑 TOP KEYWORDS")
    print("-" * 50)

    queries = data.get('queries')
    if queries and isinstance(queries, list):
        sorted_queries = sorted(queries, key=lambda x: getattr(x, 'impressions', 0) or 0, reverse=True)[:10]

        for i, query in enumerate(sorted_queries, 1):
            keyword = getattr(query, 'query', 'Unknown')
            impressions = getattr(query, 'impressions', 0) or 0
            clicks = getattr(query, 'clicks', 0) or 0
            position = getattr(query, 'avg_click_position', 0) or 0

            display_keyword = keyword[:40] + "..." if len(keyword) > 40 else keyword
            print(f"  {i}. \"{display_keyword}\"")
            print(f"     Pos: {format_position(position)} | Clicks: {format_number(clicks)} | Impr: {format_number(impressions)}")
    else:
        print("  No keyword data available.")

    # --- Sitemap Health ---
    print(f"\n🗺️ SITEMAP HEALTH")
    print("-" * 50)

    sitemaps = data.get('sitemaps')
    if sitemaps:
        sitemap_list = sitemaps if isinstance(sitemaps, list) else [sitemaps]
        total_urls = 0
        healthy = 0
        with_errors = 0

        for sm in sitemap_list:
            url_count = getattr(sm, 'submitted_count', 0) or getattr(sm, 'url_count', 0) or 0
            total_urls += url_count
            errors = getattr(sm, 'errors', 0) or 0
            if errors > 0:
                with_errors += 1
            else:
                healthy += 1

        print(f"  Total Sitemaps: {len(sitemap_list)}")
        print(f"  Total URLs: {format_number(total_urls)}")
        print(f"  Healthy: {healthy} | With Errors: {with_errors}")
    else:
        print("  No sitemap data available.")

    # --- Crawl Statistics ---
    print(f"\n🕷️ CRAWL STATISTICS")
    print("-" * 50)

    crawl = data.get('crawl_stats')
    if crawl:
        if isinstance(crawl, list):
            total_crawled = sum(getattr(c, 'pages_crawled', 0) or 0 for c in crawl)
            total_errors = sum(getattr(c, 'crawl_errors', 0) or 0 for c in crawl)
            print(f"  Pages Crawled: {format_number(total_crawled)}")
            print(f"  Crawl Errors: {format_number(total_errors)}")
        else:
            for attr in ['pages_crawled', 'crawl_errors', 'avg_download_time']:
                value = getattr(crawl, attr, None)
                if value is not None:
                    label = attr.replace('_', ' ').title()
                    print(f"  {label}: {format_number(int(value))}")
    else:
        print("  No crawl data available.")

    # --- Backlinks ---
    print(f"\n🔗 BACKLINKS")
    print("-" * 50)

    backlinks = data.get('backlinks')
    if backlinks:
        for attr in ['all_inbound_count', 'index_inbound_count', 'linking_domains', 'total_links']:
            value = getattr(backlinks, attr, None)
            if value is not None:
                label = attr.replace('_', ' ').title()
                print(f"  {label}: {format_number(int(value))}")
    else:
        print("  No backlink data available.")

    # --- URL Submission Quota ---
    print(f"\n📤 URL SUBMISSION QUOTA")
    print("-" * 50)

    quota = data.get('submission_quota')
    if quota:
        daily = getattr(quota, 'daily_quota', 0) or 0
        used = getattr(quota, 'daily_used', 0) or 0
        remaining = daily - used

        print(f"  Daily Quota: {format_number(daily)}")
        print(f"  Used Today: {format_number(used)}")
        print(f"  Remaining: {format_number(remaining)}")

        if daily > 0:
            usage_pct = (used / daily) * 100
            bar_filled = int(usage_pct / 5)
            bar = "█" * bar_filled + "░" * (20 - bar_filled)
            print(f"  Usage: [{bar}] {usage_pct:.1f}%")
    else:
        print("  No quota data available.")

    # --- Summary & Recommendations ---
    print(f"\n{'='*70}")
    print(f"  💡 KEY INSIGHTS & RECOMMENDATIONS")
    print(f"{'='*70}")

    recommendations = []

    # Check for low CTR pages
    if pages:
        low_ctr_pages = [p for p in pages
                        if (getattr(p, 'impressions', 0) or 0) > 100
                        and ((getattr(p, 'clicks', 0) or 0) / max(getattr(p, 'impressions', 0) or 1, 1)) < 0.02]
        if low_ctr_pages:
            recommendations.append(f"📝 {len(low_ctr_pages)} pages have low CTR - consider improving titles/descriptions")

    # Check sitemap health
    if sitemaps:
        sitemap_list = sitemaps if isinstance(sitemaps, list) else [sitemaps]
        errored = sum(1 for sm in sitemap_list if (getattr(sm, 'errors', 0) or 0) > 0)
        if errored > 0:
            recommendations.append(f"🗺️ {errored} sitemap(s) have errors - review in Bing Webmaster Tools")

    # Check submission quota
    if quota:
        remaining = (getattr(quota, 'daily_quota', 0) or 0) - (getattr(quota, 'daily_used', 0) or 0)
        if remaining > 0:
            recommendations.append(f"📤 {format_number(remaining)} URL submissions available today")

    if recommendations:
        for rec in recommendations:
            print(f"  {rec}")
    else:
        print("  ✅ No immediate action items identified.")

    print(f"\n{'='*70}")


async def export_report(data: Dict[str, Any], output_dir: str):
    """Export report data to directory."""
    try:
        import pandas as pd

        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)

        # Summary JSON
        summary = {
            'site_url': data['site_url'],
            'generated_at': data['generated_at'],
            'has_traffic': data['traffic'] is not None,
            'has_pages': data['pages'] is not None,
            'has_queries': data['queries'] is not None,
            'has_sitemaps': data['sitemaps'] is not None,
            'has_crawl_stats': data['crawl_stats'] is not None,
            'has_backlinks': data['backlinks'] is not None
        }

        with open(output_path / 'summary.json', 'w') as f:
            json.dump(summary, f, indent=2, default=str)

        # Pages CSV
        if data['pages']:
            pages_data = []
            for p in data['pages']:
                row = {}
                for attr in dir(p):
                    if not attr.startswith('_'):
                        value = getattr(p, attr)
                        if not callable(value):
                            row[attr] = value
                pages_data.append(row)
            pd.DataFrame(pages_data).to_csv(output_path / 'pages.csv', index=False)

        # Keywords CSV
        if data['queries']:
            queries_data = []
            for q in data['queries']:
                row = {}
                for attr in dir(q):
                    if not attr.startswith('_'):
                        value = getattr(q, attr)
                        if not callable(value):
                            row[attr] = value
                queries_data.append(row)
            pd.DataFrame(queries_data).to_csv(output_path / 'keywords.csv', index=False)

        print(f"\n✅ Report exported to {output_dir}/")
        print(f"   - summary.json")
        if data['pages']:
            print(f"   - pages.csv ({len(data['pages'])} rows)")
        if data['queries']:
            print(f"   - keywords.csv ({len(data['queries'])} rows)")

    except ImportError:
        print("\n❌ pandas required for CSV export.")
    except Exception as e:
        print(f"\n❌ Error exporting: {e}")


async def main_async(args):
    """Main async function."""
    from bing_webmaster_tools import BingWebmasterClient

    settings = get_settings(args.api_key)
    site_url = get_site_url(args.site)

    if not site_url:
        print("❌ Site URL required. Use --site or set BING_SITE_URL env var.")
        return

    print(f"\n🔍 Bing Comprehensive SEO Report - {site_url}")

    async with BingWebmasterClient(settings) as client:
        data = await gather_all_data(client, site_url)

        if args.output_dir:
            await export_report(data, args.output_dir)
        elif args.json:
            # Convert to serializable format
            output = {}
            for key, value in data.items():
                if value is None:
                    output[key] = None
                elif isinstance(value, list):
                    output[key] = [v.__dict__ if hasattr(v, '__dict__') else str(v) for v in value]
                elif hasattr(value, '__dict__'):
                    output[key] = value.__dict__
                else:
                    output[key] = str(value)
            print(json.dumps(output, indent=2, default=str))
        else:
            print_comprehensive_report(data)


def main():
    parser = argparse.ArgumentParser(
        description='Bing Webmaster Tools - Comprehensive SEO Report'
    )
    add_common_args(parser)

    parser.add_argument(
        '--output-dir', '-o',
        help='Export report to directory'
    )
    parser.add_argument(
        '--json', action='store_true',
        help='Output raw JSON data'
    )

    args = parser.parse_args()
    asyncio.run(main_async(args))


if __name__ == "__main__":
    main()
