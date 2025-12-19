# Google Search Console API Reference

Complete reference for all Search Console API endpoints.

## Base URLs

- **Search Console v1**: `https://searchconsole.googleapis.com/v1`
- **Webmasters v3**: `https://www.googleapis.com/webmasters/v3`

## Authentication Scopes

| Scope | Access Level |
|-------|--------------|
| `https://www.googleapis.com/auth/webmasters.readonly` | Read-only access |
| `https://www.googleapis.com/auth/webmasters` | Full read/write access |

---

## Search Analytics

### Query Performance Data

**Endpoint**: `POST /sites/{siteUrl}/searchAnalytics/query`
**Base**: Webmasters v3

Query search traffic data with filters and dimensions.

#### Request Body

```json
{
  "startDate": "YYYY-MM-DD",
  "endDate": "YYYY-MM-DD",
  "dimensions": ["query", "page", "country", "device", "date"],
  "type": "web",
  "dimensionFilterGroups": [{
    "filters": [{
      "dimension": "query",
      "operator": "contains",
      "expression": "keyword"
    }]
  }],
  "aggregationType": "auto",
  "rowLimit": 25000,
  "startRow": 0,
  "dataState": "final"
}
```

#### Parameters

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `startDate` | string | Yes | Start date (YYYY-MM-DD, Pacific time) |
| `endDate` | string | Yes | End date (YYYY-MM-DD, Pacific time) |
| `dimensions` | array | No | Group by: query, page, country, device, searchAppearance, date |
| `type` | string | No | web (default), image, video, news, discover, googleNews |
| `dimensionFilterGroups` | array | No | Filters (AND logic within groups) |
| `aggregationType` | string | No | auto (default), byPage, byProperty |
| `rowLimit` | int | No | 1-25,000 (default: 1,000) |
| `startRow` | int | No | Pagination offset (0-based) |
| `dataState` | string | No | all, final (default) |

#### Dimensions Reference

| Dimension | Description | Values |
|-----------|-------------|--------|
| `query` | Search query keywords | String (user's search term) |
| `page` | URL of the clicked page | Full URL |
| `country` | Country of user | ISO 3166-1 alpha-3 (e.g., USA, GBR, DEU) |
| `device` | Device type | DESKTOP, MOBILE, TABLET |
| `date` | Date of search | YYYY-MM-DD format |
| `searchAppearance` | Rich result type | See Search Appearance Types below |

#### Search Types

| Type | Description |
|------|-------------|
| `web` | Standard Google web search (default) |
| `image` | Google Images search |
| `video` | Video search results |
| `news` | Google News search |
| `discover` | Google Discover feed |
| `googleNews` | Google News app/website |

#### Search Appearance Types

When using `searchAppearance` as a dimension, these are the possible values:

| Value | Description |
|-------|-------------|
| `AMP_ARTICLE` | AMP article in carousel or standalone |
| `AMP_STORY` | AMP visual story format |
| `AMP_TOP_STORIES` | AMP in Top Stories carousel |
| `BREADCRUMB` | Breadcrumb rich result |
| `COURSE_INFO` | Course information rich result |
| `DATASET` | Dataset rich result |
| `DISCUSSION_FORUM` | Forum discussion rich result |
| `EDUCATION_QA` | Education Q&A rich result |
| `EVENT` | Event rich result |
| `FAQ` | FAQ rich result with expandable answers |
| `FACT_CHECK` | Fact check rich result |
| `HOW_TO` | How-to rich result with steps |
| `IMAGE_GALLERY` | Image gallery rich result |
| `INSTANT_APP` | Android Instant App link |
| `JOB_DETAILS` | Job posting details |
| `JOB_LISTING` | Job posting list |
| `LEARNING_VIDEO` | Educational video rich result |
| `LIVE_STREAM` | Live streaming video |
| `LOGO` | Organization logo |
| `MATH_SOLVER` | Math problem solver |
| `MERCHANT_LISTINGS` | Product listings (Shopping) |
| `MOVIE` | Movie information |
| `ORGANIZATION` | Organization info |
| `ORGANIC_SHOPPING` | Organic shopping results |
| `PRACTICE_PROBLEM` | Practice problems |
| `PRODUCT_SNIPPETS` | Product rich snippets (price, availability) |
| `PROFILE_PAGE` | Profile page rich result |
| `QA_PAGE` | Q&A page rich result |
| `RECIPE_FEATURE` | Recipe with image, ratings, cook time |
| `RECIPE_RICH_SNIPPET` | Recipe rich snippet |
| `REVIEW_SNIPPET` | Review stars/rating snippet |
| `SITE_LINKS` | Sitelinks shown with result |
| `SITE_LINKS_SEARCHBOX` | Sitelinks search box |
| `SOFTWARE_APP` | Software app information |
| `SPECIAL_ANNOUNCEMENT` | COVID-19 special announcements |
| `SUBSCRIBED_CONTENT` | Reader Revenue Manager content |
| `TRANSLATION` | Translation results |
| `VIDEO` | Video rich result |
| `WEB_LIGHT` | Transcoded page for slow connections |
| `WEB_STORY` | Web Story format |
| `WEBLINKING` | Standard web result (no enhancement) |

#### Filter Operators

| Operator | Description |
|----------|-------------|
| `equals` | Exact match |
| `contains` | Substring match |
| `notEquals` | Exclude exact match |
| `notContains` | Exclude substring |
| `includingRegex` | RE2 regex match |
| `excludingRegex` | RE2 regex exclude |

#### Response

```json
{
  "rows": [
    {
      "keys": ["query_value", "page_value"],
      "clicks": 150,
      "impressions": 5000,
      "ctr": 0.03,
      "position": 4.5
    }
  ],
  "responseAggregationType": "byPage"
}
```

---

## URL Inspection

### Inspect URL Index Status

**Endpoint**: `POST /urlInspection/index:inspect`
**Base**: Search Console v1

Get index status, mobile usability, and rich results for a URL.

#### Request Body

```json
{
  "inspectionUrl": "https://example.com/page",
  "siteUrl": "https://example.com/",
  "languageCode": "en-US"
}
```

#### Parameters

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `inspectionUrl` | string | Yes | URL to inspect (must be within property) |
| `siteUrl` | string | Yes | Property URL (with trailing slash) or `sc-domain:example.com` |
| `languageCode` | string | No | IETF BCP-47 code (default: en-US) |

#### Response Structure

```json
{
  "inspectionResult": {
    "inspectionResultLink": "https://search.google.com/search-console/inspect?...",
    "indexStatusResult": {
      "verdict": "PASS",
      "coverageState": "Submitted and indexed",
      "robotsTxtState": "ALLOWED",
      "indexingState": "INDEXING_ALLOWED",
      "pageFetchState": "SUCCESSFUL",
      "lastCrawlTime": "2024-01-15T10:30:00Z",
      "crawledAs": "MOBILE",
      "googleCanonical": "https://example.com/page",
      "userCanonical": "https://example.com/page",
      "sitemap": ["https://example.com/sitemap.xml"],
      "referringUrls": ["https://example.com/"]
    },
    "mobileUsabilityResult": {
      "verdict": "PASS",
      "issues": []
    },
    "richResultsResult": {
      "verdict": "PASS",
      "detectedItems": [{
        "richResultType": "Article",
        "items": [{
          "name": "Article title",
          "issues": []
        }]
      }]
    }
  }
}
```

#### Verdict Values

| Value | Meaning |
|-------|---------|
| `PASS` | No issues found |
| `FAIL` | Critical issues prevent indexing/display |
| `NEUTRAL` | Non-critical issues or not applicable |
| `PARTIAL` | Some issues detected |

#### Index Coverage States

| State | Description |
|-------|-------------|
| `Submitted and indexed` | URL is in Google's index |
| `Crawled - currently not indexed` | Crawled but not indexed (quality/relevance) |
| `Discovered - currently not indexed` | Known but not yet crawled |
| `URL is unknown to Google` | Never seen this URL |
| `Blocked by robots.txt` | Robots.txt prevents crawling |
| `Blocked by noindex` | Page has noindex directive |
| `Duplicate without user-selected canonical` | Duplicate of another URL |
| `Duplicate, Google chose different canonical than user` | Canonical mismatch |
| `Soft 404` | Page content suggests 404 |
| `Page with redirect` | URL redirects to another page |
| `Alternate page with proper canonical tag` | Valid alternate version |

#### Crawl States (pageFetchState)

| State | Description |
|-------|-------------|
| `SUCCESSFUL` | Page fetched successfully |
| `SOFT_404` | Server returned 200 but content suggests 404 |
| `REDIRECT_ERROR` | Too many redirects or redirect loop |
| `ACCESS_DENIED` | 401/403 response |
| `SERVER_ERROR` | 5xx response |
| `DNS_ERROR` | Could not resolve domain |
| `TIMEOUT` | Request timed out |
| `BLOCKED` | Robots.txt blocked access |
| `NOT_FOUND` | 404 response |

#### Mobile Usability Issues

| Issue | Description |
|-------|-------------|
| `MOBILE_SMALL_FONT_SIZE` | Text too small to read |
| `MOBILE_VIEWPORT_NOT_SET` | No viewport meta tag |
| `MOBILE_HORIZONTAL_SCROLLING` | Content wider than screen |
| `MOBILE_CLICKABLE_ELEMENTS_TOO_CLOSE` | Touch targets too close |
| `MOBILE_USE_INCOMPATIBLE_PLUGINS` | Uses Flash or other incompatible plugins |

#### Rich Results Types

When URL has structured data, `richResultsResult.detectedItems` may include:

| Type | Schema |
|------|--------|
| `Article` | NewsArticle, BlogPosting, Article |
| `BreadcrumbList` | Breadcrumb navigation |
| `Event` | Event schema |
| `FAQPage` | FAQ structured data |
| `HowTo` | How-to instructions |
| `JobPosting` | Job listings |
| `LocalBusiness` | Business info |
| `Product` | Product schema |
| `Recipe` | Recipe schema |
| `Review` | Review/rating |
| `VideoObject` | Video schema |

---

## Sitemaps

### List Sitemaps

**Endpoint**: `GET /sites/{siteUrl}/sitemaps`
**Base**: Webmasters v3

```json
{
  "sitemap": [
    {
      "path": "https://example.com/sitemap.xml",
      "lastSubmitted": "2024-01-15T10:30:00Z",
      "isPending": false,
      "isSitemapsIndex": false,
      "type": "sitemap",
      "lastDownloaded": "2024-01-15T12:00:00Z",
      "warnings": 0,
      "errors": 0,
      "contents": [{
        "type": "web",
        "submitted": 500,
        "indexed": 450
      }]
    }
  ]
}
```

### Submit Sitemap

**Endpoint**: `PUT /sites/{siteUrl}/sitemaps/{feedpath}`
**Base**: Webmasters v3

No request body needed. Returns empty response on success.

### Delete Sitemap

**Endpoint**: `DELETE /sites/{siteUrl}/sitemaps/{feedpath}`
**Base**: Webmasters v3

---

## Sites

### List Sites

**Endpoint**: `GET /sites`
**Base**: Webmasters v3

```json
{
  "siteEntry": [
    {
      "siteUrl": "https://example.com/",
      "permissionLevel": "siteOwner"
    },
    {
      "siteUrl": "sc-domain:example.com",
      "permissionLevel": "siteFullUser"
    }
  ]
}
```

#### Permission Levels

| Level | Description |
|-------|-------------|
| `siteOwner` | Full access, can add/remove users |
| `siteFullUser` | Full access to data |
| `siteRestrictedUser` | Limited access |
| `siteUnverifiedUser` | Pending verification |

### Get Site

**Endpoint**: `GET /sites/{siteUrl}`
**Base**: Webmasters v3

### Add Site

**Endpoint**: `PUT /sites/{siteUrl}`
**Base**: Webmasters v3

### Delete Site

**Endpoint**: `DELETE /sites/{siteUrl}`
**Base**: Webmasters v3

---

## Rate Limits & Quotas

### Search Analytics

| Limit | Value |
|-------|-------|
| Queries per second (QPS) | 20 |
| Queries per minute (QPM) | 200 |
| Queries per day (QPD) | 100,000,000 |
| Max rows per request | 25,000 |
| Max date range | 16 months |

**Cost factors:**
- Queries grouped/filtered by `page` or `query` are expensive
- Queries with `page` AND `query` are most expensive
- Longer date ranges cost more quota

### URL Inspection

| Limit | Value |
|-------|-------|
| URLs per day per property | 2,000 |
| Request rate | ~1 request/second recommended |

### Sitemaps & Sites

Standard quota limits apply (generous for typical use).

---

## Error Codes

| Code | Description | Solution |
|------|-------------|----------|
| 401 | Unauthorized | Check credentials, refresh token |
| 403 | Forbidden | User doesn't have access to property |
| 403 | Quota exceeded | Wait 15 min (short-term) or next day (long-term) |
| 404 | Not found | Property doesn't exist or invalid URL |
| 500 | Server error | Retry with exponential backoff |

---

## Data Freshness

- **Search Analytics**: 2-3 day delay (data not real-time)
- **URL Inspection**: Near real-time for indexed version
- **Sitemaps**: Updated on sitemap refresh schedule

---

## Python Client Examples

### Using google-api-python-client

```python
from googleapiclient.discovery import build
from google.oauth2 import service_account

# Authenticate
credentials = service_account.Credentials.from_service_account_file(
    'service_account.json',
    scopes=['https://www.googleapis.com/auth/webmasters.readonly']
)

# Search Analytics (webmasters v3)
webmasters = build('webmasters', 'v3', credentials=credentials)

# URL Inspection (searchconsole v1)
searchconsole = build('searchconsole', 'v1', credentials=credentials)
```

### Using searchconsole wrapper

```python
import searchconsole

account = searchconsole.authenticate(
    client_config='client_secrets.json',
    serialize='credentials.json'
)

site = account['https://example.com/']
report = site.query.range('today', days=-7).dimension('query').get()
df = report.to_dataframe()
```
