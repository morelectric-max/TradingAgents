"""Batch the SEPA brain over the MOR-grade universe. Saves decisions for Notion + MD posting."""
from __future__ import annotations
import json, os, sys
from datetime import datetime, timezone
from pathlib import Path

if sys.stdout is not None:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

key = json.loads(Path(r"F:\A1 MOR INC\KEYS\anthropic-mem1.json").read_text(encoding="utf-8"))
os.environ["ANTHROPIC_API_KEY"] = key["api_key"]

from tradingagents.graph.trading_graph import TradingAgentsGraph
from tradingagents.default_config import DEFAULT_CONFIG

tickers = sys.argv[1:] or ["AMZN", "AVGO", "TSM", "AAPL"]
date = "2026-06-01"

config = DEFAULT_CONFIG.copy()
config.update(llm_provider="anthropic", backend_url=None,
              deep_think_llm="claude-sonnet-4-6", quick_think_llm="claude-haiku-4-5",
              max_debate_rounds=1, max_risk_discuss_rounds=1)
config["data_vendors"] = {k: "yfinance" for k in
                          ("core_stock_apis", "technical_indicators", "fundamental_data", "news_data")}

ta = TradingAgentsGraph(debug=False, config=config)
out = {}
for t in tickers:
    try:
        final_state, decision = ta.propagate(t, date)
        out[t] = {
            "decision": str(decision),
            "trader": str(final_state.get("trader_investment_decision", ""))[:1200],
            "plan": str(final_state.get("investment_plan", ""))[:800],
        }
        print(f"[{t}] {str(decision)[:60]}")
    except Exception as e:
        out[t] = {"decision": f"ERROR: {e}", "trader": "", "plan": ""}
        print(f"[{t}] ERROR {e}")

dest = Path(r"F:\A1 MOR INC\MEMORY\team-scroll\260602-2-mor-brain-batch-decisions.json")
dest.write_text(json.dumps({"as_of": date, "tickers": tickers, "results": out}, indent=2), encoding="utf-8")
print(f"DONE -> {dest}")
