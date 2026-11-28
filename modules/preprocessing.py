
"""
Image preprocessing utilities for AI-Driven Examination & OSM.

Purpose:
- Prepare uploaded answer-sheet images for OCR.
- Improve OCR accuracy using grayscale, denoising,
  contrast enhancement and adaptive thresholding.
- Keep processing lightweight for faster hackathon demos.
- Return a processed image path that can be directly
  consumed by the OCR module.
"""

from pathlib import Path

import cv2
import numpy as np


# ============================================================
# CONFIGURATION
# ============================================================

# Very large images can make OCR unnecessarily slow.
MAX_IMAGE_WIDTH = 2200
MAX_IMAGE_HEIGHT = 3000

# Minimum width useful for OCR.
MIN_IMAGE_WIDTH = 1000

# Gaussian blur kernel.
BLUR_KERNEL = (3, 3)

# Adaptive threshold configuration.
THRESHOLD_BLOCK_SIZE = 11
THRESHOLD_C = 2


# ============================================================
# BASIC HELPERS
# ============================================================

def _validate_image(image):
    """
    Validate that OpenCV successfully loaded an image.
    """

    if image is None:
        raise ValueError(
            "Unable to read uploaded image. "
            "The image may be corrupted or unsupported."
        )

    if not isinstance(image, np.ndarray):
        raise ValueError(
            "Invalid image data received."
        )

    if image.size == 0:
        raise ValueError(
            "Uploaded image is empty."
        )

    return image


def _resize_for_ocr(image):
    """
    Resize an image only when necessary.

    Very large images increase OCR processing time.
    Small images are upscaled slightly to improve readability.
    """

    height, width = image.shape[:2]

    if width <= 0 or height <= 0:
        return image

    # --------------------------------------------------------
    # Downscale very large images
    # --------------------------------------------------------

    scale = 1.0

    if width > MAX_IMAGE_WIDTH:
        scale = min(
            scale,
            MAX_IMAGE_WIDTH / float(width)
        )

    if height > MAX_IMAGE_HEIGHT:
        scale = min(
            scale,
            MAX_IMAGE_HEIGHT / float(height)
        )

    if scale < 1.0:

        new_width = max(
            1,
            int(width * scale)
        )

        new_height = max(
            1,
            int(height * scale)
        )

        image = cv2.resize(
            image,
            (new_width, new_height),
            interpolation=cv2.INTER_AREA
        )

        return image

    # --------------------------------------------------------
    # Slightly upscale small images
    # --------------------------------------------------------

    if width < MIN_IMAGE_WIDTH:

        upscale = min(
            2.0,
            MIN_IMAGE_WIDTH / float(width)
        )

        new_width = int(width * upscale)
        new_height = int(height * upscale)

        image = cv2.resize(
            image,
            (new_width, new_height),
            interpolation=cv2.INTER_CUBIC
        )

    return image


def _ensure_odd(value):
    """
    OpenCV adaptive threshold requires an odd block size.
    """

    value = int(value)

    if value < 3:
        value = 3

    if value % 2 == 0:
        value += 1

    return value


# ============================================================
# MAIN PREPROCESSING FUNCTION
# ============================================================

def preprocess_image(input_path):
    """
    Preprocess an uploaded answer-sheet image.

    Processing pipeline:

        Uploaded Image
              ↓
        Resize if required
              ↓
        Grayscale
              ↓
        Contrast enhancement
              ↓
        Light denoising
              ↓
        Adaptive threshold
              ↓
        Processed PNG
              ↓
        OCR

    PDF files are returned unchanged because PDF processing
    is handled separately by the OCR module.

    Parameters
    ----------
    input_path : str | Path
        Path of uploaded image/PDF.

    Returns
    -------
    str
        Path of processed image or original PDF.

    Raises
    ------
    FileNotFoundError
        If input file does not exist.

    ValueError
        If image cannot be read or processed.
    """

    input_path = Path(input_path)

    # ========================================================
    # FILE VALIDATION
    # ========================================================

    if not input_path.exists():

        raise FileNotFoundError(
            f"File not found: {input_path}"
        )

    if not input_path.is_file():

        raise ValueError(
            f"Input path is not a file: {input_path}"
        )

    # ========================================================
    # PDF
    # ========================================================

    if input_path.suffix.lower() == ".pdf":

        return str(input_path)

    # ========================================================
    # SUPPORTED IMAGE EXTENSIONS
    # ========================================================

    supported_extensions = {
        ".png",
        ".jpg",
        ".jpeg",
        ".bmp",
        ".tif",
        ".tiff",
        ".webp"
    }

    if input_path.suffix.lower() not in supported_extensions:

        raise ValueError(
            f"Unsupported image format: "
            f"{input_path.suffix}"
        )

    # ========================================================
    # READ IMAGE
    # ========================================================

    image = cv2.imread(
        str(input_path),
        cv2.IMREAD_COLOR
    )

    image = _validate_image(image)

    # ========================================================
    # RESIZE
    # ========================================================

    image = _resize_for_ocr(image)

    # ========================================================
    # GRAYSCALE
    # ========================================================

    gray = cv2.cvtColor(
        image,
        cv2.COLOR_BGR2GRAY
    )

    # ========================================================
    # CONTRAST ENHANCEMENT
    # ========================================================

    # CLAHE improves text visibility when the answer sheet
    # has uneven lighting or shadows.
    try:

        clahe = cv2.createCLAHE(
            clipLimit=2.0,
            tileGridSize=(8, 8)
        )

        enhanced = clahe.apply(gray)

    except Exception:

        # Fallback to original grayscale image.
        enhanced = gray

    # ========================================================
    # LIGHT DENOISING
    # ========================================================

    denoised = cv2.GaussianBlur(
        enhanced,
        BLUR_KERNEL,
        0
    )

    # ========================================================
    # ADAPTIVE THRESHOLD
    # ========================================================

    block_size = _ensure_odd(
        THRESHOLD_BLOCK_SIZE
    )

    processed = cv2.adaptiveThreshold(

        denoised,

        255,

        cv2.ADAPTIVE_THRESH_GAUSSIAN_C,

        cv2.THRESH_BINARY,

        block_size,

        THRESHOLD_C
    )

    # ========================================================
    # SMALL MORPHOLOGICAL CLEANUP
    # ========================================================

    # Removes tiny isolated noise while preserving letters.
    kernel = np.ones(
        (2, 2),
        np.uint8
    )

    processed = cv2.morphologyEx(
        processed,
        cv2.MORPH_OPEN,
        kernel,
        iterations=1
    )

    # ========================================================
    # OUTPUT PATH
    # ========================================================

    output_path = (
        input_path.parent
        / f"processed_{input_path.stem}.png"
    )

    # ========================================================
    # SAVE
    # ========================================================

    success = cv2.imwrite(
        str(output_path),
        processed
    )

    if not success:

        raise ValueError(
            "Unable to save processed image."
        )

    # Final safety check.
    if not output_path.exists():

        raise ValueError(
            "Processed image was not created."
        )

    return str(output_path)


# ============================================================
# OPTIONAL UTILITIES
# ============================================================

def preprocess_image_array(image):
    """
    Preprocess an already-loaded OpenCV image.

    Useful when another module already has the image in memory.

    Returns
    -------
    numpy.ndarray
        Processed binary image.
    """

    image = _validate_image(image)

    image = _resize_for_ocr(image)

    if len(image.shape) == 3:

        gray = cv2.cvtColor(
            image,
            cv2.COLOR_BGR2GRAY
        )

    else:

        gray = image

    # Contrast enhancement.
    try:

        clahe = cv2.createCLAHE(
            clipLimit=2.0,
            tileGridSize=(8, 8)
        )

        gray = clahe.apply(gray)

    except Exception:
        pass

    # Light denoising.
    gray = cv2.GaussianBlur(
        gray,
        BLUR_KERNEL,
        0
    )

    # Adaptive threshold.
    processed = cv2.adaptiveThreshold(

        gray,

        255,

        cv2.ADAPTIVE_THRESH_GAUSSIAN_C,

        cv2.THRESH_BINARY,

        _ensure_odd(THRESHOLD_BLOCK_SIZE),

        THRESHOLD_C
    )

    # Small cleanup.
    kernel = np.ones(
        (2, 2),
        np.uint8
    )

    processed = cv2.morphologyEx(
        processed,
        cv2.MORPH_OPEN,
        kernel,
        iterations=1
    )

    return processed


def get_image_dimensions(input_path):
    """
    Return image dimensions.

    Returns
    -------
    dict
        width, height and channels.
    """

    input_path = Path(input_path)

    if not input_path.exists():

        raise FileNotFoundError(
            f"File not found: {input_path}"
        )

    image = cv2.imread(
        str(input_path),
        cv2.IMREAD_UNCHANGED
    )

    if image is None:

        raise ValueError(
            "Unable to read image."
        )

    height, width = image.shape[:2]

    channels = (
        1
        if len(image.shape) == 2
        else image.shape[2]
    )

    return {
        "width": int(width),
        "height": int(height),
        "channels": int(channels)
    }


# ============================================================
# MODULE EXPORTS
# ============================================================

__all__ = [
    "preprocess_image",
    "preprocess_image_array",
    "get_image_dimensions"
]
