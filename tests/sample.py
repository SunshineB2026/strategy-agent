"""A strategy for the practice shop in conftest.py, in the form Claude returns."""

from strategy_agent.strategy import Journey, Risk, Strategy, TestArea, TestCase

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
        functional=TestArea(
            priority="Must",
            approach="Automate the contact and browsing journeys, including error cases.",
            tools=["Playwright", "pytest"],
            cases=[
                TestCase(
                    title="Send a valid message",
                    focus="Contact form",
                    priority="Must",
                    steps=[
                        "Open the Contact page",
                        "Enter a valid email address and a message",
                        "Select Send message",
                    ],
                    expected="A confirmation appears and the message reaches the test inbox.",
                    evidence=["P3", "A2"],
                ),
                TestCase(
                    title="Reject a missing email address",
                    focus="Contact form",
                    priority="Must",
                    steps=[
                        "Open the Contact page",
                        "Enter a message but no email address",
                        "Select Send message",
                    ],
                    expected="The form is not sent and the error says an email address is needed.",
                    evidence=["P3"],
                ),
                TestCase(
                    title="Show offers without errors",
                    focus="Offers page",
                    priority="Must",
                    steps=[
                        "Open the Offers page with the browser console open",
                        "Check every offer image",
                    ],
                    expected="All images load and the console shows no errors.",
                    evidence=["P2"],
                ),
                TestCase(
                    title="Move through the item pages",
                    focus="Item list",
                    priority="Should",
                    steps=["Open the first page of items", "Open pages 2 and 3"],
                    expected="Each page shows different items, with none repeated.",
                    evidence=["P4", "P5", "P6"],
                ),
            ],
        ),
        integration=TestArea(
            priority="Could",
            approach=(
                "The crawler saw one stock API call, but the team has not said which service owns "
                "it. Add cases once that is known."
            ),
            tools=[],
            cases=[],
        ),
        performance=TestArea(
            priority="Should",
            approach="Measure the main pages against the published Core Web Vitals thresholds.",
            tools=["Lighthouse"],
            cases=[
                TestCase(
                    title="Home page loads quickly on a phone",
                    focus="Largest Contentful Paint",
                    priority="Should",
                    steps=[
                        "Run Lighthouse with the mobile profile five times",
                        "Take the middle result",
                    ],
                    expected="Largest Contentful Paint is 2.5 seconds or less.",
                    evidence=["P1"],
                ),
            ],
        ),
        security=TestArea(
            priority="Must",
            approach="Use passive checks, and test the contact form only in a test environment.",
            tools=["OWASP ZAP"],
            cases=[
                TestCase(
                    title="Contact form treats code as plain text",
                    focus="Script injection",
                    priority="Must",
                    steps=[
                        "In the test environment, enter a script tag as the message",
                        "Send it and open the message in the inbox",
                    ],
                    expected="The script appears as text and does not run.",
                    evidence=["P3"],
                ),
                TestCase(
                    title="Repeated messages are limited",
                    focus="Spam and flooding",
                    priority="Could",
                    steps=["In the test environment, send 50 messages in a minute"],
                    expected="Later messages are refused with a clear explanation.",
                    evidence=[],
                ),
            ],
        ),
        accessibility=TestArea(
            priority="Should",
            approach="Scan every page, then test by hand with a keyboard and screen reader.",
            tools=["axe-core", "NVDA"],
            cases=[
                TestCase(
                    title="Complete the contact form by keyboard",
                    focus="2.1.1 Keyboard",
                    priority="Must",
                    steps=[
                        "Open the Contact page",
                        "Use only Tab, typing and Enter to send a message",
                    ],
                    expected="Every field and the button can be reached, and focus is visible.",
                    evidence=["P3"],
                ),
                TestCase(
                    title="Offer images have descriptions",
                    focus="1.1.1 Non-text Content",
                    priority="Should",
                    steps=["Open the Offers page with a screen reader", "Move to each image"],
                    expected="Each image is read out with a useful description.",
                    evidence=["P2"],
                ),
            ],
        ),
        privacy=TestArea(
            priority="Should",
            approach="Follow an email address from the form to where it is stored.",
            tools=["Browser developer tools"],
            cases=[
                TestCase(
                    title="Email addresses stay out of web addresses",
                    focus="Customer email address",
                    priority="Must",
                    steps=["Open the network tab", "Send a message from the Contact page"],
                    expected="No request has the email address in its web address.",
                    evidence=["P3"],
                )
            ],
        ),
        compatibility=TestArea(
            priority="Could",
            approach="Not planned yet, because the team has not said which browsers customers use.",
            tools=[],
            cases=[],
        ),
        content=TestArea(
            priority="Should",
            approach="Check every link and page title after each release.",
            tools=["Playwright"],
            cases=[
                TestCase(
                    title="No links lead to missing pages",
                    focus="Old page link",
                    priority="Should",
                    steps=["Open each link on the home page"],
                    expected="Every link opens a working page.",
                    evidence=["P1", "P7"],
                )
            ],
        ),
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
