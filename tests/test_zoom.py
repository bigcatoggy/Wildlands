"""Camera zoom regression tests (no OpenGL context required)."""
import unittest

from game.config import CAMERA_MAX_ZOOM, CAMERA_MIN_ZOOM
from game.zoom import change_zoom, smooth_zoom


class ZoomTests(unittest.TestCase):
    def test_default_view_is_min_zoom(self):
        self.assertEqual(CAMERA_MIN_ZOOM, 1.0)

    def test_wheel_up_moves_camera_closer(self):
        self.assertAlmostEqual(change_zoom(1.0, 1), 1.25)
        self.assertAlmostEqual(change_zoom(1.25, 1), 1.5)

    def test_wheel_down_restores_original_view_but_never_zooms_out(self):
        self.assertEqual(change_zoom(1.0, -1), CAMERA_MIN_ZOOM)
        self.assertEqual(change_zoom(1.5, -2), CAMERA_MIN_ZOOM)

    def test_limits_also_work_for_large_scroll_events(self):
        self.assertEqual(change_zoom(2.0, 1000), CAMERA_MAX_ZOOM)
        self.assertEqual(change_zoom(2.0, -1000), CAMERA_MIN_ZOOM)

    def test_easing_moves_towards_target_without_overshooting(self):
        near = smooth_zoom(1.0, 3.0, 1 / 60)
        self.assertGreater(near, 1.0)
        self.assertLess(near, 3.0)
        self.assertEqual(smooth_zoom(1.0, 1.0, 1 / 60), 1.0)
        self.assertEqual(smooth_zoom(1.0, 3.0, 0), 1.0)

    def test_zoom_out_easing_converges(self):
        current = 3.0
        for _ in range(60):
            current = smooth_zoom(current, 1.0, 1 / 60)
        self.assertAlmostEqual(current, 1.0, places=3)


if __name__ == "__main__":
    unittest.main()
