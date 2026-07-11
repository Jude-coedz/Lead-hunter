"""LeadHunter API — FastAPI server for programmatic access."""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from leadhunter.models import ResearchRequest, LeadReport
from leadhunter.scraper import scrape_company
from leadhunter.researcher import research_company
from leadhunter.prospector import identify_decision_maker
from leadhunter.scorer import score_lead
from leadhunter.writer import generate_outreach
from leadhunter.cache import clear_cache

app = FastAPI(
    title="LeadHunter",
    description="AI-powered outbound research agent. Provide a company URL and your product description — get back a full lead report with scoring and personalized outreach.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class HealthResponse(BaseModel):
    status: str = "healthy"
    version: str = "1.0.0"


@app.get("/health", response_model=HealthResponse)
async def health():
    return HealthResponse()


@app.post("/research", response_model=LeadReport)
async def research(request: ResearchRequest):
    """
    Run the full research pipeline for a company.

    Provide:
    - company_url: the target company's website
    - product_description: what YOU do / what you're selling
    - target_department: which department to target (gtm, product, engineering, founder)

    Returns a complete LeadReport with company profile, lead score,
    decision maker, and personalized outreach drafts.
    """
    try:
        scraped = await scrape_company(request.company_url)
        profile = await research_company(scraped)
        decision_maker = await identify_decision_maker(profile, request.target_department)
        score = await score_lead(profile, request.product_description)
        outreach = await generate_outreach(profile, decision_maker, score, request.product_description)

        return LeadReport(
            request=request,
            company=profile,
            decision_maker=decision_maker,
            score=score,
            outreach=outreach,
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/cache")
async def delete_cache():
    """Clear the scraping cache."""
    count = clear_cache()
    return {"cleared": count}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
