# System Architecture

*Adapted from the `safeway-guardian-core` design study (preserved in
`docs/core-design-package.md`), rewritten to describe the system as
it is actually implemented in this repo's `safeway` package.*

Safeway Guardian operates on a **Safety-First Middleware**
architecture. The `SafetyKernel` sits between the AI planner (the
"brain") and the hardware (the "body"). The planner proposes; the
kernel disposes.

```text
   AI Planner ──proposes──► SafetyKernel ──approved──► Actuators
                                 │  ▲
                    forecasts ───┘  └─── physical ceilings
                 HumanIntentPredictor   CompliantHardware
                                 │
                                 └── every decision ──► audit log
```

## The flow of one action

1. **AI Planner** proposes an action (type, force, speed, target).
2. **Human Intent Predictor** forecasts human movement — in this
   release, an honest constant-velocity stub (see
   `docs/intent_prediction.md`).
3. **Safety Kernel** intercepts the action and checks it, in order:
   emergency stop → policy force limit → policy speed limit →
   hardware physical ceilings (when a hardware layer is attached) →
   current human proximity → predicted human-path conflict.
4. **Compliant Hardware** (`safeway/hardware.py`) models the
   machine's own absolute limits — the ceilings of its force-torque
   sensors and compliant actuators — which sit outside any policy:
   a policy suits a *setting*, the hardware limits describe what the
   *machine* can be trusted with.

If any check fails, the kernel vetoes the action and `act()`
substitutes the fail-safe — by default a **graceful stop** (hold →
retract toward a safe pose → ask a human for help; the robot never
resumes on its own), bringing the robot to a safe state without
dropping payloads or causing harm.

**Every** decision, pass or veto, is appended to the kernel's audit
log with its reason, exportable as JSON lines — so behaviour can be
reconstructed after the fact, which is the minimum bar for calling a
system "verifiable" in practice.

## Where this sits in the fleet

This kernel is the reference safety law for the QUENNE Physical AI
body stack
([QUENNE-PHYSICAL-AI](https://github.com/nickjaimes/QUENNE-PHYSICAL-AI)):
its `human_nearby` and `lab` policy limits are harmonized value for
value with the QUENNE Guard profiles there. See
`docs/safety-kernel.md` for the full kernel reference and
`docs/safety_guarantees.md` for an honest account of what is — and is
not — proven.
