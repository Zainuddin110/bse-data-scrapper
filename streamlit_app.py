"""Streamlit dashboard for BSE Top Gainers. Run: streamlit run streamlit_app.py"""
import json
import os
import subprocess
import sys
import threading
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

from scraper import URL

HERE = Path(__file__).parent
IST = timezone(timedelta(hours=5, minutes=30))
MIN_GAP = 60  # seconds between scrapes, whatever the user clicks

st.set_page_config(page_title="BSE Top Gainers", page_icon="📈", layout="wide")
st.markdown("""<style>
.block-container {padding-top: 2rem; max-width: 1200px;}
.hero {background: linear-gradient(120deg,#0b2341,#1b4f80); color:#fff;
       padding: 1.4rem 1.6rem; border-radius: 12px; margin-bottom: 1rem;}
.hero h1 {color:#fff; margin:0; padding:0; font-size:1.8rem;}
.hero p {margin:.35rem 0 0; opacity:.85;}
[data-testid="stMetric"] {background:#f3f6f9; border:1px solid #e1e7ee;
       border-radius:10px; padding:.8rem 1rem;}
</style>""", unsafe_allow_html=True)


@st.cache_resource
def store():
    """Shared by all browser sessions, so only one scrape runs at a time."""
    return {"lock": threading.Lock(), "rows": [], "updated": None,
            "attempted": None, "error": None}


def run_scraper():
    # A separate process avoids Playwright / Streamlit event-loop clashes on Windows.
    proc = subprocess.run(
        [sys.executable, str(HERE / "scraper.py"), "--json"],
        capture_output=True, text=True, encoding="utf-8", timeout=240,
        env={**os.environ, "PYTHONIOENCODING": "utf-8"})
    if proc.returncode != 0:
        lines = proc.stderr.strip().splitlines()
        raise RuntimeError(lines[-1] if lines else "Scraper failed")
    return json.loads(proc.stdout)


def get_data(max_age):
    s = store()
    with s["lock"]:
        if s["attempted"] is None or time.monotonic() - s["attempted"] >= max_age:
            try:
                with st.spinner("Fetching live data from BSE..."):
                    s["rows"] = run_scraper()
                s["updated"], s["error"] = datetime.now(IST), None
            except Exception as exc:  # keep the last good data
                s["error"] = str(exc)
            s["attempted"] = time.monotonic()
        return dict(s)


with st.sidebar:
    st.header("Controls")
    auto = st.toggle("Auto-refresh", value=True)
    interval = st.select_slider("Refresh every (seconds)", [60, 120, 300], value=60,
                                disabled=not auto)
    if st.button("Refresh now", width="stretch"):
        s = store()
        if s["attempted"] and time.monotonic() - s["attempted"] < MIN_GAP:
            st.toast("Data is under a minute old. Try again shortly.")
        else:
            s["attempted"] = None
    st.divider()
    search = st.text_input("Search code, symbol or company").strip()
    min_change = st.slider("Minimum % change", 0.0, 20.0, 0.0, 0.5)
    st.caption(f"[Source: BSE India]({URL})")

st.markdown('<div class="hero"><h1>BSE Top Gainers</h1>'
            '<p>Equity market movers scraped from BSE India</p></div>',
            unsafe_allow_html=True)


@st.fragment(run_every=interval if auto else None)
def dashboard():
    # With auto-refresh off, only the first load and "Refresh now" scrape.
    data = get_data(interval - 5 if auto else float("inf"))
    if data["error"]:
        st.error(f"Latest scrape failed: {data['error']}"
                 + (" Showing older data." if data["rows"] else ""))
    if not data["rows"]:
        st.info("No data yet.")
        return

    df = pd.DataFrame(data["rows"])
    st.caption(f"Last successful scrape: {data['updated']:%d %b %Y, %H:%M:%S} IST")

    top = df.loc[df["pct_change"].idxmax()]
    a, b, c, d = st.columns(4)
    a.metric("Stocks listed", len(df))
    b.metric("Top gainer", top["symbol"] or top["name"], f"{top['pct_change']:+.2f}%")
    c.metric("Median change", f"{df['pct_change'].median():.2f}%")
    d.metric("Up 10% or more", int((df["pct_change"] >= 10).sum()))

    view = df[df["pct_change"] >= min_change]
    if search:
        text = view[["code", "symbol", "name"]].agg(" ".join, axis=1)
        view = view[text.str.contains(search, case=False, regex=False)]

    table_tab, chart_tab = st.tabs(["Table", "Top 10 chart"])
    with table_tab:
        if view.empty:
            st.info("No stocks match the filters.")
        else:
            st.dataframe(
                view, hide_index=True, width="stretch", height=520,
                column_order=["code", "symbol", "name", "ltp", "pct_change"],
                column_config={
                    "code": "Security Code",
                    "symbol": "Symbol",
                    "name": st.column_config.TextColumn("Company Name", width="large"),
                    "ltp": st.column_config.NumberColumn("LTP (₹)", format="%.2f"),
                    "pct_change": st.column_config.ProgressColumn(
                        "% Change", format="%.2f%%", min_value=0,
                        max_value=max(float(df["pct_change"].max()), 1.0)),
                })
            st.download_button("Download CSV", view.to_csv(index=False),
                               "bse_top_gainers.csv", "text/csv")
    with chart_tab:
        if view.empty:
            st.info("No stocks match the filters.")
        else:
            best = view.nlargest(10, "pct_change").copy()
            best["label"] = best["symbol"].where(best["symbol"] != "", best["name"])
            chart = alt.Chart(best).mark_bar(color="#188a50", cornerRadiusEnd=4).encode(
                x=alt.X("pct_change:Q", title="% change"),
                y=alt.Y("label:N", sort="-x", title=None),
                tooltip=["code", "name", "ltp", "pct_change"],
            ).properties(height=420)
            st.altair_chart(chart, width="stretch")


dashboard()
