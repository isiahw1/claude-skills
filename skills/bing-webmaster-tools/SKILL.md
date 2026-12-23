---
name: bing-webmaster-tools
description: Query and analyze Bing Webmaster Tools data for SEO insights. Use when users want to analyze Bing search performance, submit URLs for indexing, manage sitemaps, analyze backlinks, or get crawl statistics. Complements Google Search Console for comprehensive search engine coverage.
---

# Bing Webmaster Tools

Query Bing Webmaster Tools API for search performance data, URL submission, sitemap management, backlink analysis, and crawl statistics.

## Quick Start

### Prerequisites
- Bing Webmaster Tools account with verified site
- API key from Bing Webmaster Tools > Settings > API Access
- Site URL verified in Bing Webmaster Tools

### First Query

The scripts call the Bing Webmaster REST API and need only the Python 3.9+ standard library:

```bash
export BING_WEBMASTER_API_KEY=your_api_key_here  # or put it in .env
uv run python scripts/auth.py sites
uv run python scripts/search_analytics.py --site "https://example.com/"
```

For other API methods, use the client in `scripts/utils.py` (run from `scripts/`):

```python
from utils import BingClient, load_api_key

client = BingClient(load_api_key())
rows = client.get("GetQueryStats", siteUrl="https://example.com/")
# Dates come back as YYYY-MM-DD. Failures raise BingError, which never contains the key.
```

### Authentication Setup
See [references/setup_guide.md](references/setup_guide.md) for step-by-step API key creation.

## API Capabilities Overview

The scripts cover these parts of the Bing Webmaster API:

| API | Capabilities | Scripts |
|-----|--------------|---------|
| **Traffic Stats** | Daily clicks and impressions; weekly CTR and position by keyword or page | `search_analytics.py`, `top_pages.py` |
| **URL Submission** | Submit single/batch URLs, check quota | `url_submission.py` |
| **Sitemaps** | List, submit, delete, monitor status | `sitemaps.py` |
| **Crawl Stats** | Crawl activity, status codes, crawl issues | `crawl_stats.py` |
| **Backlinks** | Inbound links, anchor text, linking domains | `backlinks.py` |

### Unique Bing Features (Not in GSC)
- **URL Submission** - Submit URLs directly for immediate crawling
- **Backlink Data** - Inbound links and anchor text
- **Crawl Statistics** - Detailed crawl activity and errors

## Core Workflows

### 1. Submit URLs for Indexing

Submit new or updated URLs for immediate crawling:

```bash
# Submit a single URL
uv run python scripts/url_submission.py \
    --site "https://example.com" submit "https://example.com/new-page"

# Submit multiple URLs from file
uv run python scripts/url_submission.py \
    --site "https://example.com" batch urls.txt

# Check remaining quota
uv run python scripts/url_submission.py \
    --site "https://example.com" quota
```

**Quota limits:**
- Daily quota per site (varies by site age/size)
- Use `quota` command to check remaining submissions
- `batch` sends 500 URLs per request and stops at the first failed request

### 2. Search Traffic Analysis

Analyze Bing search performance:

```bash
# Get traffic stats for last 30 days
uv run python scripts/search_analytics.py \
    --site "https://example.com" --days 30

# Get keyword performance
uv run python scripts/search_analytics.py \
    --site "https://example.com" --days 30 --breakdown keyword

# Export to CSV
uv run python scripts/search_analytics.py \
    --site "https://example.com" --days 30 --output traffic.csv
```

### 3. Best Performing Pages

Comprehensive top pages analysis with scoring:

```bash
# Full top pages report
uv run python scripts/top_pages.py \
    --site "https://example.com" --sort-by performance_score

# Compare the last 28 days with the 28 before
uv run python scripts/top_pages.py \
    --site "https://example.com" --days 28 --compare-period
```

**Features:**
- Performance scoring (0-100) based on clicks, impressions, CTR, position
- Tier categorization (Star Performers, Solid Performers, Developing, Low Traffic)
- Period-over-period change in clicks and impressions

### 4. Sitemap Management

Full sitemap lifecycle management:

```bash
# List all sitemaps
uv run python scripts/sitemaps.py --site "https://example.com" list

# Submit a new sitemap
uv run python scripts/sitemaps.py --site "https://example.com" \
    submit "https://example.com/sitemap.xml"

# Check sitemap health
uv run python scripts/sitemaps.py --site "https://example.com" health

# Delete a sitemap
uv run python scripts/sitemaps.py --site "https://example.com" \
    delete "https://example.com/old-sitemap.xml"
```

### 5. Backlink Analysis (Bing-Specific)

Analyze inbound links to your site:

```bash
# Get all backlinks
uv run python scripts/backlinks.py --site "https://example.com" list

# Get backlinks to specific page
uv run python scripts/backlinks.py --site "https://example.com" \
    page "https://example.com/popular-page"

# Export backlink data
uv run python scripts/backlinks.py --site "https://example.com" \
    --output backlinks.csv
```

**Data includes:**
- Source URL and linking domain
- Target page
- Anchor text

Bing may return no links for a site, even when crawl stats show an `InLinks` count.

### 6. Crawl Statistics (Bing-Specific)

Monitor Bingbot crawling activity:

```bash
# Get crawl stats overview
uv run python scripts/crawl_stats.py --site "https://example.com"

# Get crawl errors
uv run python scripts/crawl_stats.py --site "https://example.com" errors

# Get pages crawled per day
uv run python scripts/crawl_stats.py --site "https://example.com" daily
```

### 7. Content Optimization Opportunities

Find pages with improvement potential:

```bash
# Generate optimization report
uv run python scripts/analyze_opportunities.py \
    --site "https://example.com" --output opportunities.csv
```

**Identifies:**
- High impressions, low CTR pages (title/description issues)
- Ranking positions 11-20 (quick win potential)
- High impression keywords ranking below position 10

### 8. Comprehensive Report

Generate all-in-one SEO report:

```bash
# Full comprehensive report
uv run python scripts/comprehensive_report.py --site "https://example.com"

# Export to directory
uv run python scripts/comprehensive_report.py \
    --site "https://example.com" --output-dir ./bing_report/
```

**Report includes:**
- Traffic summary
- Top pages and keywords
- Sitemap health status
- Crawl statistics
- Crawl issues
- Backlink summary
- Optimization opportunities
- URL submission quota status

`--output-dir` writes `summary.json` (totals, row counts, errors) and one CSV per section that has data. The exit code is 1 if any request failed.

### Common options

`--site` and `--api-key` work on every script. `--days N` limits the data window (`search_analytics.py` defaults to 30, others to everything Bing returns). Keyword and page data come in weekly buckets.

## API Endpoints Reference

| Endpoint | Use Case |
|----------|----------|
| GetUserSites | List sites |
| GetRankAndTrafficStats | Daily clicks and impressions |
| GetQueryStats | Keyword-level performance |
| GetPageStats | Page-level performance |
| SubmitUrl / SubmitUrlBatch | Submit URLs for indexing |
| GetUrlSubmissionQuota | Remaining submissions |
| GetFeeds / SubmitFeed / RemoveFeed | List, submit, delete sitemaps |
| GetCrawlStats / GetCrawlIssues | Crawl activity and problems |
| GetLinkCounts / GetUrlLinks | Backlinks |

See [references/api_endpoints.md](references/api_endpoints.md) for complete API documentation.

## Bundled Scripts

### scripts/auth.py
Authentication utilities with API key support:
```bash
uv run python scripts/auth.py test
```

### scripts/search_analytics.py
Query search performance data:
```bash
uv run python scripts/search_analytics.py --site "https://example.com/" --days 28
```

### scripts/top_pages.py
Comprehensive top pages analysis with scoring:
```bash
uv run python scripts/top_pages.py --site "https://example.com/"
```

### scripts/url_submission.py
Submit URLs for indexing:
```bash
uv run python scripts/url_submission.py --site "https://example.com/" submit "https://example.com/new"
```

### scripts/sitemaps.py
Full sitemap management:
```bash
uv run python scripts/sitemaps.py --site "https://example.com/" list
```

### scripts/crawl_stats.py
Crawl activity and errors:
```bash
uv run python scripts/crawl_stats.py --site "https://example.com/"
```

### scripts/backlinks.py
Backlink analysis:
```bash
uv run python scripts/backlinks.py --site "https://example.com/"
```

### scripts/analyze_opportunities.py
Generate content optimization report:
```bash
uv run python scripts/analyze_opportunities.py --site "https://example.com/"
```

### scripts/comprehensive_report.py
All-in-one SEO report:
```bash
uv run python scripts/comprehensive_report.py --site "https://example.com/"
```

## Rate Limits & Best Practices

**Quotas:**
- URL submission has daily quota per site
- Data typically has 2-3 day delay

**Optimization tips:**
- Cache API responses where possible
- Batch URL submissions when possible
- Check quota before large submission batches

## Environment Variables

```bash
# Required
BING_WEBMASTER_API_KEY=your_api_key_here

# Optional (for convenience)
BING_SITE_URL=https://your-site.com
```

## Comparison with Google Search Console

| Feature | GSC | Bing |
|---------|-----|------|
| Auth method | OAuth 2.0 / Service Account | API Key (simpler) |
| URL Inspection | Rich results, mobile, AMP | Limited crawl data |
| Backlinks | Not in the API | Available in the API |
| URL Submission | Not available (use IndexNow) | Built-in batch submission ✓ |
| Data freshness | 2-3 day delay | Similar delay |

## Common Issues

**"Invalid API key"**: Verify API key in Bing Webmaster Tools > Settings > API Access.

**"Site not verified"**: Ensure site is verified in your Bing Webmaster account.

**"Quota exceeded"**: Check daily submission quota with `url_submission.py quota`.

**Empty results**: Data has 2-3 day delay. Query older dates.

**Rate limited**: The scripts do not retry. Wait and run the command again.

See [references/setup_guide.md](references/setup_guide.md) for troubleshooting guide.
