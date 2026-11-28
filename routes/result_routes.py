"""
============================================================
OSM AI - RESULT ROUTES
AI-Driven Examination & On-Screen Marking Transformation
============================================================

API:
GET /api/result/<student_id>
GET /api/result/<student_id>/summary
GET /api/result/ping

Features:
- Student evaluation records
- Question and answer details
- AI scores and feedback
- Marks and percentage
- Grade and pass/fail status
- Result summary
============================================================
"""

from flask import Blueprint, jsonify, current_app

from database.db import get_db


# ============================================================
# BLUEPRINT
# ============================================================

result_bp = Blueprint(
    "result",
    __name__,
    url_prefix="/api/result",
)


# ============================================================
# HELPERS
# ============================================================

def row_to_dict(row):
    """Convert a database row into a dictionary."""

    if row is None:
        return {}

    if hasattr(row, "keys"):
        return dict(row)

    return {}


def safe_float(value, default=0.0):
    """Safely convert a value into a float."""

    try:
        number = float(value)

        if number != number:
            return default

        return number

    except (TypeError, ValueError):
        return default


def safe_text(value, default=""):
    """Convert a value into safe text."""

    if value is None:
        return default

    return str(value).strip()


def calculate_grade(percentage):
    """Calculate a simple percentage-based grade."""

    percentage = safe_float(percentage)

    if percentage >= 90:
        return "A+"

    if percentage >= 80:
        return "A"

    if percentage >= 70:
        return "B"

    if percentage >= 60:
        return "C"

    if percentage >= 40:
        return "D"

    return "F"


def calculate_status(percentage):
    """Determine overall result status."""

    return "PASS" if percentage >= 40 else "FAIL"


def calculate_record_status(marks, max_marks):
    """Determine status for an individual evaluation."""

    marks = safe_float(marks)
    max_marks = safe_float(max_marks)

    if max_marks <= 0:
        return "NOT_AVAILABLE"

    percentage = (marks / max_marks) * 100

    return "PASS" if percentage >= 40 else "FAIL"


# ============================================================
# DATABASE ACCESS
# ============================================================

def fetch_student_evaluations(student_id):
    """
    Fetch a student's evaluations.

    The query uses LEFT JOIN so that an evaluation can still
    be returned if its associated question is unavailable.
    """

    db = get_db()

    cursor = db.execute(
        """
        SELECT
            e.*,
            q.question_text AS question_text,
            q.expected_answer AS question_expected_answer,
            q.rubric AS question_rubric
        FROM evaluations AS e
        LEFT JOIN questions AS q
            ON q.id = e.question_id
        WHERE CAST(e.student_id AS TEXT) = ?
        ORDER BY e.id DESC
        """,
        (str(student_id),),
    )

    rows = cursor.fetchall()

    return [
        row_to_dict(row)
        for row in rows
    ]


# ============================================================
# NORMALIZE EVALUATION
# ============================================================

def normalize_evaluation(record, index):
    """Normalize database fields for the frontend."""

    marks = safe_float(
        record.get("marks")
    )

    max_marks = safe_float(
        record.get("max_marks")
    )

    overall_score = safe_float(
        record.get("overall_score")
    )

    semantic_score = safe_float(
        record.get("semantic_score")
    )

    keyword_score = safe_float(
        record.get("keyword_score")
    )

    concept_score = safe_float(
        record.get("concept_score")
    )

    # Some evaluators save scores on a 0-1 scale.
    if 0 < overall_score <= 1:
        overall_score *= 100

    if 0 < semantic_score <= 1:
        semantic_score *= 100

    if 0 < keyword_score <= 1:
        keyword_score *= 100

    if 0 < concept_score <= 1:
        concept_score *= 100

    # If overall score is missing, derive it from marks.
    if (
        overall_score == 0
        and max_marks > 0
        and marks > 0
    ):
        overall_score = (
            marks / max_marks
        ) * 100

    overall_score = max(
        0,
        min(100, overall_score),
    )

    question = (
        record.get("question_text")
        or record.get("question")
        or ""
    )

    expected_answer = (
        record.get("question_expected_answer")
        or record.get("expected_answer")
        or ""
    )

    status = calculate_record_status(
        marks,
        max_marks,
    )

    return {
        "id": record.get("id", index + 1),

        "student_id": safe_text(
            record.get("student_id")
        ),

        "exam_id": record.get("exam_id"),

        "question_id": record.get("question_id"),

        "question_number": index + 1,

        "question": safe_text(
            question,
            "Question unavailable",
        ),

        "question_text": safe_text(
            question,
            "Question unavailable",
        ),

        "expected_answer": safe_text(
            expected_answer,
            "Not available",
        ),

        "student_answer": safe_text(
            record.get("student_answer"),
            "Not available",
        ),

        "rubric": safe_text(
            record.get("question_rubric")
            or record.get("rubric"),
            "Not available",
        ),

        "semantic_score": round(
            semantic_score,
            2,
        ),

        "keyword_score": round(
            keyword_score,
            2,
        ),

        "concept_score": round(
            concept_score,
            2,
        ),

        "overall_score": round(
            overall_score,
            2,
        ),

        "score": round(
            overall_score,
            2,
        ),

        "marks": round(
            marks,
            2,
        ),

        "max_marks": round(
            max_marks,
            2,
        ),

        "feedback": safe_text(
            record.get("feedback"),
            "No feedback available.",
        ),

        "anomaly": record.get("anomaly"),

        "confidence": safe_float(
            record.get("confidence")
        ),

        "overlap": safe_float(
            record.get("overlap")
        ),

        "status": status,

        "created_at": record.get("created_at"),
    }


# ============================================================
# BUILD SUMMARY
# ============================================================

def build_summary(results):
    """Calculate student result statistics."""

    total = len(results)

    total_marks = sum(
        safe_float(item.get("marks"))
        for item in results
    )

    total_max_marks = sum(
        safe_float(item.get("max_marks"))
        for item in results
    )

    if total_max_marks > 0:
        percentage = (
            total_marks / total_max_marks
        ) * 100

    elif total > 0:
        percentage = sum(
            safe_float(item.get("overall_score"))
            for item in results
        ) / total

    else:
        percentage = 0.0

    percentage = round(
        max(0, min(100, percentage)),
        2,
    )

    passed = sum(
        1
        for item in results
        if item.get("status") == "PASS"
    )

    failed = sum(
        1
        for item in results
        if item.get("status") == "FAIL"
    )

    return {
        "question_count": total,
        "total_evaluations": total,
        "total_marks": round(total_marks, 2),
        "total_max_marks": round(
            total_max_marks,
            2,
        ),
        "percentage": percentage,
        "average_score": percentage,
        "passed": passed,
        "failed": failed,
        "grade": calculate_grade(percentage),
        "status": (
            calculate_status(percentage)
            if total > 0
            else "NO RESULTS"
        ),
    }


# ============================================================
# GET STUDENT RESULTS
# GET /api/result/<student_id>
# ============================================================

@result_bp.route(
    "/<string:student_id>",
    methods=["GET"],
)
def get_student_results(student_id):
    """Return all evaluation results for a student."""

    student_id = safe_text(student_id)

    if not student_id:
        return jsonify({
            "success": False,
            "message": "Student ID is required.",
            "results": [],
        }), 400

    try:
        records = fetch_student_evaluations(
            student_id
        )

        results = [
            normalize_evaluation(record, index)
            for index, record in enumerate(records)
        ]

        summary = build_summary(results)

        return jsonify({
            "success": True,
            "student_id": student_id,
            "results": results,
            "summary": summary,
            "score_summary": summary,
            "question_count": summary["question_count"],
            "percentage": summary["percentage"],
            "average_percentage": summary["percentage"],
            "grade": summary["grade"],
            "status": summary["status"],
            "message": (
                "Results loaded successfully."
                if results
                else "No evaluation records found for this student."
            ),
        }), 200

    except Exception as exc:
        current_app.logger.exception(
            "Failed to retrieve results for student %s",
            student_id,
        )

        return jsonify({
            "success": False,
            "message": "Unable to retrieve student results.",
            "error": str(exc),
            "student_id": student_id,
            "results": [],
        }), 500


# ============================================================
# RESULT SUMMARY
# GET /api/result/<student_id>/summary
# ============================================================

@result_bp.route(
    "/<string:student_id>/summary",
    methods=["GET"],
)
def get_student_result_summary(student_id):
    """Return only the result summary."""

    student_id = safe_text(student_id)

    if not student_id:
        return jsonify({
            "success": False,
            "message": "Student ID is required.",
        }), 400

    try:
        records = fetch_student_evaluations(
            student_id
        )

        results = [
            normalize_evaluation(record, index)
            for index, record in enumerate(records)
        ]

        summary = build_summary(results)

        return jsonify({
            "success": True,
            "student_id": student_id,
            "summary": summary,
        }), 200

    except Exception as exc:
        current_app.logger.exception(
            "Failed to retrieve result summary for %s",
            student_id,
        )

        return jsonify({
            "success": False,
            "message": "Unable to retrieve result summary.",
            "error": str(exc),
        }), 500


# ============================================================
# HEALTH CHECK
# GET /api/result/ping
# ============================================================

@result_bp.route(
    "/ping",
    methods=["GET"],
)
def result_ping():
    """Check whether the results API is registered."""

    return jsonify({
        "success": True,
        "message": "Results API is working.",
        "service": "result",
    }), 200


# ============================================================
# EXPORTS
# ============================================================

__all__ = [
    "result_bp",
]