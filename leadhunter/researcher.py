"""Researcher. Uses Claude to analyze scraped company data."""

import json
import anthropic
from .models import ScrapedCompany, CompanyProfile
from .config import ANTHROPIC_API_KEY, CLAUDE_MODEL, MAX_TOKENS


RESEARCH_PROMPT = """You are a B2B sales research analyst. Analyze the following website content scraped from a company and extract a structured company profile.

SCRAPED WEBSITE CONTENT:
---
{scraped_content}
---

Based on this content, produce a JSON object with these fields:
- "name": company name (string)
- "description": what the company does in 1-2 sentences (string)
- "industry": primary industry (string)
- "stage": one of ["pre-seed", "seed", "series-a", "series-b", "series-c+", "growth", "public", "unknown"]
- "team_size": one of ["1-10", "11-50", "51-200", "201-1000", "1000+", "unknown"]
- "product_summary": what their product/service does and who it serves, 2-3 sentences (string)
- "pain_points": list of 3-5 likely business pain points based on their product and stage (list of strings)
- "tech_signals": any technologies, frameworks, or tools mentioned on the site (list of strings)
- "recent_activity": any signals of growth, hiring, fundraising, product launches (list of strings)

Infer stage and team size from context clues: pricing page complexity, team page size, blog frequency, job openings, language about "scaling" vs "launching", presence of enterprise features, etc.

For pain points, think about what challenges a company at this stage in this industry typically faces — especially around go-to-market, revenue operations, and automation.

Respond with ONLY the JSON object, no markdown formatting, no explanation."""


async def research_company(scraped: ScrapedCompany) -> CompanyProfile:
    """Send scraped content to Claude for analysis. Returns a CompanyProfile."""

    if not scraped.pages or all(p.page_type == "error" for p in scraped.pages):
        return CompanyProfile(
            name="[SCRAPE FAILED]",
            description="Could not scrape this website. The site may block automated access.",
            pain_points=["Unable to analyze — scraping failed"],
        )

    client = anthropic.AsyncAnthropic(api_key=ANTHROPIC_API_KEY)

    prompt = RESEARCH_PROMPT.format(scraped_content=scraped.combined_text)

    try:
        response = await client.messages.create(
            model=CLAUDE_MODEL,
            max_tokens=MAX_TOKENS,
            messages=[{"role": "user", "content": prompt}],
        )

        raw = response.content[0].text.strip()

        # Strip markdown fences if Claude adds them despite instructions
        if raw.startswith("```"):
            raw = raw.split("\n", 1)[1]  # remove first line
        if raw.endswith("```"):
            raw = raw.rsplit("\n", 1)[0]  # remove last line
        raw = raw.strip()

        data = json.loads(raw)
        return CompanyProfile(**data)

    except (json.JSONDecodeError, KeyError, IndexError) as e:
        return CompanyProfile(
            name="[PARSE ERROR]",
            description=f"Claude returned unparseable response: {e}",
        )
    except anthropic.APIError as e:
        return CompanyProfile(
            name="[API ERROR]",
            description=f"Claude API error: {e}",
        )
