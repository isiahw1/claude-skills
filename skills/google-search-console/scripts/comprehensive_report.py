#!/usr/bin/env python3
"""
Google Search Console - Comprehensive Performance Report

Generates a full SEO report utilizing all GSC API endpoints:
- Search Analytics (all search types: web, image, video, news, discover, googleNews)
- URL Inspection (index status, mobile usability, rich results)
- Sitemaps (health check)
- Sites (property info)

Usage:
    # Full comprehensive report
    uv run --with google-api-python-client,google-auth,pandas python comprehensive_report.py \
        --site "https://example.com/" --key-file service_account.json

    # Quick summary only
    uv run python comprehensive_report.py \
        --site "https://example.com/" --key-file service_account.json --summary-only

    # Include URL inspection for top pages
    uv run python comprehensive_report.py \
        --site "https://example.com/" --key-file service_account.json --inspect-top-pages 10

    # Export all data
    uv run python comprehensive_report.py \
        --site "https://example.com/" --key-file service_account.json \
        --output-dir ./gsc_report/
"""

import argparse
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import json
import os
import sys
import time

# Add scripts directory to path for utils import
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import pandas as pd
from google.oauth2 import service_account
from googleapiclient.discovery import build

from utils import load_credentials


class GSCComprehensiveReport:
    """Generate comprehensive GSC reports."""

    def __init__(self, credentials, site_url: str):
        self.credentials = credentials
        self.site_url = site_url
        self.webmasters_service = build('webmasters', 'v3', credentials=credentials)
        self.searchconsole_service = build('searchconsole', 'v1', credentials=credentials)
        self.report_data = {}

    def get_search_analytics(
        self,
        start_date: str,
        end_date: str,
        dimensions: List[str],
        search_type: str = 'web',
        row_limit: int = 25000
    ) -> pd.DataFrame:
        """Query search analytics data."""
        body = {
            'startDate': start_date,
            'endDate': end_date,
            'dimensions': dimensions,
            'rowLimit': row_limit,
            'type': search_type
        }

        try:
            response = self.webmasters_service.searchanalytics().query(
                siteUrl=self.site_url, body=body
            ).execute()
        except Exception as e:
            print(f"    Warning: Could not fetch {search_type} data: {e}")
            return pd.DataFrame()

        rows = response.get('rows', [])
        if not rows:
            return pd.DataFrame()

        data = []
        for row in rows:
            record = {
                'clicks': row['clicks'],
                'impressions': row['impressions'],
                'ctr': row['ctr'],
                'position': row['position']
            }
            for i, dim in enumerate(dimensions):
                if i < len(row.get('keys', [])):
                    record[dim] = row['keys'][i]
            data.append(record)

        return pd.DataFrame(data)

    def get_all_search_types(self, start_date: str, end_date: str) -> Dict[str, pd.DataFrame]:
        """Get data for all search types."""
        search_types = ['web', 'image', 'video', 'news', 'discover', 'googleNews']
        results = {}

        for search_type in search_types:
            print(f"    Fetching {search_type} search data...")
            df = self.get_search_analytics(
                start_date, end_date,
                dimensions=['query'],
                search_type=search_type,
                row_limit=1000
            )
            if not df.empty:
                results[search_type] = df
                print(f"      Found {len(df)} queries, {df['clicks'].sum():,} clicks")
            else:
                print(f"      No data")

        return results

    def get_device_breakdown(self, start_date: str, end_date: str) -> pd.DataFrame:
        """Get performance breakdown by device."""
        return self.get_search_analytics(
            start_date, end_date,
            dimensions=['device'],
            row_limit=10
        )

    def get_country_breakdown(self, start_date: str, end_date: str, limit: int = 20) -> pd.DataFrame:
        """Get performance breakdown by country."""
        return self.get_search_analytics(
            start_date, end_date,
            dimensions=['country'],
            row_limit=limit
        )

    def get_search_appearance(self, start_date: str, end_date: str) -> pd.DataFrame:
        """Get performance by search appearance type."""
        return self.get_search_analytics(
            start_date, end_date,
            dimensions=['searchAppearance'],
            row_limit=50
        )

    def get_date_trends(self, start_date: str, end_date: str) -> pd.DataFrame:
        """Get daily performance trends."""
        return self.get_search_analytics(
            start_date, end_date,
            dimensions=['date'],
            row_limit=400
        )

    def get_top_pages(self, start_date: str, end_date: str, limit: int = 100) -> pd.DataFrame:
        """Get top performing pages."""
        return self.get_search_analytics(
            start_date, end_date,
            dimensions=['page'],
            row_limit=limit
        )

    def get_top_queries(self, start_date: str, end_date: str, limit: int = 100) -> pd.DataFrame:
        """Get top performing queries."""
        return self.get_search_analytics(
            start_date, end_date,
            dimensions=['query'],
            row_limit=limit
        )

    def inspect_url(self, url: str) -> Dict:
        """Inspect a single URL."""
        try:
            result = self.searchconsole_service.urlInspection().index().inspect(body={
                'inspectionUrl': url,
                'siteUrl': self.site_url
            }).execute()
            return result.get('inspectionResult', {})
        except Exception as e:
            return {'error': str(e)}

    def batch_inspect_urls(self, urls: List[str], delay: float = 0.5) -> List[Dict]:
        """Batch inspect multiple URLs with rate limiting."""
        results = []
        for i, url in enumerate(urls):
            print(f"    Inspecting {i+1}/{len(urls)}: {url[:60]}...")
            result = self.inspect_url(url)
            results.append({'url': url, **result})
            if i < len(urls) - 1:
                time.sleep(delay)
        return results

    def get_sitemaps(self) -> List[Dict]:
        """Get all sitemaps for the site."""
        try:
            response = self.webmasters_service.sitemaps().list(siteUrl=self.site_url).execute()
            return response.get('sitemap', [])
        except Exception as e:
            print(f"    Warning: Could not fetch sitemaps: {e}")
            return []

    def get_site_info(self) -> Dict:
        """Get site/property information."""
        try:
            response = self.webmasters_service.sites().get(siteUrl=self.site_url).execute()
            return response
        except Exception as e:
            return {'error': str(e)}

    def calculate_opportunities(self, pages_df: pd.DataFrame, queries_df: pd.DataFrame) -> Dict:
        """Identify optimization opportunities."""
        opportunities = {
            'low_ctr_high_impressions': [],
            'position_opportunities': [],
            'quick_wins': []
        }

        if not pages_df.empty:
            # Low CTR pages with high impressions
            low_ctr = pages_df[
                (pages_df['impressions'] > 100) &
                (pages_df['ctr'] < 0.02) &
                (pages_df['position'] < 20)
            ].head(10).to_dict('records')
            opportunities['low_ctr_high_impressions'] = low_ctr

        if not queries_df.empty:
            # Queries close to page 1
            position_opps = queries_df[
                (queries_df['position'] >= 8) &
                (queries_df['position'] <= 15) &
                (queries_df['impressions'] > 50)
            ].sort_values('impressions', ascending=False).head(10).to_dict('records')
            opportunities['position_opportunities'] = position_opps

            # Quick wins (page 1, low CTR)
            quick_wins = queries_df[
                (queries_df['position'] <= 5) &
                (queries_df['ctr'] < 0.05) &
                (queries_df['impressions'] > 100)
            ].head(10).to_dict('records')
            opportunities['quick_wins'] = quick_wins

        return opportunities

    def generate_report(
        self,
        start_date: str,
        end_date: str,
        include_inspection: bool = False,
        inspect_top_n: int = 10
    ) -> Dict:
        """Generate comprehensive report."""
        report = {
            'generated_at': datetime.now().isoformat(),
            'site_url': self.site_url,
            'date_range': {'start': start_date, 'end': end_date},
            'summary': {},
            'search_types': {},
            'devices': {},
            'countries': {},
            'search_appearances': {},
            'trends': {},
            'top_pages': {},
            'top_queries': {},
            'sitemaps': {},
            'opportunities': {},
            'url_inspections': {}
        }

        # Site info
        print("\n📍 Getting site info...")
        report['site_info'] = self.get_site_info()

        # Search analytics by type
        print("\n📊 Fetching search analytics by type...")
        search_types_data = self.get_all_search_types(start_date, end_date)
        for st, df in search_types_data.items():
            report['search_types'][st] = {
                'total_clicks': int(df['clicks'].sum()),
                'total_impressions': int(df['impressions'].sum()),
                'avg_ctr': round(df['ctr'].mean() * 100, 2),
                'avg_position': round(df['position'].mean(), 1),
                'top_queries': df.nlargest(5, 'clicks')[['query', 'clicks', 'impressions']].to_dict('records')
            }

        # Device breakdown
        print("\n📱 Getting device breakdown...")
        devices_df = self.get_device_breakdown(start_date, end_date)
        if not devices_df.empty:
            report['devices'] = devices_df.to_dict('records')

        # Country breakdown
        print("\n🌍 Getting country breakdown...")
        countries_df = self.get_country_breakdown(start_date, end_date)
        if not countries_df.empty:
            report['countries'] = countries_df.to_dict('records')

        # Search appearance
        print("\n🔍 Getting search appearance data...")
        appearances_df = self.get_search_appearance(start_date, end_date)
        if not appearances_df.empty:
            report['search_appearances'] = appearances_df.to_dict('records')

        # Date trends
        print("\n📈 Getting date trends...")
        trends_df = self.get_date_trends(start_date, end_date)
        if not trends_df.empty:
            report['trends'] = {
                'daily_data': trends_df.to_dict('records'),
                'total_clicks': int(trends_df['clicks'].sum()),
                'total_impressions': int(trends_df['impressions'].sum()),
                'avg_daily_clicks': round(trends_df['clicks'].mean(), 1),
                'best_day': trends_df.loc[trends_df['clicks'].idxmax()].to_dict() if not trends_df.empty else None,
                'worst_day': trends_df.loc[trends_df['clicks'].idxmin()].to_dict() if not trends_df.empty else None
            }

        # Top pages
        print("\n📄 Getting top pages...")
        pages_df = self.get_top_pages(start_date, end_date)
        if not pages_df.empty:
            report['top_pages'] = {
                'count': len(pages_df),
                'data': pages_df.head(20).to_dict('records')
            }

        # Top queries
        print("\n🔑 Getting top queries...")
        queries_df = self.get_top_queries(start_date, end_date)
        if not queries_df.empty:
            report['top_queries'] = {
                'count': len(queries_df),
                'data': queries_df.head(20).to_dict('records')
            }

        # Sitemaps
        print("\n🗺️ Getting sitemaps...")
        sitemaps = self.get_sitemaps()
        if sitemaps:
            total_submitted = sum(
                sum(int(c.get('submitted', 0) or 0) for c in s.get('contents', []))
                for s in sitemaps
            )
            total_indexed = sum(
                sum(int(c.get('indexed', 0) or 0) for c in s.get('contents', []))
                for s in sitemaps
            )
            report['sitemaps'] = {
                'count': len(sitemaps),
                'total_urls_submitted': total_submitted,
                'total_urls_indexed': total_indexed,
                'index_rate': round(total_indexed / total_submitted * 100, 1) if total_submitted > 0 else 0,
                'details': [{'path': s['path'], 'errors': s.get('errors', 0), 'warnings': s.get('warnings', 0)} for s in sitemaps]
            }

        # Opportunities
        print("\n💡 Calculating opportunities...")
        report['opportunities'] = self.calculate_opportunities(pages_df, queries_df)

        # URL Inspections
        if include_inspection and not pages_df.empty:
            print(f"\n🔎 Inspecting top {inspect_top_n} pages...")
            top_urls = pages_df.head(inspect_top_n)['page'].tolist()
            inspections = self.batch_inspect_urls(top_urls)

            # Parse inspection results
            inspection_summary = {
                'inspected': len(inspections),
                'indexed': 0,
                'not_indexed': 0,
                'mobile_usable': 0,
                'has_rich_results': 0,
                'details': []
            }

            for insp in inspections:
                index_result = insp.get('indexStatusResult', {})
                verdict = index_result.get('verdict', 'UNKNOWN')

                if verdict == 'PASS':
                    inspection_summary['indexed'] += 1
                else:
                    inspection_summary['not_indexed'] += 1

                mobile = insp.get('mobileUsabilityResult', {})
                if mobile.get('verdict') == 'PASS':
                    inspection_summary['mobile_usable'] += 1

                rich = insp.get('richResultsResult', {})
                if rich.get('detectedItems'):
                    inspection_summary['has_rich_results'] += 1

                inspection_summary['details'].append({
                    'url': insp.get('url'),
                    'indexed': verdict == 'PASS',
                    'coverage': index_result.get('coverageState', 'UNKNOWN'),
                    'last_crawl': index_result.get('lastCrawlTime'),
                    'mobile_usable': mobile.get('verdict') == 'PASS',
                    'rich_results': bool(rich.get('detectedItems'))
                })

            report['url_inspections'] = inspection_summary

        # Summary
        web_data = report['search_types'].get('web', {})
        report['summary'] = {
            'total_clicks': web_data.get('total_clicks', 0),
            'total_impressions': web_data.get('total_impressions', 0),
            'avg_ctr': web_data.get('avg_ctr', 0),
            'avg_position': web_data.get('avg_position', 0),
            'total_pages': report['top_pages'].get('count', 0),
            'total_queries': report['top_queries'].get('count', 0),
            'sitemap_index_rate': report['sitemaps'].get('index_rate', 0),
            'search_types_with_traffic': len([st for st, data in report['search_types'].items() if data.get('total_clicks', 0) > 0])
        }

        return report


def print_report(report: Dict, summary_only: bool = False):
    """Print formatted report to console."""
    print("\n" + "=" * 70)
    print(f"📊 COMPREHENSIVE GSC REPORT")
    print(f"   Site: {report['site_url']}")
    print(f"   Period: {report['date_range']['start']} to {report['date_range']['end']}")
    print(f"   Generated: {report['generated_at'][:19]}")
    print("=" * 70)

    # Summary
    s = report['summary']
    print(f"\n📈 PERFORMANCE SUMMARY")
    print("-" * 40)
    print(f"   Total Clicks: {s.get('total_clicks', 0):,}")
    print(f"   Total Impressions: {s.get('total_impressions', 0):,}")
    print(f"   Average CTR: {s.get('avg_ctr', 0)}%")
    print(f"   Average Position: {s.get('avg_position', 0)}")
    print(f"   Unique Pages: {s.get('total_pages', 0):,}")
    print(f"   Unique Queries: {s.get('total_queries', 0):,}")
    print(f"   Search Types with Traffic: {s.get('search_types_with_traffic', 0)}")
    print(f"   Sitemap Index Rate: {s.get('sitemap_index_rate', 0)}%")

    if summary_only:
        return

    # Search types
    print(f"\n🔍 SEARCH TYPE BREAKDOWN")
    print("-" * 40)
    for st, data in report['search_types'].items():
        print(f"   {st.upper()}: {data['total_clicks']:,} clicks, {data['total_impressions']:,} impressions")

    # Devices
    if report['devices']:
        print(f"\n📱 DEVICE BREAKDOWN")
        print("-" * 40)
        for d in report['devices']:
            print(f"   {d['device']}: {d['clicks']:,} clicks ({d['ctr']*100:.1f}% CTR)")

    # Countries (top 5)
    if report['countries']:
        print(f"\n🌍 TOP COUNTRIES")
        print("-" * 40)
        for c in report['countries'][:5]:
            print(f"   {c['country']}: {c['clicks']:,} clicks, {c['impressions']:,} impressions")

    # Search appearances
    if report['search_appearances']:
        print(f"\n✨ SEARCH APPEARANCES")
        print("-" * 40)
        for sa in report['search_appearances']:
            print(f"   {sa['searchAppearance']}: {sa['clicks']:,} clicks")

    # Opportunities
    opps = report['opportunities']
    print(f"\n💡 OPPORTUNITIES")
    print("-" * 40)

    if opps.get('quick_wins'):
        print(f"\n   🎯 Quick Wins (Top 5, high position but low CTR):")
        for q in opps['quick_wins'][:5]:
            print(f"      • {q['query'][:50]}: pos {q['position']:.1f}, CTR {q['ctr']*100:.1f}%")

    if opps.get('position_opportunities'):
        print(f"\n   📈 Position Opportunities (push to page 1):")
        for q in opps['position_opportunities'][:5]:
            print(f"      • {q['query'][:50]}: pos {q['position']:.1f}, {q['impressions']:,} impr")

    if opps.get('low_ctr_high_impressions'):
        print(f"\n   📝 Low CTR Pages (improve titles/descriptions):")
        for p in opps['low_ctr_high_impressions'][:5]:
            print(f"      • {p['page'][:60]}: CTR {p['ctr']*100:.1f}%, {p['impressions']:,} impr")

    # URL Inspections
    if report.get('url_inspections') and report['url_inspections'].get('inspected'):
        insp = report['url_inspections']
        print(f"\n🔎 URL INSPECTION SUMMARY")
        print("-" * 40)
        print(f"   Inspected: {insp['inspected']} pages")
        print(f"   Indexed: {insp['indexed']}")
        print(f"   Mobile Usable: {insp['mobile_usable']}")
        print(f"   Has Rich Results: {insp['has_rich_results']}")

    # Sitemaps
    if report.get('sitemaps') and report['sitemaps'].get('count'):
        sm = report['sitemaps']
        print(f"\n🗺️ SITEMAP STATUS")
        print("-" * 40)
        print(f"   Sitemaps: {sm['count']}")
        print(f"   URLs Submitted: {sm['total_urls_submitted']:,}")
        print(f"   URLs Indexed: {sm['total_urls_indexed']:,}")
        print(f"   Index Rate: {sm['index_rate']}%")


def main():
    parser = argparse.ArgumentParser(description='Generate comprehensive GSC report')

    # Required
    parser.add_argument('--site', required=True, help='Site URL (e.g., https://example.com/ or sc-domain:example.com)')

    # Authentication (one required)
    auth_group = parser.add_mutually_exclusive_group(required=True)
    auth_group.add_argument('--key-file', help='Service account JSON key file')
    auth_group.add_argument('--credentials', help='OAuth credentials file (from auth.py)')

    # Date range
    parser.add_argument('--days', type=int, default=28, help='Days to analyze')
    parser.add_argument('--start-date', help='Start date (YYYY-MM-DD)')
    parser.add_argument('--end-date', help='End date (YYYY-MM-DD)')

    # Options
    parser.add_argument('--summary-only', action='store_true', help='Show summary only')
    parser.add_argument('--inspect-top-pages', type=int, default=0, help='Number of top pages to inspect')
    parser.add_argument('--output-dir', help='Directory to export report files')
    parser.add_argument('--json', action='store_true', help='Output full report as JSON')

    args = parser.parse_args()

    # Calculate dates
    if args.start_date and args.end_date:
        start_date = args.start_date
        end_date = args.end_date
    else:
        end_date = (datetime.now() - timedelta(days=3)).strftime('%Y-%m-%d')
        start_date = (datetime.now() - timedelta(days=args.days + 3)).strftime('%Y-%m-%d')

    # Authenticate
    auth_type = "service account" if args.key_file else "OAuth"
    print(f"🔐 Authenticating with {auth_type}...")
    credentials = load_credentials(
        key_file=args.key_file,
        credentials_file=args.credentials
    )

    # Generate report
    reporter = GSCComprehensiveReport(credentials, args.site)
    report = reporter.generate_report(
        start_date,
        end_date,
        include_inspection=args.inspect_top_pages > 0,
        inspect_top_n=args.inspect_top_pages
    )

    # Output
    if args.json:
        print(json.dumps(report, indent=2, default=str))
    else:
        print_report(report, args.summary_only)

    # Export files
    if args.output_dir:
        os.makedirs(args.output_dir, exist_ok=True)

        # Full JSON report
        with open(os.path.join(args.output_dir, 'report.json'), 'w') as f:
            json.dump(report, f, indent=2, default=str)

        # CSV files for data tables
        if report.get('top_pages', {}).get('data'):
            pd.DataFrame(report['top_pages']['data']).to_csv(
                os.path.join(args.output_dir, 'top_pages.csv'), index=False
            )

        if report.get('top_queries', {}).get('data'):
            pd.DataFrame(report['top_queries']['data']).to_csv(
                os.path.join(args.output_dir, 'top_queries.csv'), index=False
            )

        if report.get('trends', {}).get('daily_data'):
            pd.DataFrame(report['trends']['daily_data']).to_csv(
                os.path.join(args.output_dir, 'daily_trends.csv'), index=False
            )

        if report.get('devices'):
            pd.DataFrame(report['devices']).to_csv(
                os.path.join(args.output_dir, 'devices.csv'), index=False
            )

        if report.get('countries'):
            pd.DataFrame(report['countries']).to_csv(
                os.path.join(args.output_dir, 'countries.csv'), index=False
            )

        print(f"\n✅ Report exported to {args.output_dir}/")


if __name__ == "__main__":
    main()
