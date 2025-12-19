#!/usr/bin/env python3
"""
Google Search Console - URL Inspection API

Check index status, mobile usability, and rich results for URLs.

Usage:
    # Inspect single URL
    uv run --with google-api-python-client,google-auth python url_inspection.py \
        --site "https://example.com/" \
        --key-file service_account.json \
        --url "https://example.com/page"

    # Batch inspect from file (one URL per line)
    uv run python url_inspection.py \
        --site "https://example.com/" \
        --key-file service_account.json \
        --urls urls.txt \
        --output inspection_results.csv

    # Check specific URL with verbose output
    uv run python url_inspection.py \
        --site "https://example.com/" \
        --key-file service_account.json \
        --url "https://example.com/page" \
        --verbose

Note: URL Inspection API has a limit of 2,000 URLs per day per property.
"""

import argparse
import json
import time
from pathlib import Path
from typing import Dict, List, Optional

from google.oauth2 import service_account
from googleapiclient.discovery import build


def inspect_url(
    service,
    site_url: str,
    inspection_url: str,
    language_code: str = 'en-US'
) -> Dict:
    """
    Inspect a single URL using the URL Inspection API.

    Args:
        service: Search Console API service
        site_url: Property URL (e.g., 'https://example.com/' or 'sc-domain:example.com')
        inspection_url: URL to inspect (must be within the property)
        language_code: Language for messages (default: en-US)

    Returns:
        Dictionary with inspection results
    """
    body = {
        'inspectionUrl': inspection_url,
        'siteUrl': site_url,
        'languageCode': language_code
    }

    response = service.urlInspection().index().inspect(body=body).execute()
    return response.get('inspectionResult', {})


def parse_inspection_result(result: Dict, url: str) -> Dict:
    """Parse inspection result into a flat dictionary for DataFrame."""

    # Index status
    index_status = result.get('indexStatusResult', {})

    # Mobile usability
    mobile = result.get('mobileUsabilityResult', {})
    mobile_issues = mobile.get('issues', [])

    # Rich results
    rich = result.get('richResultsResult', {})
    rich_issues = []
    for item_type in rich.get('detectedItems', []):
        for item in item_type.get('items', []):
            rich_issues.extend(item.get('issues', []))

    return {
        'url': url,
        # Index status
        'index_verdict': index_status.get('verdict', 'UNKNOWN'),
        'coverage_state': index_status.get('coverageState', ''),
        'indexing_state': index_status.get('indexingState', ''),
        'robots_txt_state': index_status.get('robotsTxtState', ''),
        'page_fetch_state': index_status.get('pageFetchState', ''),
        'last_crawl_time': index_status.get('lastCrawlTime', ''),
        'crawled_as': index_status.get('crawledAs', ''),
        'google_canonical': index_status.get('googleCanonical', ''),
        'user_canonical': index_status.get('userCanonical', ''),
        # Mobile usability
        'mobile_verdict': mobile.get('verdict', 'UNKNOWN'),
        'mobile_issues': ', '.join([i.get('issueType', '') for i in mobile_issues]),
        # Rich results
        'rich_verdict': rich.get('verdict', 'UNKNOWN'),
        'rich_issues': ', '.join([i.get('issueMessage', '') for i in rich_issues]),
        # Link to Search Console
        'inspection_link': result.get('inspectionResultLink', '')
    }


def batch_inspect(
    service,
    site_url: str,
    urls: List[str],
    delay: float = 0.5,
    verbose: bool = False
) -> List[Dict]:
    """
    Batch inspect multiple URLs with rate limiting.

    Args:
        service: Search Console API service
        site_url: Property URL
        urls: List of URLs to inspect
        delay: Delay between requests in seconds (default: 0.5)
        verbose: Print progress

    Returns:
        List of parsed inspection results
    """
    results = []
    total = len(urls)

    for i, url in enumerate(urls, 1):
        try:
            if verbose:
                print(f"  [{i}/{total}] Inspecting: {url}")

            result = inspect_url(service, site_url, url)
            parsed = parse_inspection_result(result, url)
            results.append(parsed)

            # Rate limiting
            if i < total:
                time.sleep(delay)

        except Exception as e:
            print(f"  Error inspecting {url}: {e}")
            results.append({
                'url': url,
                'index_verdict': 'ERROR',
                'coverage_state': str(e)
            })

    return results


def print_inspection_result(result: Dict, verbose: bool = False):
    """Pretty print an inspection result."""

    index_status = result.get('indexStatusResult', {})
    mobile = result.get('mobileUsabilityResult', {})
    rich = result.get('richResultsResult', {})

    verdict = index_status.get('verdict', 'UNKNOWN')
    verdict_emoji = {'PASS': '✅', 'FAIL': '❌', 'NEUTRAL': '⚠️'}.get(verdict, '❓')

    print(f"\n{verdict_emoji} Index Status: {verdict}")
    print(f"   Coverage: {index_status.get('coverageState', 'Unknown')}")

    if index_status.get('lastCrawlTime'):
        print(f"   Last Crawl: {index_status['lastCrawlTime']}")

    if index_status.get('crawledAs'):
        print(f"   Crawled As: {index_status['crawledAs']}")

    # Canonical URLs
    google_canonical = index_status.get('googleCanonical', '')
    user_canonical = index_status.get('userCanonical', '')
    if google_canonical or user_canonical:
        print(f"\n   Canonical URLs:")
        if user_canonical:
            print(f"     User-declared: {user_canonical}")
        if google_canonical:
            print(f"     Google-selected: {google_canonical}")

    # Mobile usability
    mobile_verdict = mobile.get('verdict', 'UNKNOWN')
    mobile_emoji = {'PASS': '✅', 'FAIL': '❌'}.get(mobile_verdict, '❓')
    print(f"\n{mobile_emoji} Mobile Usability: {mobile_verdict}")

    if mobile.get('issues'):
        for issue in mobile['issues']:
            print(f"   - {issue.get('issueType', 'Unknown issue')}")

    # Rich results
    if rich:
        rich_verdict = rich.get('verdict', 'UNKNOWN')
        rich_emoji = {'PASS': '✅', 'FAIL': '❌', 'NEUTRAL': '⚠️'}.get(rich_verdict, '❓')
        print(f"\n{rich_emoji} Rich Results: {rich_verdict}")

        for detected in rich.get('detectedItems', []):
            print(f"   Type: {detected.get('richResultType', 'Unknown')}")
            for item in detected.get('items', []):
                if item.get('issues'):
                    for issue in item['issues']:
                        print(f"     - {issue.get('issueMessage', 'Unknown issue')}")

    # Verbose: additional details
    if verbose:
        print(f"\n   Indexing State: {index_status.get('indexingState', 'Unknown')}")
        print(f"   Robots.txt: {index_status.get('robotsTxtState', 'Unknown')}")
        print(f"   Page Fetch: {index_status.get('pageFetchState', 'Unknown')}")

        if index_status.get('sitemap'):
            print(f"   Sitemaps: {', '.join(index_status['sitemap'])}")

        if index_status.get('referringUrls'):
            print(f"   Referring URLs: {', '.join(index_status['referringUrls'][:3])}")


def main():
    parser = argparse.ArgumentParser(description='Google Search Console URL Inspection')

    # Required arguments
    parser.add_argument('--site', required=True, help='Site URL (e.g., https://example.com/)')
    parser.add_argument('--key-file', required=True, help='Service account JSON key file')

    # URL input (one of these required)
    parser.add_argument('--url', help='Single URL to inspect')
    parser.add_argument('--urls', help='File with URLs to inspect (one per line)')

    # Options
    parser.add_argument('--output', '-o', help='Output CSV file for batch results')
    parser.add_argument('--verbose', '-v', action='store_true', help='Verbose output')
    parser.add_argument('--delay', type=float, default=0.5, help='Delay between requests (default: 0.5s)')

    args = parser.parse_args()

    if not args.url and not args.urls:
        parser.error("Provide either --url or --urls")

    # Authenticate
    print(f"Authenticating with service account...")
    credentials = service_account.Credentials.from_service_account_file(
        args.key_file,
        scopes=['https://www.googleapis.com/auth/webmasters.readonly']
    )

    service = build('searchconsole', 'v1', credentials=credentials)

    # Single URL inspection
    if args.url:
        print(f"\nInspecting: {args.url}")
        result = inspect_url(service, args.site, args.url)
        print_inspection_result(result, verbose=args.verbose)
        return

    # Batch inspection
    if args.urls:
        urls_file = Path(args.urls)
        if not urls_file.exists():
            print(f"Error: File not found: {args.urls}")
            return

        urls = [line.strip() for line in urls_file.read_text().splitlines() if line.strip()]
        print(f"\nInspecting {len(urls)} URLs...")
        print(f"Note: API limit is 2,000 URLs/day per property")

        results = batch_inspect(
            service, args.site, urls,
            delay=args.delay,
            verbose=args.verbose
        )

        # Summary
        verdicts = [r.get('index_verdict', 'UNKNOWN') for r in results]
        print(f"\nSummary:")
        print(f"  ✅ PASS: {verdicts.count('PASS')}")
        print(f"  ❌ FAIL: {verdicts.count('FAIL')}")
        print(f"  ⚠️ NEUTRAL: {verdicts.count('NEUTRAL')}")
        print(f"  ❓ OTHER: {len(verdicts) - verdicts.count('PASS') - verdicts.count('FAIL') - verdicts.count('NEUTRAL')}")

        # Export to CSV
        if args.output:
            import pandas as pd
            df = pd.DataFrame(results)
            df.to_csv(args.output, index=False)
            print(f"\nExported to {args.output}")


if __name__ == "__main__":
    main()
