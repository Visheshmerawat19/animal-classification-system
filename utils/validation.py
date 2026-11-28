from pathlib import Path
from PIL import Image, UnidentifiedImageError
from config import ALLOWED_EXTENSIONS

def validate_upload(file):
    if file is None or not file.filename:
        return False, "Please choose an image first."
    suffix = Path(file.filename).suffix.lower().lstrip(".")
    if suffix not in ALLOWED_EXTENSIONS:
        return False, "Unsupported file format. Upload JPG, JPEG, PNG or WEBP."
    try:
        file.stream.seek(0)
        image = Image.open(file.stream)
        image.verify()
        file.stream.seek(0)
        image = Image.open(file.stream)
        if image.width < 32 or image.height < 32:
            return False, "Image is too small. Please upload a clearer image."
        if image.width * image.height > 25_000_000:
            return False, "Image dimensions are too large."
        file.stream.seek(0)
        return True, "Valid image."
    except (UnidentifiedImageError, OSError, ValueError):
        file.stream.seek(0)
        return False, "The uploaded file is not a valid image or is corrupted."
