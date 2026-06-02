"""MOR run harness for the SEPA-styled TradingAgents brain — Claude provider, decision-only.

    python mor_run.py NVDA 2026-06-01

Reads the Anthropic key from KEYS, runs the bull/bear + analyst pipeline (SEPA style injected),
prints the debate + final BUY/HOLD/SELL. No execution — analysis only.
"""
from __future__ import annotations
import json
import os
import sys
from pathlib import Path

# Windows console is cp1252 — force UTF-8 so agent output (✓, —, etc.) prints
if sys.stdout is not None:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

# --- Claude key ---
key = json.loads(Path(r"F:\A1 MOR INC\KEYS\anthropic-mem1.json").read_text(encoding="utf-8"))
os.environ["ANTHROPIC_API_KEY"] = key["api_key"]

from tradingagents.graph.trading_graph import TradingAgentsGraph
from tradingagents.default_config import DEFAULT_CONFIG

ticker = sys.argv[1] if len(sys.argv) > 1 else "NVDA"
date = sys.argv[2] if len(sys.argv) > 2 else "2026-06-01"

config = DEFAULT_CONFIG.copy()
config["llm_provider"] = "anthropic"
config["backend_url"] = None              # provider default endpoint
config["deep_think_llm"] = "claude-sonnet-4-6"
config["quick_think_llm"] = "claude-haiku-4-5"
config["max_debate_rounds"] = 1
config["max_risk_discuss_rounds"] = 1
config["data_vendors"] = {k: "yfinance" for k in
                          ("core_stock_apis", "technical_indicators", "fundamental_data", "news_data")}

print(f">>> MOR SEPA bull/bear run — {ticker} @ {date} (Claude sonnet-4-6 / haiku-4-5)\n")
ta = TradingAgentsGraph(debug=False, config=config)
final_state, decision = ta.propagate(ticker, date)

print("\n================ MARKET ANALYST (SEPA technical) ================")
print((final_state.get("market_report") or "")[:1800])
deb = final_state.get("investment_debate_state", {})
print("\n================ BULL vs BEAR DEBATE ================")
print((deb.get("history") or "")[:3000])
print("\n================ TRADER (MOR-grade decision) ================")
print((final_state.get("trader_investment_plan") or "")[:1500])
print("\n================ FINAL DECISION ================")
print(decision)
