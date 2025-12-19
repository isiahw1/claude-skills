#!/usr/bin/env python3
"""
Google Search Console Authentication Utilities

Supports both OAuth 2.0 (for desktop apps) and Service Account authentication.

Usage:
    # OAuth flow (interactive, opens browser)
    uv run --with google-api-python-client,google-auth-oauthlib,google-auth python auth.py oauth --client-secrets client_secrets.json

    # Service Account (non-interactive, for automation)
    uv run --with google-api-python-client,google-auth python auth.py service-account --key-file service_account.json

    # Test authentication
    uv run python auth.py test --credentials credentials.json
"""

import argparse
import json
import os
from pathlib import Path


SCOPES = [
    'https://www.googleapis.com/auth/webmasters.readonly',
    'https://www.googleapis.com/auth/webmasters'
]

SCOPES_READONLY = ['https://www.googleapis.com/auth/webmasters.readonly']


def authenticate_oauth(client_secrets_path: str, credentials_path: str = None, readonly: bool = True):
    """
    Authenticate using OAuth 2.0 flow (opens browser for consent).

    Args:
        client_secrets_path: Path to client_secrets.json from Google Cloud Console
        credentials_path: Optional path to save/load credentials for reuse
        readonly: Use read-only scope (recommended for analysis)

    Returns:
        google.oauth2.credentials.Credentials object
    """
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow

    scopes = SCOPES_READONLY if readonly else SCOPES
    creds = None

    # Load existing credentials if available
    if credentials_path and Path(credentials_path).exists():
        creds = Credentials.from_authorized_user_file(credentials_path, scopes)

    # If no valid credentials, run OAuth flow
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            from google.auth.transport.requests import Request
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(client_secrets_path, scopes)
            creds = flow.run_local_server(port=0)

        # Save credentials for reuse
        if credentials_path:
            with open(credentials_path, 'w') as f:
                f.write(creds.to_json())
            print(f"Credentials saved to {credentials_path}")

    return creds


def authenticate_service_account(key_file_path: str, readonly: bool = True):
    """
    Authenticate using a Service Account (non-interactive).

    Note: Service account email must be added as a user in Search Console
    with at least "Full" permissions for the properties you want to access.

    Args:
        key_file_path: Path to service account JSON key file
        readonly: Use read-only scope (recommended for analysis)

    Returns:
        google.oauth2.service_account.Credentials object
    """
    from google.oauth2 import service_account

    scopes = SCOPES_READONLY if readonly else SCOPES
    credentials = service_account.Credentials.from_service_account_file(
        key_file_path,
        scopes=scopes
    )

    return credentials


def build_service(credentials, api: str = 'searchconsole', version: str = 'v1'):
    """
    Build a Google API service client.

    Args:
        credentials: Authenticated credentials object
        api: API name ('searchconsole' or 'webmasters')
        version: API version ('v1' for searchconsole, 'v3' for webmasters)

    Returns:
        googleapiclient.discovery.Resource object
    """
    from googleapiclient.discovery import build
    return build(api, version, credentials=credentials)


def list_sites(service):
    """List all verified sites accessible with the credentials."""
    # Use webmasters v3 API for sites
    from googleapiclient.discovery import build

    # sites.list is in webmasters v3
    webmasters = build('webmasters', 'v3', credentials=service._http.credentials)
    sites = webmasters.sites().list().execute()
    return sites.get('siteEntry', [])


def test_connection(credentials):
    """Test the connection by listing accessible sites."""
    from googleapiclient.discovery import build

    service = build('webmasters', 'v3', credentials=credentials)
    try:
        sites = service.sites().list().execute()
        site_entries = sites.get('siteEntry', [])

        print(f"\nConnection successful! Found {len(site_entries)} site(s):\n")
        for site in site_entries:
            print(f"  - {site['siteUrl']} ({site['permissionLevel']})")

        return True
    except Exception as e:
        print(f"\nConnection failed: {e}")
        return False


def main():
    parser = argparse.ArgumentParser(description='Google Search Console Authentication')
    subparsers = parser.add_subparsers(dest='command', help='Authentication method')

    # OAuth subcommand
    oauth_parser = subparsers.add_parser('oauth', help='OAuth 2.0 authentication (interactive)')
    oauth_parser.add_argument('--client-secrets', required=True, help='Path to client_secrets.json')
    oauth_parser.add_argument('--credentials', default='credentials.json', help='Path to save credentials')
    oauth_parser.add_argument('--write', action='store_true', help='Request write permissions')

    # Service Account subcommand
    sa_parser = subparsers.add_parser('service-account', help='Service Account authentication')
    sa_parser.add_argument('--key-file', required=True, help='Path to service account JSON key')
    sa_parser.add_argument('--write', action='store_true', help='Request write permissions')

    # Test subcommand
    test_parser = subparsers.add_parser('test', help='Test authentication')
    test_parser.add_argument('--credentials', help='Path to OAuth credentials.json')
    test_parser.add_argument('--key-file', help='Path to service account JSON key')

    args = parser.parse_args()

    if args.command == 'oauth':
        print("Starting OAuth flow (browser will open)...")
        creds = authenticate_oauth(
            args.client_secrets,
            args.credentials,
            readonly=not args.write
        )
        print("\nAuthentication successful!")
        test_connection(creds)

    elif args.command == 'service-account':
        print("Authenticating with service account...")
        creds = authenticate_service_account(args.key_file, readonly=not args.write)
        print("\nAuthentication successful!")
        test_connection(creds)

    elif args.command == 'test':
        if args.credentials:
            from google.oauth2.credentials import Credentials
            creds = Credentials.from_authorized_user_file(args.credentials, SCOPES_READONLY)
        elif args.key_file:
            creds = authenticate_service_account(args.key_file)
        else:
            print("Error: Provide --credentials or --key-file")
            return

        test_connection(creds)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
