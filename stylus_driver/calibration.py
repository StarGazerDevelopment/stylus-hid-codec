"""Pressure curve mapping (pure Python, no numpy required)."""

from __future__ import annotations


def apply_pressure_curve(raw_pressure, max_pressure: int = 4096, gamma: float = 1.0, min_pressure: int = 0) -> int:
    """Map raw pressure through a gamma curve.

    ``normalized = clamp((raw - min) / (max - min), 0, 1)`` then
    ``out = round(normalized ** gamma * max)``. ``gamma < 1`` makes light
    presses stronger; ``gamma > 1`` makes the curve softer.
    """
    if max_pressure <= 0:
        raise ValueError("max_pressure must be > 0")
    if not 0 <= min_pressure < max_pressure:
        raise ValueError("min_pressure must be in [0, max_pressure)")
    if gamma <= 0:
        raise ValueError("gamma must be > 0")
    span = max_pressure - min_pressure
    normalized = (float(raw_pressure) - min_pressure) / span
    normalized = min(max(normalized, 0.0), 1.0)
    adjusted = normalized ** gamma
    return int(round(adjusted * max_pressure))


def deadzone(raw_pressure, threshold: int = 20) -> int:
    """Zero out tiny pressure values to suppress resting-pen noise."""
    return 0 if raw_pressure < threshold else int(raw_pressure)


def calibration_points(raw_values, max_pressure: int = 4096, gamma: float = 1.0):
    return [apply_pressure_curve(v, max_pressure=max_pressure, gamma=gamma) for v in raw_values]
