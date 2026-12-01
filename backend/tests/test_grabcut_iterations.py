import unittest
import cv2
import numpy as np

from app.core.grabcut import GrabCutEngine
from app.models.session import SegmentationSession
from app.schemas.segmentation import InitializeRequest, Rectangle, RefineRequest, Stroke, Point
from app.services.segmentation_service import segmentation_service


def sample_image():
    image = np.zeros((96, 96, 3), dtype=np.uint8)
    image[:] = (35, 95, 145)
    cv2.rectangle(image, (25, 18), (72, 78), (180, 190, 205), -1)
    cv2.circle(image, (48, 46), 15, (210, 80, 45), -1)
    return image


class GrabCutIterationTests(unittest.TestCase):
    def test_fixed_iterations_record_exact_count(self):
        image = sample_image()
        run = GrabCutEngine.initialize(image, (8, 8, 80, 80), iterations=3)
        self.assertEqual(len(run.history), 3)
        self.assertEqual(len(run.snapshots), 3)
        self.assertEqual([x.iteration for x in run.history], [1, 2, 3])
        self.assertTrue(all(0 <= x.mask_change_rate <= 100 for x in run.history))
        self.assertTrue(all(x.foreground_ratio >= 0 for x in run.history))

    def test_adaptive_stopping_is_bounded(self):
        run = GrabCutEngine.initialize(
            sample_image(), (8, 8, 80, 80), iterations=8,
            adaptive=True, convergence_threshold=100.0, stable_iterations=1,
        )
        self.assertGreaterEqual(len(run.history), 2)
        self.assertLess(len(run.history), 8)
        self.assertIn("连续", run.stop_reason)

    def test_refine_reuses_existing_models_and_keeps_hard_labels(self):
        image = sample_image()
        first = GrabCutEngine.initialize(image, (8, 8, 80, 80), iterations=2)
        stroke = Stroke(id="fg", type="foreground", radius=4, points=[Point(x=48, y=46)])
        refined = GrabCutEngine.refine(
            image, (8, 8, 80, 80), [stroke], iterations=2,
            previous_mask=first.mask, previous_bgd_model=first.bgd_model,
            previous_fgd_model=first.fgd_model, reuse_model=True,
        )
        self.assertEqual(len(refined.history), 2)
        self.assertEqual(int(refined.mask[46, 48]), cv2.GC_FGD)

    def test_api_result_includes_history_and_snapshot_urls(self):
        image = sample_image()
        session = SegmentationSession("test", "sample.png", image, "png", 100)
        request = InitializeRequest(rectangle=Rectangle(x=8, y=8, width=80, height=80), iterations=2)
        result = segmentation_service.initialize(session, request)
        self.assertEqual(result.iterations, 2)
        self.assertEqual(len(result.iteration_history), 2)
        self.assertIn("/iterations/0/mask", result.iteration_history[0].mask_url)
        self.assertEqual(len(session.iteration_snapshots), 2)

    def test_refine_can_initialize_first_pass_with_user_strokes(self):
        image = sample_image()
        session = SegmentationSession("first-refine", "sample.png", image, "png", 100)
        strokes = [
            Stroke(id="fg", type="foreground", radius=4, points=[Point(x=48, y=46)]),
            Stroke(id="bg", type="background", radius=3, points=[Point(x=10, y=10)]),
        ]
        request = RefineRequest(
            rectangle=Rectangle(x=8, y=8, width=80, height=80),
            iterations=2, strokes=strokes,
        )
        result = segmentation_service.refine(session, request)
        self.assertTrue(session.initialized)
        self.assertEqual(result.iterations, 2)
        self.assertEqual(int(session.mask[46, 48]), cv2.GC_FGD)


if __name__ == "__main__":
    unittest.main()
