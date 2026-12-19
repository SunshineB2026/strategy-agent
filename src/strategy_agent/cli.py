"""Command-line entry point."""

import os
from pathlib import Path
from typing import Annotated
from urllib.parse import urlsplit

import typer
from dotenv import find_dotenv, load_dotenv

from strategy_agent.crawler import CrawlError, crawl
from strategy_agent.models import PageRecord
from strategy_agent.report import render_html
from strategy_agent.strategy import DEFAULT_MODEL, QUESTIONS, StrategyError, draft_strategy

app = typer.Typer(add_completion=False)


def validate_url(url: str) -> str:
    """Return the URL if it is a full http(s) address, otherwise stop with a clear message."""
    try:
        parts = urlsplit(url)
        valid = parts.scheme in {"http", "https"} and bool(parts.hostname)
    except ValueError:
        valid = False
    if not valid:
        raise typer.BadParameter("Enter a full address, such as https://example.com")
    return url


def show_page(page: PageRecord) -> None:
    typer.echo(f"  {page.status or '---'}  {page.url}")


def ask_questions() -> dict[str, str]:
    typer.echo("\nA few questions the crawler cannot answer. Press Enter to skip one.")
    answers = {
        question: typer.prompt(question, default="", show_default=False).strip()
        for question in QUESTIONS
    }
    return {question: answer for question, answer in answers.items() if answer}


@app.command()
def main(
    url: Annotated[str, typer.Argument(callback=validate_url, help="Website to analyse")],
    max_pages: Annotated[int, typer.Option(min=1, max=200, help="Most pages to visit")] = 20,
    output: Annotated[Path, typer.Option(help="Folder for the results")] = Path("output"),
    ignore_robots: Annotated[
        bool, typer.Option("--ignore-robots", help="Use only on sites you own")
    ] = False,
    crawl_only: Annotated[
        bool, typer.Option("--crawl-only", help="Save site-map.json and stop")
    ] = False,
    skip_questions: Annotated[
        bool, typer.Option("--skip-questions", help="Do not ask about the project")
    ] = False,
    model: Annotated[str, typer.Option(help="Claude model to use")] = DEFAULT_MODEL,
) -> None:
    """Explore a website and write a test strategy for it."""
    typer.echo(f"Exploring {url} (up to {max_pages} pages)")
    try:
        site_map = crawl(url, max_pages, obey_robots=not ignore_robots, on_page=show_page)
    except CrawlError as error:
        typer.echo(f"Error: {error}", err=True)
        raise typer.Exit(1) from error

    output.mkdir(parents=True, exist_ok=True)
    target = output / "site-map.json"
    target.write_text(site_map.model_dump_json(indent=2), encoding="utf-8")

    pages = site_map.pages
    typer.echo(
        f"\nPages: {len(pages)}"
        f"\nForms: {sum(len(page.forms) for page in pages)}"
        f"\nPages with console errors: {sum(bool(page.console_errors) for page in pages)}"
        f"\nPages with accessibility issues: {sum(bool(p.accessibility_issues) for p in pages)}"
        f"\nLinks skipped: {len(site_map.skipped)}"
    )
    if site_map.hit_page_limit:
        typer.echo(f"Stopped at the page limit. {len(site_map.not_visited)} more pages were found.")
    typer.echo(f"Saved to {target.resolve()}")

    if crawl_only:
        return
    load_dotenv(find_dotenv(usecwd=True))
    if not os.environ.get("ANTHROPIC_API_KEY"):
        typer.echo(
            "\nNo strategy was written because there is no API key. "
            "Copy .env.example to .env and add your key, then run this again.",
            err=True,
        )
        raise typer.Exit(1)

    answers = {} if skip_questions else ask_questions()
    typer.echo("\nWriting the strategy. This can take a few minutes.")
    try:
        strategy = draft_strategy(site_map, answers, model)
    except StrategyError as error:
        typer.echo(f"Error: {error}", err=True)
        raise typer.Exit(1) from error
    report = output / "strategy.html"
    report.write_text(render_html(strategy, site_map, answers), encoding="utf-8")
    typer.echo(f"Saved to {report.resolve()}. Open it in your browser.")
