#!/usr/bin/env python3
"""
Google Search Console - Top Performing Pages Analysis

Comprehensive analysis of best performing pages with multiple metrics and breakdowns.

Usage:
    # Basic top pages report (last 28 days)
    uv run --with google-api-python-client,google-auth,pandas python top_pages.py \
        --site "https://example.com/" --key-file service_account.json

    # Top pages by different metrics
    uv run python top_pages.py \
        --site "https://example.com/" --key-file service_account.json \
        --sort-by impressions --limit 100

    # With device breakdown
    uv run python top_pages.py \
        --site "https://example.com/" --key-file service_account.json \
        --breakdown device

    # Compare to previous period
    uv run python top_pages.py \
        --site "https://example.com/" --key-file service_account.json \
        --compare-period

    # Export full report
    uv run python top_pages.py \
        --site "https://example.com/" --key-file service_account.json \
        --output top_pages_report.csv
"""

import argparse
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import json
import sys
import os

# Add scripts directory to path for utils import
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import pandas as pd
from google.oauth2 import service_account
from googleapiclient.discovery import build

from utils import load_credentials, add_auth_args


def get_top_pages(
    credentials,
    site_url: str,
    start_date: str,
    end_date: str,
    search_type: str = 'web',
    row_limit: int = 25000
) -> pd.DataFrame:
    """Fetch top performing pages."""
    service = build('webmasters', 'v3', credentials=credentials)

    body = {
        'startDate': start_date,
        'endDate': end_date,
        'dimensions': ['page'],
        'rowLimit': row_limit,
        'type': search_type
    }

    response = service.searchanalytics().query(siteUrl=site_url, body=body).execute()
    rows = response.get('rows', [])

    if not rows:
        return pd.DataFrame()

    data = []
    for row in rows:
        data.append({
            'page': row['keys'][0],
            'clicks': row['clicks'],
            'impressions': row['impressions'],
            'ctr': row['ctr'],
            'position': row['position']
        })

    return pd.DataFrame(data)


def get_pages_with_breakdown(
    credentials,
    site_url: str,
    start_date: str,
    end_date: str,
    breakdown: str,  # 'device', 'country', 'query', 'searchAppearance'
    search_type: str = 'web',
    row_limit: int = 25000
) -> pd.DataFrame:
    """Fetch pages with additional dimension breakdown."""
    service = build('webmasters', 'v3', credentials=credentials)

    body = {
        'startDate': start_date,
        'endDate': end_date,
        'dimensions': ['page', breakdown],
        'rowLimit': row_limit,
        'type': search_type
    }

    response = service.searchanalytics().query(siteUrl=site_url, body=body).execute()
    rows = response.get('rows', [])

    if not rows:
        return pd.DataFrame()

    data = []
    for row in rows:
        data.append({
            'page': row['keys'][0],
            breakdown: row['keys'][1],
            'clicks': row['clicks'],
            'impressions': row['impressions'],
            'ctr': row['ctr'],
            'position': row['position']
        })

    return pd.DataFrame(data)


def get_page_trends(
    credentials,
    site_url: str,
    start_date: str,
    end_date: str,
    top_n_pages: int = 10,
    search_type: str = 'web'
) -> pd.DataFrame:
    """Get daily trends for top pages."""
    service = build('webmasters', 'v3', credentials=credentials)

    # First get top pages
    top_pages_df = get_top_pages(credentials, site_url, start_date, end_date, search_type, top_n_pages)

    if top_pages_df.empty:
        return pd.DataFrame()

    top_page_urls = top_pages_df['page'].tolist()

    # Get daily data for top pages
    body = {
        'startDate': start_date,
        'endDate': end_date,
        'dimensions': ['date', 'page'],
        'rowLimit': 25000,
        'type': search_type,
        'dimensionFilterGroups': [{
            'filters': [{
                'dimension': 'page',
                'operator': 'includingRegex',
                'expression': '|'.join([f"^{url.replace('.', '\\.').replace('/', '\\/')}$" for url in top_page_urls[:10]])
            }]
        }]
    }

    response = service.searchanalytics().query(siteUrl=site_url, body=body).execute()
    rows = response.get('rows', [])

    if not rows:
        return pd.DataFrame()

    data = []
    for row in rows:
        data.append({
            'date': row['keys'][0],
            'page': row['keys'][1],
            'clicks': row['clicks'],
            'impressions': row['impressions'],
            'ctr': row['ctr'],
            'position': row['position']
        })

    return pd.DataFrame(data)


def calculate_page_scores(df: pd.DataFrame) -> pd.DataFrame:
    """Calculate composite performance scores for pages."""
    if df.empty:
        return df

    df = df.copy()

    # Normalize metrics (0-1 scale)
    df['clicks_norm'] = df['clicks'] / df['clicks'].max() if df['clicks'].max() > 0 else 0
    df['impressions_norm'] = df['impressions'] / df['impressions'].max() if df['impressions'].max() > 0 else 0
    df['ctr_norm'] = df['ctr'] / df['ctr'].max() if df['ctr'].max() > 0 else 0
    df['position_norm'] = 1 - (df['position'] / 100).clip(0, 1)  # Lower position = better

    # Composite score (weighted)
    df['performance_score'] = (
        df['clicks_norm'] * 0.35 +
        df['impressions_norm'] * 0.25 +
        df['ctr_norm'] * 0.25 +
        df['position_norm'] * 0.15
    ) * 100

    # Round and clean up
    df['performance_score'] = df['performance_score'].round(1)

    # Remove intermediate columns
    df = df.drop(columns=['clicks_norm', 'impressions_norm', 'ctr_norm', 'position_norm'])

    return df


def compare_periods(
    credentials,
    site_url: str,
    current_start: str,
    current_end: str,
    previous_start: str,
    previous_end: str,
    search_type: str = 'web'
) -> pd.DataFrame:
    """Compare page performance between two periods."""

    current_df = get_top_pages(credentials, site_url, current_start, current_end, search_type)
    previous_df = get_top_pages(credentials, site_url, previous_start, previous_end, search_type)

    if current_df.empty:
        return pd.DataFrame()

    # Merge datasets
    merged = current_df.merge(
        previous_df,
        on='page',
        how='left',
        suffixes=('', '_prev')
    )

    # Calculate changes
    merged['clicks_change'] = merged['clicks'] - merged['clicks_prev'].fillna(0)
    merged['clicks_change_pct'] = ((merged['clicks'] - merged['clicks_prev'].fillna(0)) / merged['clicks_prev'].fillna(1) * 100).round(1)
    merged['impressions_change'] = merged['impressions'] - merged['impressions_prev'].fillna(0)
    merged['impressions_change_pct'] = ((merged['impressions'] - merged['impressions_prev'].fillna(0)) / merged['impressions_prev'].fillna(1) * 100).round(1)
    merged['ctr_change'] = merged['ctr'] - merged['ctr_prev'].fillna(0)
    merged['position_change'] = merged['position_prev'].fillna(merged['position']) - merged['position']  # Positive = improved

    # Mark new pages
    merged['is_new'] = merged['clicks_prev'].isna()

    return merged


def get_search_appearance_breakdown(
    credentials,
    site_url: str,
    start_date: str,
    end_date: str
) -> pd.DataFrame:
    """Get page performance broken down by search appearance type."""
    service = build('webmasters', 'v3', credentials=credentials)

    body = {
        'startDate': start_date,
        'endDate': end_date,
        'dimensions': ['page', 'searchAppearance'],
        'rowLimit': 25000
    }

    response = service.searchanalytics().query(siteUrl=site_url, body=body).execute()
    rows = response.get('rows', [])

    if not rows:
        return pd.DataFrame()

    data = []
    for row in rows:
        data.append({
            'page': row['keys'][0],
            'search_appearance': row['keys'][1],
            'clicks': row['clicks'],
            'impressions': row['impressions'],
            'ctr': row['ctr'],
            'position': row['position']
        })

    return pd.DataFrame(data)


def categorize_pages(df: pd.DataFrame) -> pd.DataFrame:
    """Categorize pages by performance tier."""
    if df.empty:
        return df

    df = df.copy()

    # Define thresholds based on percentiles
    clicks_75 = df['clicks'].quantile(0.75)
    clicks_50 = df['clicks'].quantile(0.50)
    clicks_25 = df['clicks'].quantile(0.25)

    def get_tier(clicks):
        if clicks >= clicks_75:
            return 'Star Performers'
        elif clicks >= clicks_50:
            return 'Solid Performers'
        elif clicks >= clicks_25:
            return 'Developing'
        else:
            return 'Low Traffic'

    df['tier'] = df['clicks'].apply(get_tier)

    return df


def generate_report_summary(df: pd.DataFrame) -> Dict:
    """Generate summary statistics for the top pages report."""
    if df.empty:
        return {}

    summary = {
        'total_pages': len(df),
        'total_clicks': int(df['clicks'].sum()),
        'total_impressions': int(df['impressions'].sum()),
        'average_ctr': round(df['ctr'].mean() * 100, 2),
        'average_position': round(df['position'].mean(), 1),
        'top_page': df.iloc[0]['page'] if len(df) > 0 else None,
        'top_page_clicks': int(df.iloc[0]['clicks']) if len(df) > 0 else 0,
        'pages_with_top_10': len(df[df['position'] <= 10]),
        'pages_with_over_1000_clicks': len(df[df['clicks'] >= 1000]),
        'pages_with_over_5pct_ctr': len(df[df['ctr'] >= 0.05])
    }

    return summary


def main():
    parser = argparse.ArgumentParser(description='Analyze top performing pages in Google Search Console')

    # Required arguments
    parser.add_argument('--site', required=True, help='Site URL (e.g., https://example.com/ or sc-domain:example.com)')

    # Authentication (one required)
    add_auth_args(parser)

    # Date range
    parser.add_argument('--days', type=int, default=28, help='Number of days to analyze (default: 28)')
    parser.add_argument('--start-date', help='Start date (YYYY-MM-DD)')
    parser.add_argument('--end-date', help='End date (YYYY-MM-DD)')

    # Analysis options
    parser.add_argument('--sort-by', default='clicks',
                       choices=['clicks', 'impressions', 'ctr', 'position', 'performance_score'],
                       help='Metric to sort by')
    parser.add_argument('--limit', type=int, default=50, help='Number of top pages to show')
    parser.add_argument('--breakdown', choices=['device', 'country', 'query', 'searchAppearance'],
                       help='Additional dimension to break down by')
    parser.add_argument('--search-type', default='web',
                       choices=['web', 'image', 'video', 'news', 'discover', 'googleNews'],
                       help='Search type to analyze')

    # Comparison
    parser.add_argument('--compare-period', action='store_true',
                       help='Compare to previous period of same length')

    # Output
    parser.add_argument('--output', '-o', help='Output CSV file')
    parser.add_argument('--json', action='store_true', help='Output summary as JSON')

    args = parser.parse_args()

    # Calculate dates
    if args.start_date and args.end_date:
        end_date = args.end_date
        start_date = args.start_date
    else:
        end_date = (datetime.now() - timedelta(days=3)).strftime('%Y-%m-%d')
        start_date = (datetime.now() - timedelta(days=args.days + 3)).strftime('%Y-%m-%d')

    # Calculate comparison period dates
    date_diff = (datetime.strptime(end_date, '%Y-%m-%d') - datetime.strptime(start_date, '%Y-%m-%d')).days
    prev_end = (datetime.strptime(start_date, '%Y-%m-%d') - timedelta(days=1)).strftime('%Y-%m-%d')
    prev_start = (datetime.strptime(prev_end, '%Y-%m-%d') - timedelta(days=date_diff)).strftime('%Y-%m-%d')

    # Authenticate
    auth_type = "service account" if args.key_file else "OAuth"
    print(f"Authenticating with {auth_type}...")
    credentials = load_credentials(
        key_file=args.key_file,
        credentials_file=args.credentials
    )

    print(f"\n📊 Top Performing Pages Analysis")
    print(f"   Site: {args.site}")
    print(f"   Period: {start_date} to {end_date}")
    print(f"   Search Type: {args.search_type}")
    print("=" * 60)

    # Get main data
    if args.breakdown:
        print(f"\nFetching pages with {args.breakdown} breakdown...")
        df = get_pages_with_breakdown(
            credentials, args.site, start_date, end_date,
            args.breakdown, args.search_type
        )
    else:
        print(f"\nFetching top pages...")
        df = get_top_pages(credentials, args.site, start_date, end_date, args.search_type)

    if df.empty:
        print("\nNo data found for the specified parameters.")
        return

    # Calculate performance scores
    df = calculate_page_scores(df)
    df = categorize_pages(df)

    # Compare periods if requested
    if args.compare_period:
        print(f"\nComparing to previous period: {prev_start} to {prev_end}...")
        comparison_df = compare_periods(
            credentials, args.site,
            start_date, end_date,
            prev_start, prev_end,
            args.search_type
        )
        df = comparison_df

    # Sort
    ascending = args.sort_by == 'position'  # Lower position is better
    df = df.sort_values(args.sort_by, ascending=ascending)

    # Generate summary
    summary = generate_report_summary(df)

    # Display summary
    print(f"\n📈 Summary")
    print(f"   Total Pages: {summary['total_pages']:,}")
    print(f"   Total Clicks: {summary['total_clicks']:,}")
    print(f"   Total Impressions: {summary['total_impressions']:,}")
    print(f"   Average CTR: {summary['average_ctr']}%")
    print(f"   Average Position: {summary['average_position']}")
    print(f"   Pages in Top 10: {summary['pages_with_top_10']}")
    print(f"   Pages with 1000+ clicks: {summary['pages_with_over_1000_clicks']}")
    print(f"   Pages with 5%+ CTR: {summary['pages_with_over_5pct_ctr']}")

    # Display top pages
    display_cols = ['page', 'clicks', 'impressions', 'ctr', 'position', 'performance_score', 'tier']
    if args.breakdown:
        display_cols.insert(1, args.breakdown)
    if args.compare_period:
        display_cols.extend(['clicks_change', 'clicks_change_pct', 'position_change'])

    display_cols = [c for c in display_cols if c in df.columns]

    print(f"\n🏆 Top {min(args.limit, len(df))} Pages (sorted by {args.sort_by}):")
    print("-" * 60)

    display_df = df[display_cols].head(args.limit).copy()
    display_df['ctr'] = display_df['ctr'].apply(lambda x: f"{x:.2%}")
    display_df['position'] = display_df['position'].apply(lambda x: f"{x:.1f}")

    print(display_df.to_string(index=False))

    # Tier breakdown
    print(f"\n📊 Performance Tiers:")
    tier_summary = df.groupby('tier').agg({
        'page': 'count',
        'clicks': 'sum',
        'impressions': 'sum'
    }).rename(columns={'page': 'pages'})
    print(tier_summary.to_string())

    # Export
    if args.output:
        df.to_csv(args.output, index=False)
        print(f"\n✅ Exported full report to {args.output}")

    if args.json:
        print(f"\n📄 JSON Summary:")
        print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
