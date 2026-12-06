"""Human-intent prediction for the Safeway safety kernel.

HONESTY NOTE — this module is a **stub**, not a trained model.

:class:`HumanIntentPredictor` defines the interface the safety kernel
expects (``future_positions(observation, horizon_s)``) and ships with a
deliberately simple heuristic behind it: constant-velocity
extrapolation of a tracked human position. It does not learn, it has
never seen training data, and its predictions are only as good as the
tracking feed and the assumption that people keep moving the way they
are already moving.

If ``model_path`` points to a file that does not exist, the predictor
says so plainly (see ``model_status``) and falls back to the stub. If
the file exists, this package still cannot run it — it has no ONNX
runtime — so the stub stays active and ``model_loaded`` stays
``False``. A future release may wire a real model behind the same
interface; until then, nothing here pretends otherwise.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np


class HumanIntentPredictor:
    """Predict where a tracked human will be over a short horizon.

    Parameters
    ----------
    model_path:
        Optional path to a trained model file. Recorded and reported
        honestly; see the module docstring for why ``model_loaded`` is
        always ``False`` in this release.
    """

    def __init__(self, model_path: str | Path | None = None) -> None:
        self.model_path = str(model_path) if model_path is not None else None
        self.model_loaded: bool = False
        self.uses_stub: bool = True
        if model_path is None:
            self.model_status = (
                "no model_path given; constant-velocity stub predictor active"
            )
        elif not Path(model_path).exists():
            self.model_status = (
                f"model file not found: {model_path}; "
                "falling back to the constant-velocity stub predictor"
            )
        else:
            self.model_status = (
                f"model file present at {model_path}, but this package has no "
                "model runtime; constant-velocity stub predictor remains active"
            )

    def future_positions(
        self, observation: dict[str, Any], horizon_s: float = 1.0, dt: float = 0.1
    ) -> np.ndarray | None:
        """Extrapolate the tracked human's position over ``horizon_s``.

        Reads ``human_position`` and ``human_velocity`` (3-vectors, in
        metres and metres/second) from the observation. Returns an
        ``(N, 3)`` array of predicted positions including the current
        one, or ``None`` when the observation tracks no human.
        """
        pos = observation.get("human_position")
        if pos is None:
            return None
        p = np.asarray(pos, dtype=float).reshape(3)
        v = np.asarray(observation.get("human_velocity", [0.0, 0.0, 0.0]), dtype=float).reshape(3)
        steps = max(1, int(round(horizon_s / dt)))
        times = np.linspace(0.0, horizon_s, steps + 1)
        return p[None, :] + np.outer(times, v)

    def predict(
        self, observation: dict[str, Any], horizon_s: float = 1.0, dt: float = 0.1
    ) -> dict[str, Any]:
        """Full prediction record, including the method used."""
        positions = self.future_positions(observation, horizon_s=horizon_s, dt=dt)
        return {
            "method": "constant_velocity_stub",
            "model_loaded": self.model_loaded,
            "model_status": self.model_status,
            "horizon_s": horizon_s,
            "predicted_positions": (
                positions.tolist() if positions is not None else []
            ),
        }
