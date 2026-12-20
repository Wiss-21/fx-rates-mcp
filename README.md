# fx-rates (MCP server)

A small, general MCP server that gives Claude official **ECB euro reference exchange rates** (via the free Frankfurter API, no key). Built because I needed historical rates for a price comparison and wanted Claude to look them up itself instead of me pasting numbers.

| Tool | What it does |
|---|---|
| `list_currencies` | currency codes with names |
| `get_rate(base, symbols, on_date)` | rate(s) on a date or `latest`; shows the date the rate really belongs to |
| `convert(amount, from_currency, to_currency, on_date)` | converts an amount |
| `rate_series(base, symbol, start, end)` | daily series up to 366 days: summary of all days plus at most 60 points |

## Safety, in plain words
- Only one host is ever contacted (`api.frankfurter.dev`, HTTPS). It never reads or writes files.
- Every currency code and date is validated before anything is sent (so a value like `USD&base=GBP` is refused, not passed on). Date ranges are capped.
- Rates are daily ECB reference rates, **not** what a bank or card charges. Weekends and holidays return the previous working day (the answer shows the real date).

`selftest.py` checks the refusals offline and does two live lookups if the internet works.

## Install (Mac Terminal)
```
cd ~/Desktop/"Personal Projects"/fx-rates-mcp
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python selftest.py
.venv/bin/python add_to_claude_desktop.py
```
Then fully quit and reopen Claude Desktop. Ask: "What was 1 EUR in Hong Kong dollars on 17 November 2023?"
