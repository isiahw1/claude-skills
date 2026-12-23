#!/usr/bin/env python3
"""
Bing Webmaster Tools - Authentication check

Usage:
    uv run auth.py test                      # key from env or .env
    uv run auth.py test --api-key YOUR_KEY
    uv run auth.py sites
"""

import argparse

from utils import common_parser, get_client, parse_args, run


def main():
    common = common_parser()
    parser = argparse.ArgumentParser(
        description="Bing Webmaster Tools Authentication", parents=[common]
    )
    subparsers = parser.add_subparsers(dest="command")
    subparsers.add_parser("test", help="Test API connection (default)", parents=[common])
    subparsers.add_parser("sites", help="List sites with verification state", parents=[common])
    args = parse_args(parser)

    # The response also holds verification codes; print only URL and state.
    sites = get_client(args).get("GetUserSites")

    if args.command == "sites":
        print(f"\nSites ({len(sites)} total)\n")
        for site in sites:
            state = "verified" if site.get("IsVerified") else "not verified"
            print(f"  {site['Url']}  ({state})")
    else:
        print(f"\n✅ Connection successful! Found {len(sites)} site(s):\n")
        for site in sites:
            print(f"  - {site['Url']}")


if __name__ == "__main__":
    run(main)
