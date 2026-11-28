
"""
Marks Engine
============

Converts AI evaluation scores into final examination marks.

Designed for:
AI-Driven Examination & On-Screen Marking (OSM)

Features:
- Overall score based marking
- Rubric-based adjustment
- Semantic / keyword / concept analysis
- Partial marking
- Weak-answer penalty
- Strong-answer bonus
- Score normalization
- Safe handling of malformed evaluation data
- Explainable marking breakdown
"""

from typing import Any, Dict, List


# ============================================================
# CONSTANTS
# ============================================================

MIN_SCORE = 0.0
MAX_SCORE = 100.0

OVERALL_WEIGHT = 0.70
RUBRIC_WEIGHT = 0.30

WEAK_CONCEPT_THRESHOLD = 20.0
WEAK_KEYWORD_THRESHOLD = 25.0

STRONG_SEMANTIC_THRESHOLD = 80.0
STRONG_CONCEPT_THRESHOLD = 70.0

WEAK_ANSWER_MULTIPLIER = 0.75
STRONG_ANSWER_MULTIPLIER = 1.05


# ============================================================
# BASIC HELPERS
# ============================================================

def clamp(
    value,
    minimum,
    maximum
):
    """
    Keep a numeric value within a specified range.
    """

    try:
        value = float(value)
    except (
        TypeError,
        ValueError
    ):
        value = minimum

    return max(
        minimum,
        min(
            maximum,
            value
        )
    )


def safe_float(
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


def normalize_score(
    value,
    default=0.0
):
    """
    Normalize a score into 0-100.

    Supports both:
        0.0 - 1.0
    and:
        0 - 100

    Examples:
        0.85 -> 85
        85 -> 85
        1.0 -> 100
    """

    score = safe_float(
        value,
        default
    )

    if 0.0 <= score <= 1.0:
        score *= 100.0

    return clamp(
        score,
        MIN_SCORE,
        MAX_SCORE
    )


def safe_dict(
    value
):
    """
    Return a dictionary or empty dictionary.
    """

    if isinstance(
        value,
        dict
    ):
        return value

    return {}


def safe_list(
    value
):
    """
    Return a list or empty list.
    """

    if isinstance(
        value,
        list
    ):
        return value

    return []


# ============================================================
# SCORE EXTRACTION
# ============================================================

def get_overall_score(
    evaluation
):
    """
    Extract and normalize overall evaluation score.

    Returns:
        float between 0 and 100
    """

    evaluation = safe_dict(
        evaluation
    )

    return normalize_score(
        evaluation.get(
            "overall_score",
            0
        )
    )


def get_component_scores(
    evaluation
):
    """
    Extract all important AI component scores.

    Returns:
        dictionary containing normalized 0-100 scores.
    """

    evaluation = safe_dict(
        evaluation
    )

    return {

        "semantic_score":
            normalize_score(
                evaluation.get(
                    "semantic_score",
                    0
                )
            ),

        "keyword_score":
            normalize_score(
                evaluation.get(
                    "keyword_score",
                    0
                )
            ),

        "concept_score":
            normalize_score(
                evaluation.get(
                    "concept_score",
                    0
                )
            ),

        "overlap_score":
            normalize_score(
                evaluation.get(
                    "overlap_score",
                    0
                )
            ),

        "confidence_score":
            normalize_score(
                evaluation.get(
                    "confidence_score",
                    0
                )
            )
    }


# ============================================================
# RUBRIC PROCESSING
# ============================================================

def extract_rubric_scores(
    evaluation
):
    """
    Extract valid rubric scores from evaluation.

    Supports:

    [
        {
            "criterion": "...",
            "score": 80
        }
    ]

    Returns:
        list of normalized 0-100 scores
    """

    evaluation = safe_dict(
        evaluation
    )

    rubric_analysis = safe_list(
        evaluation.get(
            "rubric_analysis",
            []
        )
    )

    scores = []

    for item in rubric_analysis:

        if not isinstance(
            item,
            dict
        ):
            continue

        score = normalize_score(
            item.get(
                "score",
                0
            )
        )

        scores.append(
            score
        )

    return scores


def calculate_rubric_average(
    evaluation
):
    """
    Calculate average rubric score.

    Returns:
        float between 0 and 100
    """

    scores = extract_rubric_scores(
        evaluation
    )

    if not scores:
        return None

    return (
        sum(scores) /
        len(scores)
    )


# ============================================================
# BASE SCORE
# ============================================================

def calculate_base_score(
    evaluation
):
    """
    Calculate the base AI score.

    The primary score comes from overall_score.
    """

    return get_overall_score(
        evaluation
    )


# ============================================================
# RUBRIC ADJUSTMENT
# ============================================================

def apply_rubric_adjustment(
    score,
    evaluation
):
    """
    Combine AI overall score and rubric score.

    Formula:

        final =
            70% overall score
            +
            30% rubric score

    If no rubric score exists, the original
    score is retained.
    """

    score = normalize_score(
        score
    )

    rubric_average = calculate_rubric_average(
        evaluation
    )

    if rubric_average is None:
        return score

    adjusted_score = (
        OVERALL_WEIGHT * score
        +
        RUBRIC_WEIGHT * rubric_average
    )

    return clamp(
        adjusted_score,
        MIN_SCORE,
        MAX_SCORE
    )


# ============================================================
# QUALITY CLASSIFICATION
# ============================================================

def classify_score(
    score
):
    """
    Convert numeric score into a human-readable quality.
    """

    score = normalize_score(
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
# PARTIAL MARKING
# ============================================================

def apply_partial_marking(
    marks,
    score,
    evaluation,
    max_marks
):
    """
    Apply partial marking rules.

    Weak conceptual answers receive a controlled
    reduction.

    Strong answers may receive a small bonus,
    while never exceeding max_marks.
    """

    evaluation = safe_dict(
        evaluation
    )

    components = get_component_scores(
        evaluation
    )

    semantic_score = components[
        "semantic_score"
    ]

    keyword_score = components[
        "keyword_score"
    ]

    concept_score = components[
        "concept_score"
    ]

    marks = safe_float(
        marks,
        0
    )

    max_marks = safe_float(
        max_marks,
        0
    )

    # --------------------------------------------------------
    # VERY WEAK CONCEPTUAL ANSWER
    # --------------------------------------------------------

    if (
        concept_score < WEAK_CONCEPT_THRESHOLD
        and
        keyword_score < WEAK_KEYWORD_THRESHOLD
    ):

        marks *= (
            WEAK_ANSWER_MULTIPLIER
        )

    # --------------------------------------------------------
    # STRONG CONCEPTUAL ANSWER
    # --------------------------------------------------------

    elif (
        semantic_score >= STRONG_SEMANTIC_THRESHOLD
        and
        concept_score >= STRONG_CONCEPT_THRESHOLD
    ):

        marks = min(
            max_marks,
            marks * STRONG_ANSWER_MULTIPLIER
        )

    return clamp(
        marks,
        0.0,
        max_marks
    )


# ============================================================
# MARKS CALCULATION
# ============================================================

def calculate_marks(
    evaluation,
    max_marks
):
    """
    Convert AI evaluation into final examination marks.

    Supports:
    - Overall AI score
    - Rubric score
    - Semantic score
    - Keyword score
    - Concept score
    - Partial marking
    - Weak-answer penalty
    - Strong-answer bonus

    Args:
        evaluation:
            Dictionary returned by answer_evaluator.py

        max_marks:
            Maximum marks for the question.

    Returns:
        float:
            Final marks rounded to 2 decimals.
    """

    evaluation = safe_dict(
        evaluation
    )

    # --------------------------------------------------------
    # VALIDATE MAX MARKS
    # --------------------------------------------------------

    max_marks = safe_float(
        max_marks,
        0
    )

    if max_marks <= 0:

        raise ValueError(
            "max_marks must be greater than 0"
        )

    # --------------------------------------------------------
    # BASE SCORE
    # --------------------------------------------------------

    base_score = calculate_base_score(
        evaluation
    )

    # --------------------------------------------------------
    # RUBRIC ADJUSTMENT
    # --------------------------------------------------------

    adjusted_score = apply_rubric_adjustment(
        base_score,
        evaluation
    )

    # --------------------------------------------------------
    # SCORE → MARKS
    # --------------------------------------------------------

    marks = (
        adjusted_score /
        100.0
    ) * max_marks

    # --------------------------------------------------------
    # PARTIAL MARKING
    # --------------------------------------------------------

    marks = apply_partial_marking(
        marks,
        adjusted_score,
        evaluation,
        max_marks
    )

    # --------------------------------------------------------
    # FINAL SAFETY LIMIT
    # --------------------------------------------------------

    marks = clamp(
        marks,
        0.0,
        max_marks
    )

    return round(
        marks,
        2
    )


# ============================================================
# DETAILED MARKING BREAKDOWN
# ============================================================

def get_marks_breakdown(
    evaluation,
    max_marks
):
    """
    Return an explainable breakdown of how marks
    were calculated.

    Useful for:
    - Teacher dashboard
    - Result page
    - Viva/demo
    - Explainable AI
    """

    evaluation = safe_dict(
        evaluation
    )

    max_marks = safe_float(
        max_marks,
        0
    )

    if max_marks <= 0:
        raise ValueError(
            "max_marks must be greater than 0"
        )

    components = get_component_scores(
        evaluation
    )

    base_score = calculate_base_score(
        evaluation
    )

    rubric_average = calculate_rubric_average(
        evaluation
    )

    adjusted_score = apply_rubric_adjustment(
        base_score,
        evaluation
    )

    base_marks = (
        adjusted_score /
        100.0
    ) * max_marks

    final_marks = apply_partial_marking(
        base_marks,
        adjusted_score,
        evaluation,
        max_marks
    )

    multiplier = (
        final_marks / base_marks
        if base_marks > 0
        else 0.0
    )

    return {

        "max_marks":
            round(
                max_marks,
                2
            ),

        "base_score":
            round(
                base_score,
                2
            ),

        "rubric_average":
            round(
                rubric_average,
                2
            )
            if rubric_average is not None
            else None,

        "adjusted_score":
            round(
                adjusted_score,
                2
            ),

        "base_marks":
            round(
                base_marks,
                2
            ),

        "final_marks":
            round(
                final_marks,
                2
            ),

        "partial_marking_multiplier":
            round(
                multiplier,
                3
            ),

        "quality":
            classify_score(
                adjusted_score
            ),

        "components":
            components
    }


# ============================================================
# MARKING EXPLANATION
# ============================================================

def explain_marks(
    evaluation,
    max_marks
):
    """
    Generate a human-readable explanation of
    the marks awarded.
    """

    breakdown = get_marks_breakdown(
        evaluation,
        max_marks
    )

    score = breakdown[
        "adjusted_score"
    ]

    marks = breakdown[
        "final_marks"
    ]

    maximum = breakdown[
        "max_marks"
    ]

    quality = breakdown[
        "quality"
    ]

    multiplier = breakdown[
        "partial_marking_multiplier"
    ]

    if multiplier < 1.0:

        reason = (
            "Marks were adjusted downward because "
            "conceptual and keyword coverage was weak."
        )

    elif multiplier > 1.0:

        reason = (
            "A small quality bonus was applied because "
            "semantic similarity and conceptual coverage "
            "were strong."
        )

    else:

        reason = (
            "Marks were calculated directly from the "
            "AI evaluation score."
        )

    return {

        "score":
            round(
                score,
                2
            ),

        "marks":
            round(
                marks,
                2
            ),

        "max_marks":
            round(
                maximum,
                2
            ),

        "quality":
            quality,

        "reason":
            reason
    }


# ============================================================
# EXPORTS
# ============================================================

__all__ = [
    "clamp",
    "safe_float",
    "normalize_score",
    "get_overall_score",
    "get_component_scores",
    "extract_rubric_scores",
    "calculate_rubric_average",
    "calculate_base_score",
    "apply_rubric_adjustment",
    "classify_score",
    "apply_partial_marking",
    "calculate_marks",
    "get_marks_breakdown",
    "explain_marks",
]

