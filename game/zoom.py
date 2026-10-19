"""Camera zoom math, kept independent of Arcade for easy testing."""
import math

from .config import (CAMERA_MAX_ZOOM, CAMERA_MIN_ZOOM,
                     CAMERA_ZOOM_SMOOTHNESS, CAMERA_ZOOM_STEP)


def change_zoom(target: float, scroll_y: float) -> float:
    """Adjust desired zoom by mouse wheel amount, always within the limits."""
    return max(CAMERA_MIN_ZOOM,
               min(CAMERA_MAX_ZOOM, target + scroll_y * CAMERA_ZOOM_STEP))


def smooth_zoom(current: float, target: float, delta_time: float) -> float:
    """Frame-rate-independent easing towards the zoom target."""
    factor = 1.0 - math.exp(-CAMERA_ZOOM_SMOOTHNESS * max(0.0, delta_time))
    next_zoom = current + (target - current) * factor
    return target if abs(next_zoom - target) < 0.001 else next_zoom
