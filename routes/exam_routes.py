
from flask import Blueprint, request, jsonify

from database.db import (
    create_exam,
    get_exam,
    get_all_exams,
    delete_exam,
    add_question,
    get_questions,
    get_question,
)


# ============================================================
# BLUEPRINT
# ============================================================

exam_bp = Blueprint(
    "exam",
    __name__,
    url_prefix="/api/exam"
)


# ============================================================
# HELPERS
# ============================================================

def _safe_float(value, default=None):
    """
    Safely convert a value to float.
    """
    try:
        if value is None or value == "":
            return default

        return float(value)

    except (TypeError, ValueError):
        return default


def _safe_int(value, default=None):
    """
    Safely convert a value to integer.
    """
    try:
        if value is None or value == "":
            return default

        return int(value)

    except (TypeError, ValueError):
        return default


def _clean_string(value, default=""):
    """
    Convert a value into a trimmed string.
    """
    if value is None:
        return default

    return str(value).strip()


def _row_to_dict(row):
    """
    Convert sqlite3.Row / dict-like object to normal dict.
    """
    if row is None:
        return None

    if isinstance(row, dict):
        return dict(row)

    try:
        return dict(row)
    except (TypeError, ValueError):
        return row


# ============================================================
# CREATE EXAM
# POST /api/exam/create
# ============================================================

@exam_bp.route(
    "/create",
    methods=["POST"]
)
def create_exam_api():

    data = request.get_json(
        silent=True
    ) or {}

    title = _clean_string(
        data.get(
            "title",
            "AI OSM Examination"
        )
    )

    subject = _clean_string(
        data.get("subject")
    )

    total_marks = _safe_float(
        data.get(
            "total_marks",
            100
        )
    )

    # --------------------------------------------------------
    # Validation
    # --------------------------------------------------------

    if not subject:

        return jsonify({
            "success": False,
            "error": "Subject is required"
        }), 400

    if not title:

        return jsonify({
            "success": False,
            "error": "Exam title is required"
        }), 400

    if total_marks is None:

        return jsonify({
            "success": False,
            "error": "Total marks must be a valid number"
        }), 400

    if total_marks <= 0:

        return jsonify({
            "success": False,
            "error": "Total marks must be greater than 0"
        }), 400

    # Convert whole-number floats to int
    if total_marks.is_integer():
        total_marks = int(total_marks)

    # --------------------------------------------------------
    # Database operation
    # --------------------------------------------------------

    try:

        exam_id = create_exam(
            title=title,
            subject=subject,
            total_marks=total_marks
        )

        return jsonify({
            "success": True,
            "message": "Exam created successfully",
            "exam_id": exam_id,
            "exam": {
                "id": exam_id,
                "title": title,
                "subject": subject,
                "total_marks": total_marks
            }
        }), 201

    except Exception as e:

        return jsonify({
            "success": False,
            "error": "Failed to create exam",
            "details": str(e)
        }), 500


# ============================================================
# GET ALL EXAMS
# GET /api/exam/list
# ============================================================

@exam_bp.route(
    "/list",
    methods=["GET"]
)
def get_all_exams_api():

    try:

        exams = get_all_exams()

        exam_list = []

        for exam in exams or []:

            exam_dict = _row_to_dict(exam)

            if exam_dict is not None:
                exam_list.append(exam_dict)

        return jsonify({
            "success": True,
            "count": len(exam_list),
            "exams": exam_list
        })

    except Exception as e:

        return jsonify({
            "success": False,
            "error": "Failed to load exams",
            "details": str(e)
        }), 500


# ============================================================
# GET SINGLE EXAM
# GET /api/exam/<exam_id>
# ============================================================

@exam_bp.route(
    "/<int:exam_id>",
    methods=["GET"]
)
def get_exam_api(exam_id):

    try:

        exam = get_exam(exam_id)

        if not exam:

            return jsonify({
                "success": False,
                "error": "Exam not found"
            }), 404

        exam_data = _row_to_dict(exam)

        questions = get_questions(
            exam_id
        )

        question_list = []

        for question in questions or []:

            question_dict = _row_to_dict(
                question
            )

            if question_dict is not None:
                question_list.append(
                    question_dict
                )

        exam_data["questions"] = question_list
        exam_data["question_count"] = len(
            question_list
        )

        return jsonify({
            "success": True,
            "exam": exam_data
        })

    except Exception as e:

        return jsonify({
            "success": False,
            "error": "Failed to load exam",
            "details": str(e)
        }), 500


# ============================================================
# ADD QUESTION
# POST /api/exam/<exam_id>/question
# ============================================================

@exam_bp.route(
    "/<int:exam_id>/question",
    methods=["POST"]
)
def create_question(exam_id):

    data = request.get_json(
        silent=True
    ) or {}

    # --------------------------------------------------------
    # Check exam
    # --------------------------------------------------------

    try:

        exam = get_exam(exam_id)

    except Exception as e:

        return jsonify({
            "success": False,
            "error": "Unable to verify exam",
            "details": str(e)
        }), 500

    if not exam:

        return jsonify({
            "success": False,
            "error": "Exam not found"
        }), 404

    # --------------------------------------------------------
    # Accept both frontend naming styles
    # --------------------------------------------------------

    question_text = _clean_string(
        data.get(
            "question_text",
            data.get(
                "question",
                ""
            )
        )
    )

    expected_answer = _clean_string(
        data.get(
            "expected_answer",
            ""
        )
    )

    rubric = _clean_string(
        data.get(
            "rubric",
            ""
        )
    )

    max_marks = _safe_float(
        data.get("max_marks")
    )

    # --------------------------------------------------------
    # Validation
    # --------------------------------------------------------

    if not question_text:

        return jsonify({
            "success": False,
            "error": "Question text is required"
        }), 400

    if len(question_text) < 3:

        return jsonify({
            "success": False,
            "error": "Question text is too short"
        }), 400

    if not expected_answer:

        return jsonify({
            "success": False,
            "error": "Expected answer is required"
        }), 400

    if len(expected_answer) < 2:

        return jsonify({
            "success": False,
            "error": "Expected answer is too short"
        }), 400

    if max_marks is None:

        return jsonify({
            "success": False,
            "error": "Maximum marks must be a valid number"
        }), 400

    if max_marks <= 0:

        return jsonify({
            "success": False,
            "error": "Maximum marks must be greater than 0"
        }), 400

    if max_marks.is_integer():
        max_marks = int(max_marks)

    # --------------------------------------------------------
    # Database operation
    # --------------------------------------------------------

    try:

        question_id = add_question(
            exam_id=exam_id,
            question_text=question_text,
            expected_answer=expected_answer,
            max_marks=max_marks,
            rubric=rubric
        )

        return jsonify({
            "success": True,
            "message": "Question added successfully",
            "question_id": question_id,
            "question": {
                "id": question_id,
                "exam_id": exam_id,
                "question_text": question_text,
                "expected_answer": expected_answer,
                "max_marks": max_marks,
                "rubric": rubric
            }
        }), 201

    except Exception as e:

        return jsonify({
            "success": False,
            "error": "Failed to add question",
            "details": str(e)
        }), 500


# ============================================================
# GET QUESTIONS OF AN EXAM
# GET /api/exam/<exam_id>/questions
# ============================================================

@exam_bp.route(
    "/<int:exam_id>/questions",
    methods=["GET"]
)
def get_exam_questions(exam_id):

    try:

        exam = get_exam(exam_id)

        if not exam:

            return jsonify({
                "success": False,
                "error": "Exam not found"
            }), 404

        questions = get_questions(
            exam_id
        )

        question_list = []

        for question in questions or []:

            question_dict = _row_to_dict(
                question
            )

            if question_dict is not None:
                question_list.append(
                    question_dict
                )

        return jsonify({
            "success": True,
            "exam_id": exam_id,
            "count": len(question_list),
            "questions": question_list
        })

    except Exception as e:

        return jsonify({
            "success": False,
            "error": "Failed to load questions",
            "details": str(e)
        }), 500


# ============================================================
# GET SINGLE QUESTION
# GET /api/exam/question/<question_id>
# ============================================================

@exam_bp.route(
    "/question/<int:question_id>",
    methods=["GET"]
)
def get_question_api(question_id):

    try:

        question = get_question(
            question_id
        )

        if not question:

            return jsonify({
                "success": False,
                "error": "Question not found"
            }), 404

        return jsonify({
            "success": True,
            "question": _row_to_dict(
                question
            )
        })

    except Exception as e:

        return jsonify({
            "success": False,
            "error": "Failed to load question",
            "details": str(e)
        }), 500


# ============================================================
# DELETE EXAM
# DELETE /api/exam/<exam_id>
# ============================================================

@exam_bp.route(
    "/<int:exam_id>",
    methods=["DELETE"]
)
def delete_exam_api(exam_id):

    try:

        exam = get_exam(
            exam_id
        )

        if not exam:

            return jsonify({
                "success": False,
                "error": "Exam not found"
            }), 404

        deleted = delete_exam(
            exam_id
        )

        return jsonify({
            "success": True,
            "message": "Exam deleted successfully",
            "exam_id": exam_id,
            "deleted": deleted
        })

    except Exception as e:

        return jsonify({
            "success": False,
            "error": "Failed to delete exam",
            "details": str(e)
        }), 500


# ============================================================
# API HEALTH / ROUTE TEST
# GET /api/exam/ping
# ============================================================

@exam_bp.route(
    "/ping",
    methods=["GET"]
)
def exam_ping():

    return jsonify({
        "success": True,
        "message": "Exam API is working",
        "service": "exam"
    })

