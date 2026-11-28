
import logging
from pathlib import Path
from uuid import uuid4

from flask import Blueprint, request, jsonify, current_app
from werkzeug.utils import secure_filename


# ============================================================
# OPTIONAL DATABASE
# ============================================================

try:
    from database.db import save_submission
except ImportError:
    save_submission = None


# ============================================================
# OPTIONAL OCR MODULES
# ============================================================

try:
    from modules.preprocessing import preprocess_image
except ImportError:
    preprocess_image = None


try:
    from modules.ocr import extract_text
except ImportError:
    extract_text = None


try:
    from modules.answer_parser import parse_answers
except ImportError:
    parse_answers = None


# ============================================================
# BLUEPRINT
# ============================================================

upload_bp = Blueprint(
    "upload",
    __name__,
    url_prefix="/api/upload"
)


# ============================================================
# HELPERS
# ============================================================

ALLOWED_EXTENSIONS = {
    "png",
    "jpg",
    "jpeg",
    "pdf"
}


def allowed_file(filename):
    if not filename or "." not in filename:
        return False

    extension = filename.rsplit(".", 1)[1].lower()

    configured = current_app.config.get(
        "ALLOWED_EXTENSIONS",
        ALLOWED_EXTENSIONS
    )

    return extension in configured


def get_extension(filename):
    if not filename or "." not in filename:
        return ""

    return "." + filename.rsplit(".", 1)[1].lower()


def safe_text(value, default=""):
    if value is None:
        return default

    return str(value).strip()


def normalize_answers(answers):
    if answers is None:
        return {}

    if isinstance(answers, (dict, list)):
        return answers

    return {"text": str(answers)}


def get_answer_count(answers):
    if isinstance(answers, (dict, list)):
        return len(answers)

    if isinstance(answers, str) and answers.strip():
        return 1

    return 0


def is_image(filepath):
    return Path(filepath).suffix.lower() in {
        ".png",
        ".jpg",
        ".jpeg"
    }


def is_pdf(filepath):
    return Path(filepath).suffix.lower() == ".pdf"


def cleanup_file(filepath):
    try:
        if filepath:
            path = Path(filepath)

            if path.exists() and path.is_file():
                path.unlink()

    except Exception:
        current_app.logger.warning(
            "Unable to clean up file: %s",
            filepath,
            exc_info=True
        )


def validate_ids(student_id, exam_id, question_id):
    student_id = student_id or "demo-student"

    if exam_id:
        try:
            exam_id = int(exam_id)

            if exam_id <= 0:
                raise ValueError

        except (ValueError, TypeError):
            raise ValueError(
                "Exam ID must be a positive integer."
            )
    else:
        exam_id = None

    if question_id:
        try:
            question_id = int(question_id)

            if question_id <= 0:
                raise ValueError

        except (ValueError, TypeError):
            raise ValueError(
                "Question ID must be a positive integer."
            )
    else:
        question_id = None

    return student_id, exam_id, question_id


# ============================================================
# IMAGE PROCESSING
# ============================================================

def process_image_file(filepath):
    """
    Preprocess an uploaded/scanned image, run OCR,
    and parse the extracted text.
    """

    if extract_text is None:
        raise RuntimeError(
            "OCR module is unavailable. Check modules/ocr.py."
        )

    current_file = str(filepath)
    processed_file = None

    if preprocess_image is not None:
        try:
            result = preprocess_image(current_file)

            if result:
                if isinstance(result, (str, Path)):
                    processed_file = str(result)
                else:
                    # Some implementations modify the image
                    # in place and return an image object.
                    current_app.logger.warning(
                        "Preprocessing returned an unsupported "
                        "result type. Using original image."
                    )

        except Exception:
            current_app.logger.exception(
                "Image preprocessing failed. Trying original image."
            )

    # Fall back to original image if preprocessing fails.
    ocr_input = processed_file or current_file

    current_app.logger.info(
        "Running OCR on %s",
        ocr_input
    )

    extracted_text = extract_text(ocr_input)

    if extracted_text is None:
        extracted_text = ""

    if not isinstance(extracted_text, str):
        extracted_text = str(extracted_text)

    extracted_text = extracted_text.strip()

    answers = {}

    if parse_answers is not None and extracted_text:
        try:
            answers = parse_answers(extracted_text)

        except Exception:
            current_app.logger.exception(
                "Answer parsing failed."
            )

            answers = {
                "raw_text": extracted_text
            }

    elif extracted_text:
        answers = {
            "raw_text": extracted_text
        }

    return (
        processed_file,
        extracted_text,
        normalize_answers(answers)
    )


# ============================================================
# PDF PROCESSING
# ============================================================

def process_pdf_file(filepath):
    """
    Run OCR on a PDF if the configured OCR implementation
    supports PDF files.
    """

    if extract_text is None:
        raise RuntimeError(
            "OCR module is unavailable. Check modules/ocr.py."
        )

    try:
        extracted_text = extract_text(str(filepath))

    except Exception as exc:
        raise RuntimeError(
            "PDF OCR failed. Check whether your OCR module "
            "supports PDF files. Details: " + str(exc)
        ) from exc

    if extracted_text is None:
        extracted_text = ""

    if not isinstance(extracted_text, str):
        extracted_text = str(extracted_text)

    extracted_text = extracted_text.strip()

    answers = {}

    if parse_answers is not None and extracted_text:
        try:
            answers = parse_answers(extracted_text)

        except Exception:
            current_app.logger.exception(
                "PDF answer parsing failed."
            )

            answers = {
                "raw_text": extracted_text
            }

    elif extracted_text:
        answers = {
            "raw_text": extracted_text
        }

    return (
        None,
        extracted_text,
        normalize_answers(answers)
    )


# ============================================================
# DATABASE SAVE
# ============================================================

def save_submission_record(
    student_id,
    exam_id,
    filename,
    filepath,
    status,
    ocr_text
):
    if save_submission is None:
        current_app.logger.warning(
            "Database save_submission function is unavailable."
        )
        return None

    try:
        return save_submission(
            student_id=student_id,
            exam_id=exam_id,
            file_name=filename,
            file_path=str(filepath),
            status=status,
            ocr_text=ocr_text
        )

    except TypeError:
        # Support implementations that use positional arguments.
        try:
            return save_submission(
                student_id,
                exam_id,
                filename,
                str(filepath),
                status,
                ocr_text
            )

        except Exception:
            current_app.logger.exception(
                "Could not save submission."
            )
            return None

    except Exception:
        current_app.logger.exception(
            "Could not save submission."
        )
        return None


# ============================================================
# UPLOAD AND PROCESS ANSWER SHEET
# POST /api/upload/answer-sheet
# ============================================================

@upload_bp.route(
    "/answer-sheet",
    methods=["POST"]
)
def upload_answer_sheet():
    filepath = None

    try:
        # ----------------------------------------------------
        # CHECK FILE
        # ----------------------------------------------------

        uploaded_file = request.files.get("file")

        if uploaded_file is None:
            return jsonify({
                "success": False,
                "error": "No answer sheet was provided."
            }), 400

        if not uploaded_file.filename:
            return jsonify({
                "success": False,
                "error": "Please select or scan an answer sheet."
            }), 400

        original_filename = secure_filename(
            uploaded_file.filename
        )

        if not original_filename:
            return jsonify({
                "success": False,
                "error": "Invalid filename."
            }), 400

        if not allowed_file(original_filename):
            return jsonify({
                "success": False,
                "error": (
                    "Unsupported file type. "
                    "Allowed types: PNG, JPG, JPEG and PDF."
                )
            }), 400

        # ----------------------------------------------------
        # FORM FIELDS
        # ----------------------------------------------------

        student_id = safe_text(
            request.form.get("student_id"),
            "demo-student"
        )

        exam_id = safe_text(
            request.form.get("exam_id")
        )

        question_id = safe_text(
            request.form.get("question_id")
        )

        try:
            student_id, exam_id, question_id = validate_ids(
                student_id,
                exam_id,
                question_id
            )

        except ValueError as exc:
            return jsonify({
                "success": False,
                "error": str(exc)
            }), 400

        # ----------------------------------------------------
        # UPLOAD DIRECTORY
        # ----------------------------------------------------

        upload_folder = Path(
            current_app.config.get(
                "UPLOAD_FOLDER",
                "uploads/answer_sheets"
            )
        ).resolve()

        upload_folder.mkdir(
            parents=True,
            exist_ok=True
        )

        unique_filename = (
            uuid4().hex + get_extension(original_filename)
        )

        filepath = upload_folder / unique_filename

        # ----------------------------------------------------
        # SAVE FILE
        # ----------------------------------------------------

        uploaded_file.save(str(filepath))

        if not filepath.exists():
            return jsonify({
                "success": False,
                "error": "The uploaded file could not be saved."
            }), 500

        file_size = filepath.stat().st_size

        if file_size <= 0:
            cleanup_file(filepath)

            return jsonify({
                "success": False,
                "error": "The uploaded file is empty."
            }), 400

        max_size = current_app.config.get(
            "MAX_CONTENT_LENGTH"
        )

        if max_size and file_size > max_size:
            cleanup_file(filepath)

            return jsonify({
                "success": False,
                "error": "File exceeds the configured size limit."
            }), 413

        # ----------------------------------------------------
        # OCR PROCESSING
        # ----------------------------------------------------

        if is_image(filepath):
            processed_file, extracted_text, answers = (
                process_image_file(filepath)
            )

        elif is_pdf(filepath):
            processed_file, extracted_text, answers = (
                process_pdf_file(filepath)
            )

        else:
            raise RuntimeError(
                "Unsupported file type."
            )

        # ----------------------------------------------------
        # STATUS
        # ----------------------------------------------------

        if extracted_text:
            status = "OCR_COMPLETED"
            message = (
                "Answer sheet uploaded and OCR completed."
            )
        else:
            status = "OCR_COMPLETED_EMPTY"
            message = (
                "File uploaded, but OCR could not extract text. "
                "Try a clearer scan or check the OCR installation."
            )

        # ----------------------------------------------------
        # DATABASE
        # ----------------------------------------------------

        submission_id = save_submission_record(
            student_id=student_id,
            exam_id=exam_id,
            filename=original_filename,
            filepath=filepath,
            status=status,
            ocr_text=extracted_text
        )

        # ----------------------------------------------------
        # RESPONSE
        # ----------------------------------------------------

        return jsonify({
            "success": True,
            "message": message,
            "submission_id": submission_id,
            "filename": unique_filename,
            "original_filename": original_filename,
            "file_size": file_size,
            "student_id": student_id,
            "exam_id": exam_id,
            "question_id": question_id,
            "status": status,
            "ocr_available": extract_text is not None,
            "preprocessing_available": preprocess_image is not None,
            "parser_available": parse_answers is not None,
            "processed_file": processed_file,
            "ocr_text": extracted_text,
            "answers": answers,
            "answer_count": get_answer_count(answers)
        }), 200

    except Exception as exc:
        current_app.logger.exception(
            "Answer sheet processing failed."
        )

        return jsonify({
            "success": False,
            "error": (
                "Answer sheet processing failed: "
                + str(exc)
            )
        }), 500


# ============================================================
# UPLOAD API HEALTH CHECK
# GET /api/upload/ping
# ============================================================

@upload_bp.route(
    "/ping",
    methods=["GET"]
)
def upload_ping():
    return jsonify({
        "success": True,
        "message": "Upload API is working.",
        "service": "upload",
        "ocr_available": extract_text is not None,
        "preprocessing_available": preprocess_image is not None,
        "parser_available": parse_answers is not None
    }), 200


# ============================================================
# EXPORTS
# ============================================================

__all__ = [
    "upload_bp",
    "allowed_file"
]

