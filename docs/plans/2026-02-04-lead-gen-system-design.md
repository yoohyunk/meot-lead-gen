# MEOT Labs Lead Generation System - Design Document

## Overview

Automated lead generation system for MEOT Labs software agency. Sources businesses from Yelp, scores them based on website quality, and prepares personalized outreach via multiple channels.

## Architecture

```
┌─────────────────────────────────────────────────────────────────────┐
│                        Google Cloud Project                         │
│              (Gmail API, Sheets API, Gemini API)                   │
└─────────────────────────────────────────────────────────────────────┘
                                    │
        ┌───────────────────────────┼───────────────────────────┐
        ▼                           ▼                           ▼
   ┌─────────┐               ┌─────────┐                ┌─────────────┐
   │ Sourcer │──────────────▶│ Scorer  │───────────────▶│  Converter  │
   │ (Python)│               │ (Python)│                │   (Python)  │
   └─────────┘               └─────────┘                └─────────────┘
        │                         │                           │
        ▼                         ▼                           ▼
   ┌─────────────────────────────────────────────────────────────────┐
   │                     Postgres (Docker)                           │
   │   businesses | outreach | run_logs                              │
   └─────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
                    ┌──────────────────────────────┐
                    │  Google Sheets (tracking)    │
                    │  Gmail Drafts (outreach)     │
                    └──────────────────────────────┘
```

## Tech Stack

- **Language:** Python
- **Database:** Postgres in Docker
- **APIs:**
  - Yelp Fusion API (free tier - 5000 calls/day)
  - Google Gmail API (drafts)
  - Google Sheets API (tracking)
  - Google Gemini API (free tier - website analysis)

## Component 1: Sourcer

### Purpose
Collect businesses from Yelp API and store raw data in Postgres.

### Inputs
- Location (city/address or bounding box)
- Category (e.g., "beautysalons", "gyms", "restaurants")
- Radius (optional)

### Yelp Fusion API Flow
1. Business Search endpoint with location + categories
2. Paginate through results (50 per request, up to 1000 total)
3. Business Details endpoint for each: website, phone, address, rating, review count, reviews, photos

### Overlap Prevention
- `run_logs` table tracks: location, category, timestamp
- Skip if same location + category searched within N days (configurable)

### Limits
- 300 businesses per run (configurable)
- 5000 API calls/day free tier

### Cost
$0 (Yelp free tier)

## Component 2: Scorer

### Purpose
Analyze each business and assign a score based on website quality and functionality gaps.

### Scoring Layers

**Layer 1 - No Website (Automatic High Score)**
```
website IS NULL or website = '' → score = 100, tag = "no_website"
```

**Layer 2 - Website Exists (Deeper Analysis)**

| Check | Method | Points |
|-------|--------|--------|
| No HTTPS | Automated (requests) | +15 |
| Not mobile-friendly | Automated (viewport meta) | +15 |
| Slow load time (>3s) | Automated (timing) | +10 |
| No contact form | Automated (HTML parsing) | +20 |
| No email capture | Automated (HTML parsing) | +20 |
| Outdated design/UX | Gemini Vision (screenshot) | +20 |

### Score Thresholds
- 0-29: No score (skip)
- 30-59: Low priority MQL
- 60-79: Medium priority MQL
- 80-100: High priority MQL

### Gemini Vision Prompt
> "Rate this website screenshot from 1-10 on modern design. List specific issues: outdated layout, poor typography, bad colors, low-quality images. Be harsh - we're looking for sites that need help."

### Output
Updates `businesses` table with `score`, `score_breakdown`, and promotes status to `mql` if threshold met.

## Component 3: Converter

### Purpose
Discover contact information, generate personalized outreach, and sync tracking to Google Sheets.

### Contact Discovery (Priority Order)
1. **Email from website** - Scrape mailto: links, contact pages, footer
2. **Instagram** - Scrape IG handle from website or Yelp
3. **Facebook** - Often linked on website
4. **Contact form** - Flag if form exists but no direct contact
5. **Phone** - Last resort, flag for manual call

### Contact Method Assignment
```
Lead has email?        → contact_method = 'email'
Lead has IG only?      → contact_method = 'instagram'
Lead has FB only?      → contact_method = 'facebook'
Contact form only?     → contact_method = 'contact_form'
Phone only?            → contact_method = 'phone'
Nothing?               → contact_method = 'none' (skip)
```

### Email Draft Generation
1. Query MQLs ordered by score (highest first)
2. Build service recommendation based on score_breakdown
3. Generate personalized email using template + Gemini
4. Create draft in Gmail via API
5. Update status to `sql`

### Email Template
```
Subject: Quick question about {business_name}'s online presence

Hi {business_name} team,

I noticed {specific_issue_from_score} and wanted to reach out...

Based on what I saw, here's what I can offer:
- {service_1}: ${price_1}
- {service_2}: ${price_2}

{personalized_closer_based_on_reviews_or_category}
```

### Service Packages
- Landing page: $500
- Email collection: $500
- Contact form: $300
- Full redesign: $1500+
- Server costs: $30/month

### Google Sheets Sync
Columns: `Name | Website | Score | Status | Contact Method | Services Recommended | Email Sent Date | Response | Notes`

## Database Schema

```sql
-- Raw business data from Yelp
businesses (
  id SERIAL PRIMARY KEY,
  yelp_id VARCHAR UNIQUE,
  name VARCHAR,
  address VARCHAR,
  city VARCHAR,
  lat DECIMAL,
  lng DECIMAL,
  website VARCHAR,
  phone VARCHAR,
  rating DECIMAL,
  review_count INT,
  reviews JSONB,
  photos JSONB,
  categories JSONB,
  sourced_at TIMESTAMP,

  -- Scoring
  score INT,
  score_breakdown JSONB,

  -- Contact discovery
  email VARCHAR,
  instagram VARCHAR,
  facebook VARCHAR,
  has_contact_form BOOLEAN,
  contact_method VARCHAR,

  -- Pipeline status
  status VARCHAR DEFAULT 'non_lead',
  status_updated_at TIMESTAMP
)

-- Track sourcing runs to prevent overlap
run_logs (
  id SERIAL PRIMARY KEY,
  bounding_box JSONB,
  category VARCHAR,
  businesses_found INT,
  ran_at TIMESTAMP
)

-- Track outreach history
outreach (
  id SERIAL PRIMARY KEY,
  business_id INT REFERENCES businesses(id),
  channel VARCHAR,
  message_content TEXT,
  sent_at TIMESTAMP,
  response VARCHAR,
  notes TEXT
)
```

## Pipeline Statuses

```
non_lead → mql → sql → customer/rejected/inactive
```

- **non_lead**: Raw from Yelp, not yet scored
- **mql** (Marketing Qualified Lead): Score >= 30
- **sql** (Sales Qualified Lead): You decided to reach out
- **customer**: Converted
- **rejected**: Said no
- **inactive**: No response after follow-ups

## Scheduling (Hybrid Approach)

**Automated daily (via Docker Compose scheduler):**
- Sourcer runs at 6:00 AM - pulls new businesses from configured locations
- Scorer runs at 7:00 AM - scores all unscored businesses

**Manual (you run when ready to do outreach):**
- Converter - creates Gmail drafts and syncs to Sheets

**Why hybrid:**
- Sourcing and scoring can run unattended - no review needed
- Converter creates drafts you need to review - running automatically would create stale backlogs
- You control when to generate outreach based on your capacity

**Configuration:**
- `config.yaml` defines target locations and categories for automated sourcer runs
- Scheduler rotates through locations to avoid hitting the same area repeatedly

```yaml
# Example config.yaml
schedule:
  sourcer:
    time: "06:00"
    locations:
      - location: "Toronto, ON"
        categories: ["beautysalons", "gyms", "spas"]
        radius: "5km"
      - location: "Mississauga, ON"
        categories: ["beautysalons", "restaurants"]
        radius: "5km"
    overlap_days: 30  # Don't re-search same location+category within 30 days
  scorer:
    time: "07:00"
```

## User Workflow

### Manual Commands
```bash
# Source new businesses (or let scheduler handle it)
python sourcer.py --location "Toronto, ON" --category "beautysalons" --radius 5km

# Score all unscored businesses (or let scheduler handle it)
python scorer.py

# Generate outreach for top leads (always manual)
python converter.py --limit 20
```

### Daily Review Process
1. Open Google Sheet → see prioritized lead list
2. Open Gmail Drafts → review/edit personalized emails, send when ready
3. For Instagram leads → manually DM using suggested message from Sheet
4. Update Sheet with responses as they come in

## Cost Summary

| Service | Cost |
|---------|------|
| Yelp Fusion API | $0 (free tier) |
| Google Gemini API | $0 (free tier) |
| Gmail API | $0 |
| Google Sheets API | $0 |
| Postgres (Docker) | $0 (local) |
| **Total** | **$0/month** |

## Future Enhancements (Not in Scope)
- Instagram DM automation
- Follow-up email sequences
- A/B testing email templates
- Lead enrichment with additional data sources
- Web dashboard instead of Google Sheets
