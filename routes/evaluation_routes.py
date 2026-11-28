from flask import Blueprint, request, jsonify
import logging
import math

from modules.answer_evaluator import evaluate_answer
from modules.marks_engine import calculate_marks
from modules.feedback import generate_feedback

try:
    from modules.anomaly_detection import detect_anomaly
except ImportError:
    detect_anomaly = None

from database.db import save_evaluation


logger = logging.getLogger("OSM_EVALUATION")


# ============================================================
# BLUEPRINT
# ============================================================

evaluation_bp = Blueprint(
    "evaluation",
    __name__,
    url_prefix="/api/evaluation"
)


# ============================================================
# HELPERS
# ============================================================

def safe_float(value, default=0.0):
    try:
        number = float(value)

        if not math.isfinite(number):
            return default

        return number

    except (TypeError, ValueError):
        return default


def clean_text(value):
    if value is None:
        return ""

    return str(value).strip()


def normalize_score(value):
    value = safe_float(value)

    # Convert fractional score to percentage.
    if 0 < value < 1:
        value *= 100

    return max(
        0.0,
        min(100.0, value)
    )


def normalize_feedback(feedback):

    if feedback is None:
        return "AI evaluation completed successfully."

    if isinstance(feedback, str):
        feedback = feedback.strip()

        if feedback:
            return feedback

        return "AI evaluation completed successfully."

    if isinstance(feedback, dict):

        for key in (
            "text",
            "message",
            "feedback",
            "summary"
        ):
            value = feedback.get(key)

            if isinstance(value, str) and value.strip():
                return value.strip()

        parts = []

        for key in (
            "strengths",
            "weaknesses",
            "suggestions"
        ):
            value = feedback.get(key)

            if not value:
                continue

            if isinstance(value, list):
                value = ", ".join(
                    str(item)
                    for item in value
                )

            parts.append(
                f"{key.title()}: {value}"
            )

        if parts:
            return "\n".join(parts)

        return "AI feedback generated successfully."

    if isinstance(feedback, list):

        return "\n".join(
            str(item)
            for item in feedback
        )

    return str(feedback)


def extract_score(result, *keys):

    if not isinstance(result, dict):
        return 0.0

    # Direct keys
    for key in keys:

        if key in result:
            return safe_float(
                result[key]
            )

    # Nested scores
    scores = result.get("scores")

    if isinstance(scores, dict):

        for key in keys:

            if key in scores:
                return safe_float(
                    scores[key]
                )

    return 0.0


def normalize_anomaly(anomaly):

    if anomaly is None:
        return "Normal"

    if isinstance(anomaly, str):

        anomaly = anomaly.strip()

        return anomaly if anomaly else "Normal"

    if isinstance(anomaly, dict):

        for key in (
            "label",
            "status",
            "message",
            "result"
        ):

            value = anomaly.get(key)

            if value:
                return str(value)

        return "Normal"

    return str(anomaly)


# ============================================================
# PING
# ============================================================

@evaluation_bp.route(
    "/ping",
    methods=["GET"]
)
def evaluation_ping():

    return jsonify({

        "success": True,

        "service": "evaluation",

        "status": "ready",

        "endpoint":
            "/api/evaluation/evaluate"

    })


# ============================================================
# EVALUATE
# ============================================================

@evaluation_bp.route(
    "/evaluate",
    methods=["POST"]
)
def evaluate():

    try:

        logger.info(
            "POST /api/evaluation/evaluate received"
        )

        # ====================================================
        # REQUEST JSON
        # ====================================================

        data = request.get_json(
            silent=True
        )

        if not isinstance(data, dict):

            return jsonify({

                "success": False,

                "message":
                    "Request must contain JSON data."

            }), 400

        # ====================================================
        # INPUT
        # ====================================================

        student_id = clean_text(
            data.get("student_id")
        )

        if not student_id:
            student_id = "demo-student"

        question = clean_text(
            data.get("question")
        )

        expected_answer = clean_text(
            data.get("expected_answer")
        )

        # Support "answer" as a fallback for frontend
        # compatibility.
        student_answer = clean_text(
            data.get(
                "student_answer",
                data.get("answer", "")
            )
        )

        rubric = clean_text(
            data.get("rubric")
        )

        max_marks = safe_float(
            data.get("max_marks", 10),
            10
        )

        exam_id = data.get("exam_id")
        question_id = data.get("question_id")

        # Convert empty IDs to None
        if clean_text(exam_id) == "":
            exam_id = None

        if clean_text(question_id) == "":
            question_id = None

        # ====================================================
        # VALIDATION
        # ====================================================

        if len(question) < 2:

            return jsonify({

                "success": False,

                "message":
                    "Question is required."

            }), 400

        if len(expected_answer) < 2:

            return jsonify({

                "success": False,

                "message":
                    "Expected answer is required."

            }), 400

        if len(student_answer) < 2:

            return jsonify({

                "success": False,

                "message":
                    "Student answer is required."

            }), 400

        if max_marks <= 0:

            return jsonify({

                "success": False,

                "message":
                    "Maximum marks must be greater than 0."

            }), 400

        # ====================================================
        # AI EVALUATION
        # ====================================================

        logger.info(
            "Running AI answer evaluator..."
        )

        ai_result = evaluate_answer(
            question=question,
            expected_answer=expected_answer,
            student_answer=student_answer,
            rubric=rubric
        )

        if ai_result is None:
            ai_result = {}

        if not isinstance(ai_result, dict):

            ai_result = {
                "overall_score":
                    safe_float(ai_result)
            }

        # ====================================================
        # SCORES
        # ====================================================

        semantic_score = normalize_score(
            extract_score(
                ai_result,
                "semantic_score",
                "semantic"
            )
        )

        keyword_score = normalize_score(
            extract_score(
                ai_result,
                "keyword_score",
                "keyword"
            )
        )

        concept_score = normalize_score(
            extract_score(
                ai_result,
                "concept_score",
                "concept"
            )
        )

        overall_score = normalize_score(
            extract_score(
                ai_result,
                "overall_score",
                "overall",
                "score"
            )
        )

        # ====================================================
        # OVERALL SCORE FALLBACK
        # ====================================================

        if overall_score <= 0:

            overall_score = round(
                (
                    semantic_score * 0.50
                    + keyword_score * 0.25
                    + concept_score * 0.25
                ),
                2
            )

        # ====================================================
        # MARKS
        # ====================================================

        marks = None

        try:

            marks_result = calculate_marks(
                overall_score,
                max_marks
            )

            if isinstance(marks_result, dict):

                marks = safe_float(
                    marks_result.get(
                        "marks",
                        marks_result.get(
                            "obtained_marks",
                            0
                        )
                    )
                )

            else:

                marks = safe_float(
                    marks_result
                )

        except TypeError:

            # Support keyword-argument version
            try:

                marks_result = calculate_marks(
                    overall_score=overall_score,
                    max_marks=max_marks
                )

                if isinstance(marks_result, dict):

                    marks = safe_float(
                        marks_result.get(
                            "marks",
                            marks_result.get(
                                "obtained_marks",
                                0
                            )
                        )
                    )

                else:

                    marks = safe_float(
                        marks_result
                    )

            except Exception:

                logger.exception(
                    "Marks engine failed"
                )

        except Exception:

            logger.exception(
                "Marks engine failed"
            )

        # Fallback marks calculation
        if marks is None:

            marks = (
                overall_score / 100
            ) * max_marks

        marks = max(
            0.0,
            min(
                max_marks,
                marks
            )
        )

        marks = round(
            marks,
            2
        )

        # ====================================================
        # FEEDBACK
        # ====================================================

        feedback = ""

        try:

            feedback_result = generate_feedback(

                question=question,

                expected_answer=expected_answer,

                student_answer=student_answer,

                overall_score=overall_score,

                rubric=rubric

            )

            feedback = normalize_feedback(
                feedback_result
            )

        except TypeError:

            # Backward compatibility with older
            # generate_feedback() signature.
            try:

                feedback_result = generate_feedback(

                    question,
                    expected_answer,
                    student_answer,
                    overall_score

                )

                feedback = normalize_feedback(
                    feedback_result
                )

            except Exception:

                logger.exception(
                    "Feedback generation failed"
                )

        except Exception:

            logger.exception(
                "Feedback generation failed"
            )

        # Fallback to AI result feedback
        if not feedback:

            feedback = normalize_feedback(
                ai_result.get("feedback")
            )

        # ====================================================
        # ANOMALY DETECTION
        # ====================================================

        anomaly = "Normal"

        if detect_anomaly:

            try:

                anomaly_result = detect_anomaly(

                    student_answer=student_answer,

                    expected_answer=expected_answer

                )

                anomaly = normalize_anomaly(
                    anomaly_result
                )

            except TypeError:

                # Backward compatibility
                try:

                    anomaly_result = detect_anomaly(
                        expected_answer,
                        student_answer
                    )

                    anomaly = normalize_anomaly(
                        anomaly_result
                    )

                except Exception:

                    logger.exception(
                        "Anomaly detection failed"
                    )

            except Exception:

                logger.exception(
                    "Anomaly detection failed"
                )

        # ====================================================
        # CONFIDENCE
        # ====================================================

        confidence = normalize_score(
            extract_score(
                ai_result,
                "confidence",
                "confidence_score"
            )
        )

        if confidence <= 0:

            confidence = round(
                (
                    semantic_score
                    + keyword_score
                    + concept_score
                ) / 3,
                2
            )

        # ====================================================
        # SAVE EVALUATION
        # ====================================================

        evaluation_id = None

        try:

            # New database version:
            # saves question + expected answer directly
            # even when question_id is NULL.

            evaluation_id = save_evaluation(

                student_id=student_id,

                exam_id=exam_id,

                question_id=question_id,

                question_text=question,

                expected_answer=expected_answer,

                rubric=rubric,

                student_answer=student_answer,

                semantic_score=semantic_score,

                keyword_score=keyword_score,

                concept_score=concept_score,

                overall_score=overall_score,

                marks=marks,

                max_marks=max_marks,

                feedback=feedback,

                anomaly=anomaly

            )

        except TypeError:

            # =================================================
            # OLD DATABASE COMPATIBILITY
            # =================================================
            #
            # If db.py has not yet been updated, try the
            # previous save_evaluation() signature.
            #
            # NOTE:
            # In this fallback, question/expected_answer
            # cannot be stored unless question_id exists.
            # =================================================

            logger.warning(
                "save_evaluation() does not support "
                "question_text/expected_answer. "
                "Trying legacy signature."
            )

            try:

                evaluation_id = save_evaluation(

                    student_id=student_id,

                    exam_id=exam_id,

                    question_id=question_id,

                    student_answer=student_answer,

                    semantic_score=semantic_score,

                    keyword_score=keyword_score,

                    concept_score=concept_score,

                    overall_score=overall_score,

                    marks=marks,

                    max_marks=max_marks,

                    feedback=feedback,

                    anomaly=anomaly

                )

            except Exception:

                logger.exception(
                    "Could not save evaluation "
                    "using legacy database function."
                )

        except Exception:

            logger.exception(
                "Could not save evaluation."
            )

        # ====================================================
        # PERCENTAGE
        # ====================================================

        percentage = round(
            (
                marks / max_marks
            ) * 100,
            2
        )

        # ====================================================
        # PASS / FAIL
        # ====================================================

        status = (
            "PASS"
            if percentage >= 40
            else "FAIL"
        )

        # ====================================================
        # QUALITY
        # ====================================================

        if overall_score >= 85:
            quality = "Excellent"

        elif overall_score >= 70:
            quality = "Good"

        elif overall_score >= 50:
            quality = "Average"

        else:
            quality = "Needs Improvement"

        # ====================================================
        # RESPONSE
        # ====================================================

        return jsonify({

            "success": True,

            "message":
                "Answer evaluated successfully using AI.",

            "evaluation_id":
                evaluation_id,

            "student_id":
                student_id,

            "question":
                question,

            "expected_answer":
                expected_answer,

            "student_answer":
                student_answer,

            "rubric":
                rubric,

            "semantic_score":
                round(
                    semantic_score,
                    2
                ),

            "keyword_score":
                round(
                    keyword_score,
                    2
                ),

            "concept_score":
                round(
                    concept_score,
                    2
                ),

            "overall_score":
                round(
                    overall_score,
                    2
                ),

            "confidence":
                round(
                    confidence,
                    2
                ),

            "marks":
                round(
                    marks,
                    2
                ),

            "max_marks":
                round(
                    max_marks,
                    2
                ),

            "percentage":
                percentage,

            "status":
                status,

            "quality":
                quality,

            "feedback":
                feedback,

            "anomaly":
                anomaly,

            "engine":
                "Hybrid AI-assisted evaluation"

        }), 200

    except Exception as exc:

        logger.exception(
            "Evaluation failed"
        )

        return jsonify({

            "success": False,

            "message":
                "AI evaluation failed.",

            "error":
                str(exc)

        }), 500