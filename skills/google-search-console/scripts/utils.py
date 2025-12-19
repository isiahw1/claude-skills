"""
Shared utilities for Google Search Console scripts.
"""

import json
from google.oauth2 import service_account
from google.oauth2.credentials import Credentials


def load_credentials(key_file: str = None, credentials_file: str = None):
    """
    Load credentials from service account or OAuth credentials file.

    Args:
        key_file: Path to service account JSON key file
        credentials_file: Path to OAuth credentials JSON file (from auth.py)

    Returns:
        Google credentials object

    Raises:
        ValueError: If neither key_file nor credentials_file provided
    """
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


def add_auth_args(parser):
    """Add authentication arguments to an argparse parser."""
    auth_group = parser.add_mutually_exclusive_group(required=True)
    auth_group.add_argument('--key-file', help='Service account JSON key file')
    auth_group.add_argument('--credentials', help='OAuth credentials file (from auth.py)')
    return parser
