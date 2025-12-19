# SEO Analysis Patterns

Shared analysis patterns for search console data (compatible with both GSC and Bing).

## Performance Scoring

### Performance Score Formula (0-100)

```python
def calculate_performance_score(clicks, impressions, ctr, position):
    """
    Components:
    - Click volume (30%): Log-scaled clicks
    - Impression volume (20%): Log-scaled impressions
    - CTR performance (25%): Compared to 3% benchmark
    - Position (25%): Inverse position score
    """
    import math

    # Click score (30%)
    click_score = min(30, (math.log10(clicks + 1) / 3) * 30)

    # Impression score (20%)
    impression_score = min(20, (math.log10(impressions + 1) / 4) * 20)

    # CTR score (25%) - benchmark 3%
    ctr_score = min(25, (ctr / 0.03) * 12.5)

    # Position score (25%)
    if position <= 10:
        position_score = 25 - ((position - 1) * 1.4)
    elif position <= 20:
        position_score = 12 - ((position - 10) * 0.8)
    else:
        position_score = max(0, 4 - ((position - 20) * 0.1))

    return click_score + impression_score + ctr_score + position_score
```

### Performance Tiers

| Score Range | Tier | Description |
|-------------|------|-------------|
| 70-100 | ⭐ Star Performer | Top performing content |
| 50-69 | ✓ Solid Performer | Good, consistent traffic |
| 25-49 | ↗ Developing | Growth potential |
| 0-24 | ○ Low Traffic | Needs attention or new |

## Opportunity Identification

### Low CTR Opportunities

Pages with impressions but poor click-through:

```python
def find_low_ctr_pages(pages):
    """
    Criteria:
    - Impressions > 100
    - CTR < 2%
    - Position < 20
    """
    return [p for p in pages
            if p.impressions > 100
            and p.ctr < 0.02
            and p.position < 20]
```

**Actions:**
- Improve title tag (more compelling)
- Rewrite meta description (clear value prop)
- Add structured data (rich snippets)
- Check search intent alignment

### Quick Win Opportunities

Pages close to page 1:

```python
def find_quick_wins(pages):
    """
    Criteria:
    - Position 11-20
    - Impressions > 50
    """
    return [p for p in pages
            if 10 < p.position <= 20
            and p.impressions > 50]
```

**Actions:**
- Add internal links to page
- Improve content depth/quality
- Acquire 1-2 backlinks
- Update with fresh content

### Keyword Gap Opportunities

High-impression keywords not in top 10:

```python
def find_keyword_gaps(queries):
    """
    Criteria:
    - Impressions > 100
    - Position > 10
    """
    return [q for q in queries
            if q.impressions > 100
            and q.position > 10]
```

**Actions:**
- Create dedicated content
- Optimize existing page for keyword
- Check competitor content
- Build topical authority

## CTR Benchmarks by Position

Expected CTR by ranking position (approximate):

| Position | Expected CTR |
|----------|-------------|
| 1 | 25-35% |
| 2 | 12-18% |
| 3 | 8-12% |
| 4-5 | 5-8% |
| 6-10 | 2-5% |
| 11-20 | 1-2% |
| 21+ | <1% |

### CTR Analysis

```python
def analyze_ctr_performance(page):
    """Check if CTR is above/below expected for position."""
    expected_ctr = get_expected_ctr(page.position)
    actual_ctr = page.ctr

    if actual_ctr > expected_ctr * 1.2:
        return "above_average"
    elif actual_ctr < expected_ctr * 0.8:
        return "below_average"
    return "average"
```

## Traffic Trend Analysis

### Week-over-Week Change

```python
def calculate_wow_change(current_week, previous_week):
    """Calculate percentage change."""
    if previous_week == 0:
        return float('inf') if current_week > 0 else 0

    return ((current_week - previous_week) / previous_week) * 100
```

### Trend Classification

| Change | Classification |
|--------|---------------|
| > +20% | 📈 Strong growth |
| +5% to +20% | ↗ Growing |
| -5% to +5% | → Stable |
| -20% to -5% | ↘ Declining |
| < -20% | 📉 Sharp decline |

## Cross-Platform Comparison (GSC + Bing)

### Traffic Distribution

```python
def analyze_search_engine_distribution(gsc_data, bing_data):
    """
    Compare traffic between Google and Bing.
    Typical distribution: 90% Google, 5-8% Bing, 2-5% Other
    """
    total = gsc_data.clicks + bing_data.clicks
    return {
        'google_share': gsc_data.clicks / total * 100,
        'bing_share': bing_data.clicks / total * 100
    }
```

### Ranking Differences

```python
def find_ranking_differences(gsc_pages, bing_pages):
    """
    Find pages that rank differently on Google vs Bing.
    Opportunity: Pages ranking well on one but not other.
    """
    differences = []
    for url in set(gsc_pages.keys()) & set(bing_pages.keys()):
        google_pos = gsc_pages[url].position
        bing_pos = bing_pages[url].position

        if abs(google_pos - bing_pos) > 10:
            differences.append({
                'url': url,
                'google_position': google_pos,
                'bing_position': bing_pos,
                'difference': google_pos - bing_pos
            })

    return differences
```

## Content Optimization Priorities

### Priority Matrix

```
High Impressions + Low CTR = Title/Meta Priority
High Impressions + Good CTR = Maintain
Low Impressions + Good Position = Content Depth
Low Impressions + Poor Position = Major Rework
```

### Prioritization Score

```python
def calculate_priority_score(page):
    """
    Higher score = Higher priority for optimization.
    """
    impression_factor = min(100, page.impressions / 100)
    ctr_gap = max(0, 0.05 - page.ctr) * 1000  # Gap from 5% benchmark
    position_factor = max(0, 30 - page.position) * 2

    return impression_factor + ctr_gap + position_factor
```

## Reporting Templates

### Weekly Report Sections

1. **Traffic Summary**
   - Total clicks, impressions
   - Week-over-week change
   - Top performing pages

2. **Keyword Performance**
   - Top 10 keywords by impressions
   - New keywords discovered
   - Declining keywords

3. **Opportunities**
   - Low CTR pages
   - Quick win candidates
   - Content gaps

4. **Technical Health**
   - Sitemap status
   - Crawl errors
   - Index coverage

5. **Action Items**
   - Prioritized list
   - Effort vs impact assessment

### Monthly Report Additions

- Trend analysis (4-week)
- Competitive benchmarking
- Content calendar recommendations
- Backlink acquisition priorities
