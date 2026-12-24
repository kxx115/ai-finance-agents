"""AI Finance Agents — offline, synthetic-data-only portfolio analysis demo.

Not investment advice. No broker, no market data, no order execution.
"""
from .orchestrator import Orchestrator, PipelineResult
from .compliance import ComplianceAgent, ComplianceDecision

__all__ = ["Orchestrator", "PipelineResult", "ComplianceAgent", "ComplianceDecision"]
__version__ = "0.1.0"
