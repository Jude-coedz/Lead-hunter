"""Website scraper. Fetches company pages and extracts useful content."""

import httpx
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
from .models import ScrapedPage, ScrapedCompany
from .config import REQUEST_TIMEOUT, MAX_PAGES_PER_SITE, USER_AGENT
from . import cache


# Pages we want to find on the site
PRIORITY_PATHS = [
    "/",           # homepage
    "/about",      # about page
    "/about-us",
    "/team",       # team page
    "/company",
    "/pricing",    # pricing signals budget
    "/blog",       # recent activity
    "/careers",    # hiring = growth signal
    "/jobs",
    "/products",
    "/solutions",
]


def _classify_page(url: str, title: str) -> str:
    """Guess what kind of page this is from the URL and title."""
    url_lower = url.lower()
    title_lower = title.lower()

    if any(k in url_lower for k in ["/about", "/company", "/who-we-are"]):
        return "about"
    if any(k in url_lower for k in ["/team", "/people", "/leadership"]):
        return "team"
    if any(k in url_lower for k in ["/blog", "/news", "/updates"]):
        return "blog"
    if "/pricing" in url_lower:
        return "pricing"
    if any(k in url_lower for k in ["/careers", "/jobs", "/hiring"]):
        return "careers"
    if any(k in url_lower for k in ["/product", "/solution", "/features"]):
        return "product"
    if url_lower.rstrip("/") == urlparse(url).scheme + "://" + urlparse(url).netloc:
        return "homepage"
    return "other"


def _extract_text(html: str) -> tuple[str, str]:
    """Pull clean text and title from HTML."""
    soup = BeautifulSoup(html, "html.parser")

    # Remove noise
    for tag in soup(["script", "style", "nav", "footer", "header", "noscript", "iframe"]):
        tag.decompose()

    title = soup.title.string.strip() if soup.title and soup.title.string else ""

    # Get text from main content areas first, fall back to body
    main = soup.find("main") or soup.find("article") or soup.find("body")
    text = main.get_text(separator="\n", strip=True) if main else ""

    # Collapse excessive whitespace
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    clean_text = "\n".join(lines)

    # Truncate per-page to keep total under Claude's sweet spot
    return title, clean_text[:3000]


def _find_internal_links(html: str, base_url: str) -> list[str]:
    """Find internal links that match our priority paths."""
    soup = BeautifulSoup(html, "html.parser")
    base_domain = urlparse(base_url).netloc
    found = []

    for a in soup.find_all("a", href=True):
        href = a["href"]
        full_url = urljoin(base_url, href)

        # Only follow internal links
        if urlparse(full_url).netloc != base_domain:
            continue

        path = urlparse(full_url).path.lower().rstrip("/")
        if any(path == p.rstrip("/") or path.startswith(p) for p in PRIORITY_PATHS):
            if full_url not in found:
                found.append(full_url)

    return found[:MAX_PAGES_PER_SITE]


async def scrape_company(url: str) -> ScrapedCompany:
    """
    Scrape a company's website. Fetches homepage first, then follows
    internal links to about/team/pricing/blog/careers pages.

    Uses cache to avoid re-scraping within 24 hours.
    """
    # Check cache first
    cached = cache.get_cached(url)
    if cached:
        return ScrapedCompany(**cached)

    # Normalize URL
    if not url.startswith("http"):
        url = "https://" + url

    pages: list[ScrapedPage] = []
    visited: set[str] = set()

    async with httpx.AsyncClient(
        timeout=REQUEST_TIMEOUT,
        follow_redirects=True,
        headers={"User-Agent": USER_AGENT},
    ) as client:

        # Fetch homepage
        try:
            resp = await client.get(url)
            resp.raise_for_status()
        except (httpx.HTTPError, httpx.TimeoutException) as e:
            # Return empty result — don't crash the whole pipeline
            return ScrapedCompany(url=url, pages=[
                ScrapedPage(url=url, title="[SCRAPE FAILED]", content=str(e), page_type="error")
            ])

        title, text = _extract_text(resp.text)
        homepage = ScrapedPage(url=url, title=title, content=text, page_type="homepage")
        pages.append(homepage)
        visited.add(url)

        # Find and fetch priority internal pages
        internal_links = _find_internal_links(resp.text, url)

        for link in internal_links:
            if link in visited or len(pages) >= MAX_PAGES_PER_SITE:
                break
            visited.add(link)

            try:
                resp = await client.get(link)
                resp.raise_for_status()
                title, text = _extract_text(resp.text)
                page_type = _classify_page(link, title)
                pages.append(ScrapedPage(
                    url=link, title=title, content=text, page_type=page_type
                ))
            except (httpx.HTTPError, httpx.TimeoutException):
                continue  # skip failed pages, don't kill the run

    result = ScrapedCompany(url=url, pages=pages)

    # Cache the result
    cache.set_cached(url, result.model_dump())

    return result
