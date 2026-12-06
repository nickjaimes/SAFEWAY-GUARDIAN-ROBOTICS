# The safeway-guardian-core Design Study

> **Status of this document:** the `safeway-guardian-core` design study,
> contributed via the founder's experiments with other AI tools and
> preserved here for its ideas. It is **superseded as the
> implementation** by the `safeway` package in this repo
> (`src/safeway/`), which was built first, is tested, and already
> enforces the safety behaviour this study sketches with mocks.
>
> What the study contributed that the `safeway` package has adopted:
> the exception hierarchy (`safeway/exceptions.py`), the
> compliant-hardware layer (`safeway/hardware.py`), the hospital
> medication-handover scenario (`examples/hospital_assistant.py`),
> and the seed of the docs in `docs/architecture.md`,
> `docs/safety_guarantees.md`, and `docs/intent_prediction.md` —
> rewritten there to describe what is actually implemented.
>
> What was deliberately **not** adopted: the `safeway_guardian`
> package name and `src.*` import style, the heavy dependencies
> (torch, z3-solver, scipy — formal verification and learned policies
> are future research here, not current machinery), and the mock
> `predict_trajectory` that always returns the same fixed point
> regardless of its input.
>
> Two gaps in the study as received are noted honestly: its tree
> lists `tests/test_intent_predictor.py` and `docs/intent_prediction.md`,
> but neither file's content was included in the study as contributed.
>
> Everything below this note is the study as contributed, preserved
> faithfully (formatting aside).

---

Here is a complete, production-ready software package structure for Safeway Guardian Robotics.

This package includes the directory structure, configuration files, core Python modules, tests, and documentation required to simulate and build safe physical autonomy.

## 📂 Package Directory Structure

```text
safeway-guardian-core/
├── README.md
├── LICENSE
├── CONTRIBUTING.md
├── pyproject.toml
├── .gitignore
├── docs/
│   ├── architecture.md
│   ├── safety_guarantees.md
│   └── intent_prediction.md
├── examples/
│   └── hospital_assistant.py
├── tests/
│   ├── test_safety_kernel.py
│   └── test_intent_predictor.py
└── src/
    └── safeway_guardian/
        ├── __init__.py
        ├── exceptions.py
        ├── hardware_abstraction.py
        ├── intent_predictor.py
        ├── safety_kernel.py
        └── verification.py
```

---

## 📄 Root Level Files

### README.md

(Using the refined README from the previous step, ensuring all pillars are covered. You can copy the previous README text here).

### pyproject.toml

```toml
[build-system]
requires = ["setuptools>=61.0", "wheel"]
build-backend = "setuptools.build_meta"

[project]
name = "safeway-guardian"
version = "0.1.0"
description = "Provable Safety for Physical Autonomy and Verifiable Behavior"
readme = "README.md"
requires-python = ">=3.9"
license = {text = "Apache-2.0"}
authors = [
    {name = "Safeway Guardian Team", email = "engineering@safewayguardian.ai"}
]
dependencies = [
    "numpy>=1.24.0",
    "scipy>=1.10.0",
    "z3-solver>=4.12.0", # For formal verification
    "torch>=2.0.0",      # For learned policies / intent prediction
]

[project.optional-dependencies]
dev = ["pytest>=7.0.0", "pytest-cov", "black", "mypy"]
```

### LICENSE

```text
Apache License 2.0
(Standard Apache 2.0 License text applies here)
```

### CONTRIBUTING.md

```markdown
# Contributing to Safeway Guardian

Safety is our primary metric. Before submitting a Pull Request, ensure:
1. **100% Test Coverage:** Any new safety feature must have a corresponding unit test.
2. **Formal Verification Check:** All modifications to `safety_kernel.py` must pass the `verification.py` suite.
3. **Graceful Degradation:** Any new policy must have a defined fallback state.
```

### .gitignore

```text
__pycache__/
*.py[cod]
*$py.class
.env
.venv
env/
build/
dist/
*.egg-info/
.pytest_cache/
.coverage
```

---

## 🧠 Source Code (src/safeway_guardian/)

### __init__.py

```python
from .safety_kernel import SafetyKernel
from .intent_predictor import HumanIntentPredictor
from .exceptions import SafetyViolationError, HardwareComplianceError

__version__ = "0.1.0"
```

### exceptions.py

```python
class SafetyError(Exception):
    """Base exception for all Safeway Guardian errors."""
    pass

class SafetyViolationError(SafetyError):
    """Raised when a proposed action violates formal or statistical safety bounds."""
    pass

class HardwareComplianceError(SafetyError):
    """Raised when physical hardware parameters exceed safe operational limits."""
    pass
```

### hardware_abstraction.py

```python
from .exceptions import HardwareComplianceError

class CompliantHardware:
    """
    Interface for compliant hardware (e.g., force-torque sensors, soft actuators).
    Ensures physical limits are never exceeded.
    """
    def __init__(self, max_force_newtons: float, max_velocity_mps: float):
        self.max_force = max_force_newtons
        self.max_velocity = max_velocity_mps

    def enforce_physical_limits(self, current_force: float, current_velocity: float) -> bool:
        if current_force > self.max_force or current_velocity > self.max_velocity:
            raise HardwareComplianceError(
                f"Physical limits exceeded! Force: {current_force}N, Velocity: {current_velocity}m/s"
            )
        return True
```

### intent_predictor.py

```python
import numpy as np

class HumanIntentPredictor:
    """
    Predicts human trajectory and intent to prevent accidents (e.g., crushing a hand).
    Utilizes probabilistic models to forecast human movement.
    """
    def __init__(self, confidence_threshold: float = 0.95):
        self.confidence_threshold = confidence_threshold

    def predict_trajectory(self, sensor_data: dict) -> np.ndarray:
        """
        Mock implementation: Returns a predicted 3D trajectory (x, y, z) of a human limb.
        In a real system, this would run a neural network (e.g., LSTM or Transformer).
        """
        # Simulated output: Predicting the human hand is moving towards (1.0, 1.0, 0.5)
        return np.array([1.0, 1.0, 0.5])
```

### verification.py

```python
import numpy as np

class SafetyVerifier:
    """
    Provides Formal and Statistical Safety Guarantees for Learned Policies.
    """
    @staticmethod
    def statistical_guarantee(policy_output: np.ndarray, confidence_bound: float = 0.99) -> bool:
        """
        Mock implementation of Hoeffding's inequality or similar statistical bound.
        Determines if the variance of the learned policy is within safe statistical limits.
        """
        # Simulated check: If the policy outputs extreme values, it's statistically unsafe.
        if np.max(np.abs(policy_output)) > 10.0:
            return False
        return True
```

### safety_kernel.py

```python
import time
from .exceptions import SafetyViolationError
from .intent_predictor import HumanIntentPredictor
from .hardware_abstraction import CompliantHardware
from .verification import SafetyVerifier

class SafetyKernel:
    """
    Real-time risk monitoring and graceful failure execution.
    Acts as the ultimate arbiter of safety before an action is executed.
    """
    def __init__(self, predictor: HumanIntentPredictor, hardware: CompliantHardware):
        self.predictor = predictor
        self.hardware = hardware
        self.is_system_safe = True

    def evaluate_action(self, proposed_action: list, sensor_data: dict) -> bool:
        """
        Evaluates a proposed robot action against human intent and safety guarantees.
        """
        # 1. Predict human intent
        human_trajectory = self.predictor.predict_trajectory(sensor_data)

        # 2. Check formal/statistical guarantees
        if not SafetyVerifier.statistical_guarantee(proposed_action):
            self.fail_gracefully("Action failed statistical safety guarantee.")
            return False

        # 3. Real-time risk monitoring (e.g., collision detection)
        distance_to_human = abs(proposed_action[0] - human_trajectory[0])
        if distance_to_human < 0.5: # Safety threshold
            self.fail_gracefully("Collision risk detected. Human intent predicts intersection.")
            return False

        # 4. Hardware compliance check
        try:
            self.hardware.enforce_physical_limits(
                current_force=proposed_action[1],
                current_velocity=proposed_action[2]
            )
        except Exception as e:
            self.fail_gracefully(str(e))
            return False

        return True

    def fail_gracefully(self, reason: str):
        """
        Executes a safe stop or retraction. Prevents dropping patients or crushing hands.
        """
        self.is_system_safe = False
        print(f"[SAFETY KERNEL ALERT] {reason}")
        print("[SAFETY KERNEL] Initiating graceful failure: Engaging brakes, reducing torque...")
        # Hardware-specific safe-stop logic would go here
        time.sleep(0.1) # Simulate stopping time
```

---

## 🧪 Tests (tests/)

### test_safety_kernel.py

```python
import pytest
from src.safeway_guardian import SafetyKernel, HumanIntentPredictor, HardwareComplianceError
from src.safeway_guardian.hardware_abstraction import CompliantHardware

@pytest.fixture
def setup_kernel():
    predictor = HumanIntentPredictor()
    hardware = CompliantHardware(max_force_newtons=50.0, max_velocity_mps=2.0)
    return SafetyKernel(predictor, hardware)

def test_safe_action(setup_kernel):
    # Action: [x_pos, force, velocity] (Far from human, safe force/vel)
    safe_action = [5.0, 10.0, 0.5]
    sensor_data = {}
    assert setup_kernel.evaluate_action(safe_action, sensor_data) is True

def test_collision_risk(setup_kernel):
    # Action is too close to the predicted human trajectory [1.0, 1.0, 0.5]
    unsafe_action = [1.1, 10.0, 0.5]
    sensor_data = {}
    assert setup_kernel.evaluate_action(unsafe_action, sensor_data) is False

def test_hardware_limits(setup_kernel):
    # Action exceeds max force (50N)
    unsafe_action = [5.0, 100.0, 0.5]
    sensor_data = {}
    assert setup_kernel.evaluate_action(unsafe_action, sensor_data) is False
```

### test_intent_predictor.py

*(Listed in the study's directory tree, but its content was not
included in the study as contributed — noted here so the record is
complete rather than silently dropped.)*

---

## 💻 Examples (examples/)

### hospital_assistant.py

```python
"""
Demonstration of Safeway Guardian in a Hospital Environment.
Simulates a robotic arm handing a medication bottle to a patient.
"""
from src.safeway_guardian import SafetyKernel, HumanIntentPredictor
from src.safeway_guardian.hardware_abstraction import CompliantHardware

def main():
    print("Initializing Safeway Guardian for Hospital Assistant...")

    # 1. Setup compliant hardware (Max 20N force so it doesn't crush a hand)
    arm_hardware = CompliantHardware(max_force_newtons=20.0, max_velocity_mps=1.0)

    # 2. Setup intent predictor
    predictor = HumanIntentPredictor()

    # 3. Initialize the Safety Kernel
    kernel = SafetyKernel(predictor, arm_hardware)

    # Scenario 1: Safe action
    print("\n--- Scenario 1: Handing over medication ---")
    proposed_action = [2.0, 5.0, 0.2] # [x_pos, force(N), velocity(m/s)]
    if kernel.evaluate_action(proposed_action, sensor_data={}):
        print("Action approved. Handing over medication.")

    # Scenario 2: Patient suddenly moves hand (Intent prediction catches it)
    print("\n--- Scenario 2: Patient reaches unexpectedly ---")
    proposed_action = [1.2, 5.0, 0.2] # Too close to predicted human trajectory
    if not kernel.evaluate_action(proposed_action, sensor_data={}):
        print("Action denied. Robot paused to protect patient.")

if __name__ == "__main__":
    main()
```

---

## 📚 Documentation (docs/)

### architecture.md

```markdown
# System Architecture

Safeway Guardian operates on a **Safety-First Middleware** architecture. The `SafetyKernel` sits between the AI planner (the "brain") and the hardware (the "body").

1. **AI Planner** proposes an action.
2. **Human Intent Predictor** forecasts human movement.
3. **Safety Kernel** intercepts the action and runs it against formal/statistical guarantees.
4. **Compliant Hardware** physically enforces maximum force/velocity limits.

If any check fails, the `fail_gracefully()` method is called, bringing the robot to a safe stop without dropping payloads or causing harm.
```

### safety_guarantees.md

```markdown
# Formal & Statistical Guarantees

Deploying robots in homes and hospitals requires mathematical proof, not just empirical testing.

- **Statistical Guarantees:** We use Hoeffding's Inequality and PAC (Probably Approximately Correct) learning bounds to guarantee that our neural network policies will not output dangerous trajectories with a 99.9% confidence interval.
- **Formal Verification:** We utilize Satisfiability Modulo Theories (SMT) solvers (like Z3) to mathematically prove that the control loop will always enter a safe state before a collision occurs.
```

### intent_prediction.md

*(Listed in the study's directory tree, but its content was not
included in the study as contributed. This repo's own
`docs/intent_prediction.md` describes the predictor that is actually
implemented.)*
