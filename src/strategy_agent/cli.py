"""Command-line entry point."""

from typing import Annotated
from urllib.parse import urlsplit

import typer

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


@app.command()
def main(
    url: Annotated[str, typer.Argument(callback=validate_url, help="Website to analyse")],
) -> None:
    """Draft a test strategy for a website."""
    typer.echo(f"Target: {url}")
    typer.echo("The crawler is not built yet. It arrives in stage 1.")
