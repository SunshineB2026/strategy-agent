import pytest

from strategy_agent.urls import normalise, same_site, skip_reason, split_query


@pytest.mark.parametrize(
    ("link", "expected"),
    [
        ("/a#top", "https://x.com/a"),
        ("#/orders", "https://x.com/shop/#/orders"),
        ("HTTPS://X.com:443", "https://x.com/"),
        ("b?p=1", "https://x.com/shop/b?p=1"),
        ("https://user:pass@x.com/", "https://x.com/"),
        ("http://[::1]:8000/", "http://[::1]:8000/"),
        ("mailto:a@x.com", None),
        ("javascript:void(0)", None),
        ("http://[bad", None),
        ("http://x.com:port/", None),
    ],
)
def test_normalise(link, expected):
    assert normalise(link, "https://x.com/shop/") == expected


@pytest.mark.parametrize(
    ("other", "expected"),
    [
        ("https://www.x.com/a", True),
        ("http://x.com/", True),
        ("https://shop.x.com/", False),
        ("https://x.com:8443/", False),
        ("https://x.com.evil.com/", False),
    ],
)
def test_same_site(other, expected):
    assert same_site("https://x.com/", other) is expected


@pytest.mark.parametrize(
    "path",
    ["/logout", "/account/sign-out", "/log_out", "/items?action=delete", "/a/remove/3", "/a.PDF"],
)
def test_skips_risky_links_and_files(path):
    assert skip_reason(f"https://x.com{path}")


@pytest.mark.parametrize("path", ["/", "/login", "/blog/undeleted-scenes", "/removed-items"])
def test_allows_ordinary_pages(path):
    assert skip_reason(f"https://x.com{path}") is None


def test_split_query_drops_values_and_sign_in_details():
    result = split_query("https://me:pw@x.com/api?token=secret&id=1#x")

    assert result == ("https://x.com/api", ["id", "token"])
