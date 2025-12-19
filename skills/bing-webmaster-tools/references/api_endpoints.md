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

| Limit Type | Value |
|------------|-------|
| Default | 10 calls/second |
| Burst | Up to 100 calls/second briefly |
| URL Submission | Daily quota per site |

The `bing-webmaster-tools` package handles rate limiting automatically with retry.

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
    "Url": "https://example.com",
    "AuthenticatedUser": "user@example.com"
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
Keyword-level performance.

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
    "AvgClickPosition": 8.2
  }
]
```

#### Get Page Stats
Page-level performance.

```
GET /GetPageStats?siteUrl=https://example.com
```

**Response:**
```json
[
  {
    "Page": "https://example.com/page",
    "Clicks": 500,
    "Impressions": 10000
  }
]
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

**Response:**
```json
{
  "DailyQuota": 10000,
  "MonthlyQuota": 500000,
  "DailyUsed": 150,
  "MonthlyUsed": 3000
}
```

### Sitemaps

#### Get Sitemaps
List all submitted sitemaps.

```
GET /GetSitemaps?siteUrl=https://example.com
```

**Response:**
```json
[
  {
    "Url": "https://example.com/sitemap.xml",
    "LastSubmitted": "2024-01-15T10:30:00Z",
    "LastCrawled": "2024-01-16T08:00:00Z",
    "SubmittedCount": 500,
    "Errors": 0,
    "Warnings": 0
  }
]
```

#### Submit Sitemap
Submit a new sitemap.

```
POST /SubmitSitemap
Body: {
  "siteUrl": "https://example.com",
  "feedpath": "https://example.com/sitemap.xml"
}
```

#### Delete Sitemap
Remove a sitemap.

```
DELETE /DeleteSitemap
Body: {
  "siteUrl": "https://example.com",
  "feedpath": "https://example.com/old-sitemap.xml"
}
```

### Crawl Information

#### Get Crawl Stats
Crawl activity statistics.

```
GET /GetCrawlStats?siteUrl=https://example.com
```

**Response:**
```json
[
  {
    "Date": "2024-01-15",
    "PagesCrawled": 1500,
    "CrawlErrors": 5,
    "AvgDownloadTime": 250
  }
]
```

#### Get URL Info
Information about specific URL.

```
GET /GetUrlInfo?siteUrl=https://example.com&url=https://example.com/page
```

### Backlinks (Link Analysis)

#### Get Link Counts
Backlink counts overview.

```
GET /GetLinkCounts?siteUrl=https://example.com
```

**Response:**
```json
{
  "AllInboundCount": 15000,
  "IndexInboundCount": 12000,
  "LinkingDomains": 350
}
```

#### Get Inbound Links
Detailed backlink list.

```
GET /GetInboundLinks?siteUrl=https://example.com
```

**Response:**
```json
[
  {
    "SourceUrl": "https://referring-site.com/page",
    "TargetUrl": "https://example.com/linked-page",
    "AnchorText": "click here"
  }
]
```

### Content Issues

#### Get Content Issues
Pages with content problems.

```
GET /GetContentIssues?siteUrl=https://example.com
```

### Deep Links

#### Get Deep Links
Site links shown in search results.

```
GET /GetDeepLinks?siteUrl=https://example.com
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

## Python SDK Methods

Using `bing-webmaster-tools` package:

```python
from bing_webmaster_tools import BingWebmasterClient

async with BingWebmasterClient(api_key="KEY") as client:
    # Sites
    sites = await client.sites.get_sites()
    await client.sites.add_site("https://new-site.com")

    # Traffic
    traffic = await client.traffic.get_rank_and_traffic_stats(site_url)
    queries = await client.traffic.get_query_stats(site_url)
    pages = await client.traffic.get_page_stats(site_url)

    # Sitemaps
    sitemaps = await client.sitemaps.get_sitemaps(site_url)
    await client.sitemaps.submit_sitemap(site_url, sitemap_url)
    await client.sitemaps.delete_sitemap(site_url, sitemap_url)

    # URL Submission
    await client.submission.submit_url(site_url, url)
    await client.submission.submit_url_batch(site_url, urls)
    quota = await client.submission.get_url_submission_quota(site_url)

    # Links
    counts = await client.links.get_link_counts(site_url)
    links = await client.links.get_inbound_links(site_url)

    # Crawl
    stats = await client.crawl.get_crawl_stats(site_url)
```

## Additional Resources

- [Official API Documentation](https://docs.microsoft.com/en-us/bingwebmaster/)
- [Bing Webmaster Guidelines](https://www.bing.com/webmaster/help/webmaster-guidelines-30fba23a)
- [IndexNow Protocol](https://www.indexnow.org/) (Alternative for URL submission)
