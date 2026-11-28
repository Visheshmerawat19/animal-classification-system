from pathlib import Path
import os

BASE_DIR = Path(__file__).resolve().parent
DATASET_RAW_DIR = BASE_DIR / "dataset" / "raw"
DATASET_PROCESSED_DIR = BASE_DIR / "dataset" / "processed"
MODEL_DIR = BASE_DIR / "models"
MODEL_PATH = MODEL_DIR / "best_model.keras"
CLASS_NAMES_PATH = MODEL_DIR / "class_names.json"
MODEL_CONFIG_PATH = MODEL_DIR / "model_config.json"
IMAGENET_WEIGHTS_PATH = MODEL_DIR / "imagenet_mobilenet_v2_weights.h5"
IMAGENET_LABELS_PATH = MODEL_DIR / "imagenet_class_index.json"
RESULTS_DIR = BASE_DIR / "results"
UPLOAD_FOLDER = BASE_DIR / "uploads"
DATABASE_DIR = BASE_DIR / "database"
DATABASE_PATH = DATABASE_DIR / "predictions.db"

ALLOWED_EXTENSIONS = {"jpg", "jpeg", "png", "webp"}
MAX_CONTENT_LENGTH = 10 * 1024 * 1024  # 10 MB
IMAGE_SIZE = (224, 224)
CLASS_NAMES = ["buffalo", "cattle", "other"]
CONFIDENCE_THRESHOLD = float(os.getenv("CONFIDENCE_THRESHOLD", "0.65"))
