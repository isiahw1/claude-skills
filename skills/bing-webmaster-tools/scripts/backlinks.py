#!/usr/bin/env python3
"""
Bing Webmaster Tools - Backlink Analysis

Inbound links as Bing knows them: source URL, target page and anchor text.

Usage:
    uv run backlinks.py --site "https://example.com"
    uv run backlinks.py --site "https://example.com" list
    uv run backlinks.py --site "https://example.com" page "https://example.com/popular-page"
    uv run backlinks.py --site "https://example.com" --output backlinks.csv
"""

import argparse
from collections import Counter
from urllib.parse import urlsplit

from utils import (
    common_parser,
    format_number,
    get_client,
    get_site_url,
    parse_args,
    positive_int,
    print_json,
    print_table,
    run,
    truncate_url,
    write_csv,
)

COLUMNS = ["source_url", "target_url", "anchor_text"]


def get_linked_pages(client, site):
    """All pages with inbound links, most linked first: [{"Url", "Count"}]."""
    pages, number, total = [], 0, 1
    while number < total:
        result = client.get("GetLinkCounts", siteUrl=site, page=number)
        pages.extend(result.get("Links") or [])
        total = result.get("TotalPages") or 0
        number += 1
    return sorted(pages, key=lambda p: p["Count"], reverse=True)


def get_page_links(client, site, target, limit=None):
    """Inbound links to one page, up to `limit`."""
    links, number, total = [], 0, 1
    while number < total and (limit is None or len(links) < limit):
        result = client.get("GetUrlLinks", siteUrl=site, link=target, page=number)
        links.extend(
            {"source_url": d["Url"], "target_url": target, "anchor_text": d.get("AnchorText") or ""}
            for d in result.get("Details") or []
        )
        total = result.get("TotalPages") or 0
        number += 1
    return links[:limit]


def get_all_links(client, site, limit=None, linked_pages=None):
    """Inbound links across every linked page, up to `limit`."""
    links = []
    if linked_pages is None:
        linked_pages = get_linked_pages(client, site)
    for page in linked_pages:
        if limit is not None and len(links) >= limit:
            break
        remaining = None if limit is None else limit - len(links)
        links.extend(get_page_links(client, site, page["Url"], remaining))
    return links


def print_links(links):
    if not links:
        print("\n  Bing reports no backlinks.")
        return
    print(f"\n  🔗 Backlinks ({len(links)} shown)")
    print("  " + "-" * 60)
    print_table(
        ["Source URL", "Target Page", "Anchor Text"],
        [
            [
                truncate_url(link["source_url"], 50),
                truncate_url(link["target_url"], 40),
                link["anchor_text"][:30] or "-",
            ]
            for link in links
        ],
        ["l", "l", "l"],
    )


def print_analysis(links):
    if not links:
        return
    domains = Counter(urlsplit(link["source_url"]).netloc for link in links)
    anchors = Counter(link["anchor_text"] for link in links if link["anchor_text"])
    print(f"\n  📊 Analysis of {format_number(len(links))} links")
    print("  " + "-" * 40)
    print(f"     Unique Domains: {len(domains)}")
    print("\n  🌐 Top Linking Domains:")
    for domain, count in domains.most_common(10):
        print(f"     {count:>4}  {domain}")
    if anchors:
        print("\n  📝 Top Anchor Texts:")
        for anchor, count in anchors.most_common(10):
            print(f"     {count:>4}  {anchor[:40]}")


def main():
    common = common_parser()
    common.add_argument("--output", "-o", help="Export to CSV file")
    common.add_argument("--json", action="store_true", help="Output JSON")
    common.add_argument("--limit", type=positive_int, help="Max links (default: 50 on screen)")
    common.add_argument("--no-tips", action="store_true", help="Hide tips")

    parser = argparse.ArgumentParser(
        description="Bing Webmaster Tools - Backlink Analysis", parents=[common]
    )
    subparsers = parser.add_subparsers(dest="command")
    subparsers.add_parser("list", help="List backlinks", parents=[common])
    page_parser = subparsers.add_parser("page", help="Backlinks to one page", parents=[common])
    page_parser.add_argument("page_url", help="Target page URL")
    args = parse_args(parser, output=None, json=False, limit=None, no_tips=False)
    site = get_site_url(args)
    client = get_client(args)

    # Exports are complete unless --limit says otherwise; the screen is capped.
    limit = args.limit or (None if args.output or args.json else 50)

    if args.command == "page":
        links = get_page_links(client, site, args.page_url, limit)
    elif args.command == "list" or args.output:
        links = get_all_links(client, site, limit)
    else:
        links = None

    if args.output:
        write_csv(links or [], args.output, COLUMNS)
    elif args.json:
        print_json(get_linked_pages(client, site) if links is None else links)
    elif links is not None:
        print(f"\n🔗 Bing Backlink Analysis - {site}")
        print("=" * 60)
        if args.command == "page":
            print(f"\n  Backlinks to: {args.page_url}")
        print_links(links)
        print_analysis(links)
    else:
        linked = get_linked_pages(client, site)
        print(f"\n🔗 Bing Backlink Analysis - {site}")
        print("=" * 60)
        if not linked:
            print("\n  Bing reports no backlinks.")
            return
        print(f"\n  Linked pages: {format_number(len(linked))}")
        print(f"  Inbound links: {format_number(sum(p['Count'] for p in linked))}\n")
        print_table(
            ["Page", "Links"],
            [[truncate_url(p["Url"], 60), format_number(p["Count"])] for p in linked[:10]],
        )
        print_analysis(get_all_links(client, site, limit, linked))
        if not args.no_tips:
            print("\n  💡 Use 'list' or 'page <url>' for links, --output to export.")


if __name__ == "__main__":
    run(main)
