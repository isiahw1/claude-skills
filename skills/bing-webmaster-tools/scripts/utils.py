"""
Shared utilities for Bing Webmaster Tools scripts.
"""

import os
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional, List, Dict, Any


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


def get_site_url(site_url: str = None) -> Optional[str]:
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


def add_common_args(parser):
    """Add common arguments to an argparse parser."""
    parser.add_argument(
        '--site',
        help='Site URL (e.g., https://example.com). '
             'Can also be set via BING_SITE_URL env var.'
    )
    parser.add_argument(
        '--api-key',
        help='API key (or set BING_WEBMASTER_API_KEY env var)'
    )
    return parser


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


def get_date_range(days: int) -> tuple[datetime, datetime]:
    """
    Get date range for queries.

    Args:
        days: Number of days to look back (positive number)

    Returns:
        Tuple of (start_date, end_date) as datetime objects
    """
    end_date = datetime.now() - timedelta(days=2)  # Data has 2-day delay
    start_date = end_date - timedelta(days=days)
    return start_date, end_date


def format_date(dt: datetime) -> str:
    """Format datetime for API requests (YYYY-MM-DD)."""
    return dt.strftime('%Y-%m-%d')


def calculate_performance_score(
    clicks: int,
    impressions: int,
    ctr: float,
    position: float
) -> float:
    """
    Calculate a performance score (0-100) for a page or keyword.

    Same algorithm as GSC skill for consistency.

    Components:
    - Click volume (30%): Log-scaled clicks
    - Impression volume (20%): Log-scaled impressions
    - CTR performance (25%): Compared to benchmark
    - Position (25%): Inverse position score

    Args:
        clicks: Number of clicks
        impressions: Number of impressions
        ctr: Click-through rate (0-1)
        position: Average position (1-100+)

    Returns:
        Performance score (0-100)
    """
    import math

    # Click score (30%) - log scaled, max around 1000 clicks/day
    click_score = min(30, (math.log10(clicks + 1) / 3) * 30) if clicks > 0 else 0

    # Impression score (20%) - log scaled, max around 10000 impressions/day
    impression_score = min(20, (math.log10(impressions + 1) / 4) * 20) if impressions > 0 else 0

    # CTR score (25%) - benchmark is ~3% for good CTR
    ctr_benchmark = 0.03
    ctr_score = min(25, (ctr / ctr_benchmark) * 12.5) if ctr > 0 else 0

    # Position score (25%) - position 1 = 25, position 10 = 12.5, position 20+ = low
    if position <= 0:
        position_score = 0
    elif position <= 10:
        position_score = 25 - ((position - 1) * 1.4)
    elif position <= 20:
        position_score = 12 - ((position - 10) * 0.8)
    else:
        position_score = max(0, 4 - ((position - 20) * 0.1))

    return round(click_score + impression_score + ctr_score + position_score, 1)


def categorize_tier(score: float) -> str:
    """
    Categorize a performance score into tiers.

    Args:
        score: Performance score (0-100)

    Returns:
        Tier name string
    """
    if score >= 70:
        return "⭐ Star Performer"
    elif score >= 50:
        return "✓ Solid Performer"
    elif score >= 25:
        return "↗ Developing"
    else:
        return "○ Low Traffic"


def format_number(n: int) -> str:
    """Format number with thousands separator."""
    return f"{n:,}"


def format_percentage(p: float) -> str:
    """Format percentage with 1 decimal place."""
    return f"{p * 100:.1f}%"


def format_position(p: float) -> str:
    """Format position with 1 decimal place."""
    return f"{p:.1f}"


def truncate_url(url: str, max_length: int = 60) -> str:
    """Truncate URL for display, keeping domain and end."""
    if len(url) <= max_length:
        return url

    # Keep protocol and domain
    if '://' in url:
        protocol_end = url.index('://') + 3
        domain_end = url.find('/', protocol_end)
        if domain_end == -1:
            domain_end = len(url)
        domain = url[:domain_end]
    else:
        domain = ''

    # Calculate remaining space
    remaining = max_length - len(domain) - 3  # 3 for "..."

    if remaining <= 0:
        return url[:max_length-3] + "..."

    # Show end of path
    path = url[len(domain):]
    if len(path) <= remaining:
        return url

    return domain + "..." + path[-remaining:]


def print_table(
    headers: List[str],
    rows: List[List[Any]],
    alignments: Optional[List[str]] = None
) -> None:
    """
    Print a formatted table to stdout.

    Args:
        headers: List of column headers
        rows: List of row data (each row is a list)
        alignments: List of alignments ('l', 'r', 'c') for each column
    """
    if not rows:
        print("No data to display.")
        return

    # Calculate column widths
    widths = [len(str(h)) for h in headers]
    for row in rows:
        for i, cell in enumerate(row):
            widths[i] = max(widths[i], len(str(cell)))

    # Default alignments (left for first, right for numbers)
    if alignments is None:
        alignments = ['l'] + ['r'] * (len(headers) - 1)

    # Print header
    header_row = []
    for i, (h, w) in enumerate(zip(headers, widths)):
        if alignments[i] == 'r':
            header_row.append(str(h).rjust(w))
        elif alignments[i] == 'c':
            header_row.append(str(h).center(w))
        else:
            header_row.append(str(h).ljust(w))
    print(" | ".join(header_row))
    print("-" * (sum(widths) + 3 * (len(headers) - 1)))

    # Print rows
    for row in rows:
        formatted_row = []
        for i, (cell, w) in enumerate(zip(row, widths)):
            cell_str = str(cell)
            if alignments[i] == 'r':
                formatted_row.append(cell_str.rjust(w))
            elif alignments[i] == 'c':
                formatted_row.append(cell_str.center(w))
            else:
                formatted_row.append(cell_str.ljust(w))
        print(" | ".join(formatted_row))
