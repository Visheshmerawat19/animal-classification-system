import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

import numpy as np
from PIL import Image

from utils.predictor import AnimalPredictor


class PredictionRejectionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.image_path = Path(self.temp.name) / "sample.jpg"
        Image.new("RGB", (64, 64), "gray").save(self.image_path)
        self.predictor = AnimalPredictor.__new__(AnimalPredictor)
        self.predictor.class_names = ["buffalo", "cattle", "other"]
        self.predictor.threshold = 0.65
        self.predictor.baseline_mode = False
        self.predictor.model = Mock()

    def tearDown(self):
        self.temp.cleanup()

    def test_other_class_is_marked_unsupported(self):
        self.predictor.model.predict.return_value = np.array([[0.03, 0.02, 0.95]])
        result = self.predictor.predict(self.image_path)
        self.assertFalse(result["success"])
        self.assertEqual(result["prediction"], "Unsupported image")
        self.assertEqual(result["status"], "invalid")

    def test_low_support_score_is_rejected(self):
        self.predictor.model.predict.return_value = np.array([[0.10, 0.50, 0.40]])
        result = self.predictor.predict(self.image_path)
        self.assertFalse(result["success"])
        self.assertEqual(result["prediction"], "Unsupported image")

    def test_secondary_buffalo_score_overrides_ox_for_ambiguous_bovine(self):
        predictor = self.predictor
        predictor.baseline_mode = True
        predictor.imagenet_labels = {
            "345": ["n02403003", "ox"],
            "346": ["n02408429", "water_buffalo"],
            "700": ["n00000001", "other_object"],
        }
        scores = np.zeros(1000, dtype=np.float32)
        scores[345] = 0.775
        scores[346] = 0.094
        predictor.model.predict.return_value = np.expand_dims(scores, axis=0)
        result = predictor.predict(self.image_path)
        self.assertEqual(result["prediction"], "Buffalo")
        self.assertLess(result["confidence"], 20)
        self.assertIn("lower-confidence", result["message"])

    def test_general_image_top_label_is_unsupported(self):
        predictor = self.predictor
        predictor.baseline_mode = True
        predictor.imagenet_labels = {
            "345": ["n02403003", "ox"],
            "346": ["n02408429", "water_buffalo"],
            "700": ["n00000001", "other_object"],
        }
        scores = np.zeros(1000, dtype=np.float32)
        scores[700] = 0.8
        predictor.model.predict.return_value = np.expand_dims(scores, axis=0)
        result = predictor.predict(self.image_path)
        self.assertEqual(result["prediction"], "Unsupported image")


if __name__ == "__main__":
    unittest.main()
