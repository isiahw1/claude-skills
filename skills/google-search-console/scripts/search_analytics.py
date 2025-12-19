#!/usr/bin/env python3
"""
Google Search Console - Search Analytics Query

Query search performance data (clicks, impressions, CTR, position).

Usage:
    # Basic query (last 28 days, by query)
    uv run --with google-api-python-client,google-auth,pandas python search_analytics.py \
        --site "https://example.com/" --key-file service_account.json

    # Custom date range with page dimension
    uv run python search_analytics.py \
        --site "https://example.com/" \
        --key-file service_account.json \
        --start-date 2024-01-01 \
        --end-date 2024-01-31 \
        --dimensions query page

    # Filter by specific page
    uv run python search_analytics.py \
        --site "https://example.com/" \
        --key-file service_account.json \
        --filter-dimension page \
        --filter-expression "/blog/" \
        --filter-operator contains

    # Export to CSV
    uv run python search_analytics.py \
        --site "https://example.com/" \
        --key-file service_account.json \
        --output report.csv
"""

import argparse
from datetime import datetime, timedelta
from typing import List, Optional
import json

import pandas as pd
from google.oauth2 import service_account
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build


def load_credentials(key_file: str = None, credentials_file: str = None):
    """Load credentials from service account or OAuth credentials file."""
    if key_file:
        return service_account.Credentials.from_service_account_file(
            key_file,
            scopes=['https://www.googleapis.com/auth/webmasters.readonly']
        )
    elif credentials_file:
        with open(credentials_file, 'r') as f:
            creds_data = json.load(f)
        return Credentials(
            token=creds_data.get('token'),
            refresh_token=creds_data.get('refresh_token'),
            token_uri=creds_data.get('token_uri'),
            client_id=creds_data.get('client_id'),
            client_secret=creds_data.get('client_secret'),
            scopes=creds_data.get('scopes')
        )
    else:
        raise ValueError("Must provide either --key-file or --credentials")


def get_search_analytics(
    site_url: str,
    credentials,
    start_date: str,
    end_date: str,
    dimensions: List[str] = None,
    search_type: str = 'web',
    filter_dimension: str = None,
    filter_operator: str = 'contains',
    filter_expression: str = None,
    row_limit: int = 25000,
    start_row: int = 0
) -> pd.DataFrame:
    """
    Query Search Analytics data from Google Search Console.

    Args:
        site_url: Property URL (e.g., 'https://example.com/' or 'sc-domain:example.com')
        credentials: Authenticated credentials object
        start_date: Start date (YYYY-MM-DD)
        end_date: End date (YYYY-MM-DD)
        dimensions: List of dimensions to group by (query, page, country, device, date)
        search_type: Search type (web, image, video, news, discover, googleNews)
        filter_dimension: Dimension to filter on
        filter_operator: Filter operator (contains, equals, notContains, notEquals, includingRegex, excludingRegex)
        filter_expression: Filter value
        row_limit: Maximum rows to return (max 25000)
        start_row: Starting row for pagination

    Returns:
        pandas DataFrame with results
    """
    service = build('webmasters', 'v3', credentials=credentials)

    # Build request body
    body = {
        'startDate': start_date,
        'endDate': end_date,
        'rowLimit': row_limit,
        'startRow': start_row,
        'type': search_type
    }

    if dimensions:
        body['dimensions'] = dimensions

    if filter_dimension and filter_expression:
        body['dimensionFilterGroups'] = [{
            'filters': [{
                'dimension': filter_dimension,
                'operator': filter_operator,
                'expression': filter_expression
            }]
        }]

    # Execute query
    response = service.searchanalytics().query(siteUrl=site_url, body=body).execute()

    # Parse results
    rows = response.get('rows', [])

    if not rows:
        return pd.DataFrame()

    # Build DataFrame
    data = []
    for row in rows:
        record = {
            'clicks': row.get('clicks', 0),
            'impressions': row.get('impressions', 0),
            'ctr': row.get('ctr', 0),
            'position': row.get('position', 0)
        }

        # Add dimension keys
        if dimensions and 'keys' in row:
            for i, dim in enumerate(dimensions):
                if i < len(row['keys']):
                    record[dim] = row['keys'][i]

        data.append(record)

    df = pd.DataFrame(data)

    # Reorder columns
    dim_cols = dimensions if dimensions else []
    metric_cols = ['clicks', 'impressions', 'ctr', 'position']
    col_order = dim_cols + metric_cols
    df = df[[c for c in col_order if c in df.columns]]

    return df


def get_all_data(
    site_url: str,
    credentials,
    start_date: str,
    end_date: str,
    dimensions: List[str] = None,
    **kwargs
) -> pd.DataFrame:
    """
    Fetch all available data with pagination (handles >25000 rows).
    """
    all_data = []
    start_row = 0
    row_limit = 25000

    while True:
        df = get_search_analytics(
            site_url=site_url,
            credentials=credentials,
            start_date=start_date,
            end_date=end_date,
            dimensions=dimensions,
            row_limit=row_limit,
            start_row=start_row,
            **kwargs
        )

        if df.empty:
            break

        all_data.append(df)

        if len(df) < row_limit:
            break

        start_row += row_limit
        print(f"  Fetched {start_row} rows...")

    if not all_data:
        return pd.DataFrame()

    return pd.concat(all_data, ignore_index=True)


def main():
    parser = argparse.ArgumentParser(description='Query Google Search Console Analytics')

    # Required arguments
    parser.add_argument('--site', required=True, help='Site URL (e.g., https://example.com/ or sc-domain:example.com)')

    # Authentication (one required)
    auth_group = parser.add_mutually_exclusive_group(required=True)
    auth_group.add_argument('--key-file', help='Service account JSON key file')
    auth_group.add_argument('--credentials', help='OAuth credentials file (from auth.py)')

    # Date range
    parser.add_argument('--days', type=int, default=28, help='Number of days to query (default: 28)')
    parser.add_argument('--start-date', help='Start date (YYYY-MM-DD)')
    parser.add_argument('--end-date', help='End date (YYYY-MM-DD)')

    # Query options
    parser.add_argument('--dimensions', nargs='+', default=['query'],
                       help='Dimensions to group by (query, page, country, device, date)')
    parser.add_argument('--search-type', default='web',
                       choices=['web', 'image', 'video', 'news', 'discover', 'googleNews'],
                       help='Search type')

    # Filters
    parser.add_argument('--filter-dimension', help='Dimension to filter')
    parser.add_argument('--filter-operator', default='contains',
                       choices=['contains', 'equals', 'notContains', 'notEquals',
                               'includingRegex', 'excludingRegex'],
                       help='Filter operator')
    parser.add_argument('--filter-expression', help='Filter value')

    # Output
    parser.add_argument('--output', '-o', help='Output CSV file')
    parser.add_argument('--limit', type=int, default=50, help='Number of rows to display (default: 50)')

    args = parser.parse_args()

    # Calculate dates
    if args.start_date and args.end_date:
        start_date = args.start_date
        end_date = args.end_date
    else:
        end_date = (datetime.now() - timedelta(days=3)).strftime('%Y-%m-%d')  # 3 day delay
        start_date = (datetime.now() - timedelta(days=args.days + 3)).strftime('%Y-%m-%d')

    # Authenticate
    auth_type = "service account" if args.key_file else "OAuth"
    print(f"Authenticating with {auth_type}...")
    credentials = load_credentials(
        key_file=args.key_file,
        credentials_file=args.credentials
    )

    # Query data
    print(f"Querying {args.site} from {start_date} to {end_date}...")
    print(f"Dimensions: {', '.join(args.dimensions)}")

    df = get_all_data(
        site_url=args.site,
        credentials=credentials,
        start_date=start_date,
        end_date=end_date,
        dimensions=args.dimensions,
        search_type=args.search_type,
        filter_dimension=args.filter_dimension,
        filter_operator=args.filter_operator,
        filter_expression=args.filter_expression
    )

    if df.empty:
        print("\nNo data found for the specified parameters.")
        return

    print(f"\nFound {len(df)} rows")

    # Summary statistics
    print(f"\nSummary:")
    print(f"  Total Clicks: {df['clicks'].sum():,.0f}")
    print(f"  Total Impressions: {df['impressions'].sum():,.0f}")
    print(f"  Average CTR: {df['ctr'].mean():.2%}")
    print(f"  Average Position: {df['position'].mean():.1f}")

    # Show top results
    print(f"\nTop {min(args.limit, len(df))} results by clicks:")
    print(df.sort_values('clicks', ascending=False).head(args.limit).to_string(index=False))

    # Export to CSV
    if args.output:
        df.to_csv(args.output, index=False)
        print(f"\nExported to {args.output}")


if __name__ == "__main__":
    main()
