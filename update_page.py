"""Puts the newest closing prices into index.html, so that the page keeps working without Claude.

    python update_page.py               the page that lies beside this file
    python update_page.py other.html    another copy

Needs Python 3.8 or newer and nothing else. All chances are worked out inside the page; this program only fetches prices from Yahoo and writes them into the page.
It places no orders, reads no account and changes no other file.
"""
import json, os, re, sys, time
from datetime import date, timedelta
from pathlib import Path
from urllib.parse import quote
from urllib.request import Request, urlopen

INDEX = {"S&P 500": "^GSPC", "Nasdaq 100": "^NDX", "Korea": "^KS11", "Taiwan": "^TWII", "Japan": "^N225", "Hong Kong": "^HSI", "Indonesia": "^JKSE",
         "Turkey": "XU100.IS", "Brazil": "^BVSP", "Germany": "^GDAXI", "United Kingdom": "^FTAS", "India": "^BSESN"}      # every other name in the page is the share's own symbol
DIGITS = "0123456789abcdefghijklmnopqrstuvwxyz"
START = date(1970, 1, 1)


def fetch(symbol, first):
    """Finished daily closes from the day number `first` on: {day number: close}."""
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{quote(symbol)}?period1={(first - 2) * 86400}&period2={int(time.time()) + 86400}&interval=1d"
    for attempt in range(4):
        try:
            with urlopen(Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=40) as answer:
                chart = json.load(answer)["chart"]["result"][0]
            break
        except Exception as problem:
            if attempt == 3:
                raise RuntimeError(f"no prices ({type(problem).__name__})")
            time.sleep(2 + 3 * attempt)
    meta, now = chart["meta"], time.time()
    day = lambda moment: int((moment + meta["gmtoffset"]) // 86400)
    closes = {day(t): c for t, c in zip(chart["timestamp"], chart["indicators"]["quote"][0]["close"]) if c}
    closes.setdefault(day(meta["regularMarketTime"]), meta["regularMarketPrice"])      # a finished day whose row is still empty
    trading = meta["currentTradingPeriod"]["regular"]
    if trading["start"] <= now < trading["end"] + 5400:      # still being traded, or shut for less than an hour and a half: no settled close yet
        closes.pop(day(now), None)
    return {d: closes[d] for d in sorted(closes) if d >= first}


def days_of(entry):
    number = (date.fromisoformat(entry["first"]) - START).days
    out = []
    for gap in entry["gaps"]:
        number += int(gap, 36)
        out.append(number)
    return out


def pack(entry, closes):
    """The page keeps the days as gaps, one sign each, and the closes beside them."""
    days = list(closes)
    entry["gaps"] = "".join(DIGITS[b - a] for a, b in zip([days[0]] + days, days))
    entry["first"] = str(START + timedelta(days[0]))
    entry["close"] = [round(float(v), 2 if v >= 100 else 3) for v in closes.values()]


def main(page):
    text = page.read_text(encoding="utf-8")
    sp = re.search(r"const BUILT=\{first:'([\d-]+)',gaps:'(\w+)',close:\[([\d.,]+)\]\};", text)
    more = re.search(r"const MORE=(\{.*\});\n", text)
    if not sp or not more:
        sys.exit("This file is not the market page, nothing was changed.")
    entries = json.loads(more[1])
    entries["S&P 500"] = {"first": sp[1], "gaps": sp[2], "close": [float(v) for v in sp[3].split(",")]}
    newest, failed = {}, []
    for name, entry in entries.items():
        old = days_of(entry)
        try:
            closes = fetch(INDEX.get(name, name), old[0])
            if name == "S&P 500":      # an index has no share splits: keep what is there and add the new days
                closes = {**dict(zip(old, entry["close"])), **{d: c for d, c in closes.items() if d > old[-1]}}
            if len(closes) < .97 * len(old) or max(closes) < old[-1]:
                raise RuntimeError("fewer prices than the page already has")
            pack(entry, closes)
            newest[name] = max(closes)
            print(f"{name:15s} up to {START + timedelta(max(closes))}, {len(closes) - len(old):+d} days, last close {entry['close'][-1]:,}")
        except Exception as problem:
            failed.append(name)
            print(f"{name:15s} kept as it was: {problem}")
        time.sleep(.3)
    if not newest:
        sys.exit("No prices could be fetched, nothing was changed.")
    s = entries.pop("S&P 500")
    built = f"const BUILT={{first:'{s['first']}',gaps:'{s['gaps']}',close:[{','.join(f'{v:.2f}' for v in s['close'])}]}};"
    text = text.replace(sp[0], built).replace(more[0], f"const MORE={json.dumps(entries, separators=(',', ':'))};\n")
    fresh = page.with_suffix(".new")
    fresh.write_text(text, encoding="utf-8")
    os.replace(fresh, page)
    print(f"\n{page.name} now holds prices up to {START + timedelta(max(newest.values()))}." + (f" Not updated: {', '.join(failed)}." if failed else "") + " Open it in any browser.")


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent / "index.html")
