"""Tests for data models — validates structure and constraints."""

import pytest
from leadhunter.models import (
    ResearchRequest,
    ScrapedPage,
    ScrapedCompany,
    CompanyProfile,
    DecisionMaker,
    LeadScore,
    OutreachDrafts,
    LeadReport,
    CompanyStage,
    TeamSize,
    Seniority,
)


def test_research_request_requires_url_and_product():
    req = ResearchRequest(
        company_url="https://example.com",
        product_description="AI automation tools"
    )
    assert req.company_url == "https://example.com"
    assert req.target_department == "gtm"  # default


def test_scraped_company_combined_text_truncates():
    pages = [
        ScrapedPage(url="https://ex.com", content="x" * 5000, page_type="homepage"),
        ScrapedPage(url="https://ex.com/about", content="y" * 5000, page_type="about"),
    ]
    sc = ScrapedCompany(url="https://ex.com", pages=pages)
    assert len(sc.combined_text) <= 8000


def test_lead_score_validates_range():
    score = LeadScore(overall=8, pain_fit=9, budget_likelihood=7, timing=8, stage_fit=7)
    assert 0 <= score.overall <= 10

    with pytest.raises(Exception):
        LeadScore(overall=11)  # should fail validation


def test_lead_report_summary_line():
    report = LeadReport(
        request=ResearchRequest(company_url="https://ex.com", product_description="test"),
        company=CompanyProfile(name="TestCo", stage=CompanyStage.SERIES_A),
        decision_maker=DecisionMaker(likely_title="CTO"),
        score=LeadScore(overall=7),
        outreach=OutreachDrafts(),
    )
    summary = report.summary_line()
    assert "TestCo" in summary
    assert "7/10" in summary
    assert "CTO" in summary


def test_company_stage_enum_values():
    assert CompanyStage.SEED.value == "seed"
    assert CompanyStage.SERIES_B.value == "series-b"


def test_seniority_enum_values():
    assert Seniority.C_LEVEL.value == "c-level"
    assert Seniority.VP.value == "vp"
