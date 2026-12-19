import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import anthropic
import pytest
from sample import ANSWERS, sample_strategy

from strategy_agent.models import FormField, PageRecord, SiteMap
from strategy_agent.strategy import StrategyError, build_facts, draft_strategy


@pytest.fixture
def site_map():
    field = FormField(name="q", type="search", label="Search", required=False)
    return SiteMap(
        start_url="https://shop.test/",
        crawled_at="2026-12-19T13:00:00+00:00",
        max_pages=3,
        pages=[
            PageRecord(url=f"https://shop.test/{n}", status=200, loose_fields=[field])
            for n in range(3)
        ],
    )


@pytest.fixture
def claude():
    """A stand-in for the Claude API, so tests are free and need no key."""

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            size = int(self.headers["Content-Length"])
            self.server.request = json.loads(self.rfile.read(size))
            status, body = self.server.reply
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps(body).encode())

        def log_message(self, *args):
            pass

    server = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    server.client = anthropic.Anthropic(
        api_key="test", base_url=f"http://127.0.0.1:{server.server_port}", max_retries=0
    )
    yield server
    server.shutdown()
    server.server_close()


def message(text, stop_reason="end_turn"):
    return {
        "id": "msg_1",
        "type": "message",
        "role": "assistant",
        "model": "claude-sonnet-5-5",
        "content": [{"type": "text", "text": text}],
        "stop_reason": stop_reason,
        "stop_sequence": None,
        "usage": {"input_tokens": 1, "output_tokens": 1},
    }


def test_sends_the_facts_and_checks_the_evidence(claude, site_map):
    claude.reply = (200, message(sample_strategy().model_dump_json()))

    strategy = draft_strategy(site_map, ANSWERS, client=claude.client)

    sent = json.loads(claude.request["messages"][0]["content"])
    assert [page["id"] for page in sent["pages"]] == ["P1", "P2", "P3"]
    assert [answer["id"] for answer in sent["answers"]] == ["A1", "A2"]
    assert claude.request["output_config"]["format"]["type"] == "json_schema"

    evidence = {risk.title: risk.evidence for risk in strategy.risks}
    assert evidence["Offers page is broken for customers"] == ["P2"]  # P99 does not exist
    assert [risk.score for risk in strategy.risks] == [6, 6, 3, 2]


@pytest.mark.parametrize(
    ("reply", "expected"),
    [
        ((200, message('{"site_type": "Sh', "max_tokens")), "cut short"),
        ((200, message(sample_strategy().model_dump_json(), "refusal")), "did not finish"),
        ((401, {"error": {"type": "authentication_error", "message": "no"}}), "API key"),
        ((400, {"error": {"type": "invalid_request_error", "message": "no credit"}}), "no credit"),
    ],
)
def test_explains_what_went_wrong(claude, site_map, reply, expected):
    claude.reply = reply

    with pytest.raises(StrategyError, match=expected):
        draft_strategy(site_map, {}, client=claude.client)


def test_facts_leave_out_empty_values(site_map):
    page = build_facts(site_map, {})["pages"][0]

    assert "forms" not in page
    assert page["status"] == 200


def test_load_time_of_the_first_page_is_not_compared(site_map):
    pages = build_facts(site_map, {})["pages"]

    assert ["load_ms" in page for page in pages] == [False, True, True]
