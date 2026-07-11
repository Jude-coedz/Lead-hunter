"""Writer. Generates personalized outreach messages using Claude."""

import json
import anthropic
from .models import CompanyProfile, DecisionMaker, LeadScore, OutreachDrafts
from .config import ANTHROPIC_API_KEY, CLAUDE_MODEL, MAX_TOKENS


WRITER_PROMPT = """You are an expert cold outreach copywriter who writes messages that get replies. Generate outreach for this specific lead.

YOUR PRODUCT / WHAT YOU DO:
{product_description}

TARGET COMPANY:
- Name: {company_name}
- What they do: {company_description}
- Product: {product_summary}
- Pain points: {pain_points}
- Stage: {stage}
- Recent activity: {recent_activity}

TARGET PERSON:
- Title: {dm_title}
- Department: {dm_department}
- Why they're the target: {dm_reasoning}

LEAD SCORE: {score}/10
SCORE REASONING: {score_reasoning}

Generate the following outreach messages. Each must:
- Reference something SPECIFIC about the company (not generic)
- Connect THEIR pain point to YOUR capability
- Be conversational, not salesy
- Have a clear, low-friction CTA (not "book a call" — more like "would it be useful if I showed you X?")

Produce a JSON object with:
- "linkedin_dm": LinkedIn DM, max 300 characters. Punchy, personal, one clear hook. No "Hi [Name]" — just start with the hook.
- "email_subject": Email subject line, max 60 characters. Curiosity-driven, not clickbait.
- "email_body": Email body, max 150 words. Problem → your solution → specific result → soft CTA.
- "follow_up_1": Follow-up for 3 days later, max 80 words. Add new value (a relevant insight or resource), don't just "circle back."
- "follow_up_2": Follow-up for 7 days later, max 60 words. Reference a specific thing they did recently (blog post, product launch, hiring).
- "follow_up_3": Final touch for 14 days later, max 40 words. Break-up style — light, honest, no guilt.

Respond with ONLY the JSON object, no markdown."""


async def generate_outreach(
    profile: CompanyProfile,
    decision_maker: DecisionMaker,
    score: LeadScore,
    product_description: str
) -> OutreachDrafts:
    """Generate personalized outreach messages for this lead."""

    client = anthropic.AsyncAnthropic(api_key=ANTHROPIC_API_KEY)

    prompt = WRITER_PROMPT.format(
        product_description=product_description,
        company_name=profile.name,
        company_description=profile.description,
        product_summary=profile.product_summary,
        pain_points=", ".join(profile.pain_points),
        stage=profile.stage.value,
        recent_activity=", ".join(profile.recent_activity) or "No recent signals found",
        dm_title=decision_maker.likely_title,
        dm_department=decision_maker.department,
        dm_reasoning=decision_maker.reasoning,
        score=score.overall,
        score_reasoning=score.reasoning,
    )

    try:
        response = await client.messages.create(
            model=CLAUDE_MODEL,
            max_tokens=MAX_TOKENS,
            messages=[{"role": "user", "content": prompt}],
        )

        raw = response.content[0].text.strip()
        if raw.startswith("```"):
            raw = raw.split("\n", 1)[1]
        if raw.endswith("```"):
            raw = raw.rsplit("\n", 1)[0]

        data = json.loads(raw.strip())
        return OutreachDrafts(**data)

    except (json.JSONDecodeError, KeyError, anthropic.APIError) as e:
        return OutreachDrafts(
            linkedin_dm=f"[Generation failed: {e}]",
            email_subject="[Generation failed]",
            email_body=f"[Generation failed: {e}]",
        )
