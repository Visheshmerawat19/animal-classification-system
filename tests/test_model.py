import unittest

from config import IMAGE_SIZE, CLASS_NAMES
from utils.preprocessing import load_image_array
from PIL import Image


class ModelInputTests(unittest.TestCase):
    def test_model_input_shape_and_class_order(self):
        self.assertEqual(IMAGE_SIZE, (224, 224))
        self.assertEqual(CLASS_NAMES, ["buffalo", "cattle", "other"])

    def test_preprocessing_returns_rgb_float_array(self):
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as directory:
            image_path = Path(directory) / "sample.jpg"
            Image.new("RGB", (64, 32), "green").save(image_path)
            array = load_image_array(image_path)
        self.assertEqual(array.shape, (224, 224, 3))
        self.assertEqual(str(array.dtype), "float32")


if __name__ == "__main__":
    unittest.main()
