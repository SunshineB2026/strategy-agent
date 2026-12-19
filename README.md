# strategy-agent

Give it a website URL and it drafts a test strategy based on what it finds there.

> **Status:** early development. The command runs, but the crawler is not built yet.

## How it will work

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
```

## Run

```bash
strategy-agent https://example.com
```

## Test

```bash
ruff check .
pytest
```

## Roadmap

- [x] Project skeleton, tests and CI
- [ ] Stage 1: crawler that produces `site-map.json`
- [ ] Stage 2: context questions and Claude call
- [ ] Stage 3: evidence links and Markdown output
- [ ] Stage 4: full test suite
- [ ] Stage 5: sample outputs and demo

## Responsible use

Only run this against sites you own or have permission to test.

## Licence

[MIT](LICENSE)
