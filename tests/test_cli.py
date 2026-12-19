import pytest
from typer.testing import CliRunner

from strategy_agent.cli import app

runner = CliRunner()


@pytest.mark.parametrize("url", ["https://example.com", "http://localhost:8000/login"])
def test_accepts_full_web_address(url):
    result = runner.invoke(app, [url])

    assert result.exit_code == 0
    assert url in result.output


@pytest.mark.parametrize("url", ["example.com", "ftp://example.com", "https://", "http://[bad"])
def test_rejects_anything_else(url):
    result = runner.invoke(app, [url])

    assert result.exit_code == 2
    assert "Target:" not in result.output
