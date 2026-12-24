"""Decimal-only portfolio maths. No float ever touches money or returns."""
from __future__ import annotations

from decimal import ROUND_CEILING, Decimal, getcontext
from typing import Mapping, Sequence

getcontext().prec = 28
ZERO = Decimal("0")
ONE = Decimal("1")
TRADING_DAYS = Decimal("252")


def D(value) -> Decimal:
    """Convert int/str/Decimal to Decimal; reject float to avoid binary noise."""
    if isinstance(value, Decimal):
        return value
    if isinstance(value, float):
        raise TypeError("float is not accepted; pass str/int/Decimal for exactness")
    return Decimal(str(value))


def portfolio_weights(holdings: Mapping[str, Decimal],
                      prices: Mapping[str, Decimal]) -> dict[str, Decimal]:
    """Weight per asset = shares*price / total. Weights sum to 1 (within rounding)."""
    if not holdings:
        raise ValueError("holdings must not be empty")
    values: dict[str, Decimal] = {}
    for symbol, shares in holdings.items():
        if symbol not in prices:
            raise ValueError(f"missing price for {symbol}")
        shares, price = D(shares), D(prices[symbol])
        if shares < ZERO:
            raise ValueError(f"negative shares for {symbol} (shorting not modelled)")
        if price <= ZERO:
            raise ValueError(f"non-positive price for {symbol}")
        values[symbol] = shares * price
    total = sum(values.values(), ZERO)
    if total <= ZERO:
        raise ValueError("portfolio value must be positive")
    return {s: v / total for s, v in values.items()}


def portfolio_values(holdings: Mapping[str, Decimal],
                     series: Mapping[str, Sequence[Decimal]]) -> list[Decimal]:
    lengths = {len(v) for v in series.values()}
    if len(lengths) != 1 or not lengths or lengths == {0}:
        raise ValueError("all price series must share a non-zero length")
    n = lengths.pop()
    out = []
    for i in range(n):
        out.append(sum((D(holdings[s]) * D(series[s][i]) for s in holdings), ZERO))
    return out


def daily_returns(values: Sequence[Decimal]) -> list[Decimal]:
    vals = [D(v) for v in values]
    if any(v <= ZERO for v in vals):
        raise ValueError("values must be positive to compute returns")
    return [vals[i] / vals[i - 1] - ONE for i in range(1, len(vals))]


def cumulative_return(values: Sequence[Decimal]) -> Decimal:
    vals = [D(v) for v in values]
    if len(vals) < 2 or vals[0] <= ZERO:
        raise ValueError("need at least two positive values")
    return vals[-1] / vals[0] - ONE


def mean(xs: Sequence[Decimal]) -> Decimal:
    if not xs:
        raise ValueError("mean of empty series")
    return sum(xs, ZERO) / Decimal(len(xs))


def volatility(returns: Sequence[Decimal], annualise: bool = True) -> Decimal:
    """Sample stdev of returns, optionally annualised by sqrt(252). Decimal sqrt."""
    if len(returns) < 2:
        return ZERO
    m = mean(list(returns))
    var = sum(((r - m) ** 2 for r in returns), ZERO) / Decimal(len(returns) - 1)
    vol = var.sqrt()
    return vol * TRADING_DAYS.sqrt() if annualise else vol


def max_drawdown(values: Sequence[Decimal]) -> Decimal:
    """Largest peak-to-trough decline as a positive fraction (0.20 == -20%)."""
    peak, worst = None, ZERO
    for v in values:
        v = D(v)
        if v <= ZERO:
            raise ValueError("values must be positive")
        peak = v if peak is None or v > peak else peak
        worst = max(worst, (peak - v) / peak)
    return worst


def historical_var(returns: Sequence[Decimal], confidence: Decimal = Decimal("0.95")) -> Decimal:
    """Historical VaR: loss fraction at the (1-confidence) percentile. Positive = loss."""
    if not returns:
        raise ValueError("need returns for VaR")
    if not (ZERO < confidence < ONE):
        raise ValueError("confidence must be in (0, 1)")
    ordered = sorted(returns)
    # Nearest-rank percentile: ceil(p * n) - 1  (5% of 20 -> worst observation)
    rank = ((ONE - confidence) * Decimal(len(ordered))).to_integral_value(
        rounding=ROUND_CEILING)
    idx = int(rank) - 1
    idx = min(max(idx, 0), len(ordered) - 1)
    return max(ZERO, -ordered[idx])


def concentration_hhi(weights: Mapping[str, Decimal]) -> Decimal:
    """Herfindahl index of weights: 1/n (equal) .. 1 (single asset)."""
    return sum((w * w for w in weights.values()), ZERO)


def pct(x: Decimal, places: int = 2) -> str:
    q = Decimal(1).scaleb(-places)
    return f"{(D(x) * 100).quantize(q)}%"
