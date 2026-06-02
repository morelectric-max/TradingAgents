"""MOR INC. rotating universe selector — feeds the TradingAgents brain only MOR-grade leaders.

Pulls Alpaca's live most-active screener and scores each name against the MOR house standard so the
watchlist ROTATES WITH THE MARKET each run while clearing the gates: high liquidity, high volume,
momentum (price above a rising 50-day MA, not extended), relative strength vs SPY, sector confirmation,
and options flow. Read-only data use (no orders). Reads Alpaca creds from KEYS/alpaca.json.

GATE DATA HONESTY:
  liquidity/volume/price  -> REAL (Alpaca most-actives + snapshots, dollar-volume ranked)
  momentum / 50-MA / RS   -> REAL (Alpaca daily bars)
  sector confirmation     -> PROXY (sector-ETF momentum; needs a symbol->sector map for full fidelity)
  options flow            -> PROXY (Alpaca options chain call/put vol + OI skew).
                             A true unusual-flow signal needs a paid feed (e.g. Unusual Whales) — not yet wired.

    from tradingagents.mor_universe import get_rotating_universe
    tickers = get_rotating_universe(n=5)          # MOR-grade, ranked
    scored  = get_rotating_universe(n=5, detail=True)  # full per-gate scorecard
"""
from __future__ import annotations
import json
import urllib.parse
import urllib.request
from datetime import date, timedelta
from pathlib import Path

ALPACA_KEY = Path(r"F:\A1 MOR INC\KEYS\alpaca.json")
DATA_BASE = "https://data.alpaca.markets"

# MOR-grade thresholds
MIN_PRICE = 20.0              # kill penny / low-float pumps
MIN_DOLLAR_VOL = 50_000_000   # >= $50M/day traded = high liquidity
MAX_EXT_ABOVE_50MA = 0.35     # > 35% above 50-MA = extended / chasing (fails MOR entry)
TOP_SCAN = 100

ETF_BLOCKLIST = {
    "SOXS", "SOXL", "TZA", "TNA", "SQQQ", "TQQQ", "SPXU", "UPRO", "SPXL", "SDOW", "UDOW",
    "BITO", "BITX", "UVXY", "VXX", "SVIX", "LABU", "LABD", "FAS", "FAZ", "YINN", "YANG",
    "NVDL", "NVDD", "TSLL", "TSLQ", "BOIL", "KOLD", "GUSH", "DRIP", "JNUG", "JDST",
    # broad-market / index / sector ETFs — not single-name SEPA leaders
    "SPY", "QQQ", "IWM", "DIA", "VOO", "IVV", "VTI", "VEA", "VWO", "EFA", "EEM", "IEMG",
    "XLK", "XLF", "XLE", "XLV", "XLI", "XLY", "XLP", "XLU", "XLB", "XLRE", "XLC", "SMH", "XBI",
}


def _headers() -> dict:
    c = json.loads(ALPACA_KEY.read_text(encoding="utf-8"))
    return {"APCA-API-KEY-ID": c["apiKey"], "APCA-API-SECRET-KEY": c["secretKey"]}


def _get(path: str, params: dict | None = None) -> dict:
    url = f"{DATA_BASE}{path}"
    if params:
        url += "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers=_headers())
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        raise urllib.error.HTTPError(e.url, e.code, f"{e.reason} @ {path}", e.hdrs, e.fp)


def _daily_closes(symbol: str, limit: int = 70) -> list[float]:
    start = (date.today() - timedelta(days=limit * 2 + 20)).isoformat()
    r = _get(f"/v2/stocks/{symbol}/bars",
             {"timeframe": "1Day", "start": start, "adjustment": "all", "feed": "iex"})
    return [b["c"] for b in (r.get("bars") or [])][-limit:]


def _spy_return(days: int = 60) -> float:
    c = _daily_closes("SPY", days + 5)
    return (c[-1] / c[-days] - 1) if len(c) > days else 0.0


def score_symbol(symbol: str, price: float, dollar_vol: float, spy_ret: float) -> dict:
    """Per-gate MOR scorecard. Returns gate booleans + a pass count."""
    closes = _daily_closes(symbol)
    gates = {"liquidity": dollar_vol >= MIN_DOLLAR_VOL, "price_floor": price >= MIN_PRICE}
    if len(closes) >= 60:
        sma50 = sum(closes[-50:]) / 50
        sma50_prev = sum(closes[-55:-5]) / 50
        ext = price / sma50 - 1
        gates["above_rising_50ma"] = price > sma50 and sma50 > sma50_prev
        gates["not_extended"] = ext <= MAX_EXT_ABOVE_50MA
        gates["rel_strength"] = (closes[-1] / closes[-60] - 1) > spy_ret  # beats SPY
        gates["_ext_above_50ma"] = round(ext * 100, 1)
    else:
        gates["above_rising_50ma"] = gates["not_extended"] = gates["rel_strength"] = False
    # sector / options-flow / GEX are computed only for hard-gate survivors (see enrich step below)
    hard = [k for k in ("liquidity", "price_floor", "above_rising_50ma", "not_extended", "rel_strength")]
    gates["_pass_count"] = sum(1 for k in hard if gates.get(k))
    gates["_mor_grade"] = gates["_pass_count"] == len(hard)
    return gates


def get_rotating_universe(n: int = 5, by: str = "trades", detail: bool = False):
    actives = _get("/v1beta1/screener/stocks/most-actives", {"by": by, "top": TOP_SCAN})
    syms = [a["symbol"] for a in actives.get("most_actives", [])
            if a["symbol"] not in ETF_BLOCKLIST and a["symbol"].isalpha()]
    if not syms:
        return []
    snaps = _get("/v2/stocks/snapshots", {"symbols": ",".join(syms[:100]), "feed": "iex"})
    spy_ret = _spy_return(60)
    rows = []
    for sym, s in (snaps.get("snapshots", snaps) or {}).items():
        bar = (s or {}).get("dailyBar") or {}
        price = bar.get("c") or ((s or {}).get("latestTrade") or {}).get("p")
        vol = bar.get("v")
        if not price or not vol or price < MIN_PRICE:
            continue
        dvol = price * vol
        sc = score_symbol(sym, price, dvol, spy_ret)
        rows.append({"symbol": sym, "price": price, "dollar_vol": dvol, **sc})
    rows = [r for r in rows if r["_mor_grade"]]
    rows.sort(key=lambda r: r["dollar_vol"], reverse=True)
    top = rows[:n]
    if not detail:
        return [r["symbol"] for r in top]
    # enrich the short list with the expensive confirmation signals (sector, flow, GEX)
    from tradingagents.mor_signals import sector_confirm, options_flow, gamma_exposure
    for r in top:
        try:
            r["sector_confirm"] = sector_confirm(r["symbol"])
            r["options_flow"] = options_flow(r["symbol"])
            r["gex"] = gamma_exposure(r["symbol"], spot=r["price"])
        except Exception as e:
            r["enrich_error"] = str(e)[:120]
    return top


if __name__ == "__main__":
    import pprint
    pprint.pp(get_rotating_universe(n=8, detail=True))
