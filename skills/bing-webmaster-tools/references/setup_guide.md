# Bing Webmaster Tools Setup Guide

Complete guide to setting up Bing Webmaster Tools API access.

## Prerequisites

1. Microsoft account
2. Website ownership/access
3. Site verified in Bing Webmaster Tools

## Step 1: Create Bing Webmaster Account

1. Go to [Bing Webmaster Tools](https://www.bing.com/webmasters)
2. Sign in with your Microsoft account
3. If new, complete the initial setup

## Step 2: Add and Verify Your Site

### Option A: Import from Google Search Console (Recommended)
1. Click "Import" in Bing Webmaster Tools
2. Sign in to Google account
3. Select sites to import
4. Sites are automatically verified

### Option B: Manual Verification
1. Click "Add a Site"
2. Enter your site URL
3. Choose verification method:
   - **XML file** - Upload verification file to root
   - **Meta tag** - Add meta tag to homepage
   - **CNAME record** - Add DNS record
   - **Auto verification** - If Google Analytics is connected

## Step 3: Get API Key

1. In Bing Webmaster Tools, click **Settings** (gear icon)
2. Click **API Access** in the left menu
3. Click **Generate API Key**
4. Copy and save the API key securely

**Important:** The API key is shown only once. Store it safely!

## Step 4: Configure Environment

### Option A: Environment Variable (Recommended)
```bash
# Add to your shell profile (~/.zshrc, ~/.bashrc)
export BING_WEBMASTER_API_KEY="your_api_key_here"

# Optional: default site
export BING_SITE_URL="https://yoursite.com"
```

### Option B: .env File
Create `.env` in the skill directory:
```bash
BING_WEBMASTER_API_KEY=your_api_key_here
BING_SITE_URL=https://yoursite.com
```

### Option C: Pass as Argument
```bash
uv run python scripts/auth.py test --api-key your_api_key_here
```

## Step 5: Install Dependencies

```bash
# Using uv (recommended)
cd /path/to/bing-webmaster-tools/scripts
uv pip install -r requirements.txt

# Or using pip
pip install bing-webmaster-tools python-dotenv pandas
```

## Step 6: Test Connection

```bash
# Test authentication
uv run python scripts/auth.py test

# Expected output:
# ✅ Connection successful! Found N site(s):
#   - https://yoursite.com
```

## Troubleshooting

### "Invalid API key"
- Verify key is correct (no extra spaces)
- Generate a new key if expired
- Check key is properly exported as environment variable

### "Site not verified"
- Verify site in Bing Webmaster Tools dashboard
- Ensure exact URL match (https vs http, with/without www)
- Allow time for verification to propagate (up to 24 hours)

### "Rate limit exceeded"
- API has 10 calls/second default limit
- The `bing-webmaster-tools` package handles throttling automatically
- If using raw API, implement exponential backoff

### "No data available"
- Data has 2-3 day delay (not real-time)
- Query older date ranges
- Ensure site has traffic on Bing

### "Permission denied"
- Verify account has access to the site
- Check if site was removed/unverified
- Regenerate API key

## API Key Security

**DO NOT:**
- Commit API key to version control
- Share API key publicly
- Embed API key in client-side code

**DO:**
- Use environment variables
- Store in `.env` file (gitignored)
- Rotate keys periodically

## Multiple Sites

The API key provides access to all sites in your Bing Webmaster account.

List available sites:
```bash
uv run python scripts/auth.py sites
```

Query specific site:
```bash
uv run python scripts/search_analytics.py --site "https://site1.com"
uv run python scripts/search_analytics.py --site "https://site2.com"
```

## Next Steps

After setup:
1. Run `comprehensive_report.py` for full site overview
2. Check `sitemaps.py` to verify sitemap status
3. Use `url_submission.py` to submit new content

## Additional Resources

- [Bing Webmaster Tools Dashboard](https://www.bing.com/webmasters)
- [Bing Webmaster API Documentation](https://docs.microsoft.com/en-us/bingwebmaster/)
- [bing-webmaster-tools Python Package](https://pypi.org/project/bing-webmaster-tools/)
