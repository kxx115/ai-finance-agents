# Devpost submission copy — AI Finance Agents

> Paste-ready. Fill in repo/video links before submitting. Keep the
> synthetic-data disclaimer in the submission exactly as written.

## Project name
AI Finance Agents — a compliance-first multi-agent portfolio analyser

## Tagline
Five agents analyse a synthetic portfolio with exact Decimal maths — and a
compliance gate that stops trading instructions before quant ever runs.

## Inspiration
"AI finance agent" demos usually rush to predictions and trade ideas. We
wanted the opposite: show that the interesting engineering is the
guardrail — an agent system that is useful for education and analysis
while being architecturally incapable of placing orders or giving
personalised advice.

## What it does
A request passes through five single-responsibility agents:
**Compliance** (blocks buy/sell/short orders in English and Chinese,
personalised advice, guaranteed-return claims, insider-info requests,
leverage, price predictions) → **Data** (deterministic synthetic series
or validated JSON) → **Quant** (weights, returns, annualised volatility,
max drawdown, VaR-95 — all `Decimal`, floats rejected) → **Risk**
(concentration/HHI/volatility/drawdown flags) → **Report** (markdown with
disclaimer + audit trail), then Compliance re-scans the report itself.
A blocked request never reaches the quant stage.

## How we built it
Pure Python 3 standard library, zero dependencies, fully offline.
Synthetic prices come from a fixed-seed integer LCG so every run is
bit-for-bit reproducible. All money/return maths is `Decimal`
(28-digit precision, `Decimal.sqrt` for volatility); the input boundary
rejects floats and requires string numbers in JSON. 18 unit tests cover
exact arithmetic, known-series drawdown/VaR, bilingual compliance
blocking, pipeline trace order, and CLI exit codes.

## Challenges we ran into
Chinese trading phrases have no word boundaries, so `\b…\b` regexes
silently missed 买入 — caught by a failing test, fixed by separating CJK
alternatives from `\b` groups. Historical VaR needed nearest-rank
percentile indexing (`ceil(p·n) − 1`) rather than naive truncation,
also caught by a known-series test.

## Accomplishments that we're proud of
The compliance gate is not a prompt — it is code that runs first, an
action allowlist, and a post-generation report scan, with a test proving
a blocked request produces no report and never touches Quant.

## What we learned
Guardrails are testable engineering: known-answer maths tests and
adversarial request tests give more confidence than any model claim.

## What's next
Richer descriptive analytics (rolling volatility, correlation) on
synthetic data, a small web UI over the same pipeline, and a broader
adversarial compliance test corpus. Still no broker, no real data, no
advice — by design.

## Built with
Python 3.12 (standard library only: `decimal`, `re`, `argparse`,
`unittest`), Markdown.

## Disclaimer (include verbatim)
SYNTHETIC DATA ONLY — educational demo, not investment advice, not a
recommendation, and no orders are placed. All assets (SYN-ALPHA etc.)
are invented; there is no market data or broker connection.

## Links to fill in
- Repository: `<TODO>`
- Demo video (2–4 min): `<TODO — see VIDEO_SCRIPT.md>`
