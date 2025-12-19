#!/usr/bin/env python3
"""
Google Search Console - Content Opportunity Analyzer

Find content optimization opportunities from Search Console data:
- Low CTR / High Impressions (title/meta issues)
- Position 11-20 (first page potential)
- High impressions, low clicks (keyword opportunities)
- Declining performance (content refresh needed)

Usage:
    # Full analysis with all opportunity types
    uv run --with google-api-python-client,google-auth,pandas python analyze_opportunities.py \
        --site "https://example.com/" \
        --key-file service_account.json

    # Export opportunities to CSV
    uv run python analyze_opportunities.py \
        --site "https://example.com/" \
        --key-file service_account.json \
        --output opportunities.csv

    # Customize thresholds
    uv run python analyze_opportunities.py \
        --site "https://example.com/" \
        --key-file service_account.json \
        --min-impressions 200 \
        --ctr-threshold 0.02

    # Focus on specific opportunity type
    uv run python analyze_opportunities.py \
        --site "https://example.com/" \
        --key-file service_account.json \
        --analysis-type low-ctr
"""

import argparse
from datetime import datetime, timedelta
from typing import Dict, List, Tuple
import sys
import os

# Add scripts directory to path for utils import
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import pandas as pd
from google.oauth2 import service_account
from googleapiclient.discovery import build

from utils import load_credentials


def get_search_data(
    credentials,
    site_url: str,
    start_date: str,
    end_date: str,
    dimensions: List[str]
) -> pd.DataFrame:
    """Fetch search analytics data."""
    service = build('webmasters', 'v3', credentials=credentials)

    all_data = []
    start_row = 0
    row_limit = 25000

    while True:
        body = {
            'startDate': start_date,
            'endDate': end_date,
            'dimensions': dimensions,
            'rowLimit': row_limit,
            'startRow': start_row
        }

        response = service.searchanalytics().query(siteUrl=site_url, body=body).execute()
        rows = response.get('rows', [])

        if not rows:
            break

        for row in rows:
            record = {
                'clicks': row.get('clicks', 0),
                'impressions': row.get('impressions', 0),
                'ctr': row.get('ctr', 0),
                'position': row.get('position', 0)
            }
            for i, dim in enumerate(dimensions):
                if i < len(row.get('keys', [])):
                    record[dim] = row['keys'][i]
            all_data.append(record)

        if len(rows) < row_limit:
            break
        start_row += row_limit

    return pd.DataFrame(all_data) if all_data else pd.DataFrame()


def find_low_ctr_opportunities(
    df: pd.DataFrame,
    min_impressions: int = 100,
    max_ctr: float = 0.03,
    max_position: float = 20
) -> pd.DataFrame:
    """
    Find queries with high impressions but low CTR.
    These are prime candidates for title tag / meta description optimization.
    """
    if df.empty:
        return pd.DataFrame()

    opportunities = df[
        (df['impressions'] >= min_impressions) &
        (df['ctr'] < max_ctr) &
        (df['position'] <= max_position)
    ].copy()

    # Calculate potential clicks if CTR improved to expected CTR for position
    # Expected CTR by position (approximate industry averages)
    expected_ctr = {
        1: 0.30, 2: 0.15, 3: 0.10, 4: 0.07, 5: 0.05,
        6: 0.04, 7: 0.03, 8: 0.03, 9: 0.02, 10: 0.02,
        11: 0.01, 12: 0.01, 13: 0.01, 14: 0.01, 15: 0.01
    }

    def get_expected_ctr(pos):
        pos = int(round(pos))
        return expected_ctr.get(pos, 0.01)

    opportunities['expected_ctr'] = opportunities['position'].apply(get_expected_ctr)
    opportunities['ctr_gap'] = opportunities['expected_ctr'] - opportunities['ctr']
    opportunities['potential_clicks'] = (
        opportunities['impressions'] * opportunities['ctr_gap']
    ).round(0).astype(int)

    opportunities['opportunity_type'] = 'Low CTR'
    opportunities['action'] = 'Improve title tag and meta description'

    return opportunities.sort_values('potential_clicks', ascending=False)


def find_position_opportunities(
    df: pd.DataFrame,
    min_impressions: int = 50,
    min_position: float = 8,
    max_position: float = 20
) -> pd.DataFrame:
    """
    Find queries ranking on page 2 or bottom of page 1.
    Small ranking improvements could yield significant traffic gains.
    """
    if df.empty:
        return pd.DataFrame()

    opportunities = df[
        (df['impressions'] >= min_impressions) &
        (df['position'] >= min_position) &
        (df['position'] <= max_position)
    ].copy()

    # Estimate traffic gain if moved to position 5
    target_position = 5
    opportunities['position_gap'] = opportunities['position'] - target_position

    # Very rough estimate: each position improvement = ~30% more clicks
    opportunities['potential_multiplier'] = (
        opportunities['position_gap'] * 0.3
    ).clip(lower=0.5, upper=5)

    opportunities['potential_clicks'] = (
        opportunities['clicks'] * opportunities['potential_multiplier']
    ).round(0).astype(int)

    opportunities['opportunity_type'] = 'Position Opportunity'
    opportunities['action'] = 'Strengthen content and build backlinks'

    return opportunities.sort_values('potential_clicks', ascending=False)


def find_keyword_opportunities(
    df: pd.DataFrame,
    min_impressions: int = 500,
    max_clicks: int = 10,
    max_position: float = 50
) -> pd.DataFrame:
    """
    Find queries with high impressions but almost no clicks.
    These may represent content gaps or new keyword targets.
    """
    if df.empty:
        return pd.DataFrame()

    opportunities = df[
        (df['impressions'] >= min_impressions) &
        (df['clicks'] <= max_clicks) &
        (df['position'] <= max_position)
    ].copy()

    opportunities['opportunity_type'] = 'Keyword Discovery'
    opportunities['action'] = 'Create dedicated content or optimize existing page'
    opportunities['potential_clicks'] = (opportunities['impressions'] * 0.02).round(0).astype(int)

    return opportunities.sort_values('impressions', ascending=False)


def find_declining_queries(
    credentials,
    site_url: str,
    dimensions: List[str],
    lookback_days: int = 90,
    compare_days: int = 30
) -> pd.DataFrame:
    """
    Find queries with declining performance over time.
    Compare recent period to earlier period.
    """
    end_date = (datetime.now() - timedelta(days=3)).strftime('%Y-%m-%d')
    mid_date = (datetime.now() - timedelta(days=3 + compare_days)).strftime('%Y-%m-%d')
    start_date = (datetime.now() - timedelta(days=3 + lookback_days)).strftime('%Y-%m-%d')

    # Get recent data
    recent_df = get_search_data(credentials, site_url, mid_date, end_date, dimensions)

    # Get earlier data
    earlier_df = get_search_data(credentials, site_url, start_date, mid_date, dimensions)

    if recent_df.empty or earlier_df.empty:
        return pd.DataFrame()

    # Merge and compare
    recent_df = recent_df.rename(columns={
        'clicks': 'recent_clicks',
        'impressions': 'recent_impressions',
        'position': 'recent_position',
        'ctr': 'recent_ctr'
    })

    earlier_df = earlier_df.rename(columns={
        'clicks': 'earlier_clicks',
        'impressions': 'earlier_impressions',
        'position': 'earlier_position',
        'ctr': 'earlier_ctr'
    })

    # Determine merge keys
    merge_keys = [d for d in dimensions if d in recent_df.columns and d in earlier_df.columns]

    merged = recent_df.merge(earlier_df, on=merge_keys, how='outer').fillna(0)

    # Calculate changes
    merged['click_change'] = merged['recent_clicks'] - merged['earlier_clicks']
    merged['click_change_pct'] = (
        merged['click_change'] / merged['earlier_clicks'].replace(0, 1)
    ).round(2)

    merged['position_change'] = merged['recent_position'] - merged['earlier_position']

    # Filter for declining queries (significant drop in clicks)
    declining = merged[
        (merged['earlier_clicks'] >= 10) &
        (merged['click_change_pct'] < -0.3)  # 30%+ decline
    ].copy()

    declining['opportunity_type'] = 'Declining Performance'
    declining['action'] = 'Refresh and update content'
    declining['potential_clicks'] = (-declining['click_change']).round(0).astype(int)

    return declining.sort_values('click_change', ascending=True)


def main():
    parser = argparse.ArgumentParser(description='Analyze Search Console for content opportunities')

    # Required arguments
    parser.add_argument('--site', required=True, help='Site URL (e.g., https://example.com/ or sc-domain:example.com)')

    # Authentication (one required)
    auth_group = parser.add_mutually_exclusive_group(required=True)
    auth_group.add_argument('--key-file', help='Service account JSON key file')
    auth_group.add_argument('--credentials', help='OAuth credentials file (from auth.py)')

    # Analysis options
    parser.add_argument('--days', type=int, default=28, help='Days to analyze (default: 28)')
    parser.add_argument('--analysis-type', choices=['all', 'low-ctr', 'position', 'keywords', 'declining'],
                       default='all', help='Type of analysis to run')

    # Thresholds
    parser.add_argument('--min-impressions', type=int, default=100, help='Minimum impressions (default: 100)')
    parser.add_argument('--ctr-threshold', type=float, default=0.03, help='CTR threshold (default: 0.03)')

    # Output
    parser.add_argument('--output', '-o', help='Output CSV file')
    parser.add_argument('--limit', type=int, default=20, help='Results to display per category (default: 20)')

    args = parser.parse_args()

    # Calculate dates
    end_date = (datetime.now() - timedelta(days=3)).strftime('%Y-%m-%d')
    start_date = (datetime.now() - timedelta(days=args.days + 3)).strftime('%Y-%m-%d')

    # Authenticate
    auth_type = "service account" if args.key_file else "OAuth"
    print(f"Authenticating with {auth_type}...")
    credentials = load_credentials(
        key_file=args.key_file,
        credentials_file=args.credentials
    )

    print(f"Analyzing {args.site} from {start_date} to {end_date}...")

    all_opportunities = []

    # Get base data
    if args.analysis_type in ['all', 'low-ctr', 'position', 'keywords']:
        print("\nFetching search data (query + page dimensions)...")
        df = get_search_data(credentials, args.site, start_date, end_date, ['query', 'page'])

        if df.empty:
            print("No data found!")
            return

        print(f"  Found {len(df)} query-page combinations")

    # Low CTR Analysis
    if args.analysis_type in ['all', 'low-ctr']:
        print("\n📊 LOW CTR OPPORTUNITIES")
        print("=" * 60)
        print("Queries with good visibility but poor click-through rate.")
        print("Action: Improve title tags and meta descriptions.\n")

        low_ctr = find_low_ctr_opportunities(
            df,
            min_impressions=args.min_impressions,
            max_ctr=args.ctr_threshold
        )

        if not low_ctr.empty:
            display_cols = ['query', 'page', 'impressions', 'clicks', 'ctr', 'position', 'potential_clicks']
            display_cols = [c for c in display_cols if c in low_ctr.columns]
            print(low_ctr[display_cols].head(args.limit).to_string(index=False))
            print(f"\nTotal opportunities: {len(low_ctr)}")
            print(f"Total potential clicks: {low_ctr['potential_clicks'].sum():,}")
            all_opportunities.append(low_ctr)
        else:
            print("No low CTR opportunities found.")

    # Position Opportunities
    if args.analysis_type in ['all', 'position']:
        print("\n🎯 POSITION OPPORTUNITIES")
        print("=" * 60)
        print("Queries ranking positions 8-20 (striking distance of page 1).")
        print("Action: Strengthen content, build backlinks, improve E-E-A-T.\n")

        position = find_position_opportunities(df, min_impressions=args.min_impressions // 2)

        if not position.empty:
            display_cols = ['query', 'page', 'impressions', 'clicks', 'position', 'potential_clicks']
            display_cols = [c for c in display_cols if c in position.columns]
            print(position[display_cols].head(args.limit).to_string(index=False))
            print(f"\nTotal opportunities: {len(position)}")
            all_opportunities.append(position)
        else:
            print("No position opportunities found.")

    # Keyword Discovery
    if args.analysis_type in ['all', 'keywords']:
        print("\n🔍 KEYWORD DISCOVERY")
        print("=" * 60)
        print("High-impression queries with almost no clicks.")
        print("Action: Create dedicated content or better target existing pages.\n")

        keywords = find_keyword_opportunities(df, min_impressions=args.min_impressions * 5)

        if not keywords.empty:
            display_cols = ['query', 'page', 'impressions', 'clicks', 'position']
            display_cols = [c for c in display_cols if c in keywords.columns]
            print(keywords[display_cols].head(args.limit).to_string(index=False))
            print(f"\nTotal discoveries: {len(keywords)}")
            all_opportunities.append(keywords)
        else:
            print("No keyword opportunities found.")

    # Declining Performance
    if args.analysis_type in ['all', 'declining']:
        print("\n📉 DECLINING QUERIES")
        print("=" * 60)
        print("Queries with significant traffic loss vs. previous period.")
        print("Action: Refresh content, check for technical issues.\n")

        declining = find_declining_queries(credentials, args.site, ['query'])

        if not declining.empty:
            display_cols = ['query', 'earlier_clicks', 'recent_clicks', 'click_change_pct', 'position_change']
            display_cols = [c for c in display_cols if c in declining.columns]
            print(declining[display_cols].head(args.limit).to_string(index=False))
            print(f"\nTotal declining: {len(declining)}")
            all_opportunities.append(declining)
        else:
            print("No significant declines found.")

    # Export combined results
    if args.output and all_opportunities:
        combined = pd.concat(all_opportunities, ignore_index=True)
        combined.to_csv(args.output, index=False)
        print(f"\n✅ Exported {len(combined)} opportunities to {args.output}")


if __name__ == "__main__":
    main()
