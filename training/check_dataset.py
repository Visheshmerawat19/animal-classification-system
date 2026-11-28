"""Validate the labeled image folders before creating splits or training."""
from collections import Counter
import hashlib
from pathlib import Path
import sys

from PIL import Image, UnidentifiedImageError

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from config import CLASS_NAMES, DATASET_RAW_DIR

EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
MIN_IMAGES_PER_CLASS = 10


def inspect_dataset(root=DATASET_RAW_DIR):
    counts = Counter()
    hashes = {}
    corrupted = []
    duplicates = []
    missing = []
    for class_name in CLASS_NAMES:
        class_dir = Path(root) / class_name
        if not class_dir.is_dir():
            missing.append(class_name)
            continue
        for path in sorted(class_dir.rglob("*")):
            if not path.is_file() or path.name == ".gitkeep" or path.suffix.lower() not in EXTENSIONS:
                continue
            try:
                with Image.open(path) as image:
                    image.verify()
                digest = hashlib.sha256(path.read_bytes()).hexdigest()
                counts[class_name] += 1
                if digest in hashes:
                    duplicates.append((str(path), hashes[digest]))
                else:
                    hashes[digest] = str(path)
            except (UnidentifiedImageError, OSError, ValueError):
                corrupted.append(str(path))
    return counts, corrupted, duplicates, missing


def main():
    counts, corrupted, duplicates, missing = inspect_dataset()
    print("Raw dataset image counts:")
    for class_name in CLASS_NAMES:
        print(f"  {class_name}: {counts[class_name]}")
    if missing:
        print("Missing class folders: " + ", ".join(missing))
    if corrupted:
        print(f"Corrupted images ({len(corrupted)}):")
        for path in corrupted:
            print(f"  {path}")
    if duplicates:
        print(f"Duplicate images ({len(duplicates)}):")
        for path, original in duplicates:
            print(f"  {path} duplicates {original}")
    populated = [counts[name] for name in CLASS_NAMES if counts[name]]
    if populated and max(populated) > 2 * min(populated):
        print("Warning: class counts differ by more than 2:1; consider balancing the dataset.")
    insufficient = [name for name in CLASS_NAMES if counts[name] < MIN_IMAGES_PER_CLASS]
    if insufficient:
        print("Dataset incomplete. Each class needs at least 10 valid, unique images before preparation/training.")
        return 1
    if corrupted or duplicates:
        print("Resolve corrupted files and duplicate content before preparation/training.")
        return 1
    print("Dataset validation passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
