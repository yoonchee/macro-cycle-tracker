"""Prices — the denominator question. No key required.

Gold is the measuring stick: every currency and index is also stored priced in
gold, because that is the comparison Dalio's framework actually turns on.
"""
import sys
import time

import yfinance as yf

TICKERS = {
    "GC=F":    "mkt.gold_usd",     # gold futures, USD/oz
    "^GSPC":   "mkt.spx",
    "^KS11":   "mkt.kospi",
    "^N225":   "mkt.nikkei",
    "KRW=X":   "fx.usdkrw",
    "JPY=X":   "fx.usdjpy",
    "CNY=X":   "fx.usdcny",
    "EURUSD=X":"fx.eurusd",
    "DX-Y.NYB":"fx.dxy",
    "BTC-USD": "mkt.btc_usd",
}

RETRIES = 2


def _download(tickers, period):
    # threads=False: yfinance's threaded download shares a SQLite timezone
    # cache across workers, and a contended write drops that ticker with only a
    # printed "database is locked" — no exception, just a missing column.
    return yf.download(tickers, period=period, interval="1d", progress=False,
                       auto_adjust=False, group_by="ticker", threads=False)


def _closes(data, tic):
    try:
        return data[tic]["Close"].dropna()
    except (KeyError, TypeError):
        return None


def fetch_all(period="5y"):
    out, pending = [], list(TICKERS)
    for attempt in range(RETRIES + 1):
        if attempt:
            time.sleep(5 * attempt)
        data = _download(pending, period)
        missing = []
        for tic in pending:
            col = _closes(data, tic)
            if col is None or col.empty:
                missing.append(tic)
                continue
            out += [{"series": TICKERS[tic], "date": d.date().isoformat(),
                     "value": float(v), "source": "yfinance"}
                    for d, v in col.items()]
        pending = missing
        if not pending:
            break
    if pending:
        # Not fatal here: snapshot.py's staleness check decides whether a gap
        # matters. But say which ticker it was, so the failure is legible.
        print(f"market: no data for {', '.join(pending)} after "
              f"{RETRIES + 1} attempts", file=sys.stderr)
    return out
