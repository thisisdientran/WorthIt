from PIL import Image
import numpy as np


CNN_IMAGE_SIZE = (224, 224)


def prepare_cnn_input(image: Image.Image) -> np.ndarray:
    """Match the notebook inference path: RGB, resize, float32, batch dimension.

    The notebooks do not divide by 255; the saved Keras model's preprocessing
    behavior is therefore intentionally left unchanged here.
    """
    rgb = image.convert("RGB")
    resized = rgb.resize(CNN_IMAGE_SIZE)
    array = np.asarray(resized, dtype=np.float32)
    return np.expand_dims(array, axis=0)
