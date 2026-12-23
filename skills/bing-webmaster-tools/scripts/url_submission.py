#!/usr/bin/env python3
"""
Bing Webmaster Tools - URL Submission

Usage:
    uv run url_submission.py --site "https://example.com" submit "https://example.com/new-page"
    uv run url_submission.py --site "https://example.com" batch urls.txt
    uv run url_submission.py --site "https://example.com" quota
    uv run url_submission.py --site "https://example.com" history
"""

import argparse
from pathlib import Path

from utils import (
    BATCH_SIZE,
    BingError,
    common_parser,
    format_number,
    get_client,
    get_quota,
    get_site_url,
    parse_args,
    print_json,
    run,
)


def submit_url(client, site, url):
    client.post("SubmitUrl", siteUrl=site, url=url)


def submit_url_batch(client, site, urls):
    """Submit in chunks. Stop at the first failure so no quota is spent blindly."""
    submitted = 0
    for start in range(0, len(urls), BATCH_SIZE):
        chunk = urls[start : start + BATCH_SIZE]
        try:
            client.post("SubmitUrlBatch", siteUrl=site, urlList=chunk)
        except BingError as error:
            return {"submitted": submitted, "failed": len(urls) - submitted, "error": str(error)}
        submitted += len(chunk)
    return {"submitted": submitted, "failed": 0, "error": None}


def read_urls(path):
    lines = Path(path).read_text(encoding="utf-8").splitlines()
    return [line.strip() for line in lines if line.strip() and not line.strip().startswith("#")]


def print_quota(quota):
    print("\n  📊 URL submissions remaining")
    print("  " + "-" * 40)
    print(f"     Today: {format_number(quota['DailyQuota'])}")
    print(f"     This month: {format_number(quota['MonthlyQuota'])}")


def main():
    common = common_parser()
    common.add_argument("--json", action="store_true", help="Output JSON (quota)")

    parser = argparse.ArgumentParser(
        description="Bing Webmaster Tools - URL Submission", parents=[common]
    )
    subparsers = parser.add_subparsers(dest="command")
    submit = subparsers.add_parser("submit", help="Submit one URL", parents=[common])
    submit.add_argument("url")
    batch = subparsers.add_parser("batch", help="Submit URLs from a file", parents=[common])
    batch.add_argument("file", help="One URL per line; # starts a comment")
    batch.add_argument("--force", action="store_true", help="Skip the quota prompt")
    subparsers.add_parser("quota", help="Show remaining quota (default)", parents=[common])
    subparsers.add_parser("history", help="Where to find submission history", parents=[common])
    args = parse_args(parser, json=False)

    if args.command == "history":
        print("Submission history is not available through the API.")
        print("See the Bing Webmaster Tools dashboard.")
        return

    site = get_site_url(args)
    client = get_client(args)

    if args.command == "submit":
        submit_url(client, site, args.url)
        print(f"✅ URL submitted: {args.url}")
        try:
            quota = get_quota(client, site)
            print(f"   Remaining today: {format_number(quota['DailyQuota'])}")
        except BingError as error:
            print(f"   Could not read the remaining quota ({error})")
        return

    if args.command == "batch":
        urls = read_urls(args.file)
        if not urls:
            raise BingError(f"No URLs found in {args.file}")
        quota = get_quota(client, site)
        remaining = min(quota["DailyQuota"], quota["MonthlyQuota"])
        if remaining < len(urls):
            print(f"⚠️  Only {remaining} submissions remaining; the file has {len(urls)} URLs.")
            if not args.force:
                try:
                    confirm = input("Continue anyway? (y/N): ")
                except EOFError:
                    confirm = ""
                if confirm.strip().lower() != "y":
                    print("Cancelled.")
                    return 1
        results = submit_url_batch(client, site, urls)
        print(f"✅ Submitted: {results['submitted']}")
        print(f"❌ Not submitted: {results['failed']}")
        if results["error"]:
            print(f"   {results['error']}")
            return 1
        return

    quota = get_quota(client, site)
    if args.json:
        print_json(quota)
        return
    print(f"\n🔗 Bing URL Submission - {site}")
    print_quota(quota)


if __name__ == "__main__":
    run(main)
