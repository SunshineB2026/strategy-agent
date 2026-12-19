import pytest

from strategy_agent.crawler import CrawlError, crawl


@pytest.fixture(scope="module")
def site_map(shop):
    shop.requests.clear()
    return crawl(shop.url)


@pytest.fixture(scope="module")
def pages(shop, site_map):
    return {page.url.removeprefix(shop.url): page for page in site_map.pages}


def test_finds_each_page_once(site_map, pages):
    expected = {"/", "/contact", "/broken-script", "/missing"}
    expected |= {"/items?page=1", "/items?page=2", "/items?page=3"}
    assert set(pages) == expected
    assert len(site_map.pages) == len(pages)
    assert not site_map.hit_page_limit


def test_explains_what_it_skipped(shop, site_map):
    reasons = {item.url.removeprefix(shop.url): item.reason for item in site_map.skipped}

    assert set(reasons) == {
        "/guide.pdf",
        "/items?page=4",
        "/leaves",
        "/logout",
        "/private/report",
        "/sneaky",
    }
    assert "another site" in reasons["/leaves"]
    assert "robots.txt" in reasons["/private/report"]
    assert "robots.txt" in reasons["/sneaky"]


def test_never_submits_or_opens_risky_links(shop, site_map):
    assert all(method == "GET" for method, _ in shop.requests)
    assert not {"/logout", "/send", "/private/report"} & {path for _, path in shop.requests}


def test_records_forms(shop, pages):
    contact = pages["/contact"]
    form = contact.forms[0]

    assert (form.method, form.action) == ("POST", f"{shop.url}/send")
    assert form.submit_text == "Send message"
    assert [(f.name, f.type, f.label, f.required) for f in form.fields] == [
        ("email", "email", "Email", True),
        ("message", "textarea", "Message", False),
    ]
    assert [field.label for field in contact.loose_fields] == ["Search"]
    assert pages["/broken-script"].forms[0].method == "not stated"
    assert [field.visible for field in pages["/broken-script"].forms[0].fields] == [True, False]


def test_records_faults(pages):
    offers = pages["/broken-script"]

    assert any("offer failed" in error for error in offers.console_errors)
    assert any(item.url.endswith("/gone.png") for item in offers.failed_requests)
    assert "image-alt" in {issue.rule for issue in offers.accessibility_issues}
    assert all(page.accessibility_checked for page in pages.values())
    assert pages["/missing"].status == 404


def test_records_api_calls_without_private_values(shop, site_map, pages):
    call = pages["/"].api_calls[0]

    assert (call.method, call.url, call.status) == ("GET", f"{shop.url}/api/stock", 200)
    assert call.query_names == ["token"]
    assert pages["/"].external_links == ["https://example.com/shop"]
    text = site_map.model_dump_json()
    assert "secret" not in text
    assert "do-not-record" not in text


def test_stops_at_the_page_limit(shop):
    site_map = crawl(shop.url, max_pages=2)

    assert len(site_map.pages) == 2
    assert site_map.hit_page_limit
    assert site_map.not_visited


def test_robots_can_be_ignored(shop):
    address = f"{shop.url}/private/report"
    with pytest.raises(CrawlError, match="robots.txt"):
        crawl(address)

    assert crawl(address, obey_robots=False).pages[0].url == address


def test_stops_if_the_first_page_leaves_the_site(shop):
    with pytest.raises(CrawlError, match="another site"):
        crawl(f"{shop.url}/leaves")


def test_explains_an_unreachable_site():
    with pytest.raises(CrawlError, match="Could not open"):
        crawl("http://127.0.0.1:9/")
