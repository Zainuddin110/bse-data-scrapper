"""Offline test on SAMPLE markup (invented values, not real BSE data)."""
from scraper import parse_gainers

SAMPLE = """
<table><tr><td>
 <table>
  <thead><tr><th>Security Code</th><th>Security Name</th><th>LTP (Rs.)</th><th>Change</th><th>% Change</th></tr></thead>
  <tbody>
   <tr><td>{{x.code}}</td><td>{{x.name}}</td><td>{{x.ltp}}</td><td></td><td>{{x.pct}}</td></tr>
   <tr><td>000001</td><td>SAMPLE ONE</td><td>1,234.50</td><td>100.00</td><td>8.81</td></tr>
   <tr><td>000002</td><td>SAMPLE TWO</td><td>99.10</td><td>4.00</td><td>4.21</td></tr>
  </tbody>
 </table>
</td></tr></table>
"""
LINK_ONLY = """
<table><tr><th>Security Name</th><th>LTP</th><th>% Change</th></tr>
<tr><td><a href="/stock-share-price/sample-three-ltd/smpl/000003/">SAMPLE THREE</a></td><td>10.00</td><td>1.00</td></tr></table>
"""

rows = parse_gainers(SAMPLE)
assert rows == [
    {"code": "000001", "symbol": "SAMPLE ONE", "name": "SAMPLE ONE", "ltp": 1234.5, "pct_change": 8.81},
    {"code": "000002", "symbol": "SAMPLE TWO", "name": "SAMPLE TWO", "ltp": 99.1, "pct_change": 4.21},
], rows
assert parse_gainers(LINK_ONLY)[0]["code"] == "000003"
assert parse_gainers("<p>Access Denied</p>") == []
row = parse_gainers(LINK_ONLY)[0]
assert (row["name"], row["symbol"]) == ("Sample Three Ltd", "SAMPLE THREE"), row
print("All parser tests passed")
