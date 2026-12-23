# Bing Webmaster Tools API Reference

Complete reference for all Bing Webmaster API endpoints.

## Base URL

```
https://ssl.bing.com/webmaster/api.svc/json/
```

## Authentication

All requests require API key in query string:
```
?apikey=YOUR_API_KEY
```

## Rate Limits

URL submission has a daily and monthly quota per site. Responses wrap the result in `{"d": ...}`, and dates are `/Date(milliseconds-offset)/` strings; the examples below show the values after `scripts/utils.py` has unwrapped them.

## Endpoints

### Sites

#### Get Sites
List all verified sites.

```
GET /GetUserSites
```

**Response:**
```json
[
  {
    "Url": "https://example.com/",
    "IsVerified": true,
    "AuthenticationCode": "...",
    "DnsVerificationCode": "..."
  }
]
```

#### Add Site
Add a new site (requires verification).

```
POST /AddSite
Body: { "siteUrl": "https://example.com" }
```

### Traffic & Rankings

#### Get Rank and Traffic Stats
Overall traffic statistics.

```
GET /GetRankAndTrafficStats?siteUrl=https://example.com
```

**Response:**
```json
{
  "Date": "2024-01-15",
  "Clicks": 1234,
  "Impressions": 56789,
  "AvgClickPosition": 12.5
}
```

#### Get Query Stats
Keyword-level performance: one row per keyword per week. Positions are -1 when there is no data.

```
GET /GetQueryStats?siteUrl=https://example.com
```

**Response:**
```json
[
  {
    "Query": "example keyword",
    "Date": "2024-01-15",
    "Clicks": 100,
    "Impressions": 5000,
    "AvgClickPosition": 8,
    "AvgImpressionPosition": 9
  }
]
```

#### Get Page Stats
Page-level performance. Same shape as Get Query Stats, with the page URL in `Query`.

```
GET /GetPageStats?siteUrl=https://example.com
```

### URL Submission

#### Submit URL
Submit single URL for indexing.

```
POST /SubmitUrl
Body: {
  "siteUrl": "https://example.com",
  "url": "https://example.com/new-page"
}
```

#### Submit URL Batch
Submit multiple URLs (up to 500).

```
POST /SubmitUrlBatch
Body: {
  "siteUrl": "https://example.com",
  "urlList": [
    "https://example.com/page1",
    "https://example.com/page2"
  ]
}
```

#### Get URL Submission Quota
Check remaining submission quota.

```
GET /GetUrlSubmissionQuota?siteUrl=https://example.com
```

**Response** (submissions remaining):
```json
{
  "DailyQuota": 100,
  "MonthlyQuota": 3000
}
```

### Sitemaps

Bing calls sitemaps "feeds".

#### Get Feeds
List all submitted sitemaps.

```
GET /GetFeeds?siteUrl=https://example.com
```

**Response:**
```json
[
  {
    "Url": "https://example.com/sitemap.xml",
    "Type": "Sitemap",
    "Status": "Success",
    "Submitted": "2024-01-15",
    "LastCrawled": "2024-01-16",
    "UrlCount": 500,
    "FileSize": 20480,
    "Compressed": false
  }
]
```

#### Submit Feed
Submit a new sitemap.

```
POST /SubmitFeed
Body: {
  "siteUrl": "https://example.com",
  "feedUrl": "https://example.com/sitemap.xml"
}
```

#### Remove Feed
Remove a sitemap.

```
POST /RemoveFeed
Body: {
  "siteUrl": "https://example.com",
  "feedUrl": "https://example.com/old-sitemap.xml"
}
```

### Crawl Information

#### Get Crawl Stats
Daily crawl activity. `InIndex` and `InLinks` are running totals.

```
GET /GetCrawlStats?siteUrl=https://example.com
```

**Response:**
```json
[
  {
    "Date": "2024-01-15",
    "CrawledPages": 1500,
    "CrawlErrors": 5,
    "Code2xx": 1480,
    "Code4xx": 5,
    "Code5xx": 0,
    "BlockedByRobotsTxt": 0,
    "InIndex": 900,
    "InLinks": 40
  }
]
```

#### Get Crawl Issues
URLs with crawl problems. `Issues` is a bit field (see `ISSUE_FLAGS` in `scripts/crawl_stats.py`).

```
GET /GetCrawlIssues?siteUrl=https://example.com
```

**Response:**
```json
[
  { "Url": "https://example.com/gone", "HttpCode": 404, "Issues": 4, "InLinks": 2 }
]
```

#### Get URL Info
Information about specific URL.

```
GET /GetUrlInfo?siteUrl=https://example.com&url=https://example.com/page
```

### Backlinks (Link Analysis)

#### Get Link Counts
Pages with inbound links. `page` is zero-based.

```
GET /GetLinkCounts?siteUrl=https://example.com&page=0
```

**Response:**
```json
{
  "Links": [{ "Url": "https://example.com/linked-page", "Count": 12 }],
  "TotalPages": 1
}
```

#### Get URL Links
Inbound links to one page.

```
GET /GetUrlLinks?siteUrl=https://example.com&link=https://example.com/linked-page&page=0
```

**Response:**
```json
{
  "Details": [{ "Url": "https://referring-site.com/page", "AnchorText": "click here" }],
  "TotalPages": 1
}
```

## Error Codes

| Code | Description |
|------|-------------|
| 200 | Success |
| 400 | Bad request (invalid parameters) |
| 401 | Unauthorized (invalid API key) |
| 403 | Forbidden (site not verified) |
| 404 | Resource not found |
| 429 | Rate limit exceeded |
| 500 | Server error |

## Data Freshness

- Traffic data: 2-3 day delay
- Crawl data: 1-2 day delay
- Backlinks: Updated weekly
- URL submission: Near real-time

## Python Client

`scripts/utils.py` has a small client used by all the scripts:

```python
from utils import BingClient, load_api_key

client = BingClient(load_api_key())
client.get("GetFeeds", siteUrl=site_url)
client.post("SubmitFeed", siteUrl=site_url, feedUrl=sitemap_url)
```

## Additional Resources

- [Official API Documentation](https://docs.microsoft.com/en-us/bingwebmaster/)
- [Bing Webmaster Guidelines](https://www.bing.com/webmaster/help/webmaster-guidelines-30fba23a)
- [IndexNow Protocol](https://www.indexnow.org/) (Alternative for URL submission)
