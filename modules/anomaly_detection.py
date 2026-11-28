
"""
Anomaly Detection Engine
========================

Explainable anomaly detection for AI-based examination
and on-screen marking.

Detects:
- Empty answers
- Extremely short answers
- Repetitive answers
- Unusually short answers
- Unusually long answers
- Very high reference-answer similarity
- Very high token overlap
- Low-information answers
- Suspicious copy-like patterns

IMPORTANT:
This module does NOT decide academic cheating by itself.
It only produces risk signals for teacher review.
"""


import re

from modules.similarity import (
    semantic_similarity,
    text_overlap,
    answer_statistics,
)


# ============================================================
# CONSTANTS
# ============================================================

VERY_SHORT_WORDS = 3
SHORT_WORDS = 8

REPETITION_THRESHOLD = 0.25
LOW_DIVERSITY_THRESHOLD = 0.35

HIGH_SEMANTIC_THRESHOLD = 0.95
MEDIUM_SEMANTIC_THRESHOLD = 0.88

HIGH_OVERLAP_THRESHOLD = 0.85
MEDIUM_OVERLAP_THRESHOLD = 0.70

HIGH_RISK_THRESHOLD = 70
MEDIUM_RISK_THRESHOLD = 40

MAX_RISK_SCORE = 100


# ============================================================
# SAFE HELPERS
# ============================================================

def _safe_float(
    value,
    default=0.0
):
    """
    Safely convert value to float.
    """

    try:

        result = float(
            value
        )

        if result != result:
            return float(default)

        return result

    except (
        TypeError,
        ValueError
    ):

        return float(default)


def _safe_int(
    value,
    default=0
):
    """
    Safely convert value to integer.
    """

    try:
        return int(
            value
        )

    except (
        TypeError,
        ValueError
    ):

        return int(default)


def _clamp(
    value,
    minimum=0.0,
    maximum=100.0
):
    """
    Clamp a numeric value.
    """

    value = _safe_float(
        value,
        minimum
    )

    return max(
        minimum,
        min(
            maximum,
            value
        )
    )


# ============================================================
# TEXT NORMALIZATION
# ============================================================

def normalize_text(
    text
):
    """
    Normalize text for lightweight anomaly analysis.

    Converts:
        punctuation -> spaces
        multiple spaces -> single space
        uppercase -> lowercase
    """

    text = str(
        text or ""
    ).lower()

    text = re.sub(
        r"[^a-z0-9\s]",
        " ",
        text
    )

    text = re.sub(
        r"\s+",
        " ",
        text
    )

    return text.strip()


def _normalized_tokens(
    text
):
    """
    Return normalized tokens.
    """

    normalized = normalize_text(
        text
    )

    if not normalized:
        return []

    return normalized.split()


# ============================================================
# REPETITION ANALYSIS
# ============================================================

def _repetition_score(
    text
):
    """
    Calculate repetition percentage.

    A low unique-word ratio means that the answer
    repeatedly uses the same vocabulary.

    Returns:
        0-100
    """

    stats = answer_statistics(
        text
    )

    word_count = _safe_int(
        stats.get(
            "words",
            0
        )
    )

    unique_ratio = _safe_float(
        stats.get(
            "unique_ratio",
            0
        )
    )

    if word_count <= 0:
        return 100.0

    score = (
        1.0 -
        max(
            0.0,
            min(
                1.0,
                unique_ratio
            )
        )
    ) * 100.0

    return round(
        _clamp(score),
        2
    )


def _is_repetitive(
    unique_ratio,
    word_count
):
    """
    Determine whether an answer appears highly repetitive.
    """

    unique_ratio = _safe_float(
        unique_ratio
    )

    word_count = _safe_int(
        word_count
    )

    if word_count < SHORT_WORDS:
        return False

    return (
        unique_ratio <
        REPETITION_THRESHOLD
    )


# ============================================================
# LENGTH ANALYSIS
# ============================================================

def _calculate_length_ratio(
    student_words,
    expected_words
):
    """
    Calculate student/expected answer length ratio.
    """

    student_words = _safe_int(
        student_words
    )

    expected_words = _safe_int(
        expected_words
    )

    if expected_words <= 0:
        return 0.0

    return (
        student_words /
        expected_words
    )


def _length_signals(
    student_words,
    expected_words
):
    """
    Generate length-related anomaly signals.
    """

    ratio = _calculate_length_ratio(
        student_words,
        expected_words
    )

    # Very short compared with a substantial reference answer.
    unusually_short = (
        expected_words >= 20
        and
        ratio < 0.15
    )

    # Long answers are only considered suspicious
    # when they are disproportionately larger.
    unusually_long = (
        expected_words >= 10
        and
        ratio > 5.0
    )

    return {
        "length_ratio":
            round(
                ratio,
                2
            ),

        "unusually_short":
            unusually_short,

        "unusually_long":
            unusually_long
    }


# ============================================================
# RISK LEVEL
# ============================================================

def _risk_level(
    risk_score
):
    """
    Convert risk score into risk level.
    """

    risk_score = _clamp(
        risk_score
    )

    if risk_score >= HIGH_RISK_THRESHOLD:
        return "HIGH"

    if risk_score >= MEDIUM_RISK_THRESHOLD:
        return "MEDIUM"

    return "LOW"


# ============================================================
# MAIN ANOMALY DETECTION
# ============================================================

def detect_anomaly(
    student_answer,
    expected_answer
):
    """
    Detect potentially unusual answer patterns.

    Args:
        student_answer:
            Student's submitted answer.

        expected_answer:
            Reference / model answer.

    Returns:
        JSON-safe dictionary containing:
        - flag
        - detected
        - risk_level
        - risk_score
        - reason
        - reasons
        - signals

    NOTE:
        A HIGH risk result is a review signal,
        not proof of cheating.
    """

    student_answer = str(
        student_answer or ""
    ).strip()

    expected_answer = str(
        expected_answer or ""
    ).strip()

    # ========================================================
    # EMPTY ANSWER
    # ========================================================

    if not student_answer:

        return {

            "flag":
                True,

            "detected":
                True,

            "risk_level":
                "HIGH",

            "risk_score":
                100,

            "reason":
                "Empty answer",

            "reasons": [
                "No answer content was detected."
            ],

            "signals": {

                "word_count":
                    0,

                "expected_word_count":
                    len(
                        _normalized_tokens(
                            expected_answer
                        )
                    ),

                "length_ratio":
                    0.0,

                "unique_ratio":
                    0.0,

                "semantic_similarity":
                    0.0,

                "text_overlap":
                    0.0,

                "repetition_score":
                    100.0
            }
        }

    # ========================================================
    # STATISTICS
    # ========================================================

    student_stats = answer_statistics(
        student_answer
    )

    expected_stats = answer_statistics(
        expected_answer
    )

    word_count = _safe_int(
        student_stats.get(
            "words",
            0
        )
    )

    expected_words = _safe_int(
        expected_stats.get(
            "words",
            0
        )
    )

    unique_ratio = _safe_float(
        student_stats.get(
            "unique_ratio",
            0
        )
    )

    # ========================================================
    # VERY SHORT ANSWER
    # ========================================================

    if word_count < VERY_SHORT_WORDS:

        return {

            "flag":
                True,

            "detected":
                True,

            "risk_level":
                "HIGH",

            "risk_score":
                90,

            "reason":
                "Very short answer",

            "reasons": [
                "The answer contains fewer than "
                f"{VERY_SHORT_WORDS} meaningful words."
            ],

            "signals": {

                "word_count":
                    word_count,

                "expected_word_count":
                    expected_words,

                "length_ratio":
                    round(
                        _calculate_length_ratio(
                            word_count,
                            expected_words
                        ),
                        2
                    ),

                "unique_ratio":
                    round(
                        unique_ratio,
                        3
                    ),

                "semantic_similarity":
                    0.0,

                "text_overlap":
                    0.0,

                "repetition_score":
                    round(
                        _repetition_score(
                            student_answer
                        ),
                        2
                    )
            }
        }

    # ========================================================
    # SIMILARITY ANALYSIS
    # ========================================================

    semantic = semantic_similarity(
        expected_answer,
        student_answer
    )

    overlap = text_overlap(
        expected_answer,
        student_answer
    )

    semantic = _clamp(
        semantic,
        0.0,
        1.0
    )

    overlap = _clamp(
        overlap,
        0.0,
        1.0
    )

    # ========================================================
    # REPETITION
    # ========================================================

    repetitive = _is_repetitive(
        unique_ratio,
        word_count
    )

    repetition_score = _repetition_score(
        student_answer
    )

    # ========================================================
    # LENGTH
    # ========================================================

    length_info = _length_signals(
        word_count,
        expected_words
    )

    unusually_short = length_info[
        "unusually_short"
    ]

    unusually_long = length_info[
        "unusually_long"
    ]

    length_ratio = length_info[
        "length_ratio"
    ]

    # ========================================================
    # RISK SCORE
    # ========================================================

    risk_score = 0

    reasons = []

    # --------------------------------------------------------
    # REPETITION
    # --------------------------------------------------------

    if repetitive:

        risk_score += 35

        reasons.append(
            "The answer contains highly repetitive "
            "word usage."
        )

    # --------------------------------------------------------
    # UNUSUALLY SHORT
    # --------------------------------------------------------

    if unusually_short:

        risk_score += 25

        reasons.append(
            "The answer is unusually short compared "
            "with the expected answer."
        )

    # --------------------------------------------------------
    # UNUSUALLY LONG
    # --------------------------------------------------------

    if unusually_long:

        risk_score += 15

        reasons.append(
            "The answer is unusually long compared "
            "with the expected answer."
        )

    # --------------------------------------------------------
    # VERY HIGH SEMANTIC SIMILARITY
    # --------------------------------------------------------

    if semantic >= HIGH_SEMANTIC_THRESHOLD:

        risk_score += 25

        reasons.append(
            "Very high semantic similarity was detected "
            "with the reference answer."
        )

    elif semantic >= MEDIUM_SEMANTIC_THRESHOLD:

        risk_score += 10

        reasons.append(
            "High semantic similarity was detected "
            "with the reference answer."
        )

    # --------------------------------------------------------
    # VERY HIGH TOKEN OVERLAP
    # --------------------------------------------------------

    if overlap >= HIGH_OVERLAP_THRESHOLD:

        risk_score += 20

        reasons.append(
            "Very high token overlap was detected "
            "with the reference answer."
        )

    elif overlap >= MEDIUM_OVERLAP_THRESHOLD:

        risk_score += 8

        reasons.append(
            "High token overlap was detected "
            "with the reference answer."
        )

    # ========================================================
    # SPECIAL CASE:
    # HIGH SIMILARITY ALONE SHOULD NOT AUTOMATICALLY
    # MEAN HIGH-RISK COPYING.
    # ========================================================

    # If the answer is short but semantically similar,
    # reduce overreaction unless there are additional signals.

    if (
        semantic >= HIGH_SEMANTIC_THRESHOLD
        and
        overlap < MEDIUM_OVERLAP_THRESHOLD
        and
        not repetitive
        and
        not unusually_short
        and
        not unusually_long
    ):

        risk_score = min(
            risk_score,
            35
        )

        reasons = [
            reason
            for reason in reasons
            if "semantic similarity" not in reason.lower()
        ]

        reasons.append(
            "High semantic similarity was observed, "
            "but no strong additional anomaly signal "
            "was detected."
        )

    # ========================================================
    # FINAL SCORE
    # ========================================================

    risk_score = int(
        round(
            _clamp(
                risk_score
            )
        )
    )

    # ========================================================
    # RISK LEVEL
    # ========================================================

    risk_level = _risk_level(
        risk_score
    )

    detected = (
        risk_score >= MEDIUM_RISK_THRESHOLD
    )

    # ========================================================
    # DEFAULT REASON
    # ========================================================

    if not reasons:

        reasons.append(
            "No significant anomaly detected."
        )

    reason = reasons[0]

    # ========================================================
    # RESULT
    # ========================================================

    return {

        "flag":
            detected,

        "detected":
            detected,

        "risk_level":
            risk_level,

        "risk_score":
            risk_score,

        "reason":
            reason,

        "reasons":
            reasons,

        "signals": {

            "word_count":
                word_count,

            "expected_word_count":
                expected_words,

            "length_ratio":
                round(
                    length_ratio,
                    2
                ),

            "unique_ratio":
                round(
                    unique_ratio,
                    3
                ),

            "repetition_score":
                round(
                    repetition_score,
                    2
                ),

            "semantic_similarity":
                round(
                    semantic * 100,
                    2
                ),

            "text_overlap":
                round(
                    overlap * 100,
                    2
                ),

            "unusually_short":
                unusually_short,

            "unusually_long":
                unusually_long,

            "repetitive":
                repetitive
        }
    }


# ============================================================
# SIMPLE BOOLEAN CHECK
# ============================================================

def is_anomalous(
    student_answer,
    expected_answer
):
    """
    Convenience function.

    Returns:
        True / False
    """

    result = detect_anomaly(
        student_answer,
        expected_answer
    )

    return bool(
        result.get(
            "detected",
            False
        )
    )


# ============================================================
# EXPORTS
# ============================================================

__all__ = [
    "normalize_text",
    "detect_anomaly",
    "is_anomalous",
]

