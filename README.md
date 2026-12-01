# BSE Top Gainers scraper

## Run
    python -m venv .venv
    source .venv/bin/activate        # Windows: .venv\Scripts\activate
    pip install -r requirements.txt
    playwright install chromium
    python test_parser.py            # offline check
    python scraper.py                # live check, prints rows
    python app.py                    # open http://127.0.0.1:5000

## Streamlit dashboard
    streamlit run streamlit_app.py   # open http://localhost:8501
The Flask app (`app.py`) remains as the plain HTML/CSS version.
Full company names come from the stock link when present; otherwise the table text is shown.

## How it works
1. Playwright opens the page in a real browser window (off-screen by default) so the page's JavaScript runs.
2. It polls every frame until numeric table rows appear and the row count is stable.
3. BeautifulSoup picks the table by header text (not brittle XPaths) and extracts the fields.
4. Flask caches results for 60 s and serves `/` (HTML) and `/api/gainers` (JSON).

## Settings (environment variables)
- `BROWSER_MODE=offscreen` (default) keeps the window off the screen; `visible` shows it;
  `headless` opens no window (more likely to be blocked).
- `BROWSER_CHANNEL=chrome` or `msedge` uses your installed browser.

## Troubleshooting
If it fails, open `debug/page.png` and `debug/page.html`.
- "Access Denied": try `BROWSER_CHANNEL=chrome`, a normal home connection, and wait before retrying.
- Table visible but not parsed: add its header spellings to `ALIASES` in `scraper.py`.

## Limitations
- Full company name extraction is not yet verified against the live page.
- Reads only the rows present in the page; further pages of a paginated table are not followed.
- A header placed in a separate table from its rows is not handled.
- Check BSE's terms of use and keep the request rate low.
