#!/usr/bin/env python3
"""
Bing Webmaster Tools - Sitemap Management

Bing calls sitemaps "feeds".

Usage:
    uv run sitemaps.py --site "https://example.com" list
    uv run sitemaps.py --site "https://example.com" submit "https://example.com/sitemap.xml"
    uv run sitemaps.py --site "https://example.com" delete "https://example.com/old-sitemap.xml"
    uv run sitemaps.py --site "https://example.com" health
"""

import argparse

from utils import (
    common_parser,
    format_number,
    get_client,
    get_site_url,
    parse_args,
    print_json,
    run,
)


def list_sitemaps(client, site):
    return client.get("GetFeeds", siteUrl=site)


def submit_sitemap(client, site, url):
    client.post("SubmitFeed", siteUrl=site, feedUrl=url)


def delete_sitemap(client, site, url):
    client.post("RemoveFeed", siteUrl=site, feedUrl=url)


def format_sitemap(sitemap):
    fields = [
        ("📄 URL", sitemap.get("Url")),
        ("📋 Type", sitemap.get("Type")),
        ("📅 Submitted", sitemap.get("Submitted")),
        ("🕷️  Last Crawled", sitemap.get("LastCrawled") or "never"),
        ("📊 URLs in Feed", format_number(sitemap.get("UrlCount") or 0)),
        ("📦 Size (bytes)", format_number(sitemap.get("FileSize") or 0)),
        ("Status", sitemap.get("Status")),
    ]
    return "\n".join(f"  {label}: {value}" for label, value in fields if value)


def check_health(sitemaps):
    """The API reports a status per feed; anything but Success needs a look."""
    issues = [
        {"url": s.get("Url"), "status": s.get("Status") or "Unknown"}
        for s in sitemaps
        if s.get("Status") != "Success"
    ]
    return {
        "total_sitemaps": len(sitemaps),
        "healthy": len(sitemaps) - len(issues),
        "needs_attention": len(issues),
        "total_urls": sum(s.get("UrlCount") or 0 for s in sitemaps),
        "issues": issues,
    }


def main():
    common = common_parser()
    common.add_argument("--json", action="store_true", help="Output JSON")

    parser = argparse.ArgumentParser(
        description="Bing Webmaster Tools - Sitemap Management", parents=[common]
    )
    subparsers = parser.add_subparsers(dest="command")
    subparsers.add_parser("list", help="List sitemaps (default)", parents=[common])
    subparsers.add_parser("health", help="Check sitemap health", parents=[common])
    submit = subparsers.add_parser("submit", help="Submit a sitemap", parents=[common])
    submit.add_argument("sitemap_url")
    delete = subparsers.add_parser("delete", help="Delete a sitemap", parents=[common])
    delete.add_argument("sitemap_url")
    delete.add_argument("--force", action="store_true", help="Skip confirmation")
    args = parse_args(parser, json=False)
    site = get_site_url(args)
    client = get_client(args)

    if args.command == "submit":
        submit_sitemap(client, site, args.sitemap_url)
        print(f"✅ Sitemap submitted: {args.sitemap_url}")
        print("   It may take some time for Bing to process it.")
        return

    if args.command == "delete":
        if not args.force:
            try:
                confirm = input(f"⚠️  Delete {args.sitemap_url}? (y/N): ")
            except EOFError:
                confirm = ""
            if confirm.strip().lower() != "y":
                print("Cancelled.")
                return 1
        delete_sitemap(client, site, args.sitemap_url)
        print(f"✅ Sitemap deleted: {args.sitemap_url}")
        return

    sitemaps = list_sitemaps(client, site)

    if args.command == "health":
        health = check_health(sitemaps)
        if args.json:
            print_json(health)
            return
        print(f"\n📊 Sitemap Health - {site}")
        print("-" * 60)
        print(f"  Total Sitemaps: {health['total_sitemaps']}")
        print(f"  ✅ Healthy: {health['healthy']}")
        print(f"  ⚠️  Needs Attention: {health['needs_attention']}")
        print(f"  📄 Total URLs: {format_number(health['total_urls'])}")
        for issue in health["issues"]:
            print(f"  ⚠️  {issue['url']}: status {issue['status']}")
        if not sitemaps:
            print("\n  No sitemaps submitted. Add one with the 'submit' command.")
        return

    if args.json:
        print_json(sitemaps)
        return
    print(f"\n🗺️  Bing Sitemaps - {site}")
    print("=" * 60)
    if not sitemaps:
        print("\n  No sitemaps found.")
    for number, sitemap in enumerate(sitemaps, 1):
        print(f"\n  Sitemap #{number}")
        print(format_sitemap(sitemap))


if __name__ == "__main__":
    run(main)
