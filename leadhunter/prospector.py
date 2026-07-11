"""Prospector. Identifies the best decision-maker to target based on company profile."""

import json
import anthropic
from .models import CompanyProfile, DecisionMaker
from .config import ANTHROPIC_API_KEY, CLAUDE_MODEL, MAX_TOKENS, TARGET_TITLES


PROSPECTOR_PROMPT = """You are an outbound sales strategist. Given a company profile, identify the best person to target for outreach about a {target_department}-related product.

COMPANY PROFILE:
- Name: {name}
- Description: {description}
- Industry: {industry}
- Stage: {stage}
- Team Size: {team_size}
- Product: {product_summary}

TARGET DEPARTMENT: {target_department}

REFERENCE TITLES FOR THIS DEPARTMENT:
{reference_titles}

Based on the company's stage and size, determine:
1. The most likely title of the decision-maker who would buy/champion a {target_department} product
2. What department they sit in
3. Their seniority level: one of ["c-level", "vp", "director", "head", "manager", "individual-contributor", "unknown"]
4. Why this person is the right target (1-2 sentences)

At smaller companies (1-50 people), founders and C-level often make these decisions directly.
At mid-stage (51-200), department heads and VPs are the target.
At larger companies (200+), directors and VPs with specific domain ownership.

Respond with ONLY a JSON object:
{{
    "likely_title": "...",
    "department": "...",
    "seniority": "...",
    "reasoning": "..."
}}"""


async def identify_decision_maker(
    profile: CompanyProfile,
    target_department: str = "gtm"
) -> DecisionMaker:
    """Figure out who to contact at this company."""

    # Get reference titles for the target department
    titles = TARGET_TITLES.get(target_department, TARGET_TITLES["gtm"])
    titles_str = "\n".join(f"- {t}" for t in titles)

    client = anthropic.AsyncAnthropic(api_key=ANTHROPIC_API_KEY)

    prompt = PROSPECTOR_PROMPT.format(
        name=profile.name,
        description=profile.description,
        industry=profile.industry,
        stage=profile.stage.value,
        team_size=profile.team_size.value,
        product_summary=profile.product_summary,
        target_department=target_department,
        reference_titles=titles_str,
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
        return DecisionMaker(**data)

    except (json.JSONDecodeError, KeyError, anthropic.APIError):
        # Fallback: use stage-based heuristic
        if profile.team_size.value in ["1-10", "11-50"]:
            return DecisionMaker(
                likely_title="Founder / CEO",
                department="Leadership",
                seniority="c-level",
                reasoning="Small team — founders typically make buying decisions directly."
            )
        return DecisionMaker(
            likely_title=titles[0] if titles else "Head of Growth",
            department=target_department.title(),
            seniority="head",
            reasoning="Mid-stage company — department heads own tool decisions."
        )
