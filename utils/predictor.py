import json
from pathlib import Path
import numpy as np
import tensorflow as tf
from config import (MODEL_PATH, CLASS_NAMES_PATH, MODEL_CONFIG_PATH,
                    IMAGENET_WEIGHTS_PATH, IMAGENET_LABELS_PATH, CONFIDENCE_THRESHOLD)
from utils.preprocessing import load_image_array

class ModelNotReadyError(RuntimeError):
    pass

class AnimalPredictor:
    def __init__(self):
        self.baseline_mode = False
        if MODEL_PATH.exists() and CLASS_NAMES_PATH.exists():
            self.model = tf.keras.models.load_model(MODEL_PATH)
            self.class_names = json.loads(CLASS_NAMES_PATH.read_text(encoding="utf-8"))
            if self.class_names != ["buffalo", "cattle", "other"]:
                raise ModelNotReadyError("Model class order is invalid. Retrain it with the current class configuration.")
            self.threshold = CONFIDENCE_THRESHOLD
            if MODEL_CONFIG_PATH.exists():
                cfg = json.loads(MODEL_CONFIG_PATH.read_text(encoding="utf-8"))
                self.threshold = float(cfg.get("confidence_threshold", self.threshold))
            return

        if not IMAGENET_WEIGHTS_PATH.exists() or not IMAGENET_LABELS_PATH.exists():
            raise ModelNotReadyError(
                "No image classifier is installed. Add a labeled dataset and train the project model, "
                "or restore the bundled MobileNetV2 ImageNet weights."
            )
        from tensorflow.keras.applications import MobileNetV2
        self.model = MobileNetV2(weights=None, include_top=True, input_shape=(224, 224, 3))
        self.model.load_weights(IMAGENET_WEIGHTS_PATH)
        self.class_names = ["buffalo", "cattle", "other"]
        self.imagenet_labels = json.loads(IMAGENET_LABELS_PATH.read_text(encoding="utf-8"))
        self.baseline_mode = True
        self.threshold = 0.20

    def predict(self, image_path):
        image = load_image_array(image_path)
        if self.baseline_mode:
            image = tf.keras.applications.mobilenet_v2.preprocess_input(image)
        probabilities = self.model.predict(np.expand_dims(image, axis=0), verbose=0)[0]
        index = int(np.argmax(probabilities))
        confidence = float(probabilities[index])
        if self.baseline_mode:
            label = self.imagenet_labels[str(index)][1]
            buffalo_index = next(int(i) for i, value in self.imagenet_labels.items()
                                 if value[1] == "water_buffalo")
            ox_index = next(int(i) for i, value in self.imagenet_labels.items()
                            if value[1] == "ox")
            buffalo_score = float(probabilities[buffalo_index])
            ox_score = float(probabilities[ox_index])
            secondary_buffalo_match = (
                label == "ox" and buffalo_score >= 0.08
                and buffalo_score >= ox_score * 0.10
            )
            if label == "water_buffalo" and confidence >= self.threshold:
                prediction, prediction_score = "Buffalo", confidence
            elif secondary_buffalo_match:
                prediction, prediction_score = "Buffalo", buffalo_score
            elif label == "ox" and confidence >= self.threshold:
                prediction, prediction_score = "Cattle", confidence
            else:
                return {
                    "success": False, "status": "invalid", "prediction": "Unsupported image",
                    "confidence": round(confidence * 100, 2),
                    "message": "Unsupported Image – Please upload a cattle or buffalo image."
                }
            if secondary_buffalo_match:
                return {
                    "success": True, "status": "classified", "prediction": prediction,
                    "confidence": round(prediction_score * 100, 2),
                    "message": "The buffalo label is a lower-confidence match; the general model also considered cattle-like labels."
                }
            return {
                "success": True, "status": "classified", "prediction": prediction,
                "confidence": round(prediction_score * 100, 2),
                "message": f"The ImageNet model recognized this photo as {prediction.lower()}."
            }

        predicted_class = self.class_names[index]
        support_score = float(1.0 - probabilities[self.class_names.index("other")])
        if predicted_class == "other" or support_score < self.threshold:
            return {
                "success": False, "status": "invalid",
                "prediction": "Unsupported image", "confidence": round(confidence * 100, 2),
                "message": "Unsupported Image – Please upload a cattle or buffalo image."
            }
        label = predicted_class.capitalize()
        return {
            "success": True, "status": "classified",
            "prediction": label, "confidence": round(confidence * 100, 2),
            "message": f"{label} detected successfully."
        }
