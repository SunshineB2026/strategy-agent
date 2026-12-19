"""A strategy for the practice shop in conftest.py, in the form Claude returns."""

from strategy_agent.strategy import Journey, Risk, Strategy, TestType

ANSWERS = {
    "Who uses this site, and roughly how many people?": "About 2,000 customers a month",
    "Which journeys must never break?": "Contacting us and browsing items",
}


def sample_strategy() -> Strategy:
    return Strategy(
        site_type="Small online shop",
        summary=(
            "This is a small shop where customers browse items and get in touch through a contact "
            "form. The Offers page already has a script error and a missing image, so start there. "
            "The contact form comes next, because the team says it must never break. Sign-in and "
            "private pages were not visited and need a separate look."
        ),
        in_scope=[
            "Home page and item listing",
            "Contact form, including validation",
            "Offers page",
            "Stock API call made by the home page",
        ],
        out_of_scope=["The external partner site", "Pages blocked by robots.txt"],
        risks=[
            Risk(
                title="Stock figures are missing or wrong on the home page",
                why_it_matters="Customers could try to buy items that are not available.",
                likelihood="Low",
                impact="High",
                how_to_test=(
                    "Return an error, an empty reply and a slow reply from the stock API. Check "
                    "that the home page still loads and shows a clear message."
                ),
                evidence=["P1"],
            ),
            Risk(
                title="Offers page is broken for customers",
                why_it_matters=(
                    "The page throws a script error and an image fails to load, so offers may not "
                    "appear."
                ),
                likelihood="High",
                impact="Medium",
                how_to_test=(
                    "Open the page in Chrome, Firefox and Safari with the console open. Confirm "
                    "the script error is fixed and every image loads."
                ),
                evidence=["P2", "P99"],
            ),
            Risk(
                title="Contact messages are lost",
                why_it_matters=(
                    "The team says this journey must never break, and customers would not know "
                    "their message had failed."
                ),
                likelihood="Medium",
                impact="High",
                how_to_test=(
                    "Send valid, empty, very long and badly formatted entries. Confirm each valid "
                    "message arrives and each invalid one shows a helpful error."
                ),
                evidence=["P3", "A2"],
            ),
            Risk(
                title="The contact form attracts spam",
                why_it_matters="Real messages could be missed among automated ones.",
                likelihood="Medium",
                impact="Low",
                how_to_test="Send repeated messages in a test environment and check for a limit.",
                evidence=[],
            ),
        ],
        test_types=[
            TestType(
                name="Functional",
                priority="Must",
                approach="Automate the contact and browsing journeys, including error cases.",
                tools=["Playwright", "pytest"],
            ),
            TestType(
                name="API",
                priority="Must",
                approach="Check the stock API's replies, errors and response time.",
                tools=["pytest"],
            ),
            TestType(
                name="Accessibility",
                priority="Should",
                approach="Run automated checks on every page, then test by keyboard.",
                tools=["axe-core", "NVDA"],
            ),
            TestType(
                name="Performance",
                priority="Could",
                approach="Measure load times at the expected monthly traffic.",
                tools=["Locust"],
            ),
        ],
        journeys=[
            Journey(
                name="Send a message",
                steps=[
                    "Open the Contact page from the home page",
                    "Enter an email address and a message",
                    "Select Send message",
                    "Confirm the message arrives",
                ],
                evidence=["P3", "A2"],
            ),
            Journey(
                name="Browse items",
                steps=["Open the item list", "Move through the pages of items"],
                evidence=["P1", "A2"],
            ),
        ],
        environments_and_data=[
            "A test environment where contact messages go to a test inbox",
            "A stock API that can be made to fail or respond slowly",
        ],
        entry_criteria=[
            "The build is deployed to the test environment and the home page returns HTTP 200",
            "A test inbox is available",
        ],
        exit_criteria=[
            "All Must tests have run, with no open high-impact defects",
            "No console errors on any page in scope",
            "No critical or serious axe-core issues on any page in scope",
        ],
        open_questions=[
            "What happens after sign-in? The crawler did not log in.",
            "Where do contact messages go, and how quickly should they arrive?",
            "Which browsers and devices do customers use?",
        ],
    )
