# MEOT Lead Gen

Automated lead generation system for MEOT Labs. Sources local businesses from Yelp, scores them based on website quality, and generates personalized outreach via Gmail drafts and Google Sheets tracking.

## Pipeline

```
Sourcer → Scorer → Converter
  ↓         ↓         ↓
 Yelp    Website    Gmail Drafts
 API     Analysis   + Sheets
```

**Sourcer** - Fetches businesses from Yelp Fusion API based on categories and location
**Scorer** - Analyzes websites for issues (no HTTPS, missing contact form, etc.) and assigns scores
**Converter** - Generates personalized email drafts and adds leads to tracking sheet

## Setup

### 1. Prerequisites

- Docker and Docker Compose
- Python 3.9+
- Google Cloud project with Gmail and Sheets APIs enabled
- Yelp Fusion API key
- Gemini API key (for design analysis)

### 2. Environment

Copy the example environment file:

```bash
cp .env.example .env
```

Fill in your API keys:

```
POSTGRES_PASSWORD=your_db_password
YELP_API_KEY=your_yelp_api_key
GEMINI_API_KEY=your_gemini_api_key
GOOGLE_SHEETS_ID=your_spreadsheet_id
```

### 3. Google OAuth Setup

1. Create OAuth 2.0 credentials in Google Cloud Console
2. Download as `credentials/client_secret.json`
3. Run any script to trigger the OAuth flow:

```bash
python -m src.converter --limit 0
```

This opens a browser for authentication. Token is saved to `credentials/token.json`.

### 4. Configuration

Edit `config.yaml` to customize:

- Target categories (beauty salons, spas, etc.)
- Location and search radius
- Scoring thresholds
- Service offerings and prices

### 5. Start Services

```bash
docker compose up -d
```

This starts:
- PostgreSQL database
- Scheduler (runs sourcer at 6 AM, scorer at 7 AM daily)

## Usage

### Manual Runs

```bash
# Source new businesses from Yelp
python -m src.sourcer --limit 50

# Score businesses (analyze websites)
python -m src.scorer --limit 20

# Generate drafts for top leads (run when ready for outreach)
python -m src.converter --limit 10
```

### Automated Scheduling

The Docker scheduler runs automatically:
- **Sourcer**: Daily at 6:00 AM
- **Scorer**: Daily at 7:00 AM

Converter is manual since you want to review drafts before sending.

## Pipeline Statuses

| Status | Description |
|--------|-------------|
| `non_lead` | New business, not yet scored |
| `mql` | Scored and meets threshold (Marketing Qualified Lead) |
| `sql` | Outreach prepared (Sales Qualified Lead) |
| `customer` | Converted to paying customer |
| `rejected` | Not a fit |
| `inactive` | Went quiet after initial contact |

## Testing

```bash
# Run all tests
pytest

# Run specific test file
pytest tests/test_scorer.py -v

# Run integration tests
pytest tests/test_integration.py -v
```

## Project Structure

```
├── src/
│   ├── db.py              # Database connection
│   ├── models.py          # CRUD operations
│   ├── config.py          # Configuration loader
│   ├── yelp_client.py     # Yelp Fusion API client
│   ├── sourcer.py         # Business sourcing script
│   ├── analyzer.py        # Website analysis
│   ├── screenshot.py      # Screenshot capture
│   ├── gemini_client.py   # Gemini Vision API
│   ├── scorer.py          # Business scoring script
│   ├── google_auth.py     # Google OAuth
│   ├── gmail_client.py    # Gmail draft creator
│   ├── sheets_client.py   # Google Sheets client
│   ├── email_generator.py # Email template generator
│   └── converter.py       # MQL to outreach converter
├── scheduler/
│   ├── Dockerfile         # Scheduler container
│   ├── crontab            # Cron schedule
│   └── entrypoint.sh      # Container entrypoint
├── tests/                 # Test files
├── credentials/           # OAuth tokens (gitignored)
├── config.yaml            # Configuration
├── docker-compose.yml     # Docker services
└── requirements.txt       # Python dependencies
```
