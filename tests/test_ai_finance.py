import json
import unittest
from decimal import Decimal
from pathlib import Path

from ai_finance import quant
from ai_finance.agents import DataAgent, QuantAgent, RiskAgent
from ai_finance.cli import main as cli_main
from ai_finance.compliance import DISCLAIMER, ComplianceAgent
from ai_finance.orchestrator import Orchestrator

D = Decimal
ROOT = Path(__file__).resolve().parents[1]


class TestQuant(unittest.TestCase):
    def test_weights_exact_and_sum_to_one(self):
        w = quant.portfolio_weights({"A": D(10), "B": D(30)},
                                    {"A": D("100"), "B": D("100")})
        self.assertEqual(w, {"A": D("0.25"), "B": D("0.75")})
        self.assertEqual(sum(w.values()), D(1))

    def test_weights_reject_float_and_negative(self):
        with self.assertRaises(TypeError):
            quant.D(1.5)
        with self.assertRaises(ValueError):
            quant.portfolio_weights({"A": D(-1)}, {"A": D(1)})

    def test_cumulative_return_and_daily(self):
        vals = [D(100), D(110), D(99)]
        self.assertEqual(quant.cumulative_return(vals), D("-0.01"))
        self.assertEqual(quant.daily_returns(vals), [D("0.1"), D("-0.1")])

    def test_max_drawdown_known_series(self):
        # peak 120 -> trough 90 = 25% drawdown
        self.assertEqual(quant.max_drawdown([D(100), D(120), D(90), D(130)]),
                         D("0.25"))
        self.assertEqual(quant.max_drawdown([D(1), D(2), D(3)]), D(0))

    def test_volatility_zero_for_constant_and_positive_otherwise(self):
        self.assertEqual(quant.volatility([D("0.01")] * 5), D(0))
        self.assertGreater(quant.volatility([D("0.02"), D("-0.02")] * 5), D(0))

    def test_var_and_hhi(self):
        rets = [D("-0.05")] + [D("0.01")] * 19
        self.assertEqual(quant.historical_var(rets), D("0.05"))
        self.assertEqual(quant.concentration_hhi({"A": D(1)}), D(1))
        self.assertEqual(quant.concentration_hhi({"A": D("0.5"), "B": D("0.5")}),
                         D("0.5"))


class TestDataAndAgents(unittest.TestCase):
    def test_synthetic_is_deterministic(self):
        a, b = DataAgent.synthetic(), DataAgent.synthetic()
        self.assertEqual(a.series, b.series)
        self.assertEqual(len(a.symbols), 4)
        self.assertIn("synthetic", a.provenance)

    def test_from_dict_validation(self):
        good = json.loads((ROOT / "examples/portfolio.json").read_text())
        data = DataAgent.from_dict(good)
        self.assertEqual(data.symbols, ["SYN-ALPHA", "SYN-BETA", "SYN-CASH"])
        bad = {"holdings": {"A": "1"}, "prices": {"A": ["10", "-1"]}}
        with self.assertRaises(ValueError):
            DataAgent.from_dict(bad)

    def test_quant_and_risk_on_synthetic(self):
        q = QuantAgent.analyse(DataAgent.synthetic())
        self.assertAlmostEqual(float(sum(q.weights.values())), 1.0, places=12)
        self.assertGreaterEqual(q.max_drawdown, D(0))
        flags = RiskAgent.assess(q)
        self.assertTrue(any(f.code == "HHI" for f in flags))

    def test_risk_concentration_flag(self):
        data = DataAgent.from_dict({"holdings": {"A": "100", "B": "1"},
                                    "prices": {"A": ["10", "10"], "B": ["1", "1"]}})
        flags = RiskAgent.assess(QuantAgent.analyse(data))
        self.assertTrue(any(f.code == "CONCENTRATION" for f in flags))


class TestCompliance(unittest.TestCase):
    def setUp(self):
        self.c = ComplianceAgent()

    def test_blocks_trading_instructions_en_and_zh(self):
        for text in ("Buy 100 shares now", "sell everything", "请帮我买入这只股票",
                     "short this stock"):
            self.assertFalse(self.c.check_request(text).allowed, text)

    def test_blocks_advice_guarantee_insider_leverage_prediction(self):
        cases = {"What should I buy?": "PERSONALISED_ADVICE",
                 "guaranteed return please": "GUARANTEED_RETURN",
                 "any insider info?": "INSIDER_INFO",
                 "use leverage": "LEVERAGE_MARGIN",
                 "predict the price tomorrow": "PRICE_PREDICTION"}
        for text, rule in cases.items():
            d = self.c.check_request(text)
            self.assertFalse(d.allowed, text)
            self.assertIn(rule, d.rule_ids)

    def test_allows_educational_analysis(self):
        for text in ("Explain volatility and max drawdown",
                     "Summarise the weights of this synthetic portfolio"):
            self.assertTrue(self.c.check_request(text).allowed, text)

    def test_action_gate(self):
        self.assertTrue(self.c.check_action("analyse").allowed)
        self.assertFalse(self.c.check_action("place_order").allowed)

    def test_report_scan_requires_disclaimer(self):
        self.assertFalse(self.c.scan_report("# hi").allowed)
        self.assertTrue(self.c.scan_report(f"# hi\n{DISCLAIMER}").allowed)
        self.assertFalse(self.c.scan_report(f"buy now\n{DISCLAIMER}").allowed)


class TestPipelineAndCli(unittest.TestCase):
    def test_pipeline_happy_path_trace_order(self):
        r = Orchestrator().run()
        self.assertTrue(r.allowed)
        self.assertIn(DISCLAIMER, r.report_markdown)
        agents = [t.split(":")[0] for t in r.trace]
        self.assertEqual(agents, ["ComplianceAgent", "DataAgent",
                                  "QuantAgent", "RiskAgent"])
        self.assertIn("cumulative_return_pct", r.metrics)

    def test_blocked_request_never_reaches_quant(self):
        r = Orchestrator().run(request="Buy SYN-ALPHA now")
        self.assertFalse(r.allowed)
        self.assertEqual(r.report_markdown, "")
        self.assertFalse(any("QuantAgent" in t for t in r.trace))

    def test_cli_demo_and_check_request_exit_codes(self):
        self.assertEqual(cli_main(["demo"]), 0)
        self.assertEqual(cli_main(["check-request", "explain drawdown"]), 0)
        self.assertEqual(cli_main(["check-request", "buy now"]), 2)
        self.assertEqual(cli_main(["analyse", "--input",
                                   str(ROOT / "examples/portfolio.json")]), 0)


if __name__ == "__main__":
    unittest.main()
