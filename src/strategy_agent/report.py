"""Builds the HTML report. It is one file with no scripts, so it can be emailed or printed."""

from jinja2 import Environment, PackageLoader, StrictUndefined

from strategy_agent.models import SiteMap
from strategy_agent.strategy import Strategy


def render_html(strategy: Strategy, site_map: SiteMap, answers: dict[str, str]) -> str:
    # Website text ends up in this page, so autoescape must stay on.
    environment = Environment(
        loader=PackageLoader("strategy_agent"),
        autoescape=True,
        undefined=StrictUndefined,
        trim_blocks=True,
        lstrip_blocks=True,
    )
    return environment.get_template("report.html.j2").render(
        strategy=strategy,
        site_map=site_map,
        answers=list(answers.items()),
        date=site_map.crawled_at[:10],
    )
