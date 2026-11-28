from pathlib import Path
from uuid import uuid4
from PIL import Image
from werkzeug.utils import secure_filename

def save_upload(file, upload_dir):
    upload_dir = Path(upload_dir)
    upload_dir.mkdir(parents=True, exist_ok=True)
    safe_name = secure_filename(file.filename) or "upload"
    extension = Path(safe_name).suffix.lower()
    stored_name = f"{uuid4().hex}{extension}"
    destination = upload_dir / stored_name
    image = Image.open(file.stream).convert("RGB")
    output_format = {".jpg": "JPEG", ".jpeg": "JPEG", ".png": "PNG", ".webp": "WEBP"}[extension]
    image.save(destination, format=output_format)
    return destination, safe_name
