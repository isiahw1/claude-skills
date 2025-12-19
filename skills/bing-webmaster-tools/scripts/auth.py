#!/usr/bin/env python3
"""
Bing Webmaster Tools Authentication Utilities

Supports API key authentication (primary method).

Usage:
    # Test authentication with .env file
    uv run --with bing-webmaster-tools,python-dotenv python auth.py test

    # Test with explicit API key
    uv run python auth.py test --api-key YOUR_API_KEY

    # List verified sites
    uv run python auth.py sites
"""

import argparse
import asyncio
import os
import sys
from pathlib import Path

# Add scripts directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def load_api_key(api_key: str = None) -> str:
    """
    Load API key from argument, environment, or .env file.

    Priority:
    1. Explicit api_key argument
    2. BING_WEBMASTER_API_KEY environment variable
    3. .env file in skill directory

    Returns:
        API key string

    Raises:
        ValueError: If no API key found
    """
    # 1. Check explicit argument
    if api_key:
        return api_key

    # 2. Check environment variable
    env_key = os.environ.get('BING_WEBMASTER_API_KEY')
    if env_key:
        return env_key

    # 3. Try loading from .env file
    try:
        from dotenv import load_dotenv

        # Look for .env in skill directory (parent of scripts)
        skill_dir = Path(__file__).parent.parent
        env_file = skill_dir / '.env'

        if env_file.exists():
            load_dotenv(env_file)
            env_key = os.environ.get('BING_WEBMASTER_API_KEY')
            if env_key:
                return env_key
    except ImportError:
        pass

    raise ValueError(
        "No API key found. Provide --api-key argument, "
        "set BING_WEBMASTER_API_KEY environment variable, "
        "or create .env file with BING_WEBMASTER_API_KEY=your_key"
    )


def get_site_url(site_url: str = None) -> str:
    """
    Get site URL from argument, environment, or .env file.

    Returns:
        Site URL string or None if not found
    """
    if site_url:
        return site_url

    site = os.environ.get('BING_SITE_URL')
    if site:
        return site

    try:
        from dotenv import load_dotenv
        skill_dir = Path(__file__).parent.parent
        env_file = skill_dir / '.env'
        if env_file.exists():
            load_dotenv(env_file)
            return os.environ.get('BING_SITE_URL')
    except ImportError:
        pass

    return None


def get_settings(api_key: str = None):
    """
    Get Settings object for Bing Webmaster Tools client.

    Args:
        api_key: Optional API key (loads from env if not provided)

    Returns:
        Settings instance
    """
    from bing_webmaster_tools.config import Settings

    key = load_api_key(api_key)
    return Settings(api_key=key)


async def get_client(api_key: str = None):
    """
    Get an authenticated Bing Webmaster Tools client.

    Args:
        api_key: Optional API key (loads from env if not provided)

    Returns:
        BingWebmasterClient instance (use as async context manager)
    """
    from bing_webmaster_tools import BingWebmasterClient

    settings = get_settings(api_key)
    return BingWebmasterClient(settings)


async def test_connection(api_key: str = None) -> bool:
    """Test the connection by listing accessible sites."""
    try:
        from bing_webmaster_tools import BingWebmasterClient

        settings = get_settings(api_key)

        async with BingWebmasterClient(settings) as client:
            sites = await client.sites.get_sites()

            print(f"\n✅ Connection successful! Found {len(sites)} site(s):\n")
            for site in sites:
                print(f"  - {site.url}")

            return True

    except Exception as e:
        print(f"\n❌ Connection failed: {e}")
        return False


async def list_sites(api_key: str = None):
    """List all verified sites with details."""
    try:
        from bing_webmaster_tools import BingWebmasterClient

        settings = get_settings(api_key)

        async with BingWebmasterClient(settings) as client:
            sites = await client.sites.get_sites()

            if not sites:
                print("\nNo verified sites found.")
                return

            print(f"\n📊 Verified Sites ({len(sites)} total)\n")
            print("=" * 60)

            for site in sites:
                print(f"\n🌐 {site.url}")
                if hasattr(site, 'authenticated_user'):
                    print(f"   User: {site.authenticated_user}")

    except Exception as e:
        print(f"\n❌ Error listing sites: {e}")


def main():
    parser = argparse.ArgumentParser(
        description='Bing Webmaster Tools Authentication'
    )
    parser.add_argument(
        '--api-key',
        help='API key (or set BING_WEBMASTER_API_KEY env var)'
    )

    subparsers = parser.add_subparsers(dest='command', help='Commands')

    # Test subcommand
    subparsers.add_parser('test', help='Test API connection')

    # Sites subcommand
    subparsers.add_parser('sites', help='List verified sites')

    args = parser.parse_args()

    if args.command == 'test':
        asyncio.run(test_connection(args.api_key))
    elif args.command == 'sites':
        asyncio.run(list_sites(args.api_key))
    else:
        # Default to test
        asyncio.run(test_connection(args.api_key))


if __name__ == "__main__":
    main()
