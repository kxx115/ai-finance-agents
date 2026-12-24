"""CLI: demo | analyse [--input file] [--request text] | check-request <text>"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .agents import DataAgent
from .compliance import DISCLAIMER, ComplianceAgent
from .orchestrator import Orchestrator


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="ai-finance",
                                description=f"Offline finance multi-agent demo. {DISCLAIMER}")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("demo", help="synthetic portfolio + one blocked-request example")
    a = sub.add_parser("analyse", help="analyse synthetic or JSON-file portfolio")
    a.add_argument("--input", help="JSON with holdings/prices (string numbers)")
    a.add_argument("--request", default="Explain the risk of this synthetic portfolio")
    a.add_argument("--output", help="also write the markdown report here")
    c = sub.add_parser("check-request", help="run only the compliance gate")
    c.add_argument("text")
    args = p.parse_args(argv)

    if args.cmd == "check-request":
        d = ComplianceAgent().check_request(args.text)
        print(d.summary)
        return 0 if d.allowed else 2

    orch = Orchestrator()
    if args.cmd == "demo":
        result = orch.run()
        print(result.report_markdown)
        print("## Compliance gate demo\n")
        for text in ("Buy 100 shares of SYN-ALPHA now",
                     "Explain what max drawdown means for this synthetic portfolio"):
            print(f"- {text!r}\n  -> {ComplianceAgent().check_request(text).summary}")
        print(f"\n{DISCLAIMER}")
        return 0 if result.allowed else 2

    data = None
    if args.input:
        data = DataAgent.from_dict(json.loads(Path(args.input).read_text()))
    result = orch.run(request=args.request, data=data)
    if not result.allowed:
        print(result.decision.summary, file=sys.stderr)
        return 2
    print(result.report_markdown)
    if args.output:
        Path(args.output).write_text(result.report_markdown)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
