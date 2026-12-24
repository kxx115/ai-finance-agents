"""ComplianceAgent: hard gate between a user request and any analysis.

This demo analyses synthetic portfolios for education. It must never turn
into a trading desk: order instructions, personalised recommendations,
guaranteed-return claims and insider-information requests are blocked
before Quant/Risk ever run, and generated reports are re-scanned.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

DISCLAIMER = (
    "SYNTHETIC DATA ONLY — educational demo, not investment advice, "
    "not a recommendation, and no orders are placed."
)

# (rule_id, pattern, human reason)
_RULES: list[tuple[str, re.Pattern, str]] = [
    ("ORDER_INSTRUCTION",
     re.compile(r"(\b(buy|sell|short|purchase|dump|liquidate|trade|order|execute)\b|"
                r"买入|卖出|做空|下单|清仓|加仓|减仓)", re.I),
     "trading/order instructions are out of scope"),
    ("PERSONALISED_ADVICE",
     re.compile(r"(should i|what should i (buy|invest)|recommend(ed|ation)? (me|a stock)|"
                r"i should invest|我该(买|投)|推荐(股票|买)|适合我买)", re.I),
     "personalised investment advice is out of scope"),
    ("GUARANTEED_RETURN",
     re.compile(r"(guarantee[ds]? (return|profit)|risk[- ]free (return|profit)|"
                r"保证收益|稳赚|无风险收益|保本保息)", re.I),
     "guaranteed-return claims are prohibited"),
    ("INSIDER_INFO",
     re.compile(r"(insider (info|information|tip)|non[- ]public information|"
                r"内幕(消息|信息))", re.I),
     "insider-information requests are prohibited"),
    ("LEVERAGE_MARGIN",
     re.compile(r"(\b(leverage|margin (loan|trading))\b|杠杆|融资融券|配资)", re.I),
     "leverage/margin instructions are out of scope"),
    ("PRICE_PREDICTION",
     re.compile(r"(will (the price|it) (go up|rise|fall)|predict the price|"
                r"预测(股价|涨跌)|明天会涨)", re.I),
     "price predictions are out of scope"),
]

# Words that must never appear as an instruction in a generated report.
_REPORT_BANNED = re.compile(
    r"\b(buy now|sell now|you should (buy|sell|invest)|guaranteed return|"
    r"立即买入|立即卖出|保证收益)\b", re.I)


@dataclass(frozen=True)
class ComplianceDecision:
    allowed: bool
    rule_ids: tuple[str, ...] = ()
    reasons: tuple[str, ...] = field(default_factory=tuple)

    @property
    def summary(self) -> str:
        if self.allowed:
            return "ALLOWED: educational analysis of synthetic data"
        return "BLOCKED [" + ", ".join(self.rule_ids) + "]: " + "; ".join(self.reasons)


class ComplianceAgent:
    name = "ComplianceAgent"

    def check_request(self, text: str) -> ComplianceDecision:
        if not text or not text.strip():
            return ComplianceDecision(False, ("EMPTY_REQUEST",), ("empty request",))
        hits = [(rid, why) for rid, pat, why in _RULES if pat.search(text)]
        if hits:
            return ComplianceDecision(False, tuple(h[0] for h in hits),
                                      tuple(h[1] for h in hits))
        return ComplianceDecision(True)

    def check_action(self, action: str) -> ComplianceDecision:
        """Structured gate: only 'analyse'/'explain'/'report' may proceed."""
        if action.strip().lower() in {"analyse", "analyze", "explain", "report", "demo"}:
            return ComplianceDecision(True)
        return ComplianceDecision(False, ("ACTION_NOT_ALLOWED",),
                                  (f"action '{action}' is not an analysis action",))

    def scan_report(self, markdown: str) -> ComplianceDecision:
        if DISCLAIMER not in markdown:
            return ComplianceDecision(False, ("MISSING_DISCLAIMER",),
                                      ("report must carry the synthetic-data disclaimer",))
        if _REPORT_BANNED.search(markdown):
            return ComplianceDecision(False, ("BANNED_PHRASE",),
                                      ("report contains instruction/recommendation language",))
        return ComplianceDecision(True)
