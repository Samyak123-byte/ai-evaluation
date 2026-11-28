"""
====================================================================
AI-DRIVEN EXAMINATION & ON-SCREEN MARKING TRANSFORMATION
====================================================================

Main Flask Application

Features:
    - Examination Management
    - Student Management
    - Question Management
    - Answer Sheet Upload
    - OCR Processing
    - AI Answer Evaluation
    - Semantic Similarity
    - Keyword Matching
    - Concept Coverage
    - Automatic Marks Calculation
    - AI Feedback Generation
    - Anomaly Detection
    - Results
    - Analytics Dashboard
    - Management Dashboard
    - AI Monitoring
    - System Health Monitoring

Main URLs:
    /
    /dashboard
    /upload
    /evaluation
    /management
    /health

Health:
    /health          -> Health UI
    /api/health      -> Health JSON API
    /api/system/health -> System health JSON

Run:
    python app.py
====================================================================
"""

# ==================================================================
# STANDARD LIBRARY
# ==================================================================

import os
import sys
import json
import logging
import importlib
import math

from pathlib import Path
from datetime import datetime, date
from typing import Any, Dict, List, Optional


# ==================================================================
# FLASK
# ==================================================================

from flask import (
    Flask,
    jsonify,
    render_template,
    request,
    redirect,
    url_for,
)


# ==================================================================
# OPTIONAL CORS
# ==================================================================

try:
    from flask_cors import CORS
except ImportError:
    CORS = None


# ==================================================================
# BASE DIRECTORY
# ==================================================================

BASE_DIR = Path(__file__).resolve().parent

if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))


# ==================================================================
# APPLICATION SETTINGS
# ==================================================================

APP_NAME = "AI-Driven Examination & On-Screen Marking"
APP_VERSION = "2.0.0"

HOST = os.getenv(
    "HOST",
    "127.0.0.1"
)

PORT = int(
    os.getenv(
        "PORT",
        "5000"
    )
)

DEBUG_MODE = (
    os.getenv(
        "FLASK_DEBUG",
        "true"
    ).lower()
    in {
        "1",
        "true",
        "yes",
        "on",
    }
)

ENVIRONMENT = os.getenv(
    "FLASK_ENV",
    "development"
)

START_TIME = datetime.now()


# ==================================================================
# DIRECTORIES
# ==================================================================

TEMPLATES_DIR = BASE_DIR / "templates"
STATIC_DIR = BASE_DIR / "static"

DATABASE_DIR = BASE_DIR / "database"

UPLOAD_DIR = BASE_DIR / "uploads"
ANSWER_SHEET_DIR = (
    UPLOAD_DIR / "answer_sheets"
)
QUESTION_PAPER_DIR = (
    UPLOAD_DIR / "question_papers"
)

OUTPUT_DIR = BASE_DIR / "outputs"
LOG_DIR = BASE_DIR / "logs"


REQUIRED_DIRECTORIES = [
    DATABASE_DIR,
    UPLOAD_DIR,
    ANSWER_SHEET_DIR,
    QUESTION_PAPER_DIR,
    OUTPUT_DIR,
    LOG_DIR,
]


for directory in REQUIRED_DIRECTORIES:

    try:
        directory.mkdir(
            parents=True,
            exist_ok=True
        )

    except Exception:
        pass


# ==================================================================
# LOGGING
# ==================================================================

LOG_FILE = (
    LOG_DIR /
    "osm_application.log"
)

logging.basicConfig(
    level=logging.INFO,
    format=(
        "%(asctime)s | "
        "%(levelname)s | "
        "OSM_APPLICATION | "
        "%(message)s"
    ),
    handlers=[
        logging.StreamHandler(
            sys.stdout
        ),
        logging.FileHandler(
            LOG_FILE,
            encoding="utf-8"
        ),
    ],
)

logger = logging.getLogger(
    "OSM_APPLICATION"
)


# ==================================================================
# CONFIG
# ==================================================================

try:

    from config import Config

except Exception as exc:

    logger.warning(
        "Config import failed: %s",
        exc
    )

    class Config:

        APP_NAME = APP_NAME
        APP_VERSION = APP_VERSION

        SECRET_KEY = (
            "ai-osm-development-secret-key"
        )

        DATABASE = str(
            DATABASE_DIR / "osm.db"
        )

        UPLOAD_FOLDER = str(
            ANSWER_SHEET_DIR
        )

        QUESTION_FOLDER = str(
            QUESTION_PAPER_DIR
        )

        OUTPUT_FOLDER = str(
            OUTPUT_DIR
        )

        MAX_CONTENT_LENGTH = (
            20 * 1024 * 1024
        )

        ALLOWED_EXTENSIONS = {
            "png",
            "jpg",
            "jpeg",
            "pdf",
        }

        OCR_LANGUAGE = "eng"

        OCR_PSM = 6

        MAX_PDF_PAGES = 10

        JSON_SORT_KEYS = False

        SEND_FILE_MAX_AGE_DEFAULT = 0


# ==================================================================
# DATABASE
# ==================================================================

DB_AVAILABLE = False

try:

    from database.db import (
        init_db,
        get_db,
        close_db,
        database_health,
        get_database_info,
        get_dashboard_stats,
    )

    DB_AVAILABLE = True

    logger.info(
        "Database module loaded successfully."
    )

except Exception as exc:

    logger.exception(
        "Database module import failed: %s",
        exc
    )

    def init_db():
        return False

    def get_db():
        return None

    def close_db(
        exception=None
    ):
        return None

    def database_health():

        return {
            "success": False,
            "status": "unavailable",
            "error": (
                "Database module unavailable"
            ),
        }

    def get_database_info():

        return {
            "success": False,
            "status": "unavailable",
        }

    def get_dashboard_stats():

        return {
            "success": False,
            "students": 0,
            "exams": 0,
            "questions": 0,
            "submissions": 0,
            "evaluations": 0,
            "anomalies": 0,
            "average_marks": 0,
        }


# ==================================================================
# BLUEPRINTS
# ==================================================================

exam_bp = None
upload_bp = None
evaluation_bp = None
result_bp = None
management_bp = None


# ==================================================================
# EXAM BLUEPRINT
# ==================================================================

try:

    from routes.exam_routes import (
        exam_bp
    )

    logger.info(
        "Exam blueprint loaded."
    )

except Exception as exc:

    logger.exception(
        "Exam blueprint failed: %s",
        exc
    )


# ==================================================================
# UPLOAD BLUEPRINT
# ==================================================================

try:

    from routes.upload_routes import (
        upload_bp
    )

    logger.info(
        "Upload blueprint loaded."
    )

except Exception as exc:

    logger.exception(
        "Upload blueprint failed: %s",
        exc
    )


# ==================================================================
# EVALUATION BLUEPRINT
# ==================================================================

try:

    from routes.evaluation_routes import (
        evaluation_bp
    )

    logger.info(
        "Evaluation blueprint loaded."
    )

except Exception as exc:

    logger.exception(
        "Evaluation blueprint failed: %s",
        exc
    )


# ==================================================================
# RESULT BLUEPRINT
# ==================================================================

try:

    from routes.result_routes import (
        result_bp
    )

    logger.info(
        "Result blueprint loaded."
    )

except Exception as exc:

    logger.exception(
        "Result blueprint failed: %s",
        exc
    )


# ==================================================================
# MANAGEMENT BLUEPRINT
# ==================================================================

try:

    from routes.management_routes import (
        management_bp
    )

    logger.info(
        "Management blueprint loaded."
    )

except Exception as exc:

    logger.exception(
        "Management blueprint failed: %s",
        exc
    )


# ==================================================================
# AI MODULE STORAGE
# ==================================================================

AI_MODULES = {}


# ==================================================================
# AI MODULE IMPORTER
# ==================================================================

def import_ai_module(
    module_name: str,
    attribute_names: Optional[
        List[str]
    ] = None,
):

    try:

        module = importlib.import_module(
            module_name
        )

        AI_MODULES[
            module_name
        ] = {
            "available": True,
            "module": module,
            "attributes": {},
        }

        if attribute_names:

            for attribute in attribute_names:

                try:

                    AI_MODULES[
                        module_name
                    ][
                        "attributes"
                    ][
                        attribute
                    ] = getattr(
                        module,
                        attribute
                    )

                except AttributeError:

                    AI_MODULES[
                        module_name
                    ][
                        "attributes"
                    ][
                        attribute
                    ] = None

        logger.info(
            "AI module loaded: %s",
            module_name
        )

        return module

    except Exception as exc:

        AI_MODULES[
            module_name
        ] = {
            "available": False,
            "module": None,
            "attributes": {},
            "error": str(exc),
        }

        logger.warning(
            "AI module unavailable: %s | %s",
            module_name,
            exc
        )

        return None


# ==================================================================
# LOAD AI MODULES
# ==================================================================

answer_evaluator_module = (
    import_ai_module(
        "modules.answer_evaluator",
        [
            "evaluate_answer",
        ],
    )
)

similarity_module = (
    import_ai_module(
        "modules.similarity",
        [
            "semantic_similarity",
            "keyword_similarity",
            "concept_coverage",
        ],
    )
)

marks_engine_module = (
    import_ai_module(
        "modules.marks_engine",
        [
            "calculate_marks",
        ],
    )
)

feedback_module = (
    import_ai_module(
        "modules.feedback",
        [
            "generate_feedback",
        ],
    )
)

anomaly_module = (
    import_ai_module(
        "modules.anomaly_detection",
        [
            "detect_anomaly",
        ],
    )
)

ocr_module = (
    import_ai_module(
        "modules.ocr",
        [
            "extract_text",
            "ocr_image",
            "ocr_pdf",
        ],
    )
)

preprocessing_module = (
    import_ai_module(
        "modules.preprocessing"
    )
)

answer_parser_module = (
    import_ai_module(
        "modules.answer_parser"
    )
)


# ==================================================================
# SAFE HELPERS
# ==================================================================

def safe_float(
    value: Any,
    default: float = 0.0,
) -> float:

    try:

        if value is None:
            return default

        if isinstance(
            value,
            bool
        ):
            return float(value)

        number = float(value)

        if math.isnan(number):
            return default

        if math.isinf(number):
            return default

        return number

    except Exception:

        return default


def safe_int(
    value: Any,
    default: int = 0,
) -> int:

    try:

        return int(
            float(value)
        )

    except Exception:

        return default


def safe_string(
    value: Any,
    default: str = "",
) -> str:

    if value is None:
        return default

    if isinstance(
        value,
        str
    ):
        return value

    if isinstance(
        value,
        dict
    ):

        for key in [
            "feedback",
            "message",
            "text",
            "description",
            "reason",
            "summary",
        ]:

            if key in value:

                nested = value.get(
                    key
                )

                if isinstance(
                    nested,
                    str
                ):
                    return nested

        try:

            return json.dumps(
                value,
                ensure_ascii=False,
                indent=2,
            )

        except Exception:

            return str(value)

    if isinstance(
        value,
        list
    ):

        try:

            return "\n".join(
                safe_string(item)
                for item in value
            )

        except Exception:

            return str(value)

    return str(value)


def json_safe(
    value: Any
) -> Any:

    if value is None:
        return None

    if isinstance(
        value,
        (
            str,
            int,
            float,
            bool,
        ),
    ):
        return value

    if isinstance(
        value,
        Path
    ):
        return str(value)

    if isinstance(
        value,
        (
            datetime,
            date,
        ),
    ):
        return value.isoformat()

    if isinstance(
        value,
        dict
    ):

        return {
            str(key): json_safe(
                val
            )
            for key, val in value.items()
        }

    if isinstance(
        value,
        list
    ):

        return [
            json_safe(item)
            for item in value
        ]

    if isinstance(
        value,
        tuple
    ):

        return [
            json_safe(item)
            for item in value
        ]

    return safe_string(value)


# ==================================================================
# SCORE NORMALIZATION
# ==================================================================

def normalize_score(
    value: Any,
    default: float = 0.0,
) -> float:

    score = safe_float(
        value,
        default
    )

    if 0 <= score <= 1:
        score *= 100

    score = max(
        0.0,
        min(
            100.0,
            score
        )
    )

    return round(
        score,
        2
    )


# ==================================================================
# EVALUATION RESULT NORMALIZER
# ==================================================================

def normalize_evaluation_result(
    result: Any,
    max_marks: float = 10.0,
) -> Dict[str, Any]:

    if result is None:
        result = {}

    if isinstance(
        result,
        str
    ):

        try:

            parsed = json.loads(
                result
            )

            if isinstance(
                parsed,
                dict
            ):
                result = parsed

        except Exception:

            result = {
                "feedback": result
            }

    if not isinstance(
        result,
        dict
    ):

        result = {
            "feedback": safe_string(
                result
            )
        }

    scores = result.get(
        "scores",
        {}
    )

    if not isinstance(
        scores,
        dict
    ):
        scores = {}

    semantic = normalize_score(
        result.get(
            "semantic_score",
            scores.get(
                "semantic_score",
                result.get(
                    "semantic",
                    scores.get(
                        "semantic",
                        0
                    )
                )
            )
        )
    )

    keyword = normalize_score(
        result.get(
            "keyword_score",
            scores.get(
                "keyword_score",
                result.get(
                    "keyword",
                    scores.get(
                        "keyword",
                        0
                    )
                )
            )
        )
    )

    concept = normalize_score(
        result.get(
            "concept_score",
            scores.get(
                "concept_score",
                result.get(
                    "concept",
                    scores.get(
                        "concept",
                        0
                    )
                )
            )
        )
    )

    overall = normalize_score(
        result.get(
            "overall_score",
            scores.get(
                "overall_score",
                result.get(
                    "overall",
                    scores.get(
                        "overall",
                        (
                            semantic * 0.50
                            + keyword * 0.25
                            + concept * 0.25
                        )
                    )
                )
            )
        )
    )

    marks = safe_float(
        result.get(
            "marks",
            result.get(
                "score",
                (
                    overall / 100
                ) * max_marks
            )
        )
    )

    marks = max(
        0.0,
        min(
            max_marks,
            marks
        )
    )

    feedback = safe_string(
        result.get(
            "feedback",
            result.get(
                "message",
                ""
            )
        )
    )

    anomaly = result.get(
        "anomaly",
        False
    )

    return {
        "semantic_score": semantic,
        "keyword_score": keyword,
        "concept_score": concept,
        "overall_score": overall,
        "marks": round(
            marks,
            2
        ),
        "max_marks": round(
            max_marks,
            2
        ),
        "percentage": round(
            (
                marks /
                max_marks *
                100
            )
            if max_marks > 0
            else 0,
            2
        ),
        "feedback": feedback,
        "anomaly": json_safe(
            anomaly
        ),
        "confidence": round(
            overall,
            2
        ),
    }


# ==================================================================
# AI STATUS
# ==================================================================

def get_ai_status() -> Dict[str, Any]:

    modules = {}

    for module_name, info in (
        AI_MODULES.items()
    ):

        short_name = (
            module_name.replace(
                "modules.",
                ""
            )
        )

        modules[
            short_name
        ] = {
            "available": bool(
                info.get(
                    "available",
                    False
                )
            ),
            "attributes": list(
                info.get(
                    "attributes",
                    {}
                ).keys()
            ),
        }

        if not info.get(
            "available",
            False
        ):

            modules[
                short_name
            ][
                "error"
            ] = info.get(
                "error",
                "Unavailable"
            )

    available_count = sum(
        1
        for item in modules.values()
        if item.get(
            "available",
            False
        )
    )

    total_count = len(
        modules
    )

    coverage = (
        available_count /
        total_count *
        100
        if total_count
        else 0
    )

    if available_count == total_count:
        status = "ready"

    elif available_count > 0:
        status = "partial"

    else:
        status = "offline"

    return {
        "success": True,
        "status": status,
        "engine": (
            "Hybrid AI-assisted evaluation"
        ),
        "modules": modules,
        "available_modules": (
            available_count
        ),
        "total_modules": (
            total_count
        ),
        "coverage": round(
            coverage,
            2
        ),
    }


# ==================================================================
# DATABASE HELPERS
# ==================================================================

def safe_database_stats():

    try:

        stats = (
            get_dashboard_stats()
        )

        if not isinstance(
            stats,
            dict
        ):
            return {}

        return stats

    except Exception as exc:

        logger.exception(
            "Dashboard statistics failed: %s",
            exc
        )

        return {}


def normalize_dashboard_stats(
    stats: Dict[str, Any]
) -> Dict[str, Any]:

    if not isinstance(
        stats,
        dict
    ):
        stats = {}

    return {
        "students": safe_int(
            stats.get(
                "students",
                stats.get(
                    "student_count",
                    0
                )
            )
        ),

        "exams": safe_int(
            stats.get(
                "exams",
                stats.get(
                    "exam_count",
                    0
                )
            )
        ),

        "questions": safe_int(
            stats.get(
                "questions",
                stats.get(
                    "question_count",
                    0
                )
            )
        ),

        "submissions": safe_int(
            stats.get(
                "submissions",
                stats.get(
                    "submission_count",
                    0
                )
            )
        ),

        "evaluations": safe_int(
            stats.get(
                "evaluations",
                stats.get(
                    "evaluation_count",
                    0
                )
            )
        ),

        "anomalies": safe_int(
            stats.get(
                "anomalies",
                stats.get(
                    "anomaly_count",
                    0
                )
            )
        ),

        "average_marks": round(
            safe_float(
                stats.get(
                    "average_marks",
                    stats.get(
                        "avg_marks",
                        0
                    )
                )
            ),
            2
        ),
    }


# ==================================================================
# CREATE FLASK APP
# ==================================================================

def create_app():

    app = Flask(
        __name__,
        template_folder=str(
            TEMPLATES_DIR
        ),
        static_folder=str(
            STATIC_DIR
        ),
    )

    # --------------------------------------------------------------
    # CONFIG
    # --------------------------------------------------------------

    try:

        app.config.from_object(
            Config
        )

    except Exception as exc:

        logger.exception(
            "Config loading failed: %s",
            exc
        )

    app.config[
        "APP_NAME"
    ] = APP_NAME

    app.config[
        "APP_VERSION"
    ] = APP_VERSION

    app.config.setdefault(
        "SECRET_KEY",
        "ai-osm-development-secret-key"
    )

    app.config.setdefault(
        "DATABASE",
        str(
            DATABASE_DIR /
            "osm.db"
        )
    )

    app.config.setdefault(
        "UPLOAD_FOLDER",
        str(
            ANSWER_SHEET_DIR
        )
    )

    app.config.setdefault(
        "QUESTION_FOLDER",
        str(
            QUESTION_PAPER_DIR
        )
    )

    app.config.setdefault(
        "OUTPUT_FOLDER",
        str(
            OUTPUT_DIR
        )
    )

    app.config.setdefault(
        "MAX_CONTENT_LENGTH",
        20 * 1024 * 1024
    )

    # --------------------------------------------------------------
    # CORS
    # --------------------------------------------------------------

    if CORS is not None:

        try:

            CORS(
                app,
                resources={
                    r"/api/*": {
                        "origins": "*"
                    }
                }
            )

            logger.info(
                "CORS enabled."
            )

        except Exception as exc:

            logger.warning(
                "CORS setup failed: %s",
                exc
            )

    # --------------------------------------------------------------
    # APP INFORMATION
    # --------------------------------------------------------------

    app.config[
        "OSM_START_TIME"
    ] = START_TIME

    app.config[
        "OSM_BASE_DIR"
    ] = str(BASE_DIR)

    # --------------------------------------------------------------
    # CREATE DIRECTORIES
    # --------------------------------------------------------------

    for directory in (
        REQUIRED_DIRECTORIES
    ):

        try:

            directory.mkdir(
                parents=True,
                exist_ok=True
            )

        except Exception as exc:

            logger.warning(
                "Directory creation failed: %s | %s",
                directory,
                exc
            )

    # --------------------------------------------------------------
    # DATABASE INITIALIZATION
    # --------------------------------------------------------------

    if DB_AVAILABLE:

        try:

            result = init_db()

            logger.info(
                "Database initialization: %s",
                result
            )

        except Exception:

            logger.exception(
                "Database initialization failed."
            )

    # --------------------------------------------------------------
    # REGISTER HOOKS
    # --------------------------------------------------------------

    register_request_hooks(
        app
    )

    # --------------------------------------------------------------
    # REGISTER SECURITY
    # --------------------------------------------------------------

    register_security_headers(
        app
    )

    # --------------------------------------------------------------
    # REGISTER ERRORS
    # --------------------------------------------------------------

    register_error_handlers(
        app
    )

    # --------------------------------------------------------------
    # REGISTER BLUEPRINTS
    # --------------------------------------------------------------

    register_blueprints(
        app
    )

    # --------------------------------------------------------------
    # FRONTEND ROUTES
    # --------------------------------------------------------------

    register_frontend_routes(
        app
    )

    # --------------------------------------------------------------
    # SYSTEM ROUTES
    # --------------------------------------------------------------

    register_system_routes(
        app
    )

    # --------------------------------------------------------------
    # ANALYTICS
    # --------------------------------------------------------------

    register_analytics_routes(
        app
    )

    # --------------------------------------------------------------
    # AI
    # --------------------------------------------------------------

    register_ai_routes(
        app
    )

    # --------------------------------------------------------------
    # DEMO
    # --------------------------------------------------------------

    register_demo_routes(
        app
    )

    # --------------------------------------------------------------
    # REPORT
    # --------------------------------------------------------------

    register_report_routes(
        app
    )

    # --------------------------------------------------------------
    # COMPATIBILITY
    # --------------------------------------------------------------

    register_compatibility_routes(
        app
    )

    # --------------------------------------------------------------
    # METADATA
    # --------------------------------------------------------------

    register_metadata_routes(
        app
    )

    logger.info(
        "Flask application created successfully."
    )

    return app


# ==================================================================
# BLUEPRINT REGISTRATION
# ==================================================================

def register_blueprints(app):

    blueprints = [
        (
            "exam",
            exam_bp
        ),
        (
            "upload",
            upload_bp
        ),
        (
            "evaluation",
            evaluation_bp
        ),
        (
            "result",
            result_bp
        ),
        (
            "management",
            management_bp
        ),
    ]

    for name, blueprint in blueprints:

        if blueprint is None:

            logger.warning(
                "Skipping unavailable blueprint: %s",
                name
            )

            continue

        try:

            app.register_blueprint(
                blueprint
            )

            logger.info(
                "Registered blueprint: %s",
                name
            )

        except Exception as exc:

            logger.exception(
                "Blueprint registration failed: %s | %s",
                name,
                exc
            )


# ==================================================================
# REQUEST HOOKS
# ==================================================================

def register_request_hooks(app):

    @app.before_request
    def before_request():

        request.start_time = (
            datetime.now()
        )

    @app.teardown_appcontext
    def teardown_db(
        exception=None
    ):

        try:

            close_db(
                exception
            )

        except Exception:
            pass


# ==================================================================
# SECURITY HEADERS
# ==================================================================

def register_security_headers(app):

    @app.after_request
    def add_security_headers(
        response
    ):

        response.headers[
            "X-Content-Type-Options"
        ] = "nosniff"

        response.headers[
            "X-Frame-Options"
        ] = "SAMEORIGIN"

        response.headers[
            "X-XSS-Protection"
        ] = "1; mode=block"

        response.headers[
            "Referrer-Policy"
        ] = (
            "strict-origin-when-cross-origin"
        )

        return response


# ==================================================================
# ERROR HANDLERS
# ==================================================================

def register_error_handlers(app):

    @app.errorhandler(400)
    def bad_request(error):

        return jsonify({
            "success": False,
            "error": "Bad request.",
            "message": safe_string(
                getattr(
                    error,
                    "description",
                    ""
                )
            ),
        }), 400

    @app.errorhandler(404)
    def not_found(error):

        if request.path.startswith(
            "/api/"
        ):

            return jsonify({
                "success": False,
                "error": "Endpoint not found.",
                "path": request.path,
            }), 404

        try:

            return render_template(
                "index.html"
            ), 404

        except Exception:

            return (
                "<h1>404 - Page Not Found</h1>",
                404
            )

    @app.errorhandler(405)
    def method_not_allowed(error):

        return jsonify({
            "success": False,
            "error": "Method not allowed.",
            "method": request.method,
            "path": request.path,
        }), 405

    @app.errorhandler(413)
    def request_too_large(error):

        return jsonify({
            "success": False,
            "error": (
                "Uploaded file is too large."
            ),
        }), 413

    @app.errorhandler(500)
    def internal_server_error(error):

        logger.exception(
            "Internal server error."
        )

        return jsonify({
            "success": False,
            "error": (
                "Internal server error."
            ),
        }), 500


# ==================================================================
# FRONTEND ROUTES
# ==================================================================

def register_frontend_routes(app):

    # --------------------------------------------------------------
    # HOME
    # --------------------------------------------------------------

    @app.route("/")
    def home():

        try:

            return render_template(
                "index.html"
            )

        except Exception as exc:

            logger.exception(
                "Home page error."
            )

            return (
                "<h1>Home Page Error</h1>"
                f"<pre>{safe_string(exc)}</pre>",
                500
            )

    # --------------------------------------------------------------
    # DASHBOARD
    # --------------------------------------------------------------

    @app.route("/dashboard")
    def dashboard():

        try:

            return render_template(
                "dashboard.html"
            )

        except Exception as exc:

            logger.exception(
                "Dashboard page error."
            )

            return (
                "<h1>Dashboard Error</h1>"
                f"<pre>{safe_string(exc)}</pre>",
                500
            )

    # --------------------------------------------------------------
    # UPLOAD
    # --------------------------------------------------------------

    @app.route("/upload")
    def upload_page():

        try:

            return render_template(
                "upload.html"
            )

        except Exception as exc:

            logger.exception(
                "Upload page error."
            )

            return (
                "<h1>Upload Error</h1>"
                f"<pre>{safe_string(exc)}</pre>",
                500
            )

    # --------------------------------------------------------------
    # EVALUATION
    # --------------------------------------------------------------

    @app.route("/evaluation")
    def evaluation_page():

        try:

            return render_template(
                "evaluation.html"
            )

        except Exception as exc:

            logger.exception(
                "Evaluation page error."
            )

            return (
                "<h1>Evaluation Error</h1>"
                f"<pre>{safe_string(exc)}</pre>",
                500
            )

    # --------------------------------------------------------------
    # RESULTS
    # --------------------------------------------------------------

    @app.route(
        "/results/<student_id>"
    )
    def results_page(
        student_id
    ):

        try:

            return render_template(
                "results.html",
                student_id=student_id
            )

        except Exception as exc:

            logger.exception(
                "Results page error."
            )

            return (
                "<h1>Results Error</h1>"
                f"<pre>{safe_string(exc)}</pre>",
                500
            )

    # --------------------------------------------------------------
    # MANAGEMENT
    # --------------------------------------------------------------

    @app.route("/management")
    def management_page():

        try:

            return render_template(
                "management.html"
            )

        except Exception as exc:

            logger.exception(
                "Management page error."
            )

            return (
                "<h1>Management Error</h1>"
                f"<pre>{safe_string(exc)}</pre>",
                500
            )

    # --------------------------------------------------------------
    # HEALTH UI
    # --------------------------------------------------------------

    @app.route(
        "/health",
        methods=["GET"]
    )
    def health_page():

        try:

            return render_template(
                "health.html"
            )

        except Exception as exc:

            logger.exception(
                "Health page rendering failed."
            )

            if DEBUG_MODE:

                return (
                    "<h1>Health Page Error</h1>"
                    "<p>Make sure "
                    "templates/health.html "
                    "exists.</p>"
                    f"<pre>{safe_string(exc)}</pre>",
                    500,
                )

            return (
                "Health page could not be loaded.",
                500,
            )

    # --------------------------------------------------------------
    # RESULT ALIAS
    # --------------------------------------------------------------

    @app.route(
        "/result/<student_id>"
    )
    def result_alias(
        student_id
    ):

        return redirect(
            url_for(
                "results_page",
                student_id=student_id
            )
        )


# ==================================================================
# SYSTEM ROUTES
# ==================================================================

def register_system_routes(app):

    # ==============================================================
    # IMPORTANT:
    # /health = UI
    # /api/health = JSON
    # ==============================================================

    @app.route(
        "/api/health",
        methods=["GET"]
    )
    def health_api():

        # ----------------------------------------------------------
        # DATABASE
        # ----------------------------------------------------------

        database = {}

        try:

            database = (
                database_health()
            )

        except Exception as exc:

            logger.exception(
                "Health database check failed."
            )

            database = {
                "success": False,
                "status": "error",
                "error": safe_string(
                    exc
                ),
            }

        # ----------------------------------------------------------
        # AI
        # ----------------------------------------------------------

        ai = get_ai_status()

        # ----------------------------------------------------------
        # DATABASE STATUS
        # ----------------------------------------------------------

        database_ok = (
            database.get(
                "success",
                False
            )
            or database.get(
                "status"
            )
            in {
                "healthy",
                "ready",
                "online",
                "ok",
            }
        )

        # ----------------------------------------------------------
        # AI STATUS
        # ----------------------------------------------------------

        ai_ok = (
            ai.get(
                "available_modules",
                0
            ) > 0
        )

        # ----------------------------------------------------------
        # OVERALL STATUS
        # ----------------------------------------------------------

        if (
            database_ok
            and ai_ok
        ):

            overall_status = (
                "healthy"
            )

        elif ai_ok:

            overall_status = (
                "degraded"
            )

        else:

            overall_status = (
                "unhealthy"
            )

        # ----------------------------------------------------------
        # UPTIME
        # ----------------------------------------------------------

        uptime_seconds = (
            datetime.now()
            - START_TIME
        ).total_seconds()

        # ----------------------------------------------------------
        # RESPONSE
        # ----------------------------------------------------------

        return jsonify({

            "success": True,

            "application": (
                APP_NAME
            ),

            "version": (
                APP_VERSION
            ),

            "status": (
                overall_status
            ),

            "environment": (
                ENVIRONMENT
            ),

            "database": (
                json_safe(
                    database
                )
            ),

            "ai": (
                json_safe(
                    ai
                )
            ),

            "uptime_seconds": round(
                uptime_seconds,
                2
            ),

            "timestamp": (
                datetime.now()
                .isoformat()
            ),
        })

    # ==============================================================
    # PING
    # ==============================================================

    @app.route("/ping")
    def ping():

        return jsonify({

            "success": True,

            "message": "pong",

            "application": (
                APP_NAME
            ),

            "version": (
                APP_VERSION
            ),

            "timestamp": (
                datetime.now()
                .isoformat()
            ),
        })

    # ==============================================================
    # API ROOT
    # ==============================================================

    @app.route("/api")
    def api_root():

        return jsonify({

            "success": True,

            "application": (
                APP_NAME
            ),

            "version": (
                APP_VERSION
            ),

            "message": (
                "OSM API is running."
            ),

            "endpoints": {

                "home": "/",

                "dashboard": (
                    "/dashboard"
                ),

                "upload": (
                    "/upload"
                ),

                "evaluation": (
                    "/evaluation"
                ),

                "management": (
                    "/management"
                ),

                "health_ui": (
                    "/health"
                ),

                "health_api": (
                    "/api/health"
                ),

                "system_health": (
                    "/api/system/health"
                ),

                "system_info": (
                    "/api/system/info"
                ),

                "ai_status": (
                    "/api/ai/status"
                ),

                "analytics": (
                    "/api/analytics/dashboard"
                ),
            },
        })

    # ==============================================================
    # SYSTEM STATUS
    # ==============================================================

    @app.route(
        "/api/system/status"
    )
    def system_status():

        try:

            database = (
                database_health()
            )

        except Exception as exc:

            database = {
                "success": False,
                "status": "error",
                "error": safe_string(
                    exc
                ),
            }

        return jsonify({

            "success": True,

            "application": (
                APP_NAME
            ),

            "version": (
                APP_VERSION
            ),

            "environment": (
                ENVIRONMENT
            ),

            "status": "online",

            "database": (
                json_safe(
                    database
                )
            ),

            "ai": (
                get_ai_status()
            ),

            "python": (
                sys.version
            ),

            "platform": (
                sys.platform
            ),

            "base_directory": (
                str(BASE_DIR)
            ),

            "timestamp": (
                datetime.now()
                .isoformat()
            ),
        })

    # ==============================================================
    # SYSTEM HEALTH
    # ==============================================================

    @app.route(
        "/api/system/health"
    )
    def system_health():

        try:

            database_status = (
                database_health()
            )

        except Exception as exc:

            database_status = {
                "success": False,
                "status": "error",
                "error": safe_string(
                    exc
                ),
            }

        ai_status = (
            get_ai_status()
        )

        database_ok = (
            database_status.get(
                "success",
                False
            )
            or database_status.get(
                "status"
            )
            in {
                "healthy",
                "ready",
                "online",
                "ok",
            }
        )

        ai_ok = (
            ai_status.get(
                "available_modules",
                0
            ) > 0
        )

        if (
            database_ok
            and ai_ok
        ):

            overall_status = (
                "healthy"
            )

        elif ai_ok:

            overall_status = (
                "degraded"
            )

        else:

            overall_status = (
                "unhealthy"
            )

        return jsonify({

            "success": True,

            "status": (
                overall_status
            ),

            "application": (
                APP_NAME
            ),

            "version": (
                APP_VERSION
            ),

            "database": (
                json_safe(
                    database_status
                )
            ),

            "ai": (
                json_safe(
                    ai_status
                )
            ),

            "timestamp": (
                datetime.now()
                .isoformat()
            ),
        })

    # ==============================================================
    # SYSTEM INFO
    # ==============================================================

    @app.route(
        "/api/system/info"
    )
    def system_info():

        try:

            database = (
                get_database_info()
            )

        except Exception as exc:

            database = {
                "success": False,
                "status": "error",
                "error": safe_string(
                    exc
                ),
            }

        uptime = (
            datetime.now()
            - START_TIME
        ).total_seconds()

        return jsonify({

            "success": True,

            "application": (
                APP_NAME
            ),

            "version": (
                APP_VERSION
            ),

            "environment": (
                ENVIRONMENT
            ),

            "python_version": (
                sys.version
            ),

            "platform": (
                sys.platform
            ),

            "base_directory": (
                str(BASE_DIR)
            ),

            "database": (
                json_safe(
                    database
                )
            ),

            "ai": (
                get_ai_status()
            ),

            "uptime_seconds": round(
                uptime,
                2
            ),

            "timestamp": (
                datetime.now()
                .isoformat()
            ),
        })

    # ==============================================================
    # ROUTES LIST
    # ==============================================================

    @app.route(
        "/api/system/routes"
    )
    def system_routes():

        routes = []

        for rule in app.url_map.iter_rules():

            methods = sorted(
                method
                for method in rule.methods
                if method not in {
                    "HEAD",
                    "OPTIONS",
                }
            )

            routes.append({

                "endpoint": (
                    rule.endpoint
                ),

                "methods": (
                    methods
                ),

                "path": str(
                    rule
                ),
            })

        routes.sort(
            key=lambda item:
            item["path"]
        )

        return jsonify({

            "success": True,

            "count": len(
                routes
            ),

            "routes": routes,
        })


# ==================================================================
# ANALYTICS ROUTES
# ==================================================================

def register_analytics_routes(
    app
):

    @app.route(
        "/api/analytics/dashboard"
    )
    def analytics_dashboard():

        stats = (
            normalize_dashboard_stats(
                safe_database_stats()
            )
        )

        ai = get_ai_status()

        return jsonify({

            "success": True,

            "data": stats,

            "stats": stats,

            "students": (
                stats["students"]
            ),

            "exams": (
                stats["exams"]
            ),

            "questions": (
                stats["questions"]
            ),

            "submissions": (
                stats["submissions"]
            ),

            "evaluations": (
                stats["evaluations"]
            ),

            "anomalies": (
                stats["anomalies"]
            ),

            "average_marks": (
                stats["average_marks"]
            ),

            "ai_coverage": (
                ai["coverage"]
            ),

            "timestamp": (
                datetime.now()
                .isoformat()
            ),
        })

    @app.route(
        "/api/analytics/overview"
    )
    def analytics_overview():

        stats = (
            normalize_dashboard_stats(
                safe_database_stats()
            )
        )

        return jsonify({

            "success": True,

            "overview": stats,

            "timestamp": (
                datetime.now()
                .isoformat()
            ),
        })

    @app.route(
        "/api/analytics/summary"
    )
    def analytics_summary():

        stats = (
            normalize_dashboard_stats(
                safe_database_stats()
            )
        )

        return jsonify({

            "success": True,

            "summary": stats,
        })

    @app.route(
        "/api/analytics/performance"
    )
    def analytics_performance():

        stats = (
            normalize_dashboard_stats(
                safe_database_stats()
            )
        )

        evaluations = (
            stats["evaluations"]
        )

        anomalies = (
            stats["anomalies"]
        )

        anomaly_rate = (
            anomalies /
            evaluations *
            100
            if evaluations > 0
            else 0
        )

        return jsonify({

            "success": True,

            "performance": {

                "average_marks": (
                    stats[
                        "average_marks"
                    ]
                ),

                "evaluations": (
                    evaluations
                ),

                "anomalies": (
                    anomalies
                ),

                "anomaly_rate": round(
                    anomaly_rate,
                    2
                ),
            },
        })


# ==================================================================
# AI ROUTES
# ==================================================================

def register_ai_routes(
    app
):

    @app.route(
        "/api/ai/status"
    )
    def ai_status():

        return jsonify(
            get_ai_status()
        )

    @app.route(
        "/api/ai/modules"
    )
    def ai_modules():

        status = (
            get_ai_status()
        )

        return jsonify({

            "success": True,

            "modules": (
                status["modules"]
            ),

            "available_modules": (
                status[
                    "available_modules"
                ]
            ),

            "total_modules": (
                status[
                    "total_modules"
                ]
            ),

            "coverage": (
                status["coverage"]
            ),
        })

    @app.route(
        "/api/ai/test",
        methods=[
            "GET",
            "POST",
        ]
    )
    def ai_test():

        payload = (
            request.get_json(
                silent=True
            )
            or {}
        )

        question = safe_string(
            payload.get(
                "question",
                "What is artificial intelligence?"
            )
        )

        expected_answer = safe_string(
            payload.get(
                "expected_answer",
                (
                    "Artificial intelligence "
                    "is the simulation of human "
                    "intelligence by machines."
                )
            )
        )

        student_answer = safe_string(
            payload.get(
                "student_answer",
                (
                    "Artificial intelligence "
                    "allows machines to perform "
                    "tasks that normally require "
                    "human intelligence."
                )
            )
        )

        max_marks = safe_float(
            payload.get(
                "max_marks",
                10
            ),
            10
        )

        result = run_ai_evaluation(
            question,
            expected_answer,
            student_answer,
            max_marks,
            safe_string(
                payload.get(
                    "rubric",
                    ""
                )
            )
        )

        return jsonify({

            "success": True,

            "test": True,

            "evaluation": result,

            "ai_status": (
                get_ai_status()
            ),
        })


# ==================================================================
# AI EVALUATION ENGINE
# ==================================================================

def run_ai_evaluation(
    question: str,
    expected_answer: str,
    student_answer: str,
    max_marks: float = 10.0,
    rubric: str = "",
):

    max_marks = max(
        0.1,
        safe_float(
            max_marks,
            10
        )
    )

    question = safe_string(
        question
    ).strip()

    expected_answer = safe_string(
        expected_answer
    ).strip()

    student_answer = safe_string(
        student_answer
    ).strip()

    if len(question) < 2:

        return {
            "success": False,
            "error": (
                "Question must contain "
                "at least 2 characters."
            ),
        }

    if len(expected_answer) < 2:

        return {
            "success": False,
            "error": (
                "Expected answer must contain "
                "at least 2 characters."
            ),
        }

    if len(student_answer) < 2:

        return {
            "success": False,
            "error": (
                "Student answer must contain "
                "at least 2 characters."
            ),
        }

    semantic_score = 0.0
    keyword_score = 0.0
    concept_score = 0.0

    # --------------------------------------------------------------
    # SEMANTIC SIMILARITY
    # --------------------------------------------------------------

    try:

        if (
            similarity_module
            and similarity_module.get(
                "available",
                False
            )
        ):

            function = (
                similarity_module[
                    "attributes"
                ].get(
                    "semantic_similarity"
                )
            )

            if callable(function):

                semantic_score = (
                    normalize_score(
                        function(
                            expected_answer,
                            student_answer
                        )
                    )
                )

    except Exception as exc:

        logger.warning(
            "Semantic similarity failed: %s",
            exc
        )

    # --------------------------------------------------------------
    # KEYWORD SIMILARITY
    # --------------------------------------------------------------

    try:

        if (
            similarity_module
            and similarity_module.get(
                "available",
                False
            )
        ):

            function = (
                similarity_module[
                    "attributes"
                ].get(
                    "keyword_similarity"
                )
            )

            if callable(function):

                keyword_score = (
                    normalize_score(
                        function(
                            expected_answer,
                            student_answer
                        )
                    )
                )

    except Exception as exc:

        logger.warning(
            "Keyword similarity failed: %s",
            exc
        )

    # --------------------------------------------------------------
    # CONCEPT COVERAGE
    # --------------------------------------------------------------

    try:

        if (
            similarity_module
            and similarity_module.get(
                "available",
                False
            )
        ):

            function = (
                similarity_module[
                    "attributes"
                ].get(
                    "concept_coverage"
                )
            )

            if callable(function):

                concept_score = (
                    normalize_score(
                        function(
                            expected_answer,
                            student_answer
                        )
                    )
                )

    except Exception as exc:

        logger.warning(
            "Concept coverage failed: %s",
            exc
        )

    # --------------------------------------------------------------
    # ANSWER EVALUATOR
    # --------------------------------------------------------------

    try:

        if (
            answer_evaluator_module
            and answer_evaluator_module.get(
                "available",
                False
            )
        ):

            evaluator = (
                answer_evaluator_module[
                    "attributes"
                ].get(
                    "evaluate_answer"
                )
            )

            if callable(evaluator):

                evaluator_result = (
                    evaluator(
                        question,
                        expected_answer,
                        student_answer,
                        rubric
                    )
                )

                if isinstance(
                    evaluator_result,
                    dict
                ):

                    semantic_score = (
                        normalize_score(
                            evaluator_result.get(
                                "semantic_score",
                                semantic_score
                            )
                        )
                    )

                    keyword_score = (
                        normalize_score(
                            evaluator_result.get(
                                "keyword_score",
                                keyword_score
                            )
                        )
                    )

                    concept_score = (
                        normalize_score(
                            evaluator_result.get(
                                "concept_score",
                                concept_score
                            )
                        )
                    )

    except Exception as exc:

        logger.warning(
            "Answer evaluator failed: %s",
            exc
        )

    # --------------------------------------------------------------
    # OVERALL
    # --------------------------------------------------------------

    overall_score = (
        semantic_score * 0.50
        + keyword_score * 0.25
        + concept_score * 0.25
    )

    overall_score = round(
        max(
            0,
            min(
                100,
                overall_score
            )
        ),
        2
    )

    # --------------------------------------------------------------
    # MARKS
    # --------------------------------------------------------------

    marks = (
        overall_score /
        100 *
        max_marks
    )

    try:

        if (
            marks_engine_module
            and marks_engine_module.get(
                "available",
                False
            )
        ):

            calculate_marks = (
                marks_engine_module[
                    "attributes"
                ].get(
                    "calculate_marks"
                )
            )

            if callable(
                calculate_marks
            ):

                try:

                    calculated = (
                        calculate_marks(
                            overall_score,
                            max_marks
                        )
                    )

                except TypeError:

                    calculated = (
                        calculate_marks(
                            overall_score
                        )
                    )

                if isinstance(
                    calculated,
                    dict
                ):

                    marks = safe_float(
                        calculated.get(
                            "marks",
                            calculated.get(
                                "score",
                                marks
                            )
                        ),
                        marks
                    )

                elif calculated is not None:

                    marks = safe_float(
                        calculated,
                        marks
                    )

    except Exception as exc:

        logger.warning(
            "Marks engine failed: %s",
            exc
        )

    marks = max(
        0,
        min(
            max_marks,
            marks
        )
    )

    # --------------------------------------------------------------
    # FEEDBACK
    # --------------------------------------------------------------

    feedback = ""

    try:

        if (
            feedback_module
            and feedback_module.get(
                "available",
                False
            )
        ):

            generate_feedback = (
                feedback_module[
                    "attributes"
                ].get(
                    "generate_feedback"
                )
            )

            if callable(
                generate_feedback
            ):

                try:

                    feedback_result = (
                        generate_feedback(
                            overall_score,
                            student_answer,
                            expected_answer
                        )
                    )

                except TypeError:

                    feedback_result = (
                        generate_feedback(
                            overall_score
                        )
                    )

                feedback = safe_string(
                    feedback_result
                )

    except Exception as exc:

        logger.warning(
            "Feedback generation failed: %s",
            exc
        )

    # --------------------------------------------------------------
    # FALLBACK FEEDBACK
    # --------------------------------------------------------------

    if not feedback:

        if overall_score >= 85:

            feedback = (
                "Excellent answer. "
                "The response demonstrates "
                "strong conceptual understanding "
                "and closely matches the expected "
                "answer."
            )

        elif overall_score >= 70:

            feedback = (
                "Good answer. "
                "The response covers the main "
                "concepts but can be improved "
                "with additional detail."
            )

        elif overall_score >= 50:

            feedback = (
                "Moderate answer. "
                "Some important concepts are "
                "present, but better coverage "
                "and explanation are required."
            )

        else:

            feedback = (
                "The answer needs improvement. "
                "Several important concepts "
                "are missing or unclear."
            )

    # --------------------------------------------------------------
    # ANOMALY
    # --------------------------------------------------------------

    anomaly = False

    try:

        if (
            anomaly_module
            and anomaly_module.get(
                "available",
                False
            )
        ):

            detect_anomaly = (
                anomaly_module[
                    "attributes"
                ].get(
                    "detect_anomaly"
                )
            )

            if callable(
                detect_anomaly
            ):

                try:

                    anomaly = (
                        detect_anomaly(
                            student_answer
                        )
                    )

                except TypeError:

                    anomaly = (
                        detect_anomaly(
                            question,
                            expected_answer,
                            student_answer
                        )
                    )

    except Exception as exc:

        logger.warning(
            "Anomaly detection failed: %s",
            exc
        )

    return {

        "success": True,

        "semantic_score": round(
            semantic_score,
            2
        ),

        "keyword_score": round(
            keyword_score,
            2
        ),

        "concept_score": round(
            concept_score,
            2
        ),

        "overall_score": round(
            overall_score,
            2
        ),

        "confidence": round(
            overall_score,
            2
        ),

        "marks": round(
            marks,
            2
        ),

        "max_marks": round(
            max_marks,
            2
        ),

        "percentage": round(
            (
                marks /
                max_marks *
                100
            )
            if max_marks
            else 0,
            2
        ),

        "feedback": safe_string(
            feedback
        ),

        "anomaly": json_safe(
            anomaly
        ),

        "engine": (
            "Hybrid AI-assisted evaluation"
        ),
    }


# ==================================================================
# DEMO
# ==================================================================

def register_demo_routes(
    app
):

    @app.route(
        "/api/demo/evaluate",
        methods=[
            "GET",
            "POST",
        ]
    )
    def demo_evaluate():

        payload = (
            request.get_json(
                silent=True
            )
            or {}
        )

        question = safe_string(
            payload.get(
                "question",
                "Define machine learning."
            )
        )

        expected = safe_string(
            payload.get(
                "expected_answer",
                (
                    "Machine learning is a "
                    "branch of artificial "
                    "intelligence that allows "
                    "systems to learn patterns "
                    "from data."
                )
            )
        )

        student = safe_string(
            payload.get(
                "student_answer",
                (
                    "Machine learning is a "
                    "part of artificial "
                    "intelligence where "
                    "computers learn from data."
                )
            )
        )

        max_marks = safe_float(
            payload.get(
                "max_marks",
                10
            ),
            10
        )

        result = run_ai_evaluation(
            question,
            expected,
            student,
            max_marks
        )

        return jsonify(
            result
        )


# ==================================================================
# REPORT
# ==================================================================

def register_report_routes(
    app
):

    @app.route(
        "/api/report/health"
    )
    def report_health():

        return jsonify({

            "success": True,

            "service": "report",

            "status": "ready",

            "timestamp": (
                datetime.now()
                .isoformat()
            ),
        })


# ==================================================================
# COMPATIBILITY
# ==================================================================

def register_compatibility_routes(
    app
):

    @app.route(
        "/api/evaluate",
        methods=["POST"]
    )
    def compatibility_evaluate():

        payload = (
            request.get_json(
                silent=True
            )
            or {}
        )

        question = safe_string(
            payload.get(
                "question",
                ""
            )
        )

        expected = safe_string(
            payload.get(
                "expected_answer",
                payload.get(
                    "expected",
                    ""
                )
            )
        )

        student = safe_string(
            payload.get(
                "student_answer",
                payload.get(
                    "answer",
                    payload.get(
                        "student",
                        ""
                    )
                )
            )
        )

        max_marks = safe_float(
            payload.get(
                "max_marks",
                10
            ),
            10
        )

        result = run_ai_evaluation(
            question,
            expected,
            student,
            max_marks,
            safe_string(
                payload.get(
                    "rubric",
                    ""
                )
            )
        )

        return jsonify(
            result
        )

    @app.route(
        "/api/status"
    )
    def compatibility_status():

        return jsonify({

            "success": True,

            "status": "online",

            "application": (
                APP_NAME
            ),

            "version": (
                APP_VERSION
            ),

            "ai": (
                get_ai_status()
            ),
        })


# ==================================================================
# METADATA
# ==================================================================

def register_metadata_routes(
    app
):

    @app.route(
        "/api/metadata"
    )
    def metadata():

        return jsonify({

            "success": True,

            "application": (
                APP_NAME
            ),

            "version": (
                APP_VERSION
            ),

            "description": (
                "AI-driven examination "
                "and on-screen marking "
                "platform."
            ),

            "features": [

                "AI answer evaluation",

                "Semantic similarity",

                "Keyword matching",

                "Concept coverage",

                "Automatic marks calculation",

                "AI feedback",

                "Anomaly detection",

                "OCR answer-sheet processing",

                "Exam management",

                "Student management",

                "Submission management",

                "Result analytics",

                "Dashboard monitoring",

                "System health monitoring",
            ],

            "ai": (
                get_ai_status()
            ),

            "timestamp": (
                datetime.now()
                .isoformat()
            ),
        })


# ==================================================================
# STARTUP DIAGNOSTICS
# ==================================================================

def print_startup_diagnostics(
    app
):

    logger.info(
        "=" * 70
    )

    logger.info(
        "AI-DRIVEN EXAMINATION & "
        "ON-SCREEN MARKING TRANSFORMATION"
    )

    logger.info(
        "=" * 70
    )

    logger.info(
        "Application : %s",
        APP_NAME
    )

    logger.info(
        "Version     : %s",
        APP_VERSION
    )

    logger.info(
        "Environment : %s",
        ENVIRONMENT
    )

    logger.info(
        "Debug       : %s",
        DEBUG_MODE
    )

    logger.info(
        "Base Dir    : %s",
        BASE_DIR
    )

    logger.info(
        "Database    : %s",
        app.config.get(
            "DATABASE",
            "unknown"
        )
    )

    ai_status = (
        get_ai_status()
    )

    logger.info(
        "AI Modules  : %d/%d",
        ai_status[
            "available_modules"
        ],
        ai_status[
            "total_modules"
        ]
    )

    logger.info(
        "AI Coverage : %.2f%%",
        ai_status[
            "coverage"
        ]
    )

    logger.info(
        "Routes      : %d",
        len(
            list(
                app.url_map.iter_rules()
            )
        )
    )

    logger.info(
        "=" * 70
    )


# ==================================================================
# CREATE APPLICATION
# ==================================================================

app = create_app()


# ==================================================================
# MAIN
# ==================================================================

if __name__ == "__main__":

    print_startup_diagnostics(
        app
    )

    logger.info(
        "Starting Flask server..."
    )

    logger.info(
        "Home       : http://%s:%d/",
        HOST,
        PORT
    )

    logger.info(
        "Dashboard  : http://%s:%d/dashboard",
        HOST,
        PORT
    )

    logger.info(
        "Upload     : http://%s:%d/upload",
        HOST,
        PORT
    )

    logger.info(
        "Evaluation : http://%s:%d/evaluation",
        HOST,
        PORT
    )

    logger.info(
        "Management : http://%s:%d/management",
        HOST,
        PORT
    )

    logger.info(
        "Health UI  : http://%s:%d/health",
        HOST,
        PORT
    )

    logger.info(
        "Health API : http://%s:%d/api/health",
        HOST,
        PORT
    )

    logger.info(
        "AI Status  : http://%s:%d/api/ai/status",
        HOST,
        PORT
    )

    logger.info(
        "Analytics  : "
        "http://%s:%d/api/analytics/dashboard",
        HOST,
        PORT
    )

    app.run(
        host=HOST,
        port=PORT,
        debug=DEBUG_MODE,
        use_reloader=False,
    )