"""Scorer. Rates lead quality based on company profile and your product fit."""

import json
import anthropic
from .models import CompanyProfile, LeadScore
from .config import ANTHROPIC_API_KEY, CLAUDE_MODEL


SCORER_PROMPT = """You are a lead scoring engine. Score this company as a potential customer on four dimensions, each 1-10.

YOUR PRODUCT:
{product_description}

TARGET COMPANY:
- Name: {name}
- Description: {description}
- Industry: {industry}
- Stage: {stage}
- Team Size: {team_size}
- Product: {product_summary}
- Pain Points: {pain_points}
- Tech Signals: {tech_signals}
- Recent Activity: {recent_activity}

SCORING DIMENSIONS:
1. pain_fit (1-10): How well does YOUR product solve THEIR likely pain points?
2. budget_likelihood (1-10): Based on their stage and size, can they afford your product? Series A+ with 50+ employees scores higher.
3. timing (1-10): Are there signals they need this NOW? (Hiring for related roles, scaling, just raised, launching new features)
4. stage_fit (1-10): Is their company stage right for your product? Too early = can't buy. Too large = already built it in-house.

Also provide:
- overall: weighted average (pain_fit 35%, budget 25%, timing 20%, stage_fit 20%), rounded to nearest integer
- reasoning: 2-3 sentences explaining the score

Respond with ONLY a JSON object:
{{
    "overall": 0,
    "pain_fit": 0,
    "budget_likelihood": 0,
    "timing": 0,
    "stage_fit": 0,
    "reasoning": "..."
}}"""


async def score_lead(
    profile: CompanyProfile,
    product_description: str
) -> LeadScore:
    """Score how good a lead this company is for your product."""

    client = anthropic.AsyncAnthropic(api_key=ANTHROPIC_API_KEY)

    prompt = SCORER_PROMPT.format(
        product_description=product_description,
        name=profile.name,
        description=profile.description,
        industry=profile.industry,
        stage=profile.stage.value,
        team_size=profile.team_size.value,
        product_summary=profile.product_summary,
        pain_points=", ".join(profile.pain_points),
        tech_signals=", ".join(profile.tech_signals),
        recent_activity=", ".join(profile.recent_activity),
    )

    try:
        response = await client.messages.create(
            model=CLAUDE_MODEL,
            max_tokens=1024,
            messages=[{"role": "user", "content": prompt}],
        )

        raw = response.content[0].text.strip()
        if raw.startswith("```"):
            raw = raw.split("\n", 1)[1]
        if raw.endswith("```"):
            raw = raw.rsplit("\n", 1)[0]

        data = json.loads(raw.strip())
        return LeadScore(**data)

    except (json.JSONDecodeError, KeyError, anthropic.APIError):
        return LeadScore(
            overall=5,
            pain_fit=5,
            budget_likelihood=5,
            timing=5,
            stage_fit=5,
            reasoning="Scoring failed — defaulting to neutral score. Manual review recommended."
        )
