"""
Shared utilities for Bing Webmaster Tools scripts, including the REST client.

Standard library only. The API key travels in the query string, so no URL may
ever reach an error message, a log line or a traceback.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

BASE_URL = "https://ssl.bing.com/webmaster/api.svc/json/"
ENV_FILE = Path(__file__).resolve().parent.parent / ".env"
BATCH_SIZE = 500  # SubmitUrlBatch limit per request


class BingError(Exception):
    """A failure that is safe to print: it never contains the request URL or key."""


class BingClient:
    """Minimal client for the Bing Webmaster JSON API."""

    def __init__(self, api_key: str, timeout: int = 60):
        self._key = api_key
        self._timeout = timeout

    def get(self, method: str, **params):
        return self._request(method, params, None)

    def post(self, method: str, **body):
        return self._request(method, {}, body)

    def _redact(self, text: str) -> str:
        return text.replace(self._key, "***")

    def _request(self, method: str, params: dict, body: dict | None):
        query = urllib.parse.urlencode({"apikey": self._key, **params})
        data = None if body is None else json.dumps(body).encode()
        headers = {"Content-Type": "application/json; charset=utf-8"} if data else {}
        # `from None` everywhere: the chained exception may carry the URL.
        try:
            request = urllib.request.Request(
                f"{BASE_URL}{method}?{query}", data=data, headers=headers
            )
            with urllib.request.urlopen(request, timeout=self._timeout) as response:
                return clean(json.load(response)["d"])
        except urllib.error.HTTPError as error:
            detail = self._redact(error.read().decode(errors="replace"))[:200]
            raise BingError(f"{method}: HTTP {error.code} {detail}") from None
        except Exception as error:
            raise BingError(f"{method}: {type(error).__name__}") from None


def clean(value):
    """Drop `__type` tags and turn `/Date(ms)/` strings into ISO dates."""
    if isinstance(value, list):
        return [clean(item) for item in value]
    if isinstance(value, dict):
        return {k: clean(v) for k, v in value.items() if k != "__type"}
    if isinstance(value, str):
        match = re.match(r"/Date\((-?\d+)([+-]\d{4})?\)/$", value)
        if match:
            millis = int(match[1])
            if millis <= 0:
                return None  # "never" (e.g. a sitemap not yet crawled)
            offset = match[2] or "+0000"
            sign = 1 if offset[0] == "+" else -1
            tz = timezone(sign * timedelta(hours=int(offset[1:3]), minutes=int(offset[3:])))
            return datetime.fromtimestamp(millis / 1000, tz).date().isoformat()
    return value


def _setting(name: str) -> str | None:
    """Read a setting from the environment, then from the skill's .env file."""
    if os.environ.get(name):
        return os.environ[name]
    if not ENV_FILE.exists():
        return None
    for line in ENV_FILE.read_text(encoding="utf-8").splitlines():
        key, sep, value = line.strip().removeprefix("export ").partition("=")
        if sep and key.strip() == name:
            value = value.strip()
            if value[:1] in ("'", '"'):
                return value[1:].partition(value[0])[0] or None
            return value.partition(" #")[0].strip() or None
    return None


def load_api_key(api_key: str | None = None) -> str:
    """Key from the argument, BING_WEBMASTER_API_KEY, or the skill's .env file."""
    key = api_key or _setting("BING_WEBMASTER_API_KEY")
    if not key:
        raise BingError(
            "No API key found. Provide --api-key, set BING_WEBMASTER_API_KEY, "
            "or create a .env file with BING_WEBMASTER_API_KEY=your_key"
        )
    return key


def get_client(args) -> BingClient:
    return BingClient(load_api_key(args.api_key))


def get_site_url(args) -> str:
    site = args.site or _setting("BING_SITE_URL")
    if not site:
        raise BingError("Site URL required. Use --site or set BING_SITE_URL.")
    return site


# --- Command line -----------------------------------------------------------


def common_parser() -> argparse.ArgumentParser:
    """Options shared by every script, accepted before or after a subcommand.

    Defaults are suppressed so a subparser never overwrites a value given to the
    main parser; `parse_args` fills in the missing ones.
    """
    parser = argparse.ArgumentParser(add_help=False, argument_default=argparse.SUPPRESS)
    parser.add_argument("--site", help="Site URL (or set BING_SITE_URL)")
    parser.add_argument("--api-key", help="API key (or set BING_WEBMASTER_API_KEY)")
    return parser


def parse_args(parser: argparse.ArgumentParser, **defaults):
    args = parser.parse_args()
    for name, value in {"site": None, "api_key": None, **defaults}.items():
        if not hasattr(args, name):
            setattr(args, name, value)
    return args


def positive_int(text: str) -> int:
    number = int(text)
    if number < 1:
        raise argparse.ArgumentTypeError("must be 1 or more")
    return number


def run(main) -> None:
    """Run a script's main(), turning expected failures into a clean exit 1."""
    try:
        sys.exit(main() or 0)
    except (BingError, OSError) as error:
        print(f"Error: {error}", file=sys.stderr)
        sys.exit(1)
    except KeyboardInterrupt:
        sys.exit(130)


# --- Data -------------------------------------------------------------------


def within_days(rows: list[dict], days: int | None) -> list[dict]:
    """Keep rows dated within the last `days` days; all rows when days is None."""
    if days is None:
        return rows
    cutoff = (date.today() - timedelta(days=days)).isoformat()
    return [row for row in rows if (row.get("Date") or "") >= cutoff]


def aggregate_stats(rows: list[dict], label: str) -> list[dict]:
    """Collapse the per-date rows of GetQueryStats / GetPageStats.

    Both methods return one row per item per week, with the query or page URL in
    `Query`. `position` is the impression-weighted AvgImpressionPosition and
    `click_position` the click-weighted AvgClickPosition; -1 means no data.
    """
    totals: dict[str, dict] = {}
    for row in rows:
        item = totals.setdefault(
            row["Query"], {"clicks": 0, "impressions": 0, "pos": [0, 0], "cpos": [0, 0]}
        )
        clicks, impressions = row.get("Clicks") or 0, row.get("Impressions") or 0
        item["clicks"] += clicks
        item["impressions"] += impressions
        for field, key, weight in (
            ("AvgImpressionPosition", "pos", impressions),
            ("AvgClickPosition", "cpos", clicks),
        ):
            value = row.get(field)
            if value is not None and value > 0 and weight:
                item[key][0] += value * weight
                item[key][1] += weight

    def mean(pair):
        return round(pair[0] / pair[1], 1) if pair[1] else None

    return [
        {
            label: name,
            "clicks": item["clicks"],
            "impressions": item["impressions"],
            "ctr": item["clicks"] / item["impressions"] if item["impressions"] else 0,
            "position": mean(item["pos"]),
            "click_position": mean(item["cpos"]),
        }
        for name, item in totals.items()
    ]


def totals_of(rows: list[dict]) -> dict:
    """Clicks, impressions and CTR over a list of rows from either naming style."""
    clicks = sum(r.get("Clicks", r.get("clicks", 0)) for r in rows)
    impressions = sum(r.get("Impressions", r.get("impressions", 0)) for r in rows)
    return {
        "clicks": clicks,
        "impressions": impressions,
        "ctr": clicks / impressions if impressions else 0,
    }


def low_ctr(rows: list[dict]) -> list[dict]:
    """Page 1-2 rows with over 100 impressions and under 2% CTR."""
    found = [
        r for r in rows if r["impressions"] > 100 and r["ctr"] < 0.02 and (r["position"] or 99) < 20
    ]
    return sorted(found, key=lambda r: r["impressions"], reverse=True)


def quick_wins(rows: list[dict]) -> list[dict]:
    """Rows just off page 1 (position 11-20) with more than 50 impressions."""
    found = [r for r in rows if 10 < (r["position"] or 0) <= 20 and r["impressions"] > 50]
    return sorted(found, key=lambda r: r["position"])


def get_quota(client: BingClient, site: str) -> dict:
    """Remaining URL submissions: {"DailyQuota": n, "MonthlyQuota": n}."""
    return client.get("GetUrlSubmissionQuota", siteUrl=site)


def calculate_performance_score(
    clicks: int, impressions: int, ctr: float, position: float | None
) -> float:
    """
    Performance score (0-100), the same algorithm as the GSC skill.

    Clicks 30% (log), impressions 20% (log), CTR 25% (3% is the benchmark),
    position 25%.
    """
    click_score = min(30, (math.log10(clicks + 1) / 3) * 30) if clicks > 0 else 0
    impression_score = min(20, (math.log10(impressions + 1) / 4) * 20) if impressions > 0 else 0
    ctr_score = min(25, (ctr / 0.03) * 12.5) if ctr > 0 else 0

    if not position or position <= 0:
        position_score = 0
    elif position <= 10:
        position_score = 25 - ((position - 1) * 1.4)
    elif position <= 20:
        position_score = 12 - ((position - 10) * 0.8)
    else:
        position_score = max(0, 4 - ((position - 20) * 0.1))

    return round(click_score + impression_score + ctr_score + position_score, 1)


def categorize_tier(score: float) -> str:
    """Tier name for a performance score."""
    if score >= 70:
        return "⭐ Star Performer"
    if score >= 50:
        return "✓ Solid Performer"
    if score >= 25:
        return "↗ Developing"
    return "○ Low Traffic"


# --- Output -----------------------------------------------------------------


def print_json(data) -> None:
    print(json.dumps(data, indent=2))


def write_csv(rows: list[dict], path, columns: list[str]) -> None:
    """Write rows as CSV. The header is written even when there are no rows."""
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)
    print(f"Wrote {len(rows)} rows to {path}")


def format_number(n: int) -> str:
    return f"{n:,}"


def format_percentage(p: float) -> str:
    return f"{p * 100:.1f}%"


def format_position(p: float | None) -> str:
    return "-" if p is None else f"{p:.1f}"


def truncate_url(url: str, max_length: int = 60) -> str:
    """Truncate a URL for display, keeping the domain and the end."""
    if len(url) <= max_length:
        return url
    parts = urllib.parse.urlsplit(url)
    domain = f"{parts.scheme}://{parts.netloc}" if parts.netloc else ""
    remaining = max_length - len(domain) - 3
    if remaining <= 0:
        return url[: max_length - 3] + "..."
    return domain + "..." + url[-remaining:]


def print_table(headers: list[str], rows: list[list], alignments: list[str] | None = None) -> None:
    """Print a table; alignments are 'l', 'r' or 'c' per column."""
    if not rows:
        print("No data to display.")
        return
    alignments = alignments or ["l"] + ["r"] * (len(headers) - 1)
    widths = [max(len(str(x)) for x in column) for column in zip(headers, *rows)]
    justify = {"l": str.ljust, "r": str.rjust, "c": str.center}

    def line(cells):
        return " | ".join(justify[a](str(c), w) for c, w, a in zip(cells, widths, alignments))

    print(line(headers))
    print("-" * (sum(widths) + 3 * (len(headers) - 1)))
    for row in rows:
        print(line(row))
