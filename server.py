"""fx-rates: an MCP server for official ECB reference exchange rates (Frankfurter API, no key needed).

Tools: list_currencies, get_rate, convert, rate_series.
Why it is safe to run: it only talks to one fixed host (api.frankfurter.dev) over HTTPS, validates every
currency code and date before sending anything, caps date ranges, and never reads or writes files.
Rates are ECB euro reference rates published on working days around 16:00 CET; a weekend or holiday date
returns the previous working day's rate, and the answer always shows the date the rate really belongs to.
"""
import json
import re
import urllib.error
import urllib.request
from datetime import date, datetime

from mcp.server.fastmcp import FastMCP

BASE = "https://api.frankfurter.dev/v1"
FIRST_DATE = date(1999, 1, 4)      # first ECB reference rate
MAX_RANGE_DAYS = 366
MAX_POINTS = 60                    # points returned by rate_series (the summary always uses all days)
CODE = re.compile(r"^[A-Z]{3}$")

mcp = FastMCP("fx-rates")
_cache: dict = {}


def _code(value: str, label: str) -> str:
    v = str(value).strip().upper()
    if not CODE.match(v):
        raise ValueError(f"{label} must be a 3-letter currency code such as EUR or USD, got {value!r}.")
    return v


def _day(value: str, label: str) -> str:
    v = str(value).strip().lower()
    if v == "latest":
        return "latest"
    try:
        d = datetime.strptime(v, "%Y-%m-%d").date()
    except ValueError:
        raise ValueError(f"{label} must look like 2023-11-17 or be 'latest', got {value!r}.")
    if d < FIRST_DATE:
        raise ValueError(f"{label} is before {FIRST_DATE}, when ECB reference rates start.")
    if d > date.today():
        raise ValueError(f"{label} is in the future.")
    return d.isoformat()


def _get(path: str) -> dict:
    if path in _cache:
        return _cache[path]
    req = urllib.request.Request(BASE + path, headers={"User-Agent": "fx-rates-mcp/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            data = json.load(r)
    except urllib.error.HTTPError as e:
        raise ValueError(f"The rates service answered {e.code}. Check the currency codes and dates.")
    except Exception as e:
        raise RuntimeError(f"Could not reach the rates service: {e}")
    if len(_cache) < 500:
        _cache[path] = data
    return data


@mcp.tool()
def list_currencies() -> dict:
    """List the currency codes the ECB publishes rates for, with their names."""
    return _get("/currencies")


@mcp.tool()
def get_rate(base: str, symbols: str, on_date: str = "latest") -> dict:
    """Exchange rate(s) from a base currency on a date.

    base: currency code, e.g. EUR. symbols: comma-separated codes, e.g. "USD,CAD". on_date: YYYY-MM-DD or "latest".
    Returns the rates (units of each symbol per 1 unit of base) and the date the rate really belongs to."""
    b = _code(base, "base")
    syms = [_code(s, "symbols") for s in str(symbols).split(",") if s.strip()]
    if not syms or len(syms) > 20:
        raise ValueError("Give between 1 and 20 currency codes in symbols.")
    d = _day(on_date, "on_date")
    data = _get(f"/{d}?base={b}&symbols={','.join(syms)}")
    return {"base": data["base"], "rate_date": data["date"], "requested_date": d, "rates": data["rates"],
            "note": "Rate date can differ from the requested date on weekends and holidays (previous working day)."}


@mcp.tool()
def convert(amount: float, from_currency: str, to_currency: str, on_date: str = "latest") -> dict:
    """Convert an amount between two currencies at the ECB reference rate for a date."""
    a, f, t = float(amount), _code(from_currency, "from_currency"), _code(to_currency, "to_currency")
    if f == t:
        return {"amount": a, "from": f, "to": t, "result": a, "rate": 1.0, "rate_date": None}
    d = _day(on_date, "on_date")
    data = _get(f"/{d}?base={f}&symbols={t}")
    rate = data["rates"][t]
    return {"amount": a, "from": f, "to": t, "rate": rate, "result": round(a * rate, 4), "rate_date": data["date"]}


@mcp.tool()
def rate_series(base: str, symbol: str, start: str, end: str) -> dict:
    """Daily rates for one currency pair between two dates (at most 366 days).

    Returns a summary over every working day (first, last, min, max, mean, % change) plus at most 60 evenly spaced points."""
    b, s = _code(base, "base"), _code(symbol, "symbol")
    d0, d1 = _day(start, "start"), _day(end, "end")
    if "latest" in (d0, d1):
        raise ValueError("start and end must be real dates for a series.")
    if d0 > d1:
        raise ValueError("start must not be after end.")
    if (date.fromisoformat(d1) - date.fromisoformat(d0)).days > MAX_RANGE_DAYS:
        raise ValueError(f"Range is longer than {MAX_RANGE_DAYS} days.")
    data = _get(f"/{d0}..{d1}?base={b}&symbols={s}")
    rows = sorted((k, v[s]) for k, v in data["rates"].items())
    if not rows:
        raise ValueError("No rates in that range.")
    vals = [v for _, v in rows]
    step = max(1, -(-len(rows) // MAX_POINTS))
    return {"base": b, "symbol": s, "working_days": len(rows), "first": rows[0], "last": rows[-1],
            "min": min(vals), "max": max(vals), "mean": round(sum(vals) / len(vals), 6),
            "change_percent": round((vals[-1] / vals[0] - 1) * 100, 3), "points": rows[::step]}


if __name__ == "__main__":
    mcp.run()
