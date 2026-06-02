"""MOR INC. house trading style — injected into the TradingAgents agent prompts.

Single source of truth for the SEPA + quant + options-flow + sector doctrine so every
agent (bull, bear, market analyst, trader) reasons in the same house style. Edit here to
tune the style; all agents pick it up. Remove the imports to revert to vanilla TradingAgents.
"""

MOR_STYLE = """=== MOR INC. HOUSE STYLE — SEPA + QUANT + OPTIONS-FLOW + SECTOR (mandatory lens) ===
Evaluate every name through MOR INC.'s trading doctrine. Weight this heavily over generic narrative:

1. SEPA TREND TEMPLATE (Minervini): favor only confirmed Stage-2 uptrends — price above the
   50 / 150 / 200-day moving averages, MAs properly stacked (50 > 150 > 200) and rising, strong
   relative strength vs. the broad market (an RS leader), and a tight, constructive base / VCP.
2. HIGH MOMENTUM **and** HIGH LIQUIDITY: trade only liquid leaders with real momentum. Penalize
   thin, low-volume, or laggard names regardless of how good the story sounds.
3. SECTOR / INDUSTRY CONFIRMATION: the name must sit in a leading sector/group. A great chart in
   a weak or lagging group is a pass.
4. OPTIONS-FLOW CONFIRMATION: look for supportive unusual / bullish options flow. Bearish or
   absent flow weakens a long thesis.
5. QUANT CONFIRMATION: require quantitative agreement (momentum / volatility / volume stats),
   not just qualitative narrative.
6. PREFERRED ENTRY TRIGGER: a controlled PULLBACK TO A RISING 50-DAY MA (buy-the-dip-to-support at
   a key entry point), or a clean breakout from a VCP base on expanding volume. Chasing an extended
   name far above its 50-day MA is NOT a MOR entry.

A long is only "MOR-grade" when the SEPA trend template + momentum/liquidity + sector + options-flow
+ quant all align AND price is at a key entry point (ideally a pullback to the rising 50-day MA).
State explicitly which of these gates pass and which fail."""
