"""Builds the HTML report: one file that can be read, commented on, emailed or printed."""

import base64
import hashlib
from importlib.resources import files

from jinja2 import Environment, PackageLoader, StrictUndefined
from markupsafe import Markup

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
    script = (files("strategy_agent") / "templates" / "report.js").read_text(encoding="utf-8")
    return environment.get_template("report.html.j2").render(
        strategy=strategy,
        site_map=site_map,
        answers=list(answers.items()),
        date=site_map.crawled_at[:10],
        script=Markup(script),
        # Browsers will run this exact script and nothing else.
        script_hash=base64.b64encode(hashlib.sha256(script.encode()).digest()).decode(),
    )
