"""Configuration and settings for LeadHunter."""

import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

# API
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
CLAUDE_MODEL = "claude-sonnet-4-6"
MAX_TOKENS = 4096

# Directories
BASE_DIR = Path(__file__).parent.parent
CACHE_DIR = Path(os.getenv("CACHE_DIR", BASE_DIR / "cache"))
OUTPUT_DIR = Path(os.getenv("OUTPUT_DIR", BASE_DIR / "output"))

# Create directories if they don't exist
CACHE_DIR.mkdir(parents=True, exist_ok=True)
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# Scraper settings
REQUEST_TIMEOUT = 15  # seconds
MAX_PAGES_PER_SITE = 5  # don't crawl more than this
USER_AGENT = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"

# Scoring weights
SCORE_WEIGHTS = {
    "pain_fit": 0.35,
    "budget_likelihood": 0.25,
    "timing": 0.20,
    "stage_fit": 0.20,
}

# Target titles for decision-maker identification
TARGET_TITLES = {
    "gtm": [
        "Head of Growth",
        "VP Growth",
        "Growth Lead",
        "GTM Engineer",
        "Revenue Operations",
        "Head of Revenue",
        "VP Revenue",
    ],
    "product": [
        "Head of Product",
        "VP Product",
        "CPO",
        "Chief Product Officer",
        "Product Lead",
        "Director of Product",
    ],
    "engineering": [
        "CTO",
        "VP Engineering",
        "Head of Engineering",
        "Engineering Manager",
        "Director of Engineering",
    ],
    "founder": [
        "CEO",
        "Co-founder",
        "Founder",
        "Managing Director",
    ],
}
