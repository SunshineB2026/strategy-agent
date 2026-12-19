# strategy-agent

Give it a website URL and it drafts a test strategy based on what it finds there.

> **Status:** early development. It crawls a site and writes a draft strategy as an HTML page.

## How it works

1. **Crawl** the site with Playwright (same domain, limited number of pages).
2. **Summarise** the pages, forms, links and API calls into `site-map.json`.
3. **Ask** a few questions a crawler cannot answer, such as critical journeys and environments.
4. **Write** the strategy with Claude: scope, ranked risks, test types, environments and gaps.
5. **Check** that every risk points to a crawled page or one of your answers. Anything else is labelled an assumption.

## Set up

You need Python 3.11 or later.

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
python -m pip install -e ".[dev]"
python -m playwright install chromium
```

## Run

```bash
strategy-agent https://example.com
```

It explores the site, asks six questions, then saves two files in `output`:

- `strategy.html`: the test strategy. It is a single page you can read in a browser, email or print.
  You can type comments in the tables, then select **Save a copy with comments** to keep them.
- `site-map.json`: everything the crawler found.

Every report has the same eight testing sections, in the same order: functional, integration,
security, performance, accessibility, privacy and consent, browser and device, and content and
links. If a section has no test cases, its table says "Nothing to show" and the report says why.

Every risk and test case links to the page or answer it is based on. Anything without evidence is marked as an
assumption.

Writing the strategy needs a Claude API key. Copy `.env.example` to `.env` and add your key. Each
run is billed to your API account. Use `--crawl-only` to explore a site without a key.

| Option | What it does |
|---|---|
| `--max-pages 50` | Visits up to 50 pages (the default is 20) |
| `--output results` | Saves to a different folder |
| `--crawl-only` | Saves `site-map.json` and stops, without using Claude |
| `--skip-questions` | Does not ask about the project |
| `--model NAME` | Uses a different Claude model |
| `--ignore-robots` | Ignores `robots.txt`. Use it only on sites you own |

The crawler stays on one site and only opens links. It does not click buttons or submit forms, and
it skips links that look like sign out or delete. It cannot log in yet.

## Test

```bash
ruff check .
pytest
```

## Roadmap

- [x] Project skeleton, tests and CI
- [x] Stage 1: crawler that produces `site-map.json`
- [x] Stage 2: context questions and Claude call
- [x] Stage 3: evidence links and HTML output
- [ ] Stage 4: full test suite
- [ ] Stage 5: sample outputs and demo

## Responsible use

Only run this against sites you own or have permission to test. Opening a page can still trigger
whatever that page does when it loads, so use a test environment where you can. Check the
results before sharing them, because page titles and addresses can contain private details.

Your answers and a summary of each page (its address, text labels, forms and errors) are sent to
the Claude API to write the strategy. Do not use it on a site whose content you may not share.

## Licence

[MIT](LICENSE)
