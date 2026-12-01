"""Scrape BSE 'Top Gainers' (Equity) with Playwright + BeautifulSoup."""
import json
import os
import re
import sys
import time
from pathlib import Path
from urllib.parse import unquote

from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright

URL = ("https://www.bseindia.com/markets/equity/EQReports/"
       "mktwatchR.html?filter=gainer*all$all$")

# Accepted header spellings, after normalisation.
ALIASES = {
    "code": ("securitycode", "scripcode", "symbol", "securityid", "code"),
    "name": ("companyname", "securityname", "scripname", "company", "security"),
    "ltp": ("ltp", "currentprice", "lasttradeprice", "lasttradedprice"),
    "pct": ("%change", "%chg", "change%", "chg%", "percentchange"),
}
DEBUG_DIR = Path(__file__).parent / "debug"


STOCK_LINK = re.compile(r"stock-share-price/([^/]+)/[^/]+/(\d{6})", re.I)


class ScrapeError(RuntimeError):
    pass


def _clean(cell):
    return " ".join(cell.get_text(" ", strip=True).split())


def _norm(text):
    text = re.sub(r"\(.*?\)", "", text.lower())  # drop units such as (Rs.)
    return re.sub(r"[^a-z0-9%]", "", text)


def _number(text):
    try:
        return float(text.replace(",", "").replace("%", "").strip())
    except ValueError:
        return None


def _map_columns(headers):
    columns = {}
    for field, names in ALIASES.items():
        for alias in names:
            if alias in headers:
                columns[field] = headers.index(alias)
                break
    has_identity = "code" in columns or "name" in columns
    return columns if has_identity and {"ltp", "pct"} <= columns.keys() else None


def _name_from_slug(slug):
    """'sample-industries-ltd' -> 'Sample Industries Ltd'."""
    return " ".join(w.capitalize() for w in unquote(slug).split("-") if w)


def parse_gainers(html):
    """Return the rows of the first table whose headers match the gainers table."""
    soup = BeautifulSoup(html, "html.parser")
    for table in soup.find_all("table"):
        # Only this table's own rows, not rows of nested layout tables.
        rows = [tr for tr in table.find_all("tr")
                if tr.find_parent("table") is table]
        columns, results = None, []
        for tr in rows:
            cells = tr.find_all(["th", "td"], recursive=False)
            if columns is None:
                columns = _map_columns([_norm(_clean(c)) for c in cells])
                continue
            if len(cells) <= max(columns.values()):
                continue
            values = {k: _clean(cells[i]) for k, i in columns.items()}
            ltp, pct = _number(values["ltp"]), _number(values["pct"])
            if ltp is None or pct is None:  # placeholders, {{templates}}, footers
                continue
            code, name = values.get("code", ""), values.get("name", "")
            symbol, company = name, ""
            for a in tr.find_all("a", href=True):
                link = STOCK_LINK.search(a["href"])
                if link:
                    company = _name_from_slug(link.group(1))
                found = link.group(2) if link else None
                if not found:
                    plain = re.search(r"(?<!\d)\d{6}(?!\d)", a["href"])
                    found = plain.group() if plain else None
                if found:
                    code = code or found
                    break
            results.append({"code": code, "symbol": symbol,
                            "name": company or name,
                            "ltp": ltp, "pct_change": pct})
        if results:
            return results
    return []


def scrape_gainers(timeout=45):
    # offscreen (default) | visible | headless
    mode = os.getenv("BROWSER_MODE", "offscreen").lower()
    channel = os.getenv("BROWSER_CHANNEL") or None  # e.g. "chrome" or "msedge"
    with sync_playwright() as p:
        args = ["--window-position=-32000,-32000"] if mode == "offscreen" else []
        browser = p.chromium.launch(headless=mode == "headless", channel=channel,
                                    args=args)
        try:
            page = browser.new_page(locale="en-IN", timezone_id="Asia/Kolkata",
                                    viewport={"width": 1366, "height": 900})
            response = page.goto(URL, wait_until="domcontentloaded",
                                 timeout=timeout * 1000)
            # Explicit wait: poll until numeric rows exist and stop changing.
            deadline, previous = time.monotonic() + timeout, 0
            while time.monotonic() < deadline:
                page.wait_for_timeout(1500)
                best = []
                for frame in page.frames:
                    try:
                        found = parse_gainers(frame.content())
                    except Exception:  # frame navigated or detached mid-read
                        continue
                    if len(found) > len(best):
                        best = found
                if best and len(best) == previous:
                    DEBUG_DIR.mkdir(exist_ok=True)
                    (DEBUG_DIR / "last_success.html").write_text(
                        "\n".join(f.content() for f in page.frames), encoding="utf-8")
                    return best
                previous = len(best)
            DEBUG_DIR.mkdir(exist_ok=True)
            (DEBUG_DIR / "page.html").write_text(page.content(), encoding="utf-8")
            page.screenshot(path=str(DEBUG_DIR / "page.png"), full_page=True)
            status = response.status if response else "unknown"
            raise ScrapeError(f"Gainers table not found (HTTP {status}). "
                              "See the debug/ folder.")
        finally:
            browser.close()


if __name__ == "__main__":
    if "--json" in sys.argv:  # used by the Streamlit app
        try:
            print(json.dumps(scrape_gainers()))
        except Exception as exc:
            sys.exit(str(exc).splitlines()[0])
    else:
        for row in scrape_gainers():
            print(row)
