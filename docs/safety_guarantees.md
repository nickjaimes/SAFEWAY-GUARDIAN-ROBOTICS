# Safety Guarantees — What Is Proven, and What Is Not

*Adapted from the `safeway-guardian-core` design study (preserved in
`docs/core-design-package.md`). The study's version claimed
statistical and formal guarantees as present machinery. This version
separates what this repo can actually evidence today from the
research direction those ideas point to — because a safety project
that overstates its guarantees has failed at its own first
principle.*

Deploying robots in homes and hospitals requires mathematical proof,
not just empirical testing. We agree with the study's premise. Here
is where we actually stand.

## What is proven today (the current evidence)

- **The kernel enforces its stated limits — demonstrably.**
  `kernel.verify_safety_guarantees(predictor)` drives the real
  kernel through a fixed battery of seven scenarios (excess force,
  excess speed, human inside proximity, emergency stop, a safe
  action that must be accepted, a predicted-path conflict, and
  fail-safe substitution on veto). The scenarios are built from the
  kernel's own policy limits and assert on its actual verdicts —
  nothing is hardcoded. The test suite proves the battery has teeth
  by running it against a deliberately broken kernel, which fails.
- **The hardware layer enforces physical ceilings.** When a
  `CompliantHardware` layer is attached, actions beyond the
  machine's own force/velocity ceilings are vetoed independently of
  policy, and the veto is recorded.
- **Every decision is audited.** Pass or veto, each check appends a
  timestamped record (policy, action, verdict, reason) to an audit
  log exportable as JSON lines.
- **The failure mode is graceful by construction.** A veto never
  leaves the proposed action half-executed: `act()` substitutes a
  fail-safe commanding zero force and zero speed (hold → retract →
  ask for help).

These are proofs **over the kernel's stated limits and this scenario
battery** — no more. No hardware has been driven by this code, and
no real-world safety certification exists or is claimed.

## Future research direction (not implemented)

The design study names two stronger forms of guarantee. Both are
worth pursuing; neither is in this repo today, and neither is a
dependency of the package:

- **Statistical guarantees for learned policies** — Hoeffding-style
  concentration bounds and PAC (Probably Approximately Correct)
  learning bounds, to bound the probability that a learned policy
  outputs a dangerous trajectory at a stated confidence level. This
  becomes relevant when a real learned policy or intent model exists
  behind the kernel; today the predictor is a deterministic stub,
  so there is nothing learned to bound.
- **Formal verification** — SMT solvers (such as Z3) to prove, over a
  model of the control loop, that the system always enters a safe
  state before a collision can occur. The kernel's limit checks are
  simple enough that a future formal model is plausible, but no such
  model or proof exists yet.

When either lands, this document will be updated with the evidence —
the theorem, the bound, the assumptions — not just the aspiration.
