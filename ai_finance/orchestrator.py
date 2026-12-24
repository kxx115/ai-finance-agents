"""Pipeline: Compliance (gate) -> Data -> Quant -> Risk -> Report -> Compliance (scan)."""
from __future__ import annotations

from dataclasses import dataclass, field

from .agents import DataAgent, MarketData, QuantAgent, ReportAgent, RiskAgent
from .compliance import ComplianceAgent, ComplianceDecision


@dataclass
class PipelineResult:
    allowed: bool
    decision: ComplianceDecision
    report_markdown: str = ""
    trace: list[str] = field(default_factory=list)
    metrics: dict = field(default_factory=dict)


class Orchestrator:
    def __init__(self) -> None:
        self.compliance = ComplianceAgent()

    def run(self, request: str = "Explain the risk of this synthetic portfolio",
            data: MarketData | None = None, action: str = "analyse") -> PipelineResult:
        trace: list[str] = []
        # 1) Compliance gate FIRST — a blocked request never reaches Quant.
        for check in (self.compliance.check_action(action),
                      self.compliance.check_request(request)):
            if not check.allowed:
                trace.append(f"ComplianceAgent: {check.summary}")
                return PipelineResult(False, check, trace=trace)
        trace.append("ComplianceAgent: request allowed (educational analysis)")

        # 2) Data
        data = data or DataAgent.synthetic()
        trace.append(f"DataAgent: {len(data.symbols)} assets x "
                     f"{len(next(iter(data.series.values())))} days, {data.provenance}")
        # 3) Quant
        q = QuantAgent.analyse(data)
        trace.append("QuantAgent: weights, cumulative return, annualised volatility, "
                     "max drawdown and VaR computed with Decimal")
        # 4) Risk
        flags = RiskAgent.assess(q)
        trace.append(f"RiskAgent: {len(flags)} flag(s): "
                     + ", ".join(f.code for f in flags))
        # 5) Report, then 6) compliance re-scan of the artefact itself
        report = ReportAgent.render(data, q, flags, trace + [
            "ReportAgent: markdown report rendered with disclaimer",
            "ComplianceAgent: report re-scanned for disclaimer + banned phrases"])
        scan = self.compliance.scan_report(report)
        if not scan.allowed:  # defence in depth: never emit a non-compliant report
            return PipelineResult(False, scan, trace=trace)
        from . import quant
        return PipelineResult(True, scan, report_markdown=report, trace=trace, metrics={
            "weights": {s: str(w) for s, w in q.weights.items()},
            "cumulative_return_pct": quant.pct(q.cumulative_return),
            "annualised_volatility_pct": quant.pct(q.annualised_volatility),
            "max_drawdown_pct": quant.pct(q.max_drawdown),
            "var_95_pct": quant.pct(q.var_95),
            "final_value": str(q.final_value.quantize(quant.Decimal("0.01"))),
            "risk_flags": [f.code for f in flags],
        })
