"""Safeway Guardian Robotics — provable safety for physical autonomy."""

from safeway.exceptions import (
    HardwareComplianceError,
    SafetyError,
    SafetyViolationError,
)
from safeway.hardware import CompliantHardware
from safeway.intent import HumanIntentPredictor
from safeway.kernel import POLICIES, Policy, SafetyKernel, Verdict
from safeway.verify import SafetyReport

__all__ = [
    "SafetyKernel",
    "HumanIntentPredictor",
    "Verdict",
    "SafetyReport",
    "Policy",
    "POLICIES",
    "CompliantHardware",
    "SafetyError",
    "SafetyViolationError",
    "HardwareComplianceError",
    "__version__",
]
__version__ = "0.1.0a0"
