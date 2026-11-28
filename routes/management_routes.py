"""
AI-DRIVEN EXAMINATION & ON-SCREEN MARKING TRANSFORMATION
=========================================================

MANAGEMENT ROUTES

API PREFIX:
    /api/management

Provides:
    - Dashboard statistics
    - Student CRUD
    - Exam management
    - Question management
    - Submission monitoring
    - AI evaluation monitoring
    - Health and ping endpoints
"""

from datetime import datetime

from flask import Blueprint, request, jsonify

from database.db import get_db, close_db


# ============================================================
# BLUEPRINT
# ============================================================

management_bp = Blueprint(
    "management",
    __name__,
    url_prefix="/api/management",
)


# ============================================================
# RESPONSE HELPERS
# ============================================================

def success_response(data=None, message=None, status=200):
    response = {
        "success": True,
    }

    if message is not None:
        response["message"] = message

    if data is not None:
        response["data"] = data

    return jsonify(response), status


def error_response(message, status=400, details=None):
    response = {
        "success": False,
        "error": str(message),
    }

    if details is not None:
        response["details"] = details

    return jsonify(response), status


# ============================================================
# REQUEST HELPERS
# ============================================================

def get_request_json():
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return {}

    return data


def clean_string(value, default=""):
    if value is None:
        return default

    return str(value).strip()


def safe_int(value, default=None):
    try:
        if value is None or value == "":
            return default

        return int(float(value))

    except (TypeError, ValueError):
        return default


def safe_float(value, default=None):
    try:
        if value is None or value == "":
            return default

        return float(value)

    except (TypeError, ValueError):
        return default


def row_to_dict(row):
    if row is None:
        return None

    try:
        return dict(row)

    except Exception:
        try:
            return {
                key: row[key]
                for key in row.keys()
            }
        except Exception:
            return {}


def close_connection(conn):
    if conn is None:
        return

    try:
        close_db(conn)

    except Exception:
        try:
            conn.close()
        except Exception:
            pass


# ============================================================
# MANAGEMENT ROOT
# ============================================================

@management_bp.route("/", methods=["GET"])
def management_root():

    return success_response(
        {
            "service": "Management API",
            "prefix": "/api/management",
            "status": "active",

            "endpoints": {
                "stats": "/api/management/stats",
                "students": "/api/management/students",
                "exams": "/api/management/exams",
                "questions": (
                    "/api/management/"
                    "exams/<exam_id>/questions"
                ),
                "submissions": (
                    "/api/management/submissions"
                ),
                "evaluations": (
                    "/api/management/evaluations"
                ),
                "health": "/api/management/health",
                "ping": "/api/management/ping",
            },
        }
    )


# ============================================================
# DASHBOARD STATISTICS
# ============================================================

@management_bp.route("/stats", methods=["GET"])
def get_stats():

    conn = None

    try:
        conn = get_db()

        students = conn.execute(
            """
            SELECT COUNT(*) AS count
            FROM students
            """
        ).fetchone()["count"]

        exams = conn.execute(
            """
            SELECT COUNT(*) AS count
            FROM exams
            """
        ).fetchone()["count"]

        questions = conn.execute(
            """
            SELECT COUNT(*) AS count
            FROM questions
            """
        ).fetchone()["count"]

        submissions = conn.execute(
            """
            SELECT COUNT(*) AS count
            FROM submissions
            """
        ).fetchone()["count"]

        evaluations = conn.execute(
            """
            SELECT COUNT(*) AS count
            FROM evaluations
            """
        ).fetchone()["count"]

        average_marks_row = conn.execute(
            """
            SELECT
                COALESCE(
                    AVG(
                        CASE
                            WHEN max_marks > 0
                            THEN
                                (marks * 100.0)
                                / max_marks
                            ELSE 0
                        END
                    ),
                    0
                ) AS average_marks
            FROM evaluations
            """
        ).fetchone()

        average_score_row = conn.execute(
            """
            SELECT
                COALESCE(
                    AVG(overall_score),
                    0
                ) AS average_score
            FROM evaluations
            """
        ).fetchone()

        anomaly_row = conn.execute(
            """
            SELECT COUNT(*) AS count
            FROM evaluations
            WHERE LOWER(
                TRIM(
                    COALESCE(anomaly, '')
                )
            ) NOT IN (
                '',
                'normal',
                'none',
                'false',
                '0',
                'no'
            )
            """
        ).fetchone()

        data = {
            "students": int(students or 0),
            "exams": int(exams or 0),
            "questions": int(questions or 0),
            "submissions": int(submissions or 0),
            "evaluations": int(evaluations or 0),

            "average_marks": round(
                float(
                    average_marks_row["average_marks"]
                    or 0
                ),
                2,
            ),

            "average_score": round(
                float(
                    average_score_row["average_score"]
                    or 0
                ),
                2,
            ),

            "anomalies": int(
                anomaly_row["count"] or 0
            ),
        }

        return success_response(data)

    except Exception as exc:

        return error_response(
            f"Unable to load dashboard statistics: {exc}",
            500,
        )

    finally:
        close_connection(conn)


# ============================================================
# STUDENTS - GET
# ============================================================

@management_bp.route("/students", methods=["GET"])
def list_students():

    conn = None

    try:
        conn = get_db()

        rows = conn.execute(
            """
            SELECT
                id,
                student_id,
                name,
                email,
                course,
                semester,
                created_at
            FROM students
            ORDER BY id DESC
            """
        ).fetchall()

        students = [
            row_to_dict(row)
            for row in rows
        ]

        return success_response(students)

    except Exception as exc:

        return error_response(
            f"Unable to load students: {exc}",
            500,
        )

    finally:
        close_connection(conn)


# ============================================================
# STUDENTS - CREATE
# ============================================================

@management_bp.route("/students", methods=["POST"])
def create_student():

    conn = None

    try:
        data = get_request_json()

        student_id = clean_string(
            data.get("student_id")
        )

        name = clean_string(
            data.get("name")
        )

        email = clean_string(
            data.get("email")
        )

        course = clean_string(
            data.get("course")
        )

        semester = clean_string(
            data.get("semester")
        )

        if not student_id:
            return error_response(
                "Student ID is required."
            )

        if not name:
            return error_response(
                "Student name is required."
            )

        conn = get_db()

        existing = conn.execute(
            """
            SELECT id
            FROM students
            WHERE student_id = ?
            """,
            (student_id,),
        ).fetchone()

        if existing:
            return error_response(
                "Student ID already exists.",
                409,
            )

        cursor = conn.execute(
            """
            INSERT INTO students (
                student_id,
                name,
                email,
                course,
                semester
            )
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                student_id,
                name,
                email,
                course,
                semester,
            ),
        )

        conn.commit()

        student_db_id = cursor.lastrowid

        student = conn.execute(
            """
            SELECT
                id,
                student_id,
                name,
                email,
                course,
                semester,
                created_at
            FROM students
            WHERE id = ?
            """,
            (student_db_id,),
        ).fetchone()

        return success_response(
            row_to_dict(student),
            "Student created successfully.",
            201,
        )

    except Exception as exc:

        if conn:
            try:
                conn.rollback()
            except Exception:
                pass

        return error_response(
            f"Unable to create student: {exc}",
            500,
        )

    finally:
        close_connection(conn)


# ============================================================
# STUDENTS - UPDATE
# ============================================================

@management_bp.route(
    "/students/<int:student_db_id>",
    methods=["PUT"],
)
def update_student(student_db_id):

    conn = None

    try:
        data = get_request_json()

        name = clean_string(
            data.get("name")
        )

        email = clean_string(
            data.get("email")
        )

        course = clean_string(
            data.get("course")
        )

        semester = clean_string(
            data.get("semester")
        )

        if not name:
            return error_response(
                "Student name is required."
            )

        conn = get_db()

        existing = conn.execute(
            """
            SELECT
                id,
                student_id
            FROM students
            WHERE id = ?
            """,
            (student_db_id,),
        ).fetchone()

        if not existing:
            return error_response(
                "Student not found.",
                404,
            )

        conn.execute(
            """
            UPDATE students
            SET
                name = ?,
                email = ?,
                course = ?,
                semester = ?
            WHERE id = ?
            """,
            (
                name,
                email,
                course,
                semester,
                student_db_id,
            ),
        )

        conn.commit()

        student = conn.execute(
            """
            SELECT
                id,
                student_id,
                name,
                email,
                course,
                semester,
                created_at
            FROM students
            WHERE id = ?
            """,
            (student_db_id,),
        ).fetchone()

        return success_response(
            row_to_dict(student),
            "Student updated successfully.",
        )

    except Exception as exc:

        if conn:
            try:
                conn.rollback()
            except Exception:
                pass

        return error_response(
            f"Unable to update student: {exc}",
            500,
        )

    finally:
        close_connection(conn)


# ============================================================
# STUDENTS - DELETE
# ============================================================

@management_bp.route(
    "/students/<int:student_db_id>",
    methods=["DELETE"],
)
def delete_student(student_db_id):

    conn = None

    try:
        conn = get_db()

        existing = conn.execute(
            """
            SELECT
                id,
                student_id
            FROM students
            WHERE id = ?
            """,
            (student_db_id,),
        ).fetchone()

        if not existing:
            return error_response(
                "Student not found.",
                404,
            )

        student_id = existing["student_id"]

        conn.execute(
            """
            DELETE FROM evaluations
            WHERE student_id = ?
            """,
            (student_id,),
        )

        conn.execute(
            """
            DELETE FROM submissions
            WHERE student_id = ?
            """,
            (student_id,),
        )

        conn.execute(
            """
            DELETE FROM students
            WHERE id = ?
            """,
            (student_db_id,),
        )

        conn.commit()

        return success_response(
            message="Student deleted successfully."
        )

    except Exception as exc:

        if conn:
            try:
                conn.rollback()
            except Exception:
                pass

        return error_response(
            f"Unable to delete student: {exc}",
            500,
        )

    finally:
        close_connection(conn)


# ============================================================
# EXAMS - GET
# ============================================================

@management_bp.route("/exams", methods=["GET"])
def list_exams():

    conn = None

    try:
        conn = get_db()

        rows = conn.execute(
            """
            SELECT
                e.id,
                e.exam_code,
                e.title,
                e.subject,
                e.duration,
                e.total_marks,
                e.status,
                e.created_at,
                COUNT(q.id) AS question_count
            FROM exams e
            LEFT JOIN questions q
                ON q.exam_id = e.id
            GROUP BY e.id
            ORDER BY e.id DESC
            """
        ).fetchall()

        exams = [
            row_to_dict(row)
            for row in rows
        ]

        return success_response(exams)

    except Exception as exc:

        return error_response(
            f"Unable to load exams: {exc}",
            500,
        )

    finally:
        close_connection(conn)


# ============================================================
# EXAMS - CREATE
# ============================================================

@management_bp.route("/exams", methods=["POST"])
def create_exam():

    conn = None

    try:
        data = get_request_json()

        exam_code = clean_string(
            data.get("exam_code")
        )

        title = clean_string(
            data.get("title")
        )

        subject = clean_string(
            data.get("subject")
        )

        duration = safe_int(
            data.get("duration"),
            60,
        )

        total_marks = safe_float(
            data.get("total_marks"),
            100,
        )

        status = clean_string(
            data.get("status"),
            "active",
        )

        if not title:
            return error_response(
                "Exam title is required."
            )

        if not subject:
            return error_response(
                "Exam subject is required."
            )

        if duration is None or duration <= 0:
            return error_response(
                "Duration must be greater than 0."
            )

        if (
            total_marks is None
            or total_marks <= 0
        ):
            return error_response(
                "Total marks must be greater than 0."
            )

        conn = get_db()

        if not exam_code:
            exam_code = (
                "EXAM-"
                + datetime.now().strftime(
                    "%Y%m%d%H%M%S"
                )
            )

        existing = conn.execute(
            """
            SELECT id
            FROM exams
            WHERE exam_code = ?
            """,
            (exam_code,),
        ).fetchone()

        if existing:
            return error_response(
                "Exam code already exists.",
                409,
            )

        cursor = conn.execute(
            """
            INSERT INTO exams (
                exam_code,
                title,
                subject,
                duration,
                total_marks,
                status
            )
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                exam_code,
                title,
                subject,
                duration,
                total_marks,
                status,
            ),
        )

        conn.commit()

        exam_id = cursor.lastrowid

        exam = conn.execute(
            """
            SELECT
                id,
                exam_code,
                title,
                subject,
                duration,
                total_marks,
                status,
                created_at
            FROM exams
            WHERE id = ?
            """,
            (exam_id,),
        ).fetchone()

        return success_response(
            row_to_dict(exam),
            "Exam created successfully.",
            201,
        )

    except Exception as exc:

        if conn:
            try:
                conn.rollback()
            except Exception:
                pass

        return error_response(
            f"Unable to create exam: {exc}",
            500,
        )

    finally:
        close_connection(conn)


# ============================================================
# EXAMS - DELETE
# ============================================================

@management_bp.route(
    "/exams/<int:exam_id>",
    methods=["DELETE"],
)
def delete_exam(exam_id):

    conn = None

    try:
        conn = get_db()

        existing = conn.execute(
            """
            SELECT id
            FROM exams
            WHERE id = ?
            """,
            (exam_id,),
        ).fetchone()

        if not existing:
            return error_response(
                "Exam not found.",
                404,
            )

        conn.execute(
            """
            DELETE FROM evaluations
            WHERE exam_id = ?
            """,
            (exam_id,),
        )

        conn.execute(
            """
            DELETE FROM submissions
            WHERE exam_id = ?
            """,
            (exam_id,),
        )

        conn.execute(
            """
            DELETE FROM questions
            WHERE exam_id = ?
            """,
            (exam_id,),
        )

        conn.execute(
            """
            DELETE FROM exams
            WHERE id = ?
            """,
            (exam_id,),
        )

        conn.commit()

        return success_response(
            message="Exam deleted successfully."
        )

    except Exception as exc:

        if conn:
            try:
                conn.rollback()
            except Exception:
                pass

        return error_response(
            f"Unable to delete exam: {exc}",
            500,
        )

    finally:
        close_connection(conn)


# ============================================================
# QUESTIONS - GET
# ============================================================

@management_bp.route(
    "/exams/<int:exam_id>/questions",
    methods=["GET"],
)
def list_questions(exam_id):

    conn = None

    try:
        conn = get_db()

        exam = conn.execute(
            """
            SELECT
                id,
                exam_code,
                title,
                subject
            FROM exams
            WHERE id = ?
            """,
            (exam_id,),
        ).fetchone()

        if not exam:
            return error_response(
                "Exam not found.",
                404,
            )

        rows = conn.execute(
            """
            SELECT
                id,
                exam_id,
                question_number,
                question,
                question_text,
                expected_answer,
                max_marks,
                rubric,
                created_at
            FROM questions
            WHERE exam_id = ?
            ORDER BY
                CASE
                    WHEN question_number IS NULL
                    THEN 999999
                    ELSE question_number
                END,
                id
            """,
            (exam_id,),
        ).fetchall()

        questions = []

        for row in rows:

            item = row_to_dict(row)

            if not item.get("question"):
                item["question"] = (
                    item.get("question_text")
                    or ""
                )

            if not item.get("question_text"):
                item["question_text"] = (
                    item.get("question")
                    or ""
                )

            questions.append(item)

        return success_response(
            {
                "exam": row_to_dict(exam),
                "questions": questions,
            }
        )

    except Exception as exc:

        return error_response(
            f"Unable to load questions: {exc}",
            500,
        )

    finally:
        close_connection(conn)


# ============================================================
# QUESTIONS - CREATE
# ============================================================

@management_bp.route(
    "/exams/<int:exam_id>/questions",
    methods=["POST"],
)
def create_question(exam_id):

    conn = None

    try:
        data = get_request_json()

        question_number = safe_int(
            data.get("question_number")
        )

        question_text = clean_string(
            data.get("question")
            or data.get("question_text")
        )

        expected_answer = clean_string(
            data.get("expected_answer")
        )

        rubric = clean_string(
            data.get("rubric")
        )

        max_marks = safe_float(
            data.get("max_marks"),
            10,
        )

        if not question_text:
            return error_response(
                "Question text is required."
            )

        if not expected_answer:
            return error_response(
                "Expected answer is required."
            )

        if (
            max_marks is None
            or max_marks <= 0
        ):
            return error_response(
                "Maximum marks must be greater than 0."
            )

        conn = get_db()

        exam = conn.execute(
            """
            SELECT id
            FROM exams
            WHERE id = ?
            """,
            (exam_id,),
        ).fetchone()

        if not exam:
            return error_response(
                "Exam not found.",
                404,
            )

        if question_number is None:

            latest = conn.execute(
                """
                SELECT
                    COALESCE(
                        MAX(question_number),
                        0
                    ) AS max_number
                FROM questions
                WHERE exam_id = ?
                """,
                (exam_id,),
            ).fetchone()

            question_number = (
                int(
                    latest["max_number"]
                    or 0
                )
                + 1
            )

        cursor = conn.execute(
            """
            INSERT INTO questions (
                exam_id,
                question_number,
                question,
                question_text,
                expected_answer,
                max_marks,
                rubric
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                exam_id,
                question_number,
                question_text,
                question_text,
                expected_answer,
                max_marks,
                rubric,
            ),
        )

        conn.commit()

        question_id = cursor.lastrowid

        question = conn.execute(
            """
            SELECT
                id,
                exam_id,
                question_number,
                question,
                question_text,
                expected_answer,
                max_marks,
                rubric,
                created_at
            FROM questions
            WHERE id = ?
            """,
            (question_id,),
        ).fetchone()

        return success_response(
            row_to_dict(question),
            "Question added successfully.",
            201,
        )

    except Exception as exc:

        if conn:
            try:
                conn.rollback()
            except Exception:
                pass

        return error_response(
            f"Unable to add question: {exc}",
            500,
        )

    finally:
        close_connection(conn)


# ============================================================
# QUESTIONS - DELETE
# ============================================================

@management_bp.route(
    "/questions/<int:question_id>",
    methods=["DELETE"],
)
def delete_question(question_id):

    conn = None

    try:
        conn = get_db()

        question = conn.execute(
            """
            SELECT id
            FROM questions
            WHERE id = ?
            """,
            (question_id,),
        ).fetchone()

        if not question:
            return error_response(
                "Question not found.",
                404,
            )

        conn.execute(
            """
            DELETE FROM evaluations
            WHERE question_id = ?
            """,
            (question_id,),
        )

        conn.execute(
            """
            DELETE FROM questions
            WHERE id = ?
            """,
            (question_id,),
        )

        conn.commit()

        return success_response(
            message="Question deleted successfully."
        )

    except Exception as exc:

        if conn:
            try:
                conn.rollback()
            except Exception:
                pass

        return error_response(
            f"Unable to delete question: {exc}",
            500,
        )

    finally:
        close_connection(conn)


# ============================================================
# SUBMISSIONS
# ============================================================

@management_bp.route(
    "/submissions",
    methods=["GET"],
)
def list_submissions():

    conn = None

    try:
        conn = get_db()

        rows = conn.execute(
            """
            SELECT
                s.id,

                s.student_id,

                st.name AS student_name,

                s.exam_id,

                e.exam_code,

                e.title AS exam_title,

                e.subject AS exam_subject,

                s.file_name AS filename,

                s.file_path,

                s.status AS submission_status,

                CASE
                    WHEN TRIM(
                        COALESCE(
                            s.ocr_text,
                            ''
                        )
                    ) != ''
                    THEN 'completed'

                    WHEN LOWER(
                        COALESCE(
                            s.status,
                            ''
                        )
                    ) IN (
                        'failed',
                        'error'
                    )
                    THEN 'failed'

                    ELSE COALESCE(
                        s.status,
                        'pending'
                    )
                END AS ocr_status,

                CASE
                    WHEN EXISTS (
                        SELECT 1
                        FROM evaluations ev
                        WHERE
                            ev.student_id =
                                s.student_id
                            AND
                            ev.exam_id =
                                s.exam_id
                    )
                    THEN 'evaluated'

                    ELSE 'pending'
                END AS evaluation_status,

                s.ocr_text,

                s.created_at AS uploaded_at

            FROM submissions s

            LEFT JOIN students st
                ON st.student_id =
                    s.student_id

            LEFT JOIN exams e
                ON e.id =
                    s.exam_id

            ORDER BY s.id DESC
            """
        ).fetchall()

        submissions = [
            row_to_dict(row)
            for row in rows
        ]

        return success_response(
            submissions
        )

    except Exception as exc:

        return error_response(
            f"Unable to load submissions: {exc}",
            500,
        )

    finally:
        close_connection(conn)


# ============================================================
# EVALUATIONS
# ============================================================

@management_bp.route(
    "/evaluations",
    methods=["GET"],
)
def list_evaluations():

    conn = None

    try:
        conn = get_db()

        rows = conn.execute(
            """
            SELECT
                ev.id,

                ev.student_id,

                st.name AS student_name,

                ev.exam_id,

                e.exam_code,

                e.title AS exam_title,

                e.subject AS exam_subject,

                ev.question_id,

                COALESCE(
                    q.question,
                    q.question_text,
                    ''
                ) AS question,

                ev.semantic_score,

                ev.keyword_score,

                ev.concept_score,

                ev.overall_score,

                ev.marks,

                ev.max_marks,

                CASE
                    WHEN ev.max_marks > 0
                    THEN
                        (
                            ev.marks * 100.0
                        )
                        /
                        ev.max_marks
                    ELSE 0
                END AS percentage,

                ev.feedback,

                ev.anomaly,

                ev.created_at

            FROM evaluations ev

            LEFT JOIN students st
                ON st.student_id =
                    ev.student_id

            LEFT JOIN exams e
                ON e.id =
                    ev.exam_id

            LEFT JOIN questions q
                ON q.id =
                    ev.question_id

            ORDER BY ev.id DESC
            """
        ).fetchall()

        evaluations = []

        numeric_fields = [
            "semantic_score",
            "keyword_score",
            "concept_score",
            "overall_score",
            "marks",
            "max_marks",
            "percentage",
        ]

        for row in rows:

            item = row_to_dict(row)

            for field in numeric_fields:

                item[field] = round(
                    float(
                        item.get(field)
                        or 0
                    ),
                    2,
                )

            if not item.get("anomaly"):
                item["anomaly"] = "Normal"

            evaluations.append(item)

        return success_response(
            evaluations
        )

    except Exception as exc:

        return error_response(
            f"Unable to load evaluations: {exc}",
            500,
        )

    finally:
        close_connection(conn)


# ============================================================
# SINGLE EVALUATION
# ============================================================

@management_bp.route(
    "/evaluations/<int:evaluation_id>",
    methods=["GET"],
)
def get_evaluation(evaluation_id):

    conn = None

    try:
        conn = get_db()

        row = conn.execute(
            """
            SELECT
                ev.id,

                ev.student_id,

                st.name AS student_name,

                ev.exam_id,

                e.exam_code,

                e.title AS exam_title,

                e.subject AS exam_subject,

                ev.question_id,

                COALESCE(
                    q.question,
                    q.question_text,
                    ''
                ) AS question,

                q.expected_answer,

                ev.student_answer,

                ev.semantic_score,

                ev.keyword_score,

                ev.concept_score,

                ev.overall_score,

                ev.marks,

                ev.max_marks,

                CASE
                    WHEN ev.max_marks > 0
                    THEN
                        (
                            ev.marks * 100.0
                        )
                        /
                        ev.max_marks
                    ELSE 0
                END AS percentage,

                ev.feedback,

                ev.anomaly,

                ev.created_at

            FROM evaluations ev

            LEFT JOIN students st
                ON st.student_id =
                    ev.student_id

            LEFT JOIN exams e
                ON e.id =
                    ev.exam_id

            LEFT JOIN questions q
                ON q.id =
                    ev.question_id

            WHERE ev.id = ?

            LIMIT 1
            """,
            (evaluation_id,),
        ).fetchone()

        if not row:
            return error_response(
                "Evaluation not found.",
                404,
            )

        evaluation = row_to_dict(row)

        numeric_fields = [
            "semantic_score",
            "keyword_score",
            "concept_score",
            "overall_score",
            "marks",
            "max_marks",
            "percentage",
        ]

        for field in numeric_fields:

            evaluation[field] = round(
                float(
                    evaluation.get(field)
                    or 0
                ),
                2,
            )

        if not evaluation.get("anomaly"):
            evaluation["anomaly"] = "Normal"

        return success_response(
            evaluation
        )

    except Exception as exc:

        return error_response(
            f"Unable to load evaluation: {exc}",
            500,
        )

    finally:
        close_connection(conn)


# ============================================================
# HEALTH
# ============================================================

@management_bp.route(
    "/health",
    methods=["GET"],
)
def management_health():

    conn = None

    try:
        conn = get_db()

        conn.execute(
            "SELECT 1"
        ).fetchone()

        return success_response(
            {
                "service": "Management API",
                "status": "healthy",
                "database": "connected",
            }
        )

    except Exception as exc:

        return error_response(
            f"Management API health check failed: {exc}",
            503,
        )

    finally:
        close_connection(conn)


# ============================================================
# PING
# ============================================================

@management_bp.route(
    "/ping",
    methods=["GET"],
)
def management_ping():

    return success_response(
        {
            "service": "Management API",
            "message": "pong",
        }
    )