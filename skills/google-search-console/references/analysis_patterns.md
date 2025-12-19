# SEO Analysis Patterns

Common analysis patterns and formulas for Search Console data.

## Content Optimization Opportunities

### Low CTR / High Impressions

Find pages visible in search but not getting clicks.

```python
# Filter criteria
opportunities = df[
    (df['impressions'] >= 100) &    # Significant visibility
    (df['ctr'] < 0.03) &            # Below 3% CTR
    (df['position'] < 20)           # Within striking distance
]
```

**Why it matters**: Good position + poor CTR = title/description issues

**Actions**:
- A/B test title tags (more compelling, include keywords)
- Improve meta descriptions (clear value prop, call to action)
- Add structured data for rich snippets
- Check search intent alignment

### Expected CTR by Position

Industry benchmarks for comparison:

| Position | Expected CTR |
|----------|--------------|
| 1 | 25-35% |
| 2 | 12-18% |
| 3 | 8-12% |
| 4 | 5-8% |
| 5 | 4-6% |
| 6-10 | 2-4% |
| 11-20 | 0.5-2% |

**Calculate CTR opportunity**:
```python
def expected_ctr(position):
    benchmarks = {1: 0.30, 2: 0.15, 3: 0.10, 4: 0.07, 5: 0.05,
                  6: 0.04, 7: 0.03, 8: 0.03, 9: 0.02, 10: 0.02}
    pos = int(round(position))
    return benchmarks.get(pos, 0.01)

df['expected_ctr'] = df['position'].apply(expected_ctr)
df['ctr_gap'] = df['expected_ctr'] - df['ctr']
df['potential_clicks'] = df['impressions'] * df['ctr_gap']
```

---

## Keyword Discovery

### Unoptimized Rankings

Find keywords you rank for but haven't targeted.

```python
# High impressions, not in top 10
discoveries = df[
    (df['impressions'] >= 500) &
    (df['position'] > 10) &
    (df['position'] < 30)
].sort_values('impressions', ascending=False)
```

**Actions**:
- Create dedicated content for high-impression keywords
- Add keywords to existing relevant pages
- Build internal links to boost rankings

### Content Gap Analysis

Find keywords competitors rank for that you don't.

```python
# High impressions but almost no clicks
# Indicates you're appearing but content doesn't match intent
gaps = df[
    (df['impressions'] >= 1000) &
    (df['clicks'] < 10) &
    (df['position'] > 15)
]
```

---

## Position Analysis

### Striking Distance Keywords (Positions 8-20)

Small improvements = big traffic gains.

```python
striking_distance = df[
    (df['impressions'] >= 50) &
    (df['position'] >= 8) &
    (df['position'] <= 20)
]

# Prioritize by potential
striking_distance['priority_score'] = (
    striking_distance['impressions'] *
    (20 - striking_distance['position']) / 10
)
```

**Actions**:
- Strengthen on-page SEO
- Build quality backlinks
- Improve content depth and E-E-A-T signals
- Add internal links from high-authority pages

### Position Tracking Over Time

```python
# Get data with date dimension
df = site.query \
    .range('today', days=-90) \
    .dimension('date', 'query') \
    .filter('query', 'target keyword') \
    .get().to_dataframe()

# Calculate rolling average
df['position_7day'] = df.groupby('query')['position'] \
    .transform(lambda x: x.rolling(7, min_periods=1).mean())
```

---

## Performance Trending

### Detecting Traffic Drops

```python
# Compare two periods
recent = get_data(start='-30d', end='-3d')
previous = get_data(start='-60d', end='-30d')

merged = recent.merge(previous, on='query', suffixes=('_recent', '_prev'))
merged['click_change'] = merged['clicks_recent'] - merged['clicks_prev']
merged['click_change_pct'] = merged['click_change'] / merged['clicks_prev']

# Significant declines (>30% drop)
declining = merged[
    (merged['clicks_prev'] >= 10) &
    (merged['click_change_pct'] < -0.30)
].sort_values('click_change')
```

**Investigation checklist**:
- Algorithm update impact?
- Technical issues (indexing, speed)?
- Content freshness needed?
- Competitive landscape changed?

### Seasonality Detection

```python
# Get 12+ months of data
df = site.query.range('today', months=-12).dimension('date').get().to_dataframe()

# Weekly aggregation
df['date'] = pd.to_datetime(df['date'])
df['week'] = df['date'].dt.isocalendar().week

weekly = df.groupby('week').agg({
    'clicks': 'sum',
    'impressions': 'sum'
}).reset_index()

# Plot to visualize seasonal patterns
```

---

## Device & Country Analysis

### Mobile vs Desktop Performance

```python
df = site.query \
    .range('today', days=-28) \
    .dimension('device', 'query') \
    .get().to_dataframe()

# Compare metrics by device
device_summary = df.groupby('device').agg({
    'clicks': 'sum',
    'impressions': 'sum',
    'ctr': 'mean',
    'position': 'mean'
})
```

**Mobile optimization signals**:
- Mobile CTR significantly lower than desktop
- Mobile position worse than desktop
- High mobile impressions, low clicks

### Geographic Opportunities

```python
df = site.query \
    .range('today', days=-28) \
    .dimension('country', 'query') \
    .get().to_dataframe()

# Find high-potential countries
by_country = df.groupby('country').agg({
    'impressions': 'sum',
    'clicks': 'sum',
    'position': 'mean'
})
by_country['ctr'] = by_country['clicks'] / by_country['impressions']
```

---

## Query Clustering

### N-gram Analysis

Find common query patterns.

```python
from collections import Counter

def get_ngrams(text, n=2):
    words = text.lower().split()
    return [' '.join(words[i:i+n]) for i in range(len(words)-n+1)]

# Extract all bigrams from queries
all_ngrams = []
for query in df['query']:
    all_ngrams.extend(get_ngrams(query, 2))

# Most common bigrams
common = Counter(all_ngrams).most_common(50)
```

**Use cases**:
- Identify content themes
- Find related keyword clusters
- Discover user intent patterns

### Query Intent Classification

```python
def classify_intent(query):
    query = query.lower()

    # Informational signals
    if any(w in query for w in ['how', 'what', 'why', 'when', 'guide', 'tutorial']):
        return 'informational'

    # Commercial investigation
    if any(w in query for w in ['best', 'top', 'review', 'compare', 'vs']):
        return 'commercial'

    # Transactional
    if any(w in query for w in ['buy', 'price', 'cost', 'cheap', 'discount']):
        return 'transactional'

    # Navigational
    if any(w in query for w in ['login', 'sign in', 'official', 'website']):
        return 'navigational'

    return 'informational'  # default

df['intent'] = df['query'].apply(classify_intent)
```

---

## Reporting Templates

### Weekly Performance Report

```python
def weekly_report(site, weeks=4):
    reports = []

    for w in range(weeks):
        start = f'-{(w+1)*7}d'
        end = f'-{w*7}d' if w > 0 else '-3d'

        df = site.query.range(start, end).get().to_dataframe()
        reports.append({
            'week': w + 1,
            'clicks': df['clicks'].sum(),
            'impressions': df['impressions'].sum(),
            'ctr': df['ctr'].mean(),
            'avg_position': df['position'].mean()
        })

    return pd.DataFrame(reports)
```

### Top Pages Report

```python
def top_pages_report(site, n=20):
    df = site.query \
        .range('today', days=-28) \
        .dimension('page') \
        .get().to_dataframe()

    return df.nlargest(n, 'clicks')[['page', 'clicks', 'impressions', 'ctr', 'position']]
```

### Top Queries Report

```python
def top_queries_report(site, n=50):
    df = site.query \
        .range('today', days=-28) \
        .dimension('query') \
        .get().to_dataframe()

    return df.nlargest(n, 'clicks')[['query', 'clicks', 'impressions', 'ctr', 'position']]
```

---

## Best Practices

### Query Optimization

1. **Use shortest effective date range** - longer ranges cost more quota
2. **Limit dimensions** - page + query together is expensive
3. **Filter before querying** - reduce data at API level, not in pandas
4. **Cache results** - data updates daily, not in real-time

### Analysis Workflow

1. **Start broad** - understand overall trends
2. **Segment** - break down by device, country, page type
3. **Identify outliers** - unusual performance (good or bad)
4. **Prioritize** - focus on highest impact opportunities
5. **Track changes** - monitor impact of optimizations

### Data Limitations

- **2-3 day delay**: Most recent data not available
- **Sampling**: Very high traffic sites may see sampled data
- **16-month history**: Older data not accessible via API
- **Aggregation**: Cannot get individual search results
