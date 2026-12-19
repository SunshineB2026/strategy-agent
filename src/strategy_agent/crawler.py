"""Visits the pages of one site and records what is on them. It never clicks or submits."""

import time
from collections import Counter, deque
from collections.abc import Callable
from datetime import UTC, datetime
from urllib.parse import urljoin, urlsplit
from urllib.robotparser import RobotFileParser

from axe_playwright_python.sync_playwright import Axe
from playwright.sync_api import BrowserContext, Page, Request, Response, sync_playwright
from playwright.sync_api import Error as PlaywrightError
from playwright.sync_api import TimeoutError as PlaywrightTimeout

from strategy_agent.models import (
    AccessibilityIssue,
    ApiCall,
    FailedRequest,
    PageRecord,
    SiteMap,
    SkippedUrl,
)
from strategy_agent.urls import normalise, same_site, skip_reason, split_query

LOAD_TIMEOUT_MS = 20_000
QUIET_TIMEOUT_MS = 5_000
# Stops calendars, filters and paging from using up the whole page limit.
MAX_VARIANTS_PER_PATH = 3

READ_PAGE = """
() => {
  const clean = (text) => (text || "").replace(/\\s+/g, " ").trim().slice(0, 120);
  const visible = (el) => el.getClientRects().length > 0;
  const unique = (items, limit) => [...new Set(items.filter(Boolean))].slice(0, limit);
  const buttonSelector =
    "button, [role=button], input[type=submit], input[type=button], input[type=image]";
  const buttonText = (el) => clean(
    el.getAttribute("aria-label") || el.innerText
    || (el.tagName === "INPUT" ? el.value || el.alt : ""));
  const isField = (el) =>
    el.matches("input, select, textarea")
    && !["hidden", "submit", "button", "image", "reset"].includes(el.type);
  const readField = (el) => ({
    name: el.name || el.id || "",
    type: el.type || el.tagName.toLowerCase(),
    label: clean(
      (el.labels && el.labels[0] && el.labels[0].innerText)
      || el.getAttribute("aria-label") || el.getAttribute("placeholder")),
    required: el.required || el.getAttribute("aria-required") === "true",
    visible: visible(el),
  });
  const isSubmit = (el) =>
    el.matches("button, input") && ["submit", "image"].includes(el.type);

  return {
    title: clean(document.title),
    headings: unique(
      [...document.querySelectorAll("h1, h2, h3")].filter(visible)
        .map((el) => clean(el.innerText)), 30),
    buttons: unique(
      [...document.querySelectorAll(buttonSelector)].filter(visible).map(buttonText), 50),
    forms: [...document.forms].slice(0, 20).map((form) => ({
      action: form.getAttribute("action") || "",
      method: (form.getAttribute("method") || "").toUpperCase() || "not stated",
      fields: [...form.elements].filter(isField).slice(0, 60).map(readField),
      submit_text: buttonText([...form.elements].find(isSubmit) || document.createElement("i")),
    })),
    loose_fields: [...document.querySelectorAll("input, select, textarea")]
      .filter((el) => !el.form && isField(el) && visible(el)).slice(0, 60).map(readField),
    links: [...document.querySelectorAll("a[href], area[href]")]
      .map((el) => el.href).filter((href) => typeof href === "string"),
  };
}
"""


class CrawlError(Exception):
    """The crawl could not start. The message is written for the person running the tool."""


def crawl(
    start_url: str,
    max_pages: int = 20,
    obey_robots: bool = True,
    on_page: Callable[[PageRecord], None] = lambda page: None,
) -> SiteMap:
    """Visit up to max_pages pages on the same site as start_url."""
    start = normalise(start_url)
    if start is None:
        raise CrawlError(f"{start_url} is not a web address.")

    with sync_playwright() as playwright:
        try:
            browser = playwright.chromium.launch()
        except PlaywrightError as error:
            if "Executable doesn't exist" in error.message:
                raise CrawlError(
                    "The browser is not installed. Run: python -m playwright install chromium"
                ) from error
            raise CrawlError(f"The browser could not start: {_first_line(error)}") from error
        try:
            context = browser.new_context(service_workers="block", accept_downloads=False)
            return _Crawl(context, start, max_pages, obey_robots, on_page).run()
        finally:
            browser.close()


class _Crawl:
    def __init__(
        self,
        context: BrowserContext,
        start: str,
        max_pages: int,
        obey_robots: bool,
        on_page: Callable[[PageRecord], None],
    ) -> None:
        self.context = context
        self.start = start
        self.on_page = on_page
        self.robots = self._read_robots() if obey_robots else None
        self.queue = deque([start])
        self.seen = {start}
        self.recorded: set[str] = set()
        self.variants: Counter[str] = Counter()
        self.site_map = SiteMap(
            start_url=start,
            crawled_at=datetime.now(UTC).isoformat(timespec="seconds"),
            max_pages=max_pages,
        )

    def run(self) -> SiteMap:
        if not self._allowed(self.start):
            raise CrawlError(
                "This site's robots.txt asks tools not to open that page. "
                "If it is your own site, add --ignore-robots."
            )
        while self.queue and len(self.site_map.pages) < self.site_map.max_pages:
            self._visit(self.queue.popleft())
        self.site_map.not_visited = list(self.queue)
        self.site_map.hit_page_limit = bool(self.queue)
        return self.site_map

    def _visit(self, url: str) -> None:
        page = self.context.new_page()
        try:
            self._open(page, url)
        finally:
            page.close()

    def _open(self, page: Page, url: str) -> None:
        activity = _Activity(page)
        started = time.monotonic()
        try:
            response = page.goto(url, wait_until="domcontentloaded", timeout=LOAD_TIMEOUT_MS)
        except PlaywrightError as error:
            self._could_not_open(url, _first_line(error))
            return
        load_ms = round((time.monotonic() - started) * 1000)
        try:
            page.wait_for_load_state("networkidle", timeout=QUIET_TIMEOUT_MS)
        except PlaywrightTimeout:
            pass  # Some pages never go quiet. What has loaded so far is enough.

        final_url = normalise(page.url)
        if final_url is None or not same_site(final_url, self.start):
            where = final_url and split_query(final_url)[0]
            if url == self.start:
                raise CrawlError(
                    f"{url} sends visitors to another site: {where}. "
                    "If that is the site you want, run the tool with that address."
                )
            self._skip(url, f"redirects to another site: {where}")
            return
        if final_url != url and (reason := self._refusal(final_url)):
            self._skip(url, f"redirects to {final_url}: {reason}")
            return
        self.seen.add(final_url)
        if final_url in self.recorded:
            return
        self.recorded.add(final_url)

        try:
            content = page.evaluate(READ_PAGE)
        except PlaywrightError as error:
            self._could_not_open(url, _first_line(error))
            return

        internal, external = self._sort_links(content.pop("links"), final_url)
        for form in content["forms"]:
            form["action"] = split_query(urljoin(final_url, form["action"]))[0]
        issues = _check_accessibility(page)
        record = PageRecord(
            url=final_url,
            status=response.status if response else None,
            load_ms=load_ms,
            internal_links=internal,
            external_links=external,
            accessibility_checked=issues is not None,
            accessibility_issues=issues or [],
            **activity.results(),
            **content,
        )
        self.site_map.pages.append(record)
        for link in internal:
            self._add_to_queue(link)
        self.on_page(record)

    def _sort_links(self, links: list[str], base: str) -> tuple[list[str], list[str]]:
        internal, external = set(), set()
        for link in links:
            url = normalise(link, base)
            if url is None:
                continue
            if same_site(url, self.start):
                internal.add(url)
            else:
                external.add(split_query(url)[0])
        return sorted(internal), sorted(external)

    def _add_to_queue(self, url: str) -> None:
        if url in self.seen:
            return
        self.seen.add(url)
        if reason := self._refusal(url):
            self._skip(url, reason)
            return
        parts = urlsplit(url)
        if parts.query:
            self.variants[parts.path] += 1
            if self.variants[parts.path] > MAX_VARIANTS_PER_PATH:
                self._skip(url, "similar to pages already listed")
                return
        self.queue.append(url)

    def _refusal(self, url: str) -> str | None:
        return skip_reason(url) or (None if self._allowed(url) else "blocked by robots.txt")

    def _skip(self, url: str, reason: str) -> None:
        self.site_map.skipped.append(SkippedUrl(url=url, reason=reason))

    def _could_not_open(self, url: str, reason: str) -> None:
        if url == self.start:
            raise CrawlError(f"Could not open {url}: {reason}")
        self._skip(url, f"could not be opened: {reason}")

    def _read_robots(self) -> RobotFileParser | None:
        try:
            response = self.context.request.get(urljoin(self.start, "/robots.txt"), timeout=10_000)
            if not response.ok:
                return None
            robots = RobotFileParser()
            robots.parse(response.text().splitlines())
            return robots
        except (PlaywrightError, UnicodeDecodeError):
            return None

    def _allowed(self, url: str) -> bool:
        return self.robots is None or self.robots.can_fetch("strategy-agent", url)


class _Activity:
    """Listens to one page and notes its errors and background requests."""

    def __init__(self, page: Page) -> None:
        self.console_errors: list[str] = []
        self.failed: dict[str, str] = {}
        self.api_calls: dict[tuple[str, str], ApiCall] = {}
        page.on("console", self._on_console)
        page.on("pageerror", lambda error: self.console_errors.append(str(error)[:300]))
        page.on("request", self._on_request)
        page.on("response", self._on_response)
        page.on("requestfailed", self._on_failed)

    def results(self) -> dict:
        return {
            "console_errors": list(dict.fromkeys(self.console_errors))[:30],
            "failed_requests": [
                FailedRequest(url=url, reason=reason) for url, reason in self.failed.items()
            ][:30],
            "api_calls": list(self.api_calls.values())[:50],
        }

    def _on_console(self, message) -> None:
        if message.type == "error":
            self.console_errors.append(message.text[:300])

    def _on_request(self, request: Request) -> None:
        if request.resource_type in {"xhr", "fetch"}:
            url, names = split_query(request.url)
            self.api_calls.setdefault(
                (request.method, url), ApiCall(method=request.method, url=url, query_names=names)
            )

    def _on_response(self, response: Response) -> None:
        url = split_query(response.url)[0]
        if call := self.api_calls.get((response.request.method, url)):
            call.status = response.status
        if response.status >= 400:
            self.failed[url] = f"HTTP {response.status}"

    def _on_failed(self, request: Request) -> None:
        # Pages often cancel their own requests, which is not a fault.
        if request.failure and "ERR_ABORTED" not in request.failure:
            self.failed[split_query(request.url)[0]] = request.failure


def _check_accessibility(page: Page) -> list[AccessibilityIssue] | None:
    """Run axe-core. Returns None if the check itself could not run."""
    try:
        violations = Axe().run(page).response["violations"]
    except PlaywrightError:
        return None
    return [
        AccessibilityIssue(
            rule=item["id"],
            impact=item["impact"] or "unknown",
            description=item["help"],
            count=len(item["nodes"]),
        )
        for item in violations
    ]


def _first_line(error: PlaywrightError) -> str:
    return error.message.splitlines()[0]
