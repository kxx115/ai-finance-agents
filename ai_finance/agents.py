"""Five single-responsibility agents. Each returns data + an audit note."""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from . import quant
from .compliance import DISCLAIMER, ComplianceAgent  # noqa: F401  (re-exported)
from .quant import D, ZERO

# ---------------------------------------------------------------- DataAgent
@dataclass
class MarketData:
    symbols: list[str]
    series: dict[str, list[Decimal]]   # symbol -> daily synthetic prices
    holdings: dict[str, Decimal]       # symbol -> shares
    provenance: str = "synthetic (deterministic LCG, seed-fixed; no market feed)"


class DataAgent:
    """Owns input integrity: generates or validates synthetic series only."""
    name = "DataAgent"

    @staticmethod
    def synthetic(days: int = 60, seed: int = 7) -> MarketData:
        """Deterministic pseudo-prices via an integer LCG (no float, no network)."""
        if days < 5:
            raise ValueError("need at least 5 days")
        specs = {  # symbol: (start price, drift bps/day, vol bps, shares)
            "SYN-ALPHA": (Decimal("100"), 4, 140, Decimal("40")),
            "SYN-BETA":  (Decimal("50"), 1, 220, Decimal("60")),
            "SYN-GAMMA": (Decimal("200"), 2, 90, Decimal("10")),
            "SYN-CASH":  (Decimal("1"), 0, 0, Decimal("2000")),
        }
        state = seed
        def next_bps(vol: int) -> int:
            nonlocal state
            state = (1103515245 * state + 12345) % (2 ** 31)
            return 0 if vol == 0 else (state % (2 * vol + 1)) - vol
        series: dict[str, list[Decimal]] = {}
        for sym, (start, drift, vol, _sh) in specs.items():
            price, out = start, [start]
            for _ in range(days - 1):
                bps = Decimal(drift + next_bps(vol))
                price = (price * (Decimal(1) + bps / Decimal(10000))).quantize(
                    Decimal("0.0001"))
                out.append(max(price, Decimal("0.0001")))
            series[sym] = out
        return MarketData(list(specs), series,
                          {s: spec[3] for s, spec in specs.items()})

    @staticmethod
    def from_dict(payload: dict) -> MarketData:
        """Validate user JSON. Prices/shares must be strings/ints (exact Decimal)."""
        try:
            holdings = {s: D(v) for s, v in payload["holdings"].items()}
            series = {s: [D(p) for p in ps] for s, ps in payload["prices"].items()}
        except (KeyError, AttributeError) as exc:
            raise ValueError("payload needs 'holdings' and 'prices' objects") from exc
        if set(holdings) != set(series):
            raise ValueError("holdings and prices symbols must match")
        if len({len(v) for v in series.values()}) != 1:
            raise ValueError("all price series must have equal length")
        for sym, ps in series.items():
            if len(ps) < 2 or any(p <= ZERO for p in ps):
                raise ValueError(f"{sym}: need >=2 positive prices")
        if any(v < ZERO for v in holdings.values()):
            raise ValueError("negative holdings (shorting) not modelled")
        return MarketData(sorted(holdings), series, holdings,
                          provenance="user-supplied file (treated as synthetic demo data)")


# ---------------------------------------------------------------- QuantAgent
@dataclass
class QuantResult:
    weights: dict[str, Decimal]
    values: list[Decimal]
    returns: list[Decimal]
    cumulative_return: Decimal
    annualised_volatility: Decimal
    max_drawdown: Decimal
    var_95: Decimal
    final_value: Decimal
    asset_returns: dict[str, Decimal]


class QuantAgent:
    name = "QuantAgent"

    @staticmethod
    def analyse(data: MarketData) -> QuantResult:
        latest = {s: data.series[s][-1] for s in data.symbols}
        weights = quant.portfolio_weights(data.holdings, latest)
        values = quant.portfolio_values(data.holdings, data.series)
        rets = quant.daily_returns(values)
        return QuantResult(
            weights=weights, values=values, returns=rets,
            cumulative_return=quant.cumulative_return(values),
            annualised_volatility=quant.volatility(rets),
            max_drawdown=quant.max_drawdown(values),
            var_95=quant.historical_var(rets),
            final_value=values[-1],
            asset_returns={s: quant.cumulative_return(data.series[s])
                           for s in data.symbols})


# ----------------------------------------------------------------- RiskAgent
@dataclass
class RiskFlag:
    level: str      # INFO | WARN
    code: str
    message: str


class RiskAgent:
    """Descriptive risk flags only — thresholds are demo constants, not advice."""
    name = "RiskAgent"
    MAX_SINGLE_WEIGHT = Decimal("0.60")
    MAX_VOLATILITY = Decimal("0.35")
    MAX_DRAWDOWN = Decimal("0.20")

    @classmethod
    def assess(cls, q: QuantResult) -> list[RiskFlag]:
        flags: list[RiskFlag] = []
        top_sym, top_w = max(q.weights.items(), key=lambda kv: kv[1])
        if top_w > cls.MAX_SINGLE_WEIGHT:
            flags.append(RiskFlag("WARN", "CONCENTRATION",
                f"{top_sym} is {quant.pct(top_w)} of the portfolio "
                f"(demo threshold {quant.pct(cls.MAX_SINGLE_WEIGHT)})"))
        hhi = quant.concentration_hhi(q.weights)
        flags.append(RiskFlag("INFO", "HHI",
            f"concentration HHI={hhi.quantize(Decimal('0.0001'))} "
            f"({len(q.weights)} assets; 1.0 = single asset)"))
        if q.annualised_volatility > cls.MAX_VOLATILITY:
            flags.append(RiskFlag("WARN", "VOLATILITY",
                f"annualised volatility {quant.pct(q.annualised_volatility)} "
                f"exceeds demo threshold {quant.pct(cls.MAX_VOLATILITY)}"))
        if q.max_drawdown > cls.MAX_DRAWDOWN:
            flags.append(RiskFlag("WARN", "DRAWDOWN",
                f"max drawdown {quant.pct(q.max_drawdown)} exceeds demo "
                f"threshold {quant.pct(cls.MAX_DRAWDOWN)}"))
        if not any(f.level == "WARN" for f in flags):
            flags.append(RiskFlag("INFO", "WITHIN_DEMO_THRESHOLDS",
                                  "no demo risk threshold breached (descriptive only)"))
        return flags


# --------------------------------------------------------------- ReportAgent
class ReportAgent:
    name = "ReportAgent"

    @staticmethod
    def render(data: MarketData, q: QuantResult, flags: list[RiskFlag],
               trace: list[str]) -> str:
        rows = "\n".join(
            f"| {s} | {data.holdings[s]} | {data.series[s][-1]} | "
            f"{quant.pct(q.weights[s])} | {quant.pct(q.asset_returns[s])} |"
            for s in data.symbols)
        flag_lines = "\n".join(f"- **{f.level} {f.code}** — {f.message}" for f in flags)
        trace_lines = "\n".join(f"{i}. {t}" for i, t in enumerate(trace, 1))
        return f"""# Synthetic Portfolio Analysis

> {DISCLAIMER}

Data provenance: {data.provenance}. Periods: {len(q.values)} days.
All figures computed with `Decimal` arithmetic (no float).

| Asset | Shares | Last price | Weight | Asset return |
|---|---:|---:|---:|---:|
{rows}

## Portfolio metrics (descriptive, historical, synthetic)

- Final value: **{q.final_value.quantize(Decimal('0.01'))}** (synthetic currency units)
- Cumulative return: **{quant.pct(q.cumulative_return)}**
- Annualised volatility: **{quant.pct(q.annualised_volatility)}**
- Max drawdown: **{quant.pct(q.max_drawdown)}**
- Historical 1-day VaR (95%): **{quant.pct(q.var_95)}**

## Risk flags

{flag_lines}

## Agent audit trail

{trace_lines}

> {DISCLAIMER}
"""
