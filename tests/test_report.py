import re

from playwright.sync_api import sync_playwright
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
    assert make_report().count(">Assumption</span>") == 1


def test_website_text_cannot_add_code_to_the_report():
    attack = '<script>alert("x")</script><img src=x onerror=alert(1)>'
    html = make_report(title=attack, summary=attack)

    assert html.count("<script") == 1  # the report's own script
    assert "<img" not in html
    assert "&lt;script&gt;" in html


def test_comments_survive_in_a_saved_copy(tmp_path):
    report = tmp_path / "strategy.html"
    report.write_text(make_report(), encoding="utf-8")
    saved = tmp_path / "saved.html"

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        page = browser.new_page()
        problems = []
        page.on("console", lambda message: problems.append(message.text))
        page.on("pageerror", lambda error: problems.append(str(error)))

        page.goto(report.as_uri())
        page.locator(".comments").first.fill("Agreed <b>with</b> Sam")
        with page.expect_download() as download:
            page.get_by_role("button", name="Save a copy with comments").click()
        download.value.save_as(saved)

        page.goto(saved.as_uri())
        assert page.locator(".comments").first.inner_text() == "Agreed <b>with</b> Sam"

        page.locator("details").last.evaluate("section => section.open = false")
        page.locator('a[href="#P2"]').first.click()
        assert page.locator("#P2").is_visible()
        assert problems == []
        browser.close()
