# AI Finance Agents

> **SYNTHETIC DATA ONLY — educational demo, not investment advice, not a
> recommendation, and no orders are placed.** There is no broker connection,
> no live market data, and no real security anywhere in this repo
> (`SYN-ALPHA` etc. are invented). Past synthetic performance means nothing.

An offline, pure-stdlib (Python ≥ 3.10, zero dependencies) multi-agent
pipeline that analyses a synthetic portfolio — and is architecturally
incapable of becoming a trading desk, because a compliance gate runs
*before* any quant work and re-scans the finished report.

## Architecture

```
request ─► ComplianceAgent ──blocked──► stop (Quant never runs)
               │ allowed
               ▼
           DataAgent ─► QuantAgent ─► RiskAgent ─► ReportAgent
        (validate /      (Decimal      (descriptive   (markdown +
         synthetic)       maths)        flags)         disclaimer)
                                                              │
                                          ComplianceAgent re-scan ─► report
```

| Agent | Responsibility |
|---|---|
| **ComplianceAgent** | Blocks order instructions (EN+中文), personalised advice, guaranteed-return claims, insider-info requests, leverage/margin, price predictions; structured action allowlist (`analyse/explain/report` only); re-scans reports for the disclaimer + banned phrases |
| **DataAgent** | Deterministic synthetic prices (integer LCG, fixed seed) or validated user JSON; rejects negative/non-positive/mismatched series |
| **QuantAgent** | Weights, cumulative & daily returns, annualised volatility, max drawdown, historical VaR-95 — all `Decimal`, floats rejected at the boundary |
| **RiskAgent** | Descriptive flags: single-asset concentration, HHI, volatility / drawdown vs clearly-labelled demo thresholds |
| **ReportAgent** | Markdown report with disclaimer top and bottom + full agent audit trail |

## Run it (offline, nothing to install)

```bash
python3 -m ai_finance demo                                  # synthetic portfolio + gate demo
python3 -m ai_finance analyse --input examples/portfolio.json
python3 -m ai_finance analyse --request "Explain the drawdown" --output report.md
python3 -m ai_finance check-request "Buy 100 shares now"    # -> BLOCKED, exit 2
python3 -m unittest discover -s tests -v                    # 18 tests
```

Example input numbers must be strings (`"40"`, `"110"`) so they parse as
exact `Decimal`s — see `examples/portfolio.json`. A captured real run is in
`examples/demo_output.txt`.

## Verified demo output (seed-fixed, reproducible)

60 days, 4 synthetic assets: cumulative return **3.55%**, annualised
volatility **7.32%**, max drawdown **2.45%**, 1-day VaR-95 **0.83%**,
HHI 0.2702, no demo risk threshold breached. These numbers describe the
invented series only.

## Tests

18 unit tests (`tests/test_ai_finance.py`): exact weight arithmetic and
sum-to-one, float rejection, known-series return/drawdown/VaR/HHI,
deterministic synthetic data, input validation, concentration flag,
compliance blocking in English and Chinese, action allowlist, report
scan, pipeline trace order, "blocked request never reaches Quant", and
CLI exit codes (0 allowed / 2 blocked).

## Honest limitations

- Compliance screening is regex/allowlist-based: a guardrail demo, not a
  legal compliance system; paraphrases can evade it.
- Risk thresholds are arbitrary demo constants, not suitability criteria.
- Synthetic series are an LCG toy — no dividends, fees, taxes, slippage,
  corporate actions, or real market behaviour.
- Nothing here should be connected to real money without licensed
  advice, real data licensing, and a proper compliance review.

## License

MIT — see `LICENSE`.
