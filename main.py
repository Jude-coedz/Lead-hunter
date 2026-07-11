"""LeadHunter CLI — AI-powered outbound research agent."""

import asyncio
import json
import sys
from datetime import datetime
from pathlib import Path

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich import box

from leadhunter.models import ResearchRequest, LeadReport
from leadhunter.scraper import scrape_company
from leadhunter.researcher import research_company
from leadhunter.prospector import identify_decision_maker
from leadhunter.scorer import score_lead
from leadhunter.writer import generate_outreach
from leadhunter.config import OUTPUT_DIR

console = Console()


def _score_color(score: int) -> str:
    """Color code for lead score."""
    if score >= 8:
        return "bold green"
    if score >= 6:
        return "bold yellow"
    if score >= 4:
        return "yellow"
    return "bold red"


def display_report(report: LeadReport) -> None:
    """Pretty-print the lead report to terminal."""
    c = report.company
    s = report.score
    dm = report.decision_maker
    o = report.outreach

    # Header
    console.print()
    console.print(Panel(
        f"[bold]{c.name}[/bold]\n{c.description}",
        title="LEAD REPORT",
        border_style="cyan",
    ))

    # Company info table
    info_table = Table(box=box.SIMPLE, show_header=False, padding=(0, 2))
    info_table.add_column("Field", style="dim")
    info_table.add_column("Value")
    info_table.add_row("Industry", c.industry)
    info_table.add_row("Stage", c.stage.value)
    info_table.add_row("Team Size", c.team_size.value)
    info_table.add_row("Tech Signals", ", ".join(c.tech_signals[:5]) or "None detected")
    console.print(info_table)

    # Pain points
    if c.pain_points:
        console.print("\n[bold]Pain Points:[/bold]")
        for pain in c.pain_points:
            console.print(f"  → {pain}")

    # Score
    console.print()
    score_table = Table(title="Lead Score", box=box.ROUNDED, border_style="cyan")
    score_table.add_column("Dimension", style="bold")
    score_table.add_column("Score", justify="center")
    score_table.add_row("Overall", f"[{_score_color(s.overall)}]{s.overall}/10[/]")
    score_table.add_row("Pain-Product Fit", f"{s.pain_fit}/10")
    score_table.add_row("Budget Likelihood", f"{s.budget_likelihood}/10")
    score_table.add_row("Timing", f"{s.timing}/10")
    score_table.add_row("Stage Fit", f"{s.stage_fit}/10")
    console.print(score_table)
    console.print(f"  [dim]{s.reasoning}[/dim]")

    # Decision maker
    console.print()
    console.print(Panel(
        f"[bold]{dm.likely_title}[/bold] — {dm.department}\n"
        f"Seniority: {dm.seniority.value}\n"
        f"[dim]{dm.reasoning}[/dim]",
        title="TARGET DECISION MAKER",
        border_style="green",
    ))

    # Outreach
    console.print()
    console.print(Panel(o.linkedin_dm, title="LinkedIn DM", border_style="blue"))
    console.print(Panel(
        f"[bold]Subject:[/bold] {o.email_subject}\n\n{o.email_body}",
        title="Email",
        border_style="blue",
    ))

    if o.follow_up_1:
        console.print(Panel(o.follow_up_1, title="Follow-up #1 (Day 3)", border_style="dim"))
    if o.follow_up_2:
        console.print(Panel(o.follow_up_2, title="Follow-up #2 (Day 7)", border_style="dim"))
    if o.follow_up_3:
        console.print(Panel(o.follow_up_3, title="Follow-up #3 (Day 14)", border_style="dim"))


def save_report(report: LeadReport) -> Path:
    """Save the report as JSON for later reference."""
    safe_name = report.company.name.lower().replace(" ", "-").replace("/", "-")[:30]
    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    filename = f"{safe_name}_{timestamp}.json"
    filepath = OUTPUT_DIR / filename
    filepath.write_text(report.model_dump_json(indent=2))
    return filepath


async def run_research(url: str, product_description: str, target_department: str = "gtm") -> LeadReport:
    """Run the full research pipeline for one company."""

    request = ResearchRequest(
        company_url=url,
        product_description=product_description,
        target_department=target_department,
    )

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as progress:

        # Step 1: Scrape
        task = progress.add_task("Scraping website...", total=None)
        scraped = await scrape_company(url)
        pages_found = len([p for p in scraped.pages if p.page_type != "error"])
        progress.update(task, description=f"Scraped {pages_found} pages", completed=True)

        # Step 2: Research
        task = progress.add_task("Analyzing with Claude...", total=None)
        profile = await research_company(scraped)
        progress.update(task, description=f"Analyzed: {profile.name}", completed=True)

        # Step 3: Identify decision maker
        task = progress.add_task("Finding decision maker...", total=None)
        decision_maker = await identify_decision_maker(profile, target_department)
        progress.update(task, description=f"Target: {decision_maker.likely_title}", completed=True)

        # Step 4: Score
        task = progress.add_task("Scoring lead...", total=None)
        score = await score_lead(profile, product_description)
        progress.update(task, description=f"Score: {score.overall}/10", completed=True)

        # Step 5: Generate outreach
        task = progress.add_task("Writing outreach...", total=None)
        outreach = await generate_outreach(profile, decision_maker, score, product_description)
        progress.update(task, description="Outreach generated", completed=True)

    report = LeadReport(
        request=request,
        company=profile,
        decision_maker=decision_maker,
        score=score,
        outreach=outreach,
    )

    return report


def main():
    """CLI entry point."""
    if len(sys.argv) < 3:
        console.print("[bold red]Usage:[/bold red] python main.py <company_url> <your_product_description>")
        console.print()
        console.print("Example:")
        console.print('  python main.py "https://paddle.com" "I build AI-powered revenue automation systems"')
        console.print()
        console.print("Options:")
        console.print("  --dept <gtm|product|engineering|founder>  Target department (default: gtm)")
        sys.exit(1)

    url = sys.argv[1]
    product = sys.argv[2]

    # Parse optional --dept flag
    dept = "gtm"
    if "--dept" in sys.argv:
        dept_idx = sys.argv.index("--dept")
        if dept_idx + 1 < len(sys.argv):
            dept = sys.argv[dept_idx + 1]

    console.print(f"\n[bold cyan]LeadHunter[/bold cyan] — Researching [bold]{url}[/bold]\n")

    report = asyncio.run(run_research(url, product, dept))

    # Display results
    display_report(report)

    # Save to file
    filepath = save_report(report)
    console.print(f"\n[dim]Report saved: {filepath}[/dim]\n")


if __name__ == "__main__":
    main()
