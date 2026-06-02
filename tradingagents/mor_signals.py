"""MOR INC. confirmation signals for the universe scorecard — sector, options flow, GEX.

Built on data we already have (Alpaca options/bars + yfinance sector). Honest fidelity notes per
signal; premium-feed upgrades are tracked in MOR_DATA_STACK_TODO.md. Read-only (no orders).

UNVERIFIED until the pipeline first runs — Alpaca options field shapes (greeks/OI keys) may need a
tweak on first live call. Marked here so it isn't mistaken for battle-tested.
"""
from __future__ import annotations
import json
import urllib.parse
import urllib.request
from datetime import date, timedelta
from pathlib import Path

ALPACA_KEY = Path(r"F:\A1 MOR INC\KEYS\alpaca.json")
DATA_BASE = "https://data.alpaca.markets"

# sector -> sector ETF (for sector-momentum confirmation)
SECTOR_ETF = {
    "Technology": "XLK", "Communication Services": "XLC", "Consumer Cyclical": "XLY",
    "Consumer Defensive": "XLP", "Energy": "XLE", "Financial Services": "XLF",
    "Healthcare": "XLV", "Industrials": "XLI", "Basic Materials": "XLB",
    "Real Estate": "XLRE", "Utilities": "XLU",
}


def _headers() -> dict:
    c = json.loads(ALPACA_KEY.read_text(encoding="utf-8"))
    return {"APCA-API-KEY-ID": c["apiKey"], "APCA-API-SECRET-KEY": c["secretKey"]}


def _get(path: str, params: dict | None = None) -> dict:
    url = f"{DATA_BASE}{path}"
    if params:
        url += "?" + urllib.parse.urlencode(params)
    with urllib.request.urlopen(urllib.request.Request(url, headers=_headers()), timeout=30) as r:
        return json.loads(r.read().decode())


# ---- SECTOR (proxy: sector-ETF above rising 50MA) ----
def sector_confirm(symbol: str) -> dict:
    """True when the name's sector ETF is itself in an uptrend. yfinance supplies the sector."""
    try:
        import yfinance as yf
        sector = yf.Ticker(symbol).info.get("sector")
    except Exception:
        sector = None
    etf = SECTOR_ETF.get(sector or "")
    if not etf:
        return {"sector": sector, "etf": None, "confirm": None, "note": "no sector map hit"}
    start = (date.today() - timedelta(days=120)).isoformat()
    bars = _get(f"/v2/stocks/{etf}/bars", {"timeframe": "1Day", "start": start, "feed": "iex"})
    c = [b["c"] for b in (bars.get("bars") or [])]
    if len(c) < 55:
        return {"sector": sector, "etf": etf, "confirm": None}
    sma50, sma50_prev = sum(c[-50:]) / 50, sum(c[-55:-5]) / 50
    return {"sector": sector, "etf": etf, "confirm": c[-1] > sma50 and sma50 > sma50_prev}


# ---- OPTIONS FLOW (proxy: call/put volume + OI skew from Alpaca chain) ----
def options_flow(symbol: str) -> dict:
    """Bullish when call volume + call OI dominate puts. PROXY for real unusual-flow (see TODO)."""
    snap = _get(f"/v1beta1/options/snapshots/{symbol}", {"limit": 1000})
    cv = pv = coi = poi = 0.0
    for occ, s in (snap.get("snapshots") or {}).items():
        # OCC symbol: ROOT + YYMMDD(6) + type(1) + strike(8) -> type char is occ[-9]
        t = occ[-9] if len(occ) >= 9 else None
        day = (s or {}).get("dailyBar") or {}
        vol = day.get("v") or 0
        oi = (s or {}).get("openInterest") or 0   # absent on this feed -> stays 0
        if t == "C":
            cv += vol; coi += oi
        elif t == "P":
            pv += vol; poi += oi
    pcr_vol = (pv / cv) if cv else None
    pcr_oi = (poi / coi) if coi else None
    bullish = pcr_vol is not None and pcr_vol < 0.7  # volume-based; OI unavailable on this feed
    return {"call_vol": cv, "put_vol": pv, "pcr_vol": pcr_vol, "pcr_oi": pcr_oi,
            "bullish": bullish, "basis": "volume-only (feed lacks OI)"}


# ---- GEX (computed dealer gamma exposure from chain greeks + OI) ----
def gamma_exposure(symbol: str, spot: float | None = None) -> dict:
    """Naive GEX = spot^2 * 0.01 * sum(gamma*OI*100), calls +, puts -. Sign convention assumes
    dealers short calls / long puts (standard SpotGamma-style naive model). Positive GEX => dealers
    suppress vol (mean-revert); negative => amplify (trend/squeeze). A premium feed (SpotGamma) would
    replace the naive dealer-sign + add zero-gamma / call-wall levels — tracked in TODO."""
    snap = _get(f"/v1beta1/options/snapshots/{symbol}", {"limit": 1000})
    if spot is None:
        u = (snap.get("snapshots") or {})
        spot = next((s.get("underlyingPrice") for s in u.values() if (s or {}).get("underlyingPrice")), None)
    gex = 0.0
    used = 0
    for occ, s in (snap.get("snapshots") or {}).items():
        g = ((s or {}).get("greeks") or {}).get("gamma")
        oi = (s or {}).get("openInterest") or 0
        if g is None or not oi:
            continue
        t = occ[-9] if len(occ) >= 9 else None
        sign = 1 if t == "C" else -1
        gex += sign * g * oi * 100
        used += 1
    if used == 0:
        # this Alpaca options feed carries no greeks/OI -> GEX not computable here
        return {"spot": spot, "gex_notional": None, "regime": None, "contracts_used": 0,
                "status": "UNAVAILABLE — data feed lacks greeks/open-interest; needs SpotGamma "
                          "or a greeks-bearing options feed (see MOR_DATA_STACK_TODO.md)"}
    notional = (spot ** 2 * 0.01 * gex) if spot else None
    return {"spot": spot, "gex_notional": notional,
            "regime": ("positive" if (notional or 0) > 0 else "negative"),
            "contracts_used": used, "note": "naive dealer-sign model"}
