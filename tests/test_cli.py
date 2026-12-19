import json

import pytest
from sample import sample_strategy
from typer.testing import CliRunner

from strategy_agent import cli
from strategy_agent.cli import app
from strategy_agent.strategy import QUESTIONS

runner = CliRunner()


@pytest.fixture(autouse=True)
def no_real_key(monkeypatch, tmp_path):
    """Keeps tests away from a real key, whether it is in the environment or in .env."""
    monkeypatch.setenv("ANTHROPIC_API_KEY", "")
    monkeypatch.chdir(tmp_path)


def test_saves_the_site_map(shop, tmp_path):
    result = runner.invoke(
        app, [shop.url, "--crawl-only", "--max-pages", "2", "--output", str(tmp_path / "new")]
    )

    assert result.exit_code == 0
    assert "Stopped at the page limit" in result.output
    saved = json.loads((tmp_path / "new" / "site-map.json").read_text(encoding="utf-8"))
    assert len(saved["pages"]) == 2


def test_reports_a_site_it_cannot_open(tmp_path):
    result = runner.invoke(app, ["http://127.0.0.1:9/", "--output", str(tmp_path / "new")])

    assert result.exit_code == 1
    assert "Could not open" in result.output
    assert not (tmp_path / "new").exists()


@pytest.mark.parametrize("url", ["example.com", "ftp://example.com", "https://", "http://[bad"])
def test_rejects_an_incomplete_address(url):
    result = runner.invoke(app, [url])

    assert result.exit_code == 2
    assert "Exploring" not in result.output


def test_writes_the_report_from_the_answers(shop, tmp_path, monkeypatch):
    received = {}

    def fake_draft(site_map, answers, model):
        received.update(answers)
        return sample_strategy()

    monkeypatch.setenv("ANTHROPIC_API_KEY", "test")
    monkeypatch.setattr(cli, "draft_strategy", fake_draft)
    typed = "Customers\n" + "\n" * (len(QUESTIONS) - 1)
    result = runner.invoke(app, [shop.url, "--max-pages", "1"], input=typed)

    assert result.exit_code == 0, result.output
    assert received == {QUESTIONS[0]: "Customers"}
    html = (tmp_path / "output" / "strategy.html").read_text(encoding="utf-8")
    assert "Contact messages are lost" in html


def test_keeps_the_site_map_when_there_is_no_key(shop, tmp_path):
    result = runner.invoke(app, [shop.url, "--max-pages", "1"])

    assert result.exit_code == 1
    assert "no API key" in result.output
    assert (tmp_path / "output" / "site-map.json").exists()
    assert not (tmp_path / "output" / "strategy.html").exists()
