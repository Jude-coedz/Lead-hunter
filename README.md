# LeadHunter

An AI-powered outbound research agent that takes a company URL, scrapes and analyzes the business, identifies decision-makers, scores lead relevance, and generates personalized outreach — all in one command.

Built as a portfolio piece demonstrating AI GTM Engineering: multi-service orchestration, Claude API structured outputs, web scraping, lead scoring, and automated outreach generation.

## Architecture

```
Input: company URL + your product description
  ┌─────────────────────────────────────────────┐
  │  1. SCRAPER                                 │
  │     Fetches company website, extracts:      │
  │     - Product/service description           │
  │     - Team page / About page                │
  │     - Recent blog posts / news              │
  │     - Tech stack signals                    │
  └──────────────┬──────────────────────────────┘
                 │
  ┌──────────────▼──────────────────────────────┐
  │  2. RESEARCHER (Claude API)                 │
  │     Analyzes scraped data to identify:      │
  │     - What the company does                 │
  │     - Their likely pain points              │
  │     - How your product solves them          │
  │     - Company stage / size signals          │
  └──────────────┬──────────────────────────────┘
                 │
  ┌──────────────▼──────────────────────────────┐
  │  3. PROSPECTOR                              │
  │     Identifies the right person to contact: │
  │     - Decision-maker title matching         │
  │     - Department identification             │
  │     - Seniority level detection             │
  └──────────────┬──────────────────────────────┘
                 │
  ┌──────────────▼──────────────────────────────┐
  │  4. SCORER                                  │
  │     Rates lead quality (1-10):              │
  │     - Pain-product fit score                │
  │     - Company stage fit                     │
  │     - Budget likelihood                     │
  │     - Timing signals                        │
  └──────────────┬──────────────────────────────┘
                 │
  ┌──────────────▼──────────────────────────────┐
  │  5. WRITER (Claude API)                     │
  │     Generates personalized outreach:        │
  │     - LinkedIn DM variant (short)           │
  │     - Email variant (detailed)              │
  │     - Follow-up sequence (3 touches)        │
  └─────────────────────────────────────────────┘

Output: JSON with full lead profile, scores, and outreach drafts
```

## Tech Stack

- **Python 3.11+** — Core language
- **FastAPI** — REST API server
- **Claude API (Sonnet)** — Research analysis + outreach generation
- **httpx + BeautifulSoup4** — Web scraping
- **Pydantic** — Data models and validation
- **Rich** — CLI terminal output
- **Railway / Render** — Deployment

## Quick Start

```bash
# Clone and setup
git clone https://github.com/YOUR_USERNAME/leadhunter.git
cd leadhunter
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Configure
cp .env.example .env
# Add your ANTHROPIC_API_KEY to .env

# Run CLI
python main.py research "https://example.com" --product "Your product description"

# Run API server
python api.py
# Then POST to http://localhost:8000/research
```

## Example Output

```json
{
  "company": {
    "name": "Acme Corp",
    "description": "B2B payments platform for SMEs",
    "stage": "Series B",
    "team_size": "50-100",
    "tech_signals": ["React", "Node.js", "AWS"]
  },
  "lead_score": {
    "overall": 8,
    "pain_fit": 9,
    "budget_likelihood": 7,
    "timing": 8,
    "reasoning": "Active hiring for GTM roles suggests scaling revenue ops..."
  },
  "decision_maker": {
    "likely_title": "Head of Growth",
    "department": "Revenue Operations",
    "seniority": "Director+"
  },
  "outreach": {
    "linkedin_dm": "...",
    "email": "...",
    "follow_up_sequence": ["...", "...", "..."]
  }
}
```

## Project Structure

```
leadhunter/
├── main.py              # CLI entry point
├── api.py               # FastAPI server
├── .env.example
├── .gitignore
├── requirements.txt
├── README.md
├── leadhunter/
│   ├── __init__.py
│   ├── models.py        # Pydantic data models
│   ├── scraper.py       # Website scraping
│   ├── researcher.py    # Claude-powered analysis
│   ├── prospector.py    # Decision-maker identification
│   ├── scorer.py        # Lead scoring
│   ├── writer.py        # Outreach generation
│   ├── cache.py         # File-based caching
│   └── config.py        # Settings and constants
├── output/              # Generated reports
└── tests/
    ├── test_scraper.py
    ├── test_researcher.py
    └── test_models.py
```

## Built by

[Your Name] — AI GTM Engineer building automated revenue systems.

## License

MIT
