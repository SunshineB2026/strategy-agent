import re

from sample import ANSWERS, sample_strategy

from strategy_agent.models import PageRecord, SiteMap
from strategy_agent.report import render_html
from strategy_agent.strategy import check_evidence


def make_report(title="Home", summary=None):
    pages = [
        PageRecord(url=f"https://shop.test/{n}", status=200, title=title, console_errors=[title])
        for n in range(3)
    ]
    site_map = SiteMap(
        start_url="https://shop.test/", crawled_at="2026-12-19T13:00:00", max_pages=3, pages=pages
    )
    strategy = check_evidence(sample_strategy(), {"P1", "P2", "P3", "A1", "A2"})
    if summary:
        strategy.summary = summary
    return render_html(strategy, site_map, ANSWERS)


def test_every_link_inside_the_report_has_a_target():
    html = make_report()

    targets = set(re.findall(r'id="([^"]+)"', html))
    links = set(re.findall(r'href="#([^"]+)"', html))
    assert {"P1", "P2", "P3", "A2"} <= links
    assert links <= targets


def test_marks_risks_without_evidence_as_assumptions():
    assert make_report().count("<strong>Assumption.</strong>") == 1


def test_website_text_cannot_add_code_to_the_report():
    attack = '<script>alert("x")</script><img src=x onerror=alert(1)>'
    html = make_report(title=attack, summary=attack)

    assert "<script" not in html
    assert "<img" not in html
    assert "&lt;script&gt;" in html
