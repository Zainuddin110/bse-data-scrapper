"""Flask frontend with a small cache so BSE is not hit on every page load."""
import threading
import time
from datetime import datetime, timedelta, timezone

from flask import Flask, jsonify, render_template

from scraper import URL, scrape_gainers

CACHE_SECONDS = 60
IST = timezone(timedelta(hours=5, minutes=30))

app = Flask(__name__)
lock = threading.Lock()
cache = {"rows": [], "updated": None, "attempted": None, "error": None}


def get_data():
    with lock:  # one browser at a time
        last = cache["attempted"]
        if last is None or time.monotonic() - last >= CACHE_SECONDS:
            try:
                cache["rows"] = scrape_gainers()
                cache["updated"] = datetime.now(IST).strftime("%d %b %Y, %H:%M:%S IST")
                cache["error"] = None
            except Exception as exc:  # keep showing the last good data
                app.logger.exception("Scrape failed")
                cache["error"] = str(exc).splitlines()[0]
            cache["attempted"] = time.monotonic()
        return {k: cache[k] for k in ("rows", "updated", "error")}


@app.route("/")
def index():
    return render_template("index.html", source=URL, refresh=CACHE_SECONDS, **get_data())


@app.route("/api/gainers")
def api():
    data = get_data()
    return jsonify(data), (200 if data["rows"] else 503)


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000)
