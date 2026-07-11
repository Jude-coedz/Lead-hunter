# LeadHunter — Build Guide

Everything you need to go from this scaffold to a deployed, demo-ready project.

---

## Phase 1: Setup (15 min)

1. Create a new GitHub repo called `leadhunter`
2. Copy all files from this scaffold into it
3. Run the setup:

```bash
cd leadhunter
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

4. Create your `.env` file:
```bash
cp .env.example .env
# Add your ANTHROPIC_API_KEY
```

5. Verify everything imports:
```bash
python -c "from leadhunter.models import LeadReport; print('Models OK')"
python -c "from leadhunter.scraper import scrape_company; print('Scraper OK')"
python -c "from leadhunter.config import ANTHROPIC_API_KEY; print('Config OK')"
```

---

## Phase 2: Test the Scraper (20 min)

Run a quick scraper test on a real site:

```python
# test_scrape_quick.py
import asyncio
from leadhunter.scraper import scrape_company

async def test():
    result = await scrape_company("https://paddle.com")
    print(f"Pages scraped: {len(result.pages)}")
    for page in result.pages:
        print(f"  [{page.page_type}] {page.title} ({len(page.content)} chars)")
    print(f"\nCombined text length: {len(result.combined_text)}")

asyncio.run(test())
```

If a site blocks you (403/cloudflare), that's expected. The scraper handles this gracefully and returns an error page instead of crashing. Move to a different test URL.

Good test URLs: paddle.com, posthog.com, cal.com, linear.app, resend.com

---

## Phase 3: Test the Full Pipeline (30 min)

Run it end-to-end:

```bash
python main.py "https://paddle.com" "I build AI-powered revenue automation systems — outbound pipelines, lead enrichment, CRM integrations"
```

You should see:
- Spinner: "Scraping website..."
- Spinner: "Analyzing with Claude..."
- Spinner: "Finding decision maker..."
- Spinner: "Scoring lead..."
- Spinner: "Writing outreach..."
- Full report printed to terminal
- JSON saved to `output/` directory

If Claude returns parse errors, check that your ANTHROPIC_API_KEY is valid and you have API credits.

---

## Phase 4: Test the API (15 min)

Start the server:
```bash
python api.py
```

Test with curl:
```bash
curl -X POST http://localhost:8000/research \
  -H "Content-Type: application/json" \
  -d '{
    "company_url": "https://linear.app",
    "product_description": "I build AI-powered revenue automation systems",
    "target_department": "gtm"
  }'
```

Or visit http://localhost:8000/docs for the interactive Swagger UI.

---

## Phase 5: Run Tests (10 min)

```bash
pip install pytest
pytest tests/ -v
```

All model tests should pass. Add more tests as you iterate.

---

## Phase 6: Deploy to Railway (30 min)

1. Create a Railway account (railway.app)
2. Connect your GitHub repo
3. Add environment variable: `ANTHROPIC_API_KEY`
4. Railway will detect the Python project automatically
5. Create a `Procfile`:
```
web: uvicorn api:app --host 0.0.0.0 --port $PORT
```
6. Deploy. Your API is now live at `https://your-app.railway.app`

Alternative: Render (render.com) works the same way.

---

## Phase 7: Record the Loom Demo (20 min)

This is the thing that gets you hired. A 3-minute Loom video showing:

1. **0:00-0:30** — "I built LeadHunter, an AI outbound research agent. You give it a company URL, it scrapes the site, analyzes the business with Claude, identifies the decision maker, scores the lead, and generates personalized outreach."

2. **0:30-1:30** — Run the CLI live on a real company. Show the terminal output. Point out the scoring, the pain points identified, the outreach generated.

3. **1:30-2:30** — Show the API. Hit the Swagger endpoint. Show the JSON response. "This is production-ready — any CRM or outbound tool can consume this API."

4. **2:30-3:00** — "I used LeadHunter to research YOUR company before reaching out. Here's what it found." (This is the meta-play — you literally used the tool to craft the DM you're sending them.)

---

## Phase 8: The LinkedIn DM Formula

Once LeadHunter is deployed and the Loom is recorded, this is your outreach template:

```
I built an AI agent that researches companies and generates 
personalized outreach — I used it to research [THEIR COMPANY] 
before messaging you.

[1 specific insight about their company from LeadHunter output]

Looking for my next AI GTM Engineer role. Here's the tool 
in action: [Loom link]

Repo: [GitHub link]
```

Target 10 people per week. Track responses in a spreadsheet.

---

## What This Project Proves to Employers

1. You can build multi-service AI orchestration (scraper + Claude API + scoring engine + outreach generator)
2. You handle production concerns (caching, error handling, rate limiting, structured outputs)
3. You ship both a CLI and REST API — you think about how systems are consumed
4. You write clean, documented, tested Python
5. You understand the GTM automation workflow these companies hire for
6. You used the tool to do the actual job — that's the meta-proof
