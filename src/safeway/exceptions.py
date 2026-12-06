"""Exception types for the Safeway safety package.

Adapted from the ``safeway-guardian-core`` design study (see
``docs/core-design-package.md``), where this small hierarchy was one
of the design's clean ideas: callers can catch :class:`SafetyError`
to handle every safety-layer failure, or the specific subclasses to
tell a *policy* violation from a *hardware* one.
"""

from __future__ import annotations


class SafetyError(Exception):
    """Base exception for all Safeway Guardian errors."""


class SafetyViolationError(SafetyError):
    """Raised when a proposed action violates formal or statistical safety bounds."""


class HardwareComplianceError(SafetyError):
    """Raised when physical hardware parameters exceed safe operational limits."""
