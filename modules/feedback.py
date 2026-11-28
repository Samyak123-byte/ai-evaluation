
"""
Feedback Engine
===============

Generates explainable, structured and frontend-safe
feedback for AI-based examination evaluation.

Compatible with:
- modules.answer_evaluator
- modules.marks_engine
- routes.evaluation_routes
- Frontend evaluation/result pages

The main function returns a dictionary containing:
- summary
- quality
- marks
- score breakdown
- strengths
- weaknesses
- missing concepts
- matched concepts
- suggestions
- explanation
- text

IMPORTANT:
"text" is always a STRING for frontend compatibility.
"""


# ============================================================
# CONSTANTS
# ============================================================

DEFAULT_QUALITY = "Needs Improvement"

MAX_MISSING_CONCEPTS = 10
MAX_MATCHED_CONCEPTS = 15
MAX_FEEDBACK_ITEMS = 10


# ============================================================
# SAFE HELPERS
# ============================================================

def _safe_float(
    value,
    default=0.0
):
    """
    Safely convert a value to float.
    """

    try:

        result = float(
            value
        )

        if result != result:  # NaN
            return float(default)

        return result

    except (
        TypeError,
        ValueError
    ):

        return float(default)


def _safe_score(
    value,
    default=0.0
):
    """
    Normalize a score into the 0-100 range.

    Supports:
        0.0 - 1.0
    and:
        0 - 100
    """

    score = _safe_float(
        value,
        default
    )

    if 0.0 <= score <= 1.0:
        score *= 100.0

    return max(
        0.0,
        min(
            100.0,
            score
        )
    )


def _safe_text(
    value,
    default=""
):
    """
    Safely convert a value to string.
    """

    if value is None:
        return default

    try:
        return str(
            value
        ).strip()

    except Exception:
        return default


def _safe_list(
    value
):
    """
    Return a clean list.

    Prevents frontend errors caused by
    None / strings / dictionaries.
    """

    if value is None:
        return []

    if isinstance(
        value,
        list
    ):

        return [
            item
            for item in value
            if item is not None
        ]

    if isinstance(
        value,
        tuple
    ):

        return list(
            value
        )

    if isinstance(
        value,
        set
    ):

        return list(
            value
        )

    if isinstance(
        value,
        str
    ):

        if not value.strip():
            return []

        return [
            value.strip()
        ]

    return [
        value
    ]


def _clean_list(
    value,
    limit=None
):
    """
    Convert list items to clean strings.
    """

    items = _safe_list(
        value
    )

    cleaned = []

    for item in items:

        text = _safe_text(
            item
        )

        if text:
            cleaned.append(
                text
            )

    if limit is not None:
        return cleaned[:limit]

    return cleaned


def _safe_evaluation(
    evaluation
):
    """
    Ensure evaluation is a dictionary.
    """

    if isinstance(
        evaluation,
        dict
    ):
        return evaluation

    return {}


# ============================================================
# QUALITY CLASSIFICATION
# ============================================================

def _classify_quality(
    score
):
    """
    Classify answer quality from overall score.
    """

    score = _safe_score(
        score
    )

    if score >= 90:
        return "Excellent"

    if score >= 75:
        return "Very Good"

    if score >= 60:
        return "Good"

    if score >= 45:
        return "Average"

    if score >= 30:
        return "Needs Improvement"

    return "Poor"


# ============================================================
# SUMMARY GENERATION
# ============================================================

def _generate_summary(
    score,
    semantic,
    keyword,
    concept
):
    """
    Generate high-level feedback summary.
    """

    score = _safe_score(
        score
    )

    semantic = _safe_score(
        semantic
    )

    keyword = _safe_score(
        keyword
    )

    concept = _safe_score(
        concept
    )

    if score >= 85:

        return (
            "Excellent response. The answer demonstrates "
            "strong conceptual understanding and good "
            "alignment with the expected answer."
        )

    if score >= 70:

        return (
            "Good response. The main concepts are present, "
            "but additional explanation or supporting points "
            "could improve the answer."
        )

    if score >= 50:

        return (
            "Partially correct response. Some relevant "
            "concepts are present, but important points "
            "are missing or insufficiently explained."
        )

    if score >= 30:

        return (
            "Weak response. The answer contains limited "
            "alignment with the expected concepts."
        )

    return (
        "Very weak response. The answer requires "
        "substantial improvement and better coverage "
        "of the expected concepts."
    )


# ============================================================
# AUTOMATIC STRENGTHS
# ============================================================

def _generate_strengths(
    semantic,
    keyword,
    concept,
    matched
):
    """
    Generate automatic strengths based on AI scores.
    """

    strengths = []

    semantic = _safe_score(
        semantic
    )

    keyword = _safe_score(
        keyword
    )

    concept = _safe_score(
        concept
    )

    matched = _clean_list(
        matched,
        limit=MAX_MATCHED_CONCEPTS
    )

    if semantic >= 80:

        strengths.append(
            "Strong semantic alignment with the expected answer."
        )

    elif semantic >= 65:

        strengths.append(
            "The answer shows reasonable similarity in meaning."
        )

    if keyword >= 75:

        strengths.append(
            "Good coverage of important keywords."
        )

    elif keyword >= 50:

        strengths.append(
            "Several important keywords are correctly included."
        )

    if concept >= 75:

        strengths.append(
            "Strong coverage of the expected concepts."
        )

    elif concept >= 50:

        strengths.append(
            "A reasonable number of expected concepts are covered."
        )

    if matched:

        strengths.append(
            "Relevant concepts were identified in the response."
        )

    return strengths


# ============================================================
# AUTOMATIC WEAKNESSES
# ============================================================

def _generate_weaknesses(
    semantic,
    keyword,
    concept,
    missing
):
    """
    Generate automatic areas for improvement.
    """

    weaknesses = []

    semantic = _safe_score(
        semantic
    )

    keyword = _safe_score(
        keyword
    )

    concept = _safe_score(
        concept
    )

    missing = _clean_list(
        missing,
        limit=MAX_MISSING_CONCEPTS
    )

    if semantic < 50:

        weaknesses.append(
            "The answer has low semantic alignment with "
            "the expected answer."
        )

    elif semantic < 70:

        weaknesses.append(
            "The explanation could be more closely aligned "
            "with the expected concepts."
        )

    if keyword < 40:

        weaknesses.append(
            "Several important keywords are missing."
        )

    elif keyword < 60:

        weaknesses.append(
            "Keyword coverage can be improved."
        )

    if concept < 40:

        weaknesses.append(
            "Important concepts from the expected answer "
            "are not sufficiently covered."
        )

    elif concept < 60:

        weaknesses.append(
            "Some expected concepts need more explanation."
        )

    if missing:

        weaknesses.append(
            "The response does not cover all major expected points."
        )

    return weaknesses


# ============================================================
# AUTOMATIC SUGGESTIONS
# ============================================================

def _generate_suggestions(
    semantic,
    keyword,
    concept,
    missing
):
    """
    Generate actionable suggestions.
    """

    suggestions = []

    semantic = _safe_score(
        semantic
    )

    keyword = _safe_score(
        keyword
    )

    concept = _safe_score(
        concept
    )

    missing = _clean_list(
        missing,
        limit=MAX_MISSING_CONCEPTS
    )

    if semantic < 70:

        suggestions.append(
            "Explain the answer more directly in the context "
            "of the question."
        )

    if keyword < 60:

        suggestions.append(
            "Include more important technical terms and "
            "keywords from the topic."
        )

    if concept < 60:

        suggestions.append(
            "Cover the major concepts and explain each "
            "with sufficient detail."
        )

    if missing:

        suggestions.append(
            "Review the missing concepts and include them "
            "in the final answer."
        )

    if not suggestions:

        suggestions.append(
            "Maintain the current level of conceptual clarity "
            "and add supporting examples where appropriate."
        )

    return suggestions


# ============================================================
# TEXT FEEDBACK
# ============================================================

def _build_feedback_text(
    quality,
    marks,
    max_marks,
    score,
    semantic,
    keyword,
    concept,
    confidence,
    summary,
    strengths,
    weaknesses,
    missing,
    suggestions
):
    """
    Build frontend-safe plain-text feedback.

    IMPORTANT:
    This function ALWAYS returns a string.
    """

    text_parts = []

    # --------------------------------------------------------
    # HEADER
    # --------------------------------------------------------

    text_parts.append(
        f"{quality}."
    )

    text_parts.append(
        f"Marks: {round(marks, 2)}/{round(max_marks, 2)}."
    )

    text_parts.append(
        f"Overall Score: {round(score, 2)}%."
    )

    text_parts.append(
        f"Semantic Understanding: {round(semantic, 2)}%."
    )

    text_parts.append(
        f"Keyword Coverage: {round(keyword, 2)}%."
    )

    text_parts.append(
        f"Concept Coverage: {round(concept, 2)}%."
    )

    text_parts.append(
        f"Confidence: {round(confidence, 2)}%."
    )

    text_parts.append(
        ""
    )

    text_parts.append(
        summary
    )

    # --------------------------------------------------------
    # STRENGTHS
    # --------------------------------------------------------

    if strengths:

        text_parts.append(
            ""
        )

        text_parts.append(
            "Strengths:"
        )

        for item in strengths:

            text_parts.append(
                "• " + _safe_text(
                    item
                )
            )

    # --------------------------------------------------------
    # WEAKNESSES
    # --------------------------------------------------------

    if weaknesses:

        text_parts.append(
            ""
        )

        text_parts.append(
            "Areas to Improve:"
        )

        for item in weaknesses:

            text_parts.append(
                "• " + _safe_text(
                    item
                )
            )

    # --------------------------------------------------------
    # MISSING CONCEPTS
    # --------------------------------------------------------

    if missing:

        text_parts.append(
            ""
        )

        text_parts.append(
            "Missing Concepts: "
            + ", ".join(
                missing[:MAX_MISSING_CONCEPTS]
            )
        )

    # --------------------------------------------------------
    # SUGGESTIONS
    # --------------------------------------------------------

    if suggestions:

        text_parts.append(
            ""
        )

        text_parts.append(
            "Suggestions:"
        )

        for item in suggestions:

            text_parts.append(
                "• " + _safe_text(
                    item
                )
            )

    return "\n".join(
        text_parts
    )


# ============================================================
# MAIN FEEDBACK FUNCTION
# ============================================================

def generate_feedback(
    evaluation,
    marks,
    max_marks
):
    """
    Generate structured explainable feedback.

    Args:
        evaluation:
            Evaluation dictionary generated by
            answer_evaluator.py.

        marks:
            Final marks calculated by marks_engine.py.

        max_marks:
            Maximum marks for the question.

    Returns:
        dict

    IMPORTANT:
        result["text"] is ALWAYS a string.
        This prevents frontend errors such as:

            feedback.replace is not a function
    """

    evaluation = _safe_evaluation(
        evaluation
    )

    # --------------------------------------------------------
    # SCORES
    # --------------------------------------------------------

    score = _safe_score(
        evaluation.get(
            "overall_score",
            0
        )
    )

    semantic = _safe_score(
        evaluation.get(
            "semantic_score",
            0
        )
    )

    keyword = _safe_score(
        evaluation.get(
            "keyword_score",
            0
        )
    )

    concept = _safe_score(
        evaluation.get(
            "concept_score",
            0
        )
    )

    confidence = _safe_score(
        evaluation.get(
            "confidence_score",
            0
        )
    )

    # --------------------------------------------------------
    # MARKS
    # --------------------------------------------------------

    marks = _safe_float(
        marks,
        0.0
    )

    max_marks = _safe_float(
        max_marks,
        0.0
    )

    if max_marks < 0:
        max_marks = 0.0

    marks = max(
        0.0,
        min(
            marks,
            max_marks
        )
    )

    # --------------------------------------------------------
    # QUALITY
    # --------------------------------------------------------

    evaluation_quality = _safe_text(
        evaluation.get(
            "quality",
            ""
        )
    )

    quality = (
        evaluation_quality
        if evaluation_quality
        else _classify_quality(
            score
        )
    )

    # --------------------------------------------------------
    # EXISTING ANALYSIS
    # --------------------------------------------------------

    matched = _clean_list(
        evaluation.get(
            "matched_keywords",
            []
        ),
        limit=MAX_MATCHED_CONCEPTS
    )

    missing = _clean_list(
        evaluation.get(
            "missing_keywords",
            []
        ),
        limit=MAX_MISSING_CONCEPTS
    )

    strengths = _clean_list(
        evaluation.get(
            "strengths",
            []
        ),
        limit=MAX_FEEDBACK_ITEMS
    )

    weaknesses = _clean_list(
        evaluation.get(
            "weaknesses",
            []
        ),
        limit=MAX_FEEDBACK_ITEMS
    )

    suggestions = _clean_list(
        evaluation.get(
            "suggestions",
            []
        ),
        limit=MAX_FEEDBACK_ITEMS
    )

    # --------------------------------------------------------
    # AUTOMATIC FALLBACK ANALYSIS
    # --------------------------------------------------------

    automatic_strengths = _generate_strengths(
        semantic,
        keyword,
        concept,
        matched
    )

    automatic_weaknesses = _generate_weaknesses(
        semantic,
        keyword,
        concept,
        missing
    )

    automatic_suggestions = _generate_suggestions(
        semantic,
        keyword,
        concept,
        missing
    )

    # Add automatic information only when the
    # evaluator did not already provide it.

    if not strengths:

        strengths = automatic_strengths

    if not weaknesses:

        weaknesses = automatic_weaknesses

    if not suggestions:

        suggestions = automatic_suggestions

    # --------------------------------------------------------
    # SUMMARY
    # --------------------------------------------------------

    summary = _generate_summary(
        score,
        semantic,
        keyword,
        concept
    )

    # --------------------------------------------------------
    # TEXT
    # --------------------------------------------------------

    text = _build_feedback_text(
        quality=quality,
        marks=marks,
        max_marks=max_marks,
        score=score,
        semantic=semantic,
        keyword=keyword,
        concept=concept,
        confidence=confidence,
        summary=summary,
        strengths=strengths,
        weaknesses=weaknesses,
        missing=missing,
        suggestions=suggestions
    )

    # --------------------------------------------------------
    # STRUCTURED RESULT
    # --------------------------------------------------------

    return {

        "summary":
            summary,

        "quality":
            quality,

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

        "score_percentage":
            round(
                score,
                2
            ),

        "score_breakdown": {

            "semantic_understanding":
                round(
                    semantic,
                    2
                ),

            "keyword_coverage":
                round(
                    keyword,
                    2
                ),

            "concept_coverage":
                round(
                    concept,
                    2
                ),

            "confidence":
                round(
                    confidence,
                    2
                )
        },

        "strengths":
            strengths,

        "weaknesses":
            weaknesses,

        "missing_concepts":
            missing,

        "matched_concepts":
            matched,

        "suggestions":
            suggestions,

        "confidence":
            round(
                confidence,
                2
            ),

        "explanation": {

            "semantic":
                "Measures similarity in meaning "
                "between the expected and student answers.",

            "keyword":
                "Measures coverage of important terms "
                "from the expected answer.",

            "concept":
                "Measures how many expected concepts "
                "are represented in the student answer.",

            "confidence":
                "Represents the confidence of the AI "
                "evaluation based on the available scoring signals."
        },

        # ----------------------------------------------------
        # CRITICAL FRONTEND FIELD
        # ----------------------------------------------------

        "text":
            text
    }


# ============================================================
# SIMPLE TEXT-ONLY FEEDBACK
# ============================================================

def generate_feedback_text(
    evaluation,
    marks,
    max_marks
):
    """
    Convenience function.

    Returns ONLY the feedback string.

    Useful if another backend module wants:
        generate_feedback_text(...)
    """

    result = generate_feedback(
        evaluation,
        marks,
        max_marks
    )

    return _safe_text(
        result.get(
            "text",
            ""
        )
    )


# ============================================================
# EXPORTS
# ============================================================

__all__ = [
    "generate_feedback",
    "generate_feedback_text",
]

