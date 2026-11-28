import numpy as np
from PIL import Image
from config import IMAGE_SIZE

def load_image_array(image_path):
    image = Image.open(image_path).convert("RGB").resize(IMAGE_SIZE)
    return np.asarray(image, dtype=np.float32)
