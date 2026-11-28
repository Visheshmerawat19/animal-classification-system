"""Create reproducible train/validation/test splits from dataset/raw.

Put source images in:
dataset/raw/cattle, dataset/raw/buffalo, dataset/raw/other
"""
from pathlib import Path
import hashlib
import random
import shutil
import sys
from PIL import Image
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from config import DATASET_RAW_DIR, DATASET_PROCESSED_DIR, CLASS_NAMES
from training.check_dataset import inspect_dataset, MIN_IMAGES_PER_CLASS

SEED = 42
SPLITS = {"train": 0.70, "validation": 0.15, "test": 0.15}
EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}

def main():
    counts, corrupted, duplicates, missing = inspect_dataset()
    if missing or corrupted or duplicates or any(counts[c] < MIN_IMAGES_PER_CLASS for c in CLASS_NAMES):
        raise SystemExit("Dataset validation failed. Run python training/check_dataset.py and resolve all reported issues.")
    random.seed(SEED)
    for split in SPLITS:
        for cls in CLASS_NAMES:
            (DATASET_PROCESSED_DIR / split / cls).mkdir(parents=True, exist_ok=True)
    for cls in CLASS_NAMES:
        source = DATASET_RAW_DIR / cls
        if not source.exists():
            raise SystemExit(f"Missing dataset folder: {source}")
        images = []
        seen = set()
        for path in source.rglob("*"):
            if not path.is_file() or path.name == ".gitkeep" or path.suffix.lower() not in EXTENSIONS:
                continue
            try:
                with Image.open(path) as im:
                    im.verify()
                digest = hashlib.sha256(path.read_bytes()).hexdigest()
                if digest in seen:
                    print(f"Skipping duplicate image in {cls}: {path}")
                    continue
                seen.add(digest)
                images.append(path)
            except Exception:
                print(f"Skipping corrupted image: {path}")
        random.shuffle(images)
        if len(images) < 10:
            raise SystemExit(f"Class '{cls}' has only {len(images)} valid images. Add at least 10; more is strongly recommended.")
        n = len(images)
        n_train = int(n * SPLITS["train"])
        n_val = int(n * SPLITS["validation"])
        partitions = {
            "train": images[:n_train],
            "validation": images[n_train:n_train+n_val],
            "test": images[n_train+n_val:]
        }
        for split, paths in partitions.items():
            target = DATASET_PROCESSED_DIR / split / cls
            # Remove only prior derived image files in this class folder.
            for old in target.iterdir():
                if old.is_file() and old.suffix.lower() in EXTENSIONS:
                    old.unlink()
            for index, path in enumerate(paths):
                shutil.copy2(path, target / f"{cls}_{index:05d}{path.suffix.lower()}")
        print(f"{cls}: {len(images)} images split into " +
              ", ".join(f"{k}={len(v)}" for k,v in partitions.items()))
    print("Dataset preparation complete.")

if __name__ == "__main__":
    main()
