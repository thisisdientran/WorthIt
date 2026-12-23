from PIL import Image
import numpy as np

from server.preprocessing import CNN_IMAGE_SIZE, prepare_cnn_input


def test_prepare_cnn_input_matches_colab_shape_dtype_and_range():
    image = Image.new("RGBA", (10, 20), (10, 20, 30, 255))
    result = prepare_cnn_input(image)
    assert result.shape == (1, *reversed(CNN_IMAGE_SIZE), 3)
    assert result.dtype == np.float32
    assert result[0, 0, 0].tolist() == [10.0, 20.0, 30.0]
    assert result.max() <= 255
