"""Run this to check the server's input checks (offline) and, if the internet works, one real lookup.
    .venv/bin/python selftest.py
"""
import sys
import server

fails = 0
def check(name, ok):
    global fails
    print(("PASS " if ok else "FAIL ") + name)
    fails += 0 if ok else 1

def raises(fn, *a, **k):
    try:
        fn(*a, **k)
    except ValueError:
        return True
    except Exception:
        return False
    return False

check("rejects a code that is not 3 letters", raises(server.get_rate, "EURO", "USD"))
check("rejects a code with injected characters", raises(server.get_rate, "EUR", "USD&base=GBP"))
check("rejects a path-like code", raises(server.convert, 1, "../x", "USD"))
check("rejects a bad date format", raises(server.get_rate, "EUR", "USD", "17-11-2023"))
check("rejects a future date", raises(server.get_rate, "EUR", "USD", "2999-01-01"))
check("rejects a date before 1999", raises(server.get_rate, "EUR", "USD", "1990-01-01"))
check("rejects start after end", raises(server.rate_series, "EUR", "USD", "2023-12-01", "2023-11-01"))
check("rejects a range over 366 days", raises(server.rate_series, "EUR", "USD", "2020-01-01", "2023-01-01"))
check("rejects too many symbols", raises(server.get_rate, "EUR", ",".join(["USD"] * 21)))
check("same-currency convert needs no network", server.convert(5, "usd", "USD")["result"] == 5.0)

try:
    r = server.get_rate("EUR", "USD", "2023-11-17")
    check("live lookup: EUR/USD on 2023-11-17 is about 1.087", abs(r["rates"]["USD"] - 1.0872) < 0.002)
    s = server.rate_series("EUR", "USD", "2023-11-01", "2023-11-30")
    check("live series returns a summary", s["working_days"] >= 15 and s["min"] <= s["max"])
except RuntimeError as e:
    print("SKIP live checks (no internet or service unreachable):", e)

print("All checks passed." if not fails else f"{fails} check(s) failed.")
sys.exit(1 if fails else 0)
