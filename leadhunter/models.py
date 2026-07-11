"""Data models for LeadHunter. Every module uses these."""

from pydantic import BaseModel, Field, HttpUrl
from typing import Optional
from datetime import datetime
from enum import Enum


class CompanyStage(str, Enum):
    PRE_SEED = "pre-seed"
    SEED = "seed"
    SERIES_A = "series-a"
    SERIES_B = "series-b"
    SERIES_C_PLUS = "series-c+"
    GROWTH = "growth"
    PUBLIC = "public"
    UNKNOWN = "unknown"


class TeamSize(str, Enum):
    TINY = "1-10"
    SMALL = "11-50"
    MEDIUM = "51-200"
    LARGE = "201-1000"
    ENTERPRISE = "1000+"
    UNKNOWN = "unknown"


class Seniority(str, Enum):
    C_LEVEL = "c-level"
    VP = "vp"
    DIRECTOR = "director"
    HEAD = "head"
    MANAGER = "manager"
    IC = "individual-contributor"
    UNKNOWN = "unknown"


# --- Input models ---

class ResearchRequest(BaseModel):
    """What the user provides to start a research run."""
    company_url: str = Field(..., description="The target company's website URL")
    product_description: str = Field(
        ...,
        description="Description of YOUR product/service — what you're selling"
    )
    target_department: str = Field(
        default="gtm",
        description="Which department to target: gtm, product, engineering, founder"
    )


# --- Scraper output ---

class ScrapedPage(BaseModel):
    """A single scraped page from the company's website."""
    url: str
    title: str = ""
    content: str = ""
    page_type: str = "unknown"  # homepage, about, team, blog, pricing, careers


class ScrapedCompany(BaseModel):
    """Everything we scraped from the company's website."""
    url: str
    pages: list[ScrapedPage] = []
    raw_text: str = ""  # combined text from all pages, truncated for Claude
    scraped_at: datetime = Field(default_factory=datetime.now)

    @property
    def combined_text(self) -> str:
        """All page content joined, truncated to ~8000 chars for the API."""
        full = "\n\n---\n\n".join(
            f"[{p.page_type.upper()}] {p.title}\n{p.content}"
            for p in self.pages
            if p.content.strip()
        )
        return full[:8000] if len(full) > 8000 else full


# --- Researcher output ---

class CompanyProfile(BaseModel):
    """Claude's analysis of the company."""
    name: str = ""
    description: str = ""
    industry: str = ""
    stage: CompanyStage = CompanyStage.UNKNOWN
    team_size: TeamSize = TeamSize.UNKNOWN
    product_summary: str = ""
    pain_points: list[str] = []
    tech_signals: list[str] = []
    recent_activity: list[str] = []  # hiring, fundraising, product launches


# --- Prospector output ---

class DecisionMaker(BaseModel):
    """The person we think should receive the outreach."""
    likely_title: str = ""
    department: str = ""
    seniority: Seniority = Seniority.UNKNOWN
    reasoning: str = ""  # why this title is the right target


# --- Scorer output ---

class LeadScore(BaseModel):
    """Quantified assessment of lead quality."""
    overall: int = Field(default=0, ge=0, le=10)
    pain_fit: int = Field(default=0, ge=0, le=10)
    budget_likelihood: int = Field(default=0, ge=0, le=10)
    timing: int = Field(default=0, ge=0, le=10)
    stage_fit: int = Field(default=0, ge=0, le=10)
    reasoning: str = ""


# --- Writer output ---

class OutreachDrafts(BaseModel):
    """Generated outreach messages."""
    linkedin_dm: str = ""
    email_subject: str = ""
    email_body: str = ""
    follow_up_1: str = ""  # 3 days later
    follow_up_2: str = ""  # 7 days later
    follow_up_3: str = ""  # 14 days later


# --- Final combined output ---

class LeadReport(BaseModel):
    """The complete research output for one company."""
    request: ResearchRequest
    company: CompanyProfile
    decision_maker: DecisionMaker
    score: LeadScore
    outreach: OutreachDrafts
    researched_at: datetime = Field(default_factory=datetime.now)

    def summary_line(self) -> str:
        """One-line summary for CLI output."""
        return (
            f"{self.company.name} | "
            f"Score: {self.score.overall}/10 | "
            f"Target: {self.decision_maker.likely_title} | "
            f"Stage: {self.company.stage.value}"
        )
