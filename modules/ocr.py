
"""
OCR engine for AI-Driven Examination & On-Screen Marking.

Features:
- Image OCR using Tesseract
- Embedded-text extraction from normal PDFs
- OCR fallback for scanned PDFs
- Automatic use of processed images
- Tesseract availability checking
- OCR confidence calculation
- Lightweight configuration for faster processing
- Safe handling of Windows paths and OCR errors
"""

from pathlib import Path
import os


# ============================================================
# CONFIGURATION
# ============================================================

DEFAULT_IMAGE_PSM = 6
FALLBACK_IMAGE_PSM = 3

DEFAULT_PDF_DPI = 150

# Keep PDF OCR bounded for hackathon/demo usage.
DEFAULT_MAX_PDF_PAGES = 10


# ============================================================
# TESSERACT HELPERS
# ============================================================

def _get_pytesseract():
    """
    Import pytesseract safely.
    """

    try:
        import pytesseract

        return pytesseract

    except ImportError as exc:

        raise RuntimeError(
            "pytesseract is not installed. "
            "Run: pip install pytesseract"
        ) from exc


def _configure_tesseract():
    """
    Configure Tesseract path.

    Priority:
    1. TESSERACT_CMD environment variable
    2. Common Windows installation paths
    3. pytesseract default PATH lookup
    """

    pytesseract = _get_pytesseract()

    # --------------------------------------------------------
    # Explicit environment configuration
    # --------------------------------------------------------

    custom_path = os.getenv(
        "TESSERACT_CMD",
        ""
    ).strip()

    if custom_path:

        custom_path = os.path.expandvars(
            custom_path
        )

        custom_path = os.path.expanduser(
            custom_path
        )

        if Path(custom_path).exists():

            pytesseract.pytesseract.tesseract_cmd = (
                custom_path
            )

            return pytesseract

    # --------------------------------------------------------
    # Common Windows installation paths
    # --------------------------------------------------------

    if os.name == "nt":

        possible_paths = [

            r"C:\Program Files\Tesseract-OCR\tesseract.exe",

            r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",

            os.path.expandvars(
                r"%LOCALAPPDATA%\Programs\Tesseract-OCR\tesseract.exe"
            ),

        ]

        for candidate in possible_paths:

            if Path(candidate).exists():

                pytesseract.pytesseract.tesseract_cmd = (
                    candidate
                )

                return pytesseract

    return pytesseract


def check_tesseract():
    """
    Check whether Tesseract OCR is available.

    Returns
    -------
    dict
        status information suitable for API responses.
    """

    try:

        pytesseract = _configure_tesseract()

        version = (
            pytesseract
            .get_tesseract_version()
        )

        return {
            "available": True,
            "version": str(version)
        }

    except Exception as exc:

        return {
            "available": False,
            "version": None,
            "error": str(exc)
        }


# ============================================================
# TEXT CLEANING
# ============================================================

def _clean_ocr_text(text):
    """
    Normalize OCR output while preserving line structure.
    """

    if text is None:

        return ""

    text = str(text)

    lines = []

    for line in text.splitlines():

        line = " ".join(
            line.strip().split()
        )

        if line:

            lines.append(line)

    return "\n".join(lines).strip()


def _text_is_useful(text):
    """
    Determine whether OCR returned meaningful text.
    """

    if not text:

        return False

    cleaned = _clean_ocr_text(text)

    if len(cleaned) < 3:

        return False

    # At least one alphanumeric character.
    return any(
        character.isalnum()
        for character in cleaned
    )


# ============================================================
# MAIN OCR FUNCTION
# ============================================================

def extract_text(file_path):
    """
    Extract text from an image or PDF.

    Parameters
    ----------
    file_path : str | Path
        Input file path.

    Returns
    -------
    str
        Extracted text.
    """

    path = Path(file_path)

    if not path.exists():

        raise FileNotFoundError(
            f"File not found: {file_path}"
        )

    if not path.is_file():

        raise ValueError(
            f"Input path is not a file: {file_path}"
        )

    extension = path.suffix.lower()

    # --------------------------------------------------------
    # PDF
    # --------------------------------------------------------

    if extension == ".pdf":

        return extract_pdf_text(
            str(path)
        )

    # --------------------------------------------------------
    # IMAGE
    # --------------------------------------------------------

    supported_images = {
        ".png",
        ".jpg",
        ".jpeg",
        ".bmp",
        ".tif",
        ".tiff",
        ".webp"
    }

    if extension not in supported_images:

        raise ValueError(
            f"Unsupported file type: {extension}"
        )

    return extract_image_text(
        str(path)
    )


# ============================================================
# PDF TEXT EXTRACTION
# ============================================================

def extract_pdf_text(file_path):
    """
    Extract text from a PDF.

    Strategy:
    1. Try embedded PDF text.
    2. If insufficient, render pages and perform OCR.
    """

    try:

        import fitz

    except ImportError as exc:

        raise RuntimeError(
            "PyMuPDF is not installed. "
            "Run: pip install pymupdf"
        ) from exc

    document = None

    try:

        document = fitz.open(
            file_path
        )

        # ----------------------------------------------------
        # EMBEDDED TEXT
        # ----------------------------------------------------

        text_parts = []

        for page in document:

            page_text = page.get_text(
                "text"
            )

            page_text = _clean_ocr_text(
                page_text
            )

            if page_text:

                text_parts.append(
                    page_text
                )

        embedded_text = "\n".join(
            text_parts
        ).strip()

        # ----------------------------------------------------
        # Use embedded text when useful
        # ----------------------------------------------------

        if _text_is_useful(
            embedded_text
        ) and len(embedded_text) >= 10:

            return embedded_text

        # ----------------------------------------------------
        # Scanned PDF fallback
        # ----------------------------------------------------

        return extract_scanned_pdf_ocr(
            document
        )

    except RuntimeError:

        raise

    except Exception as exc:

        raise RuntimeError(
            f"PDF processing failed: {exc}"
        ) from exc

    finally:

        if document is not None:

            document.close()


# ============================================================
# SCANNED PDF OCR
# ============================================================

def extract_scanned_pdf_ocr(
    document,
    max_pages=None,
    dpi=DEFAULT_PDF_DPI
):
    """
    OCR scanned PDF pages.

    Parameters
    ----------
    document:
        Open PyMuPDF document.

    max_pages : int | None
        Maximum pages to OCR.

    dpi : int
        Rendering resolution.

    Returns
    -------
    str
        OCR text from pages.
    """

    try:

        import fitz
        import pytesseract
        from PIL import Image

    except ImportError as exc:

        raise RuntimeError(
            "Required OCR libraries are missing. "
            "Install using: "
            "pip install pymupdf pillow pytesseract"
        ) from exc

    # Configure Tesseract if installed in a standard
    # Windows location.
    pytesseract = _configure_tesseract()

    # --------------------------------------------------------
    # Page limit
    # --------------------------------------------------------

    if max_pages is None:

        max_pages = _get_config_int(
            "MAX_PDF_PAGES",
            DEFAULT_MAX_PDF_PAGES
        )

    max_pages = max(
        1,
        int(max_pages)
    )

    max_pages = min(
        len(document),
        max_pages
    )

    # --------------------------------------------------------
    # DPI → zoom
    # --------------------------------------------------------

    dpi = max(
        100,
        min(
            int(dpi),
            200
        )
    )

    zoom = dpi / 72.0

    matrix = fitz.Matrix(
        zoom,
        zoom
    )

    extracted_pages = []

    for page_number in range(
        max_pages
    ):

        try:

            page = document[
                page_number
            ]

            # ------------------------------------------------
            # Render page
            # ------------------------------------------------

            pixmap = page.get_pixmap(
                matrix=matrix,
                alpha=False,
                colorspace=fitz.csRGB
            )

            image_bytes = pixmap.tobytes(
                "png"
            )

            image = Image.open(
                __import__("io").BytesIO(
                    image_bytes
                )
            )

            # ------------------------------------------------
            # OCR
            # ------------------------------------------------

            text = pytesseract.image_to_string(
                image,
                config=_get_ocr_config()
            )

            text = _clean_ocr_text(
                text
            )

            if _text_is_useful(text):

                extracted_pages.append(
                    f"--- Page {page_number + 1} ---\n"
                    f"{text}"
                )

        except Exception as exc:

            # Do not stop the entire PDF because one page
            # failed.
            extracted_pages.append(
                f"--- Page {page_number + 1} ---\n"
                f"OCR page error: {exc}"
            )

    result = "\n\n".join(
        extracted_pages
    ).strip()

    if not result:

        raise RuntimeError(
            "OCR completed but no readable text was found "
            "in the scanned PDF."
        )

    return result


# ============================================================
# IMAGE OCR
# ============================================================

def extract_image_text(
    file_path,
    use_fallback=True
):
    """
    Extract text from an image using Tesseract.

    The preprocessing module can pass its generated
    processed PNG directly to this function.
    """

    try:

        from PIL import Image

    except ImportError as exc:

        raise RuntimeError(
            "Pillow is not installed. "
            "Run: pip install pillow"
        ) from exc

    pytesseract = _configure_tesseract()

    path = Path(file_path)

    if not path.exists():

        raise FileNotFoundError(
            f"Image not found: {file_path}"
        )

    try:

        with Image.open(path) as image:

            # Ensure a compatible image mode.
            if image.mode not in {
                "RGB",
                "L"
            }:

                image = image.convert(
                    "RGB"
                )

            # ------------------------------------------------
            # Primary OCR
            # ------------------------------------------------

            text = pytesseract.image_to_string(
                image,
                config=_get_ocr_config()
            )

            text = _clean_ocr_text(
                text
            )

            if _text_is_useful(text):

                return text

            # ------------------------------------------------
            # Lightweight fallback
            # ------------------------------------------------

            if use_fallback:

                fallback_text = (
                    pytesseract
                    .image_to_string(
                        image,
                        config=(
                            "--oem 3 "
                            f"--psm {FALLBACK_IMAGE_PSM}"
                        )
                    )
                )

                fallback_text = _clean_ocr_text(
                    fallback_text
                )

                if _text_is_useful(
                    fallback_text
                ):

                    return fallback_text

            return ""

    except RuntimeError:

        raise

    except Exception as exc:

        raise RuntimeError(
            "OCR failed. "
            "Make sure Tesseract OCR is installed "
            "and available in PATH. "
            f"Details: {exc}"
        ) from exc


# ============================================================
# OCR WITH CONFIDENCE
# ============================================================

def extract_text_with_confidence(
    file_path
):
    """
    Extract OCR text together with average confidence.

    Returns
    -------
    dict
        {
            "text": "...",
            "confidence": 87.5,
            "word_count": 120
        }
    """

    path = Path(file_path)

    if not path.exists():

        raise FileNotFoundError(
            f"File not found: {file_path}"
        )

    pytesseract = _configure_tesseract()

    try:

        from PIL import Image

        with Image.open(path) as image:

            if image.mode not in {
                "RGB",
                "L"
            }:

                image = image.convert(
                    "RGB"
                )

            data = pytesseract.image_to_data(
                image,
                config=_get_ocr_config(),
                output_type=pytesseract.Output.DICT
            )

            texts = []
            confidences = []

            total_items = len(
                data.get(
                    "text",
                    []
                )
            )

            for index in range(
                total_items
            ):

                word = str(
                    data["text"][index]
                ).strip()

                if not word:

                    continue

                try:

                    confidence = float(
                        data["conf"][index]
                    )

                except (
                    TypeError,
                    ValueError
                ):

                    confidence = -1

                texts.append(
                    word
                )

                if confidence >= 0:

                    confidences.append(
                        confidence
                    )

            text = _clean_ocr_text(
                " ".join(texts)
            )

            average_confidence = (
                sum(confidences)
                / len(confidences)
                if confidences
                else 0.0
            )

            return {
                "text": text,
                "confidence": round(
                    average_confidence,
                    2
                ),
                "word_count": len(texts),
                "status": (
                    "success"
                    if text
                    else "no_text"
                )
            }

    except Exception as exc:

        raise RuntimeError(
            f"OCR confidence extraction failed: {exc}"
        ) from exc


# ============================================================
# OCR CONFIGURATION
# ============================================================

def _get_ocr_config():
    """
    Return Tesseract configuration.

    PSM 6 is useful for answer sheets containing
    blocks of text.
    """

    psm = _get_config_int(
        "OCR_PSM",
        DEFAULT_IMAGE_PSM
    )

    # Keep PSM within valid Tesseract range.
    psm = max(
        3,
        min(
            psm,
            13
        )
    )

    return (
        "--oem 3 "
        f"--psm {psm}"
    )


def _get_config_int(
    key,
    default
):
    """
    Read integer configuration from:
    1. Environment variable
    2. modules/config-like runtime
    3. Default value
    """

    value = os.getenv(
        key,
        ""
    ).strip()

    if value:

        try:

            return int(value)

        except ValueError:

            pass

    return int(default)


# ============================================================
# OCR STATUS
# ============================================================

def get_ocr_status():
    """
    Return complete OCR system status.

    Useful for /api/system/status or dashboard.
    """

    status = check_tesseract()

    try:

        import pytesseract

        pytesseract_imported = True

    except ImportError:

        pytesseract_imported = False

    try:

        import fitz

        pymupdf_available = True

    except ImportError:

        pymupdf_available = False

    try:

        from PIL import Image

        pillow_available = True

    except ImportError:

        pillow_available = False

    return {
        "tesseract": status,
        "pytesseract_installed": pytesseract_imported,
        "pymupdf_installed": pymupdf_available,
        "pillow_installed": pillow_available,
        "ready_for_image_ocr": (
            status["available"]
            and pillow_available
            and pytesseract_imported
        ),
        "ready_for_pdf_ocr": (
            status["available"]
            and pillow_available
            and pymupdf_available
            and pytesseract_imported
        )
    }


# ============================================================
# SIMPLE HEALTH CHECK
# ============================================================

def is_ocr_available():
    """
    Return True when Tesseract is available.
    """

    return bool(
        check_tesseract().get(
            "available",
            False
        )
    )


# ============================================================
# EXPORTS
# ============================================================

__all__ = [
    "extract_text",
    "extract_pdf_text",
    "extract_scanned_pdf_ocr",
    "extract_image_text",
    "extract_text_with_confidence",
    "check_tesseract",
    "get_ocr_status",
    "is_ocr_available"
]
