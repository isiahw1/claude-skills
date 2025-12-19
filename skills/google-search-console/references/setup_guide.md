# Google Search Console API Setup Guide

Step-by-step instructions to set up API access for Search Console.

## Overview

Two authentication methods are available:

| Method | Best For | Requires Browser | Automation Ready |
|--------|----------|------------------|------------------|
| **OAuth 2.0** | Interactive scripts, personal use | Yes (first time) | After initial auth |
| **Service Account** | Automated systems, servers | No | Yes |

---

## Method 1: OAuth 2.0 (Interactive)

Best for personal use and testing. Requires browser for initial authorization.

### Step 1: Create Google Cloud Project

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Click **Select a Project** → **New Project**
3. Enter project name (e.g., "Search Console API")
4. Click **Create**

### Step 2: Enable Search Console API

1. Go to **APIs & Services** → **Library**
2. Search for "Google Search Console API"
3. Click on it and click **Enable**

### Step 3: Configure OAuth Consent Screen

1. Go to **APIs & Services** → **OAuth consent screen**
2. Choose **External** (or Internal if using Google Workspace)
3. Fill in required fields:
   - **App name**: Your app name
   - **User support email**: Your email
   - **Developer contact**: Your email
4. Click **Save and Continue**
5. Skip Scopes (click **Save and Continue**)
6. Add yourself as a test user
7. Click **Save and Continue**

### Step 4: Create OAuth Credentials

1. Go to **APIs & Services** → **Credentials**
2. Click **+ Create Credentials** → **OAuth client ID**
3. Application type: **Desktop app**
4. Name: "Search Console Client"
5. Click **Create**
6. Click **Download JSON**
7. Save as `client_secrets.json`

### Step 5: Authenticate

```python
import searchconsole

# First run: Opens browser for authorization
account = searchconsole.authenticate(
    client_config='client_secrets.json',
    serialize='credentials.json'  # Saves tokens for reuse
)

# Subsequent runs: Uses saved credentials
account = searchconsole.authenticate(
    client_config='client_secrets.json',
    credentials='credentials.json'
)
```

Or using the script:

```bash
uv run --with google-api-python-client,google-auth-oauthlib \
    python scripts/auth.py oauth \
    --client-secrets client_secrets.json \
    --credentials credentials.json
```

---

## Method 2: Service Account (Automated)

Best for servers, cron jobs, and automation. No browser required.

### Step 1: Create Service Account

1. Go to **APIs & Services** → **Credentials**
2. Click **+ Create Credentials** → **Service account**
3. Enter:
   - **Service account name**: "search-console-api"
   - **Service account ID**: Auto-generated
4. Click **Create and Continue**
5. Skip roles (click **Continue**)
6. Click **Done**

### Step 2: Create Service Account Key

1. Click on the newly created service account
2. Go to **Keys** tab
3. Click **Add Key** → **Create new key**
4. Select **JSON**
5. Click **Create**
6. Save the downloaded file as `service_account.json`

### Step 3: Grant Search Console Access

**Important**: The service account needs explicit access to your Search Console properties.

1. Copy the service account email from the JSON file (`client_email` field)
   - Format: `name@project-id.iam.gserviceaccount.com`

2. Go to [Google Search Console](https://search.google.com/search-console)

3. Select your property

4. Go to **Settings** → **Users and permissions**

5. Click **Add user**

6. Enter the service account email

7. Set permission to **Full** (required for read access)

8. Click **Add**

### Step 4: Authenticate

```python
from google.oauth2 import service_account
from googleapiclient.discovery import build

credentials = service_account.Credentials.from_service_account_file(
    'service_account.json',
    scopes=['https://www.googleapis.com/auth/webmasters.readonly']
)

service = build('webmasters', 'v3', credentials=credentials)
```

Or using the script:

```bash
uv run --with google-api-python-client,google-auth \
    python scripts/auth.py service-account \
    --key-file service_account.json
```

---

## Verify Setup

Test your configuration:

```bash
# OAuth
uv run python scripts/auth.py test --credentials credentials.json

# Service Account
uv run python scripts/auth.py test --key-file service_account.json
```

Expected output:
```
Connection successful! Found 3 site(s):

  - https://example.com/ (siteOwner)
  - https://blog.example.com/ (siteFullUser)
  - sc-domain:example.com (siteOwner)
```

---

## Property URL Formats

Search Console properties use different URL formats:

| Type | Format | Example |
|------|--------|---------|
| URL Prefix | Full URL with protocol and trailing slash | `https://www.example.com/` |
| Domain Property | `sc-domain:` prefix | `sc-domain:example.com` |

**Note**: Domain properties include all subdomains and protocols. URL prefix properties are exact matches.

---

## Security Best Practices

### Protect Credentials

```bash
# Add to .gitignore
echo "client_secrets.json" >> .gitignore
echo "service_account.json" >> .gitignore
echo "credentials.json" >> .gitignore
```

### Use Environment Variables

```python
import os
from google.oauth2 import service_account
import json

# Store as environment variable
credentials_json = os.environ.get('GOOGLE_SERVICE_ACCOUNT')
credentials_dict = json.loads(credentials_json)

credentials = service_account.Credentials.from_service_account_info(
    credentials_dict,
    scopes=['https://www.googleapis.com/auth/webmasters.readonly']
)
```

### Limit Scope

Always use read-only scope unless you need write access:

```python
# Read-only (recommended)
scopes = ['https://www.googleapis.com/auth/webmasters.readonly']

# Full access (only if needed for sitemap submission)
scopes = ['https://www.googleapis.com/auth/webmasters']
```

---

## Troubleshooting

### "You do not own this site"

**Cause**: Service account not added to Search Console property.

**Solution**:
1. Add service account email to Search Console users
2. Grant "Full" permission level
3. Wait a few minutes for propagation

### "Request had insufficient authentication scopes"

**Cause**: Using wrong scope.

**Solution**: Use `webmasters.readonly` or `webmasters` scope.

### "Access blocked: App not verified"

**Cause**: OAuth consent screen in testing mode.

**Solution**:
1. Add your email as a test user, or
2. Submit app for verification (production)

### "Quota exceeded"

**Cause**: Too many API requests.

**Solution**:
- Wait 15 minutes (short-term quota)
- Wait until next day (long-term quota)
- Reduce query complexity (avoid page + query dimensions)

### "Module not found"

**Solution**: Install dependencies:

```bash
uv pip install google-api-python-client google-auth google-auth-oauthlib pandas
```

---

## Quick Reference

### Files You'll Create

| File | Purpose | Add to .gitignore? |
|------|---------|-------------------|
| `client_secrets.json` | OAuth client credentials | Yes |
| `credentials.json` | Saved OAuth tokens | Yes |
| `service_account.json` | Service account key | Yes |

### Scopes

| Scope | Access |
|-------|--------|
| `webmasters.readonly` | Read data only |
| `webmasters` | Read and write (sitemap submission) |

### Required Permissions

| API Action | Minimum Permission |
|------------|-------------------|
| Query search analytics | Full |
| URL inspection | Full |
| List sitemaps | Full |
| Submit sitemaps | Full |
