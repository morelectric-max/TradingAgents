# MOR Data Stack — TODO / "stack-in" backlog

CEO directive 260602: *"we have a lot of good MCPs/APIs, it should have all this data — GEX should factor too. make note for claude to stack in if you do not have."*

This tracks the data sources behind each MOR-grade gate: what's wired, what's a proxy, and what to stack in for full fidelity. The universe selector ([tradingagents/mor_universe.py](tradingagents/mor_universe.py)) + signals ([tradingagents/mor_signals.py](tradingagents/mor_signals.py)) read these.

| Gate | Current source | Fidelity | Stack-in to upgrade |
|---|---|---|---|
| Liquidity / volume / price | Alpaca most-actives + snapshots (dollar-vol) | ✅ real | — |
| Momentum (price > rising 50-MA, not extended) | Alpaca daily bars | ✅ real | 150-MA + full SEPA trend template (200-MA, 52wk hi proximity) |
| Relative strength vs SPY | Alpaca bars | ✅ real | IBD-style RS rank percentile |
| Sector confirmation | yfinance sector → sector-ETF 50-MA momentum | ⚠️ proxy | industry-group RS (not just 11 SPDR sectors); a real sector/industry map |
| **Options flow** | Alpaca chain: call/put **volume** PCR (✅ verified live) | ⚠️ volume-only — feed has **no open-interest** | OI-bearing or unusual-flow feed (Unusual Whales / Cheddar / FlowAlgo) |
| **GEX (gamma exposure)** | ⛔ BLOCKED — Alpaca options snapshot feed carries **no greeks/OI** (verified 260602) | ❌ not computable on current data | **SpotGamma** (zero-gamma, call/put walls) or a greeks-bearing options feed (paid Alpaca tier / Tradier greeks) |

## CONFIRMED FLOW SOURCE (CEO 260602)
**Unusual Whales via Discord.** CEO runs a Discord bot + webhook with a UW flow channel (plus multiple
other good channels). This is the real unusual-flow feed — read the UW channel, parse alerts, wire as the
`options_flow` source (demote Alpaca volume-PCR to fallback). UW posts may also carry gamma/GEX + dark-pool
levels → potential GEX source too. Bot creds: `F:\A1 MOR INC\KEYS\discord-bbot.json`.

## Action items
- [ ] **Wire UW Discord channel** as `options_flow` source: identify the UW channel ID, read recent messages, parse flow alerts (ticker, call/put, size, sweep/block, sentiment).
- [ ] Check if the UW channel also carries GEX / gamma levels → use for the GEX gate (else SpotGamma).
- [ ] **Verify** `mor_signals.py` field shapes against a live Alpaca options snapshot (done 260602: feed lacks greeks/OI — Alpaca is volume-only fallback).
- [ ] Wire **SpotGamma** (or equivalent) for real GEX levels — replace naive dealer-sign calc. Ties to existing SpotGamma scout lane in charter.
- [ ] Add 150-MA + 200-MA to complete the full Minervini SEPA trend template.
- [ ] Industry-group RS (finer than 11-sector SPDR proxy).

## Notes
- GEX regime feeds entries: **positive GEX** = dealers suppress vol (favor mean-revert / pullback-to-50MA buys); **negative GEX** = vol amplification (trend/squeeze) — adjust entry tactics accordingly.
- All signals are read-only data. Execution stays in the separate MOR rails (`mor-claw-bot/coinbase_perps.py`) with CEO trigger.
