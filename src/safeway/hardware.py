"""Compliant hardware — the physical-limits layer.

Adapted from the ``safeway-guardian-core`` design study (see
``docs/core-design-package.md``). The design's insight is that a
safety kernel should not rely on software policy alone: the hardware
itself — force-torque sensors, soft actuators, compliant joints —
has absolute physical ceilings, and an action that would exceed them
is not merely against policy, it is asking the machine to do
something it must never do.

:class:`CompliantHardware` models those ceilings. It is deliberately
independent of :class:`~safeway.kernel.SafetyKernel` policies: a
policy describes what is appropriate for a *setting* (a home, a lab),
while the hardware limits describe what the *machine* can physically
be trusted with. The kernel accepts an optional hardware layer; when
one is attached, :meth:`SafetyKernel.check` enforces it alongside the
policy, and a hardware violation vetoes the action with the
hardware's own reason, recorded in the audit log like any other veto.
"""

from __future__ import annotations

from safeway.exceptions import HardwareComplianceError


class CompliantHardware:
    """Interface for compliant hardware (e.g. force-torque sensors, soft actuators).

    Ensures physical limits are never exceeded.

    Parameters
    ----------
    max_force_newtons:
        Absolute force ceiling of the physical hardware, in newtons.
    max_velocity_mps:
        Absolute velocity ceiling of the physical hardware, in
        metres per second.
    """

    def __init__(self, max_force_newtons: float, max_velocity_mps: float):
        if max_force_newtons < 0 or max_velocity_mps < 0:
            raise ValueError("hardware limits must be non-negative")
        self.max_force = max_force_newtons
        self.max_velocity = max_velocity_mps

    def enforce_physical_limits(self, current_force: float, current_velocity: float) -> bool:
        """Return ``True`` when within limits, else raise.

        Raises
        ------
        HardwareComplianceError
            When ``current_force`` or ``current_velocity`` exceeds
            the hardware's physical ceilings.
        """
        if current_force > self.max_force or current_velocity > self.max_velocity:
            raise HardwareComplianceError(
                f"Physical limits exceeded! Force: {current_force}N, Velocity: {current_velocity}m/s"
            )
        return True

    def __repr__(self) -> str:
        return (
            f"CompliantHardware(max_force_newtons={self.max_force}, "
            f"max_velocity_mps={self.max_velocity})"
        )
