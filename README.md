# BSE Top Gainers Scraper

I built a scraper and two lightweight web views to pull the live Equity Top Gainers list from BSE India and display it cleanly. Because the BSE page loads its market table dynamically via JavaScript and often blocks plain HTTP clients or headless browsers, I used Playwright (running Chromium off-screen by default, with options for visible mode or Chrome/Edge channels) to load the page like a normal browser session, wait until the table rows finish rendering, and hand the HTML off to BeautifulSoup.

Instead of relying on brittle XPaths or fixed column positions, the parser in `scraper.py` scans tables across frames, matches headers against normalized aliases, and pulls security codes and full company names from the stock links alongside the LTP and percentage change. An offline test script (`test_parser.py`) verifies the table parsing against sample markup without hitting the live site.

On top of the scraper, I built both a simple Flask app (`app.py`) with a 60-second in-memory cache and JSON endpoint (`/api/gainers`), and an interactive Streamlit dashboard (`streamlit_app.py`) that runs the scraper in a subprocess to avoid Windows event-loop conflicts with Playwright, letting you filter gainers, inspect a top-10 chart, and export the table to CSV.

I have deployed this project on streamlit as well. https://bse-data-scrapper.streamlit.app/
