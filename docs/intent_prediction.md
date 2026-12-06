# Intent Prediction

*The `safeway-guardian-core` design study's tree listed this
document but its content was not included in the study as contributed
(see `docs/core-design-package.md`). This document describes the
predictor that is actually implemented in this repo.*

## Why prediction at all

A safety kernel that only reacts to where a human *is* reacts too
late: by the time a hand is inside the robot's path, stopping
distance may not suffice. The kernel therefore also asks where the
human *will be* over the next second, and vetoes an action whose
swept path (end-effector position → target) comes within the
policy's proximity limit of that predicted path — before contact is
imminent. `examples/hospital_assistant.py` shows this catching a
patient's unexpected reach while the patient is still, at that
instant, a safe distance away.

## What is implemented: an honest stub

`HumanIntentPredictor` (`src/safeway/intent.py`) defines the
interface the kernel consumes — `future_positions(observation,
horizon_s)` — and implements it with constant-velocity extrapolation
of a tracked human position and velocity from the observation. It:

- does not learn, and has never seen training data;
- is only as good as the tracking feed and the assumption that
  people keep moving the way they are already moving;
- reports its own status plainly (`model_status`): if handed a
  `model_path` that does not exist, it says the file was not found
  and that the stub is active; if the file exists, it still says
  this package has no model runtime, and `model_loaded` stays
  `False`. It never fakes a loaded model.

The design study's predictor — a mock returning one fixed point
regardless of sensor input — was deliberately not adopted: a
prediction that ignores the observation is worse than an honest
simple one, because the kernel would veto (or fail to veto) based on
fiction.

## Future direction

A learned predictor (sequence models such as LSTMs or Transformers
over tracked joint trajectories, with calibrated confidence) is the
intended successor behind the same interface. When it arrives, its
errors become a safety input of their own — see the statistical
guarantees research direction in `docs/safety_guarantees.md` — and
this document will describe its evidence, not its promise.
