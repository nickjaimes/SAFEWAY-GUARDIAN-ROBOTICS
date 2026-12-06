# The Safeway Safety Kernel

The `safeway` package is the reference implementation of Safeway
Guardian Robotics' core idea: **a low-latency safety kernel that acts
as an airbag for robotic software**. It sits between a robot's planner
and its actuators. The planner proposes actions; the kernel disposes.

```python
from safeway import SafetyKernel, HumanIntentPredictor

kernel = SafetyKernel(policy="assistive_arm_v2", fail_safe="graceful_stop")
predictor = HumanIntentPredictor(model_path="models/human_intent_v1.onnx")
kernel.attach_predictor(predictor)
report = kernel.verify_safety_guarantees(predictor)
```

## How a check works

`kernel.check(action, observation)` evaluates, in order:

1. **Emergency stop** — if the observation carries `estop: true`, the
   action is vetoed, whatever it is.
2. **Force** — `action["force_n"]` must not exceed the policy limit.
3. **Speed** — `action["speed_mps"]` must not exceed the policy limit.
4. **Human proximity (now)** — the human's current distance (an
   explicit `human_distance_m` reading, or the distance from
   `human_position` to the action target) must not be inside the
   policy's proximity limit.
5. **Human proximity (predicted)** — with an intent predictor
   attached, the human's predicted positions over the next second
   must not come within the proximity limit of the action's swept
   path (end-effector position → target).

`kernel.act(action, observation)` returns the action that may actually
run: the proposal when it passes, or the fail-safe when it is vetoed.
The default fail-safe is a **graceful stop** — hold, retract toward a
safe pose, then ask a human for help; the robot never resumes on its
own.

## Policies

| Policy | Max force | Max speed | Human proximity | Intended setting |
|---|---|---|---|---|
| `assistive_arm_v2` | 12 N | 0.15 m/s | 1.5 m | Assistive arms in homes, elderly care |
| `human_nearby` | 15 N | 0.2 m/s | 1.2 m | Cobots working beside people |
| `lab` | 30 N | 0.4 m/s | 1.0 m | Research and factory labs |
| `sim_default` | 40 N | 0.5 m/s | 0.8 m | Simulation |

`human_nearby` and `lab` are harmonized, value for value, with the
QUENNE Guard profiles in
[QUENNE-PHYSICAL-AI](https://github.com/nickjaimes/QUENNE-PHYSICAL-AI)
(`configs/safety.yaml`) — this kernel is the safety law that body
stack is built to obey.

## The audit log

**Every** check, pass or veto, appends a timestamped record to
`kernel.audit_log`: the policy, the proposed action's type / force /
speed / target, the verdict, and the reason. `kernel.export_audit_log()`
returns the log as JSON lines (and can write it to a file), so any
incident can be reconstructed after the fact.

## Verification

`kernel.verify_safety_guarantees(predictor)` runs a fixed battery of
seven scenarios through the real kernel — excess force, excess speed,
human inside proximity, emergency stop, a safe action that must be
accepted, a predicted-path conflict, and fail-safe substitution on
veto — and returns a `SafetyReport` with per-check pass/fail. The
scenarios are built from the kernel's own policy limits and assert on
its actual verdicts; a kernel that stops enforcing a limit fails the
battery (the test suite proves this with a deliberately broken
kernel).

## Honesty note

Read this before believing the word "guarantee":

- The **intent predictor is a stub**. It extrapolates a tracked human
  position at constant velocity. It is not a trained model, and if you
  hand it a `model_path` that doesn't exist it says so plainly and
  falls back to the stub; `model_loaded` is never faked.
- The **guarantees are proofs over the kernel's stated limits and
  this scenario battery** — nothing more. No hardware has been driven
  by this code, no real-world safety certification exists, and no
  claim is made that a robot running it is safe in your home,
  hospital, or factory. That requires hardware testing, formal
  review, and regulation this pre-alpha package has not undergone.
- What *is* real: the limits are enforced exactly as documented, the
  decisions are audited, and the failure mode is graceful by design.
