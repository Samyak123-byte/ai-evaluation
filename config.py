
import os
from pathlib import Path

from dotenv import load_dotenv


# ============================================================
# BASE DIRECTORY
# ============================================================

BASE_DIR = Path(__file__).resolve().parent


# ============================================================
# ENVIRONMENT VARIABLES
# ============================================================

ENV_FILE = BASE_DIR / ".env"

if ENV_FILE.exists():
    load_dotenv(ENV_FILE)
else:
    load_dotenv()


# ============================================================
# HELPER FUNCTIONS
# ============================================================

def get_env(name, default=None):
    """
    Get an environment variable safely.
    """

    value = os.getenv(name)

    if value is None:
        return default

    return value.strip()


def get_env_int(name, default):
    """
    Get integer environment variable safely.
    """

    value = os.getenv(name)

    if value is None:
        return default

    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def get_env_float(name, default):
    """
    Get float environment variable safely.
    """

    value = os.getenv(name)

    if value is None:
        return default

    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def get_env_bool(name, default=False):
    """
    Get boolean environment variable safely.
    """

    value = os.getenv(name)

    if value is None:
        return default

    return value.lower() in {
        "1",
        "true",
        "yes",
        "y",
        "on"
    }


# ============================================================
# FLASK CONFIGURATION
# ============================================================

class Config:

    # ========================================================
    # APPLICATION
    # ========================================================

    APP_NAME = get_env(
        "APP_NAME",
        "AI-Driven Examination & On-Screen Marking"
    )

    APP_VERSION = get_env(
        "APP_VERSION",
        "1.0.0"
    )

    SECRET_KEY = get_env(
        "SECRET_KEY",
        "ai-osm-development-secret-key"
    )

    DEBUG = get_env_bool(
        "FLASK_DEBUG",
        True
    )

    TESTING = False


    # ========================================================
    # SERVER
    # ========================================================

    HOST = get_env(
        "FLASK_HOST",
        "0.0.0.0"
    )

    PORT = get_env_int(
        "FLASK_PORT",
        5000
    )


    # ========================================================
    # DATABASE
    # ========================================================

    DATABASE_DIR = BASE_DIR / "database"

    DATABASE = str(
        DATABASE_DIR / "osm.db"
    )

    # Compatibility alias
    DATABASE_PATH = DATABASE

    SQLITE_TIMEOUT = get_env_int(
        "SQLITE_TIMEOUT",
        30
    )


    # ========================================================
    # UPLOAD DIRECTORIES
    # ========================================================

    UPLOAD_ROOT = BASE_DIR / "uploads"

    UPLOAD_FOLDER = str(
        UPLOAD_ROOT / "answer_sheets"
    )

    QUESTION_FOLDER = str(
        UPLOAD_ROOT / "question_papers"
    )

    TEMP_FOLDER = str(
        UPLOAD_ROOT / "temp"
    )


    # ========================================================
    # OUTPUT DIRECTORIES
    # ========================================================

    OUTPUT_FOLDER = str(
        BASE_DIR / "outputs"
    )

    REPORT_FOLDER = str(
        BASE_DIR / "outputs" / "reports"
    )

    RESULT_FOLDER = str(
        BASE_DIR / "outputs" / "results"
    )


    # ========================================================
    # FILE UPLOAD SETTINGS
    # ========================================================

    # Maximum upload size = 20 MB
    MAX_CONTENT_LENGTH = get_env_int(
        "MAX_CONTENT_LENGTH",
        20 * 1024 * 1024
    )

    ALLOWED_EXTENSIONS = {
        "png",
        "jpg",
        "jpeg",
        "pdf"
    }

    IMAGE_EXTENSIONS = {
        "png",
        "jpg",
        "jpeg"
    }

    PDF_EXTENSIONS = {
        "pdf"
    }


    # ========================================================
    # OCR SETTINGS
    # ========================================================

    OCR_LANGUAGE = get_env(
        "OCR_LANGUAGE",
        "eng"
    )

    OCR_PSM = get_env_int(
        "OCR_PSM",
        6
    )

    OCR_OEM = get_env_int(
        "OCR_OEM",
        3
    )

    MAX_PDF_PAGES = get_env_int(
        "MAX_PDF_PAGES",
        10
    )

    OCR_TIMEOUT = get_env_int(
        "OCR_TIMEOUT",
        30
    )


    # ========================================================
    # AI ANSWER EVALUATION
    # ========================================================

    # Semantic similarity weight
    SEMANTIC_WEIGHT = get_env_float(
        "SEMANTIC_WEIGHT",
        0.50
    )

    # Keyword similarity weight
    KEYWORD_WEIGHT = get_env_float(
        "KEYWORD_WEIGHT",
        0.25
    )

    # Concept coverage weight
    CONCEPT_WEIGHT = get_env_float(
        "CONCEPT_WEIGHT",
        0.25
    )

    # Default maximum marks
    DEFAULT_MAX_MARKS = get_env_float(
        "DEFAULT_MAX_MARKS",
        10.0
    )

    # Enable/disable individual AI components
    ENABLE_SEMANTIC_EVALUATION = get_env_bool(
        "ENABLE_SEMANTIC_EVALUATION",
        True
    )

    ENABLE_KEYWORD_EVALUATION = get_env_bool(
        "ENABLE_KEYWORD_EVALUATION",
        True
    )

    ENABLE_CONCEPT_EVALUATION = get_env_bool(
        "ENABLE_CONCEPT_EVALUATION",
        True
    )

    ENABLE_ANOMALY_DETECTION = get_env_bool(
        "ENABLE_ANOMALY_DETECTION",
        True
    )


    # ========================================================
    # MARKING / RESULT SETTINGS
    # ========================================================

    PASS_PERCENTAGE = get_env_float(
        "PASS_PERCENTAGE",
        40.0
    )

    MAX_SCORE = get_env_float(
        "MAX_SCORE",
        100.0
    )


    # ========================================================
    # MANAGEMENT DASHBOARD
    # ========================================================

    MANAGEMENT_ENABLED = get_env_bool(
        "MANAGEMENT_ENABLED",
        True
    )


    # ========================================================
    # CORS
    # ========================================================

    CORS_ENABLED = get_env_bool(
        "CORS_ENABLED",
        True
    )

    CORS_ORIGINS = get_env(
        "CORS_ORIGINS",
        "*"
    )


    # ========================================================
    # FLASK JSON SETTINGS
    # ========================================================

    JSON_SORT_KEYS = False

    JSONIFY_PRETTYPRINT_REGULAR = True

    SEND_FILE_MAX_AGE_DEFAULT = 0


    # ========================================================
    # SESSION SETTINGS
    # ========================================================

    SESSION_COOKIE_HTTPONLY = True

    SESSION_COOKIE_SAMESITE = "Lax"

    SESSION_COOKIE_SECURE = get_env_bool(
        "SESSION_COOKIE_SECURE",
        False
    )


    # ========================================================
    # LOGGING
    # ========================================================

    LOG_LEVEL = get_env(
        "LOG_LEVEL",
        "INFO"
    )

    LOG_FILE = str(
        BASE_DIR / "osm.log"
    )


    # ========================================================
    # API SETTINGS
    # ========================================================

    API_PREFIX = "/api"


    # ========================================================
    # PAGINATION
    # ========================================================

    DEFAULT_PAGE_SIZE = get_env_int(
        "DEFAULT_PAGE_SIZE",
        20
    )

    MAX_PAGE_SIZE = get_env_int(
        "MAX_PAGE_SIZE",
        100
    )


# ============================================================
# DIRECTORY SETUP
# ============================================================

def ensure_directories():
    """
    Create all required application directories.
    """

    directories = [
        Config.DATABASE_DIR,

        Config.UPLOAD_ROOT,

        Path(Config.UPLOAD_FOLDER),

        Path(Config.QUESTION_FOLDER),

        Path(Config.TEMP_FOLDER),

        Path(Config.OUTPUT_FOLDER),

        Path(Config.REPORT_FOLDER),

        Path(Config.RESULT_FOLDER)
    ]

    for directory in directories:
        directory.mkdir(
            parents=True,
            exist_ok=True
        )


# ============================================================
# FILE VALIDATION
# ============================================================

def allowed_file(filename):
    """
    Check whether the uploaded file has
    an allowed extension.
    """

    if not filename:
        return False

    if "." not in filename:
        return False

    extension = (
        filename
        .rsplit(".", 1)[1]
        .lower()
    )

    return extension in Config.ALLOWED_EXTENSIONS


def allowed_image(filename):
    """
    Check whether uploaded file is an image.
    """

    if not filename:
        return False

    if "." not in filename:
        return False

    extension = (
        filename
        .rsplit(".", 1)[1]
        .lower()
    )

    return extension in Config.IMAGE_EXTENSIONS


def allowed_pdf(filename):
    """
    Check whether uploaded file is a PDF.
    """

    if not filename:
        return False

    if "." not in filename:
        return False

    extension = (
        filename
        .rsplit(".", 1)[1]
        .lower()
    )

    return extension in Config.PDF_EXTENSIONS


# ============================================================
# CONFIGURATION VALIDATION
# ============================================================

def validate_config():
    """
    Validate important configuration values.

    Returns:
        (True, []) if configuration is valid.
        (False, [errors]) if configuration has problems.
    """

    errors = []

    # --------------------------------------------------------
    # Secret key
    # --------------------------------------------------------

    if not Config.SECRET_KEY:
        errors.append(
            "SECRET_KEY cannot be empty."
        )


    # --------------------------------------------------------
    # Database
    # --------------------------------------------------------

    if not Config.DATABASE:
        errors.append(
            "DATABASE path is not configured."
        )


    # --------------------------------------------------------
    # Upload size
    # --------------------------------------------------------

    if Config.MAX_CONTENT_LENGTH <= 0:
        errors.append(
            "MAX_CONTENT_LENGTH must be greater than 0."
        )


    # --------------------------------------------------------
    # OCR
    # --------------------------------------------------------

    if Config.OCR_PSM < 1 or Config.OCR_PSM > 13:
        errors.append(
            "OCR_PSM should be between 1 and 13."
        )

    if Config.MAX_PDF_PAGES <= 0:
        errors.append(
            "MAX_PDF_PAGES must be greater than 0."
        )


    # --------------------------------------------------------
    # AI weights
    # --------------------------------------------------------

    total_weight = (
        Config.SEMANTIC_WEIGHT
        + Config.KEYWORD_WEIGHT
        + Config.CONCEPT_WEIGHT
    )

    if abs(total_weight - 1.0) > 0.001:
        errors.append(
            "SEMANTIC_WEIGHT + KEYWORD_WEIGHT + "
            "CONCEPT_WEIGHT must equal 1.0."
        )


    # --------------------------------------------------------
    # Marks
    # --------------------------------------------------------

    if Config.DEFAULT_MAX_MARKS <= 0:
        errors.append(
            "DEFAULT_MAX_MARKS must be greater than 0."
        )

    if not 0 <= Config.PASS_PERCENTAGE <= 100:
        errors.append(
            "PASS_PERCENTAGE must be between 0 and 100."
        )


    return (
        len(errors) == 0,
        errors
    )


# ============================================================
# INITIALIZE DIRECTORIES
# ============================================================

try:

    ensure_directories()

except Exception as exc:

    print(
        f"[WARNING] Directory initialization failed: {exc}"
    )


# ============================================================
# MODULE EXPORTS
# ============================================================

__all__ = [
    "BASE_DIR",
    "ENV_FILE",
    "Config",
    "ensure_directories",
    "allowed_file",
    "allowed_image",
    "allowed_pdf",
    "validate_config"
]


