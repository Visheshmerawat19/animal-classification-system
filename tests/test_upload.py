import io
import tempfile
import unittest
from unittest.mock import patch

from PIL import Image
from app import app
from utils.predictor import ModelNotReadyError


def image_bytes():
    data = io.BytesIO()
    Image.new("RGB", (64, 64), "green").save(data, format="JPEG")
    data.seek(0)
    return data


class UploadTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.original_upload_folder = app.config["UPLOAD_FOLDER"]
        app.config.update(TESTING=True, UPLOAD_FOLDER=self.temp.name)
        self.client = app.test_client()

    def tearDown(self):
        app.config["UPLOAD_FOLDER"] = self.original_upload_folder
        self.temp.cleanup()

    def test_invalid_extension_is_rejected(self):
        response = self.client.post("/api/predict", data={"image": (io.BytesIO(b"x"), "notes.txt")})
        self.assertEqual(response.status_code, 400)

    def test_corrupt_image_is_rejected(self):
        response = self.client.post("/api/predict", data={"image": (io.BytesIO(b"not image"), "broken.jpg")})
        self.assertEqual(response.status_code, 400)

    def test_upload_over_10_mb_is_rejected(self):
        payload = io.BytesIO(b"x" * (10 * 1024 * 1024 + 1))
        response = self.client.post("/api/predict", data={"image": (payload, "large.jpg")})
        self.assertEqual(response.status_code, 413)

    def test_valid_image_is_classified_and_recorded(self):
        result = {"success": True, "status": "classified", "prediction": "Cattle", "confidence": 98.0,
                  "message": "Cattle detected successfully."}
        with patch("app.get_predictor") as get_predictor, patch("app.add_prediction") as add_prediction:
            get_predictor.return_value.predict.return_value = result
            response = self.client.post("/api/predict", data={"animal_category": "Cattle",
                "image": (image_bytes(), "cow.jpg")})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["prediction"], "Cattle")
        self.assertEqual(response.get_json()["animal_category"], "Cattle")
        self.assertIn(response.get_json()["model_mode"], {"imagenet-baseline", "project-trained"})
        add_prediction.assert_called_once()

    def test_unknown_selected_category_is_rejected(self):
        response = self.client.post("/api/predict", data={"animal_category": "Dog",
            "image": (image_bytes(), "dog.jpg")})
        self.assertEqual(response.status_code, 400)

    def test_uploaded_images_are_not_publicly_browsable(self):
        response = self.client.get("/uploads/private-image.jpg")
        self.assertEqual(response.status_code, 404)

    def test_valid_photo_is_not_misreported_when_model_is_missing(self):
        with patch("app.get_predictor", side_effect=ModelNotReadyError("not trained")):
            response = self.client.post("/classify", data={"image": (image_bytes(), "sample.jpg")})
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Not analyzed", response.data)
        self.assertIn(b"no animal prediction was made", response.data.lower())
        self.assertIn(b"passed file checks", response.data.lower())


if __name__ == "__main__":
    unittest.main()
