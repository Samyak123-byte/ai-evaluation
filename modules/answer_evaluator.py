
"""
============================================================
AI ANSWER EVALUATOR
AI-DRIVEN EXAMINATION & ON-SCREEN MARKING TRANSFORMATION
============================================================

Purpose:
    Evaluate student answers using multiple AI/NLP signals.

Evaluation signals:
    1. Semantic similarity
    2. Keyword coverage
    3. Concept coverage
    4. Text overlap
    5. Rubric analysis

Output:
    - Individual scores
    - Overall score
    - Confidence score
    - Answer quality
    - Matched keywords
    - Missing keywords
    - Extra keywords
    - Strengths
    - Weaknesses
    - Suggestions
    - Rubric analysis
    - Answer statistics
    - Explainable AI information

Compatible with:
    - routes/evaluation_routes.py
    - modules/similarity.py
    - modules/marks_engine.py
    - modules/feedback.py
    - database/db.py
============================================================
"""

# ============================================================
# IMPORTS
# ============================================================

from modules.similarity import (
    semantic_similarity,
    keyword_similarity,
    concept_coverage,
    matched_keywords,
    missing_keywords,
    extra_keywords,
    text_overlap,
    answer_statistics
)


# ============================================================
# CONSTANTS
# ============================================================

SEMANTIC_WEIGHT = 0.50
KEYWORD_WEIGHT = 0.20
CONCEPT_WEIGHT = 0.20
OVERLAP_WEIGHT = 0.10

MAX_LIST_ITEMS = 20
MAX_ANALYSIS_ITEMS = 10


# ============================================================
# BASIC HELPERS
# ============================================================

def clamp(
    value,
    minimum=0.0,
    maximum=1.0
):
    """
    Safely constrain a numeric value to a range.
    """

    try:
        value = float(value)
    except (
        TypeError,
        ValueError
    ):
        value = minimum

    if value != value:
        # NaN protection
        value = minimum

    return max(
        minimum,
        min(
            maximum,
            value
        )
    )


def percentage(value):
    """
    Convert normalized 0-1 score into 0-100 percentage.
    """

    return round(
        clamp(value) * 100,
        2
    )


def safe_percentage_value(value):
    """
    Normalize a value that may already be either:
        - 0 to 1
        - 0 to 100
    """

    try:
        value = float(value)
    except (
        TypeError,
        ValueError
    ):
        return 0.0

    if value > 1.0:
        return round(
            clamp(
                value,
                0.0,
                100.0
            ),
            2
        )

    return percentage(value)


def safe_string(
    value,
    default=""
):
    """
    Convert arbitrary values into safe strings.
    """

    if value is None:
        return default

    try:
        return str(value).strip()
    except Exception:
        return default


def safe_list(
    value,
    limit=MAX_LIST_ITEMS
):
    """
    Normalize an arbitrary value into a list.

    Prevents frontend failures caused by:
        null
        dict
        number
        string
    """

    if value is None:
        return []

    if isinstance(
        value,
        (list, tuple, set)
    ):
        items = list(value)

    elif isinstance(
        value,
        str
    ):
        if not value.strip():
            return []

        items = [
            item.strip()
            for item in value.split(",")
            if item.strip()
        ]

    else:
        items = [value]

    cleaned = []

    for item in items:

        if item is None:
            continue

        if isinstance(
            item,
            dict
        ):
            # Keep dictionaries when they are meaningful
            cleaned.append(item)
            continue

        text = safe_string(item)

        if text:
            cleaned.append(text)

    return cleaned[:limit]


def safe_dict(value):
    """
    Safely normalize a dictionary-like value.
    """

    if isinstance(
        value,
        dict
    ):
        return value

    return {}


# ============================================================
# ANSWER QUALITY
# ============================================================

def classify_answer(score):
    """
    Convert percentage score into a human-readable quality.
    """

    score = safe_percentage_value(
        score
    )

    if score >= 90:
        return "Excellent"

    if score >= 80:
        return "Very Good"

    if score >= 70:
        return "Good"

    if score >= 50:
        return "Needs Improvement"

    if score >= 30:
        return "Weak"

    return "Very Weak"


# ============================================================
# CONFIDENCE
# ============================================================

def calculate_confidence(
    semantic,
    keyword,
    concept
):
    """
    Calculate confidence based on agreement between
    evaluation signals.

    If all signals are close:
        confidence increases.

    If signals strongly disagree:
        confidence decreases.
    """

    scores = [
        clamp(semantic),
        clamp(keyword),
        clamp(concept)
    ]

    if not scores:
        return 0.0

    average = (
        sum(scores) /
        len(scores)
    )

    difference = (
        max(scores) -
        min(scores)
    )

    agreement_factor = (
        1.0 -
        min(
            0.5,
            difference
        )
    )

    confidence = (
        average *
        agreement_factor
    )

    return clamp(
        confidence
    )


# ============================================================
# RUBRIC PARSER
# ============================================================

def parse_rubric(rubric):
    """
    Parse a lightweight rubric.

    Supported formats:

        Definition: 2
        Explanation: 3
        Example: 2

    Also:

        Definition - 2
        Example - 2

    And:

        Definition
        Explanation
        Example
    """

    rubric = safe_string(
        rubric
    )

    if not rubric:
        return []

    items = []

    for line in rubric.splitlines():

        line = line.strip()

        if not line:
            continue

        criterion = line
        marks = None

        # ----------------------------------------------------
        # Colon format
        # ----------------------------------------------------

        if ":" in line:

            name, marks_text = line.rsplit(
                ":",
                1
            )

            name = name.strip()

            try:
                marks = float(
                    marks_text.strip()
                )
            except (
                TypeError,
                ValueError
            ):
                marks = None

            criterion = name

        # ----------------------------------------------------
        # Dash format
        # ----------------------------------------------------

        elif " - " in line:

            name, marks_text = line.rsplit(
                " - ",
                1
            )

            name = name.strip()

            try:
                marks = float(
                    marks_text.strip()
                )
            except (
                TypeError,
                ValueError
            ):
                marks = None

            criterion = name

        criterion = safe_string(
            criterion
        )

        if not criterion:
            continue

        items.append({
            "criterion": criterion,
            "marks": marks
        })

    return items[:MAX_ANALYSIS_ITEMS]


# ============================================================
# RUBRIC CRITERION MATCHING
# ============================================================

def _normalize_words(text):
    """
    Convert text into normalized word tokens.
    """

    text = safe_string(
        text
    ).lower()

    if not text:
        return set()

    punctuation = (
        ".,:;!?()[]{}\"'`"
        "/\\|+-=*<>@#$%^&~"
    )

    words = set()

    for word in text.split():

        word = word.strip(
            punctuation
        )

        if len(word) > 1:
            words.add(word)

    return words


def evaluate_rubric(
    rubric,
    student_answer,
    expected_answer=""
):
    """
    Perform lightweight rubric-based evaluation.

    The rubric is treated as an explainable supplementary
    signal and does not directly override the main AI score.
    """

    criteria = parse_rubric(
        rubric
    )

    if not criteria:
        return []

    student_words = _normalize_words(
        student_answer
    )

    expected_words = _normalize_words(
        expected_answer
    )

    results = []

    for item in criteria:

        criterion = safe_string(
            item.get(
                "criterion",
                ""
            )
        )

        criterion_words = _normalize_words(
            criterion
        )

        if not criterion_words:

            criterion_score = 0.0

        else:

            matched_student = (
                criterion_words &
                student_words
            )

            criterion_score = (
                len(matched_student) /
                len(criterion_words)
            )

        criterion_score = clamp(
            criterion_score
        )

        # ----------------------------------------------------
        # Status
        # ----------------------------------------------------

        if criterion_score >= 0.75:
            status = "Covered"

        elif criterion_score > 0:
            status = "Partially Covered"

        else:
            status = "Missing"

        # ----------------------------------------------------
        # Expected-answer support
        # ----------------------------------------------------

        expected_support = 0.0

        if (
            criterion_words and
            expected_words
        ):

            expected_support = clamp(
                len(
                    criterion_words &
                    expected_words
                ) /
                len(
                    criterion_words
                )
            )

        results.append({

            "criterion":
                criterion,

            "marks":
                item.get(
                    "marks"
                ),

            "score":
                percentage(
                    criterion_score
                ),

            "status":
                status,

            "expected_support":
                percentage(
                    expected_support
                )
        })

    return results


# ============================================================
# SIGNAL CALLER
# ============================================================

def _safe_similarity_call(
    function,
    expected_answer,
    student_answer
):
    """
    Safely call a similarity function.

    Supports functions returning:
        0-1
        0-100
        invalid values
    """

    try:

        value = function(
            expected_answer,
            student_answer
        )

    except Exception:

        return 0.0

    try:
        value = float(value)
    except (
        TypeError,
        ValueError
    ):
        return 0.0

    # Convert 0-100 -> 0-1
    if value > 1.0:
        value = value / 100.0

    return clamp(
        value
    )


# ============================================================
# SAFE ANALYSIS CALLER
# ============================================================

def _safe_analysis_call(
    function,
    expected_answer,
    student_answer
):
    """
    Safely call keyword/concept analysis functions.
    """

    try:

        result = function(
            expected_answer,
            student_answer
        )

    except Exception:

        return []

    return safe_list(
        result
    )


# ============================================================
# SAFE STATISTICS
# ============================================================

def _safe_statistics(text):
    """
    Safely calculate answer statistics.
    """

    try:

        result = answer_statistics(
            safe_string(text)
        )

        if isinstance(
            result,
            dict
        ):
            return result

        return {}

    except Exception:

        text = safe_string(
            text
        )

        words = text.split()

        return {

            "characters":
                len(text),

            "words":
                len(words),

            "sentences":
                max(
                    0,
                    text.count(".")
                    + text.count("?")
                    + text.count("!")
                )
        }


# ============================================================
# EMPTY ANSWER RESULT
# ============================================================

def _empty_answer_result(
    question,
    expected_answer,
    student_answer,
    rubric
):
    """
    Return a complete standardized result for an empty answer.
    """

    missing = _safe_analysis_call(
        missing_keywords,
        expected_answer,
        expected_answer
    )

    return {

        "question":
            question,

        "semantic_score":
            0.0,

        "keyword_score":
            0.0,

        "concept_score":
            0.0,

        "overlap_score":
            0.0,

        "overall_score":
            0.0,

        "confidence_score":
            0.0,

        "quality":
            "Very Weak",

        "matched_keywords":
            [],

        "missing_keywords":
            missing,

        "extra_keywords":
            [],

        "strengths":
            [],

        "weaknesses":
            [
                "No answer provided."
            ],

        "suggestions":
            [
                "Provide a complete answer covering the main concepts."
            ],

        "rubric":
            rubric,

        "rubric_analysis":
            evaluate_rubric(
                rubric,
                student_answer,
                expected_answer
            ),

        "student_statistics":
            _safe_statistics(
                student_answer
            ),

        "expected_statistics":
            _safe_statistics(
                expected_answer
            ),

        "explainable_ai":
            {
                "decision":
                    "Very Weak",

                "reason":
                    "No student answer was detected.",

                "signals":
                    {
                        "semantic":
                            0.0,

                        "keyword":
                            0.0,

                        "concept":
                            0.0,

                        "overlap":
                            0.0
                    }
            }
    }


# ============================================================
# MAIN ANSWER EVALUATOR
# ============================================================

def evaluate_answer(
    question,
    expected_answer,
    student_answer,
    rubric=""
):
    """
    Advanced AI-assisted answer evaluation engine.

    Main weights:

        Semantic similarity  = 50%
        Keyword coverage     = 20%
        Concept coverage     = 20%
        Text overlap         = 10%

    Returns a standardized dictionary suitable for:

        evaluation_routes.py
        marks_engine.py
        feedback.py
        frontend JSON
        database storage
    """

    question = safe_string(
        question
    )

    expected_answer = safe_string(
        expected_answer
    )

    student_answer = safe_string(
        student_answer
    )

    rubric = safe_string(
        rubric
    )

    # ========================================================
    # EMPTY ANSWER
    # ========================================================

    if not student_answer:

        return _empty_answer_result(
            question,
            expected_answer,
            student_answer,
            rubric
        )

    # ========================================================
    # INDIVIDUAL AI SIGNALS
    # ========================================================

    semantic = _safe_similarity_call(
        semantic_similarity,
        expected_answer,
        student_answer
    )

    keyword = _safe_similarity_call(
        keyword_similarity,
        expected_answer,
        student_answer
    )

    concept = _safe_similarity_call(
        concept_coverage,
        expected_answer,
        student_answer
    )

    overlap = _safe_similarity_call(
        text_overlap,
        expected_answer,
        student_answer
    )

    # ========================================================
    # OVERALL SCORE
    # ========================================================

    overall = (

        SEMANTIC_WEIGHT *
        semantic

        +

        KEYWORD_WEIGHT *
        keyword

        +

        CONCEPT_WEIGHT *
        concept

        +

        OVERLAP_WEIGHT *
        overlap
    )

    overall = clamp(
        overall
    )

    overall_percentage = percentage(
        overall
    )

    # ========================================================
    # KEYWORD ANALYSIS
    # ========================================================

    matched = _safe_analysis_call(
        matched_keywords,
        expected_answer,
        student_answer
    )

    missing = _safe_analysis_call(
        missing_keywords,
        expected_answer,
        student_answer
    )

    extra = _safe_analysis_call(
        extra_keywords,
        expected_answer,
        student_answer
    )

    # ========================================================
    # CONFIDENCE
    # ========================================================

    confidence = calculate_confidence(
        semantic,
        keyword,
        concept
    )

    confidence_percentage = percentage(
        confidence
    )

    # ========================================================
    # QUALITY
    # ========================================================

    quality = classify_answer(
        overall_percentage
    )

    # ========================================================
    # STRENGTHS
    # ========================================================

    strengths = []

    if semantic >= 0.75:

        strengths.append(
            "Strong semantic understanding."
        )

    elif semantic >= 0.60:

        strengths.append(
            "The answer is reasonably aligned "
            "with the expected meaning."
        )

    if keyword >= 0.70:

        strengths.append(
            "Good coverage of important keywords."
        )

    elif keyword >= 0.50:

        strengths.append(
            "Several important keywords are present."
        )

    if concept >= 0.70:

        strengths.append(
            "Good coverage of expected concepts."
        )

    elif concept >= 0.50:

        strengths.append(
            "The answer covers some major concepts."
        )

    if overlap >= 0.60:

        strengths.append(
            "Good alignment with the expected answer."
        )

    if not strengths:

        strengths.append(
            "The answer contains some relevant content."
        )

    # Remove duplicate strengths
    strengths = list(
        dict.fromkeys(
            strengths
        )
    )

    # ========================================================
    # WEAKNESSES
    # ========================================================

    weaknesses = []

    if semantic < 0.50:

        weaknesses.append(
            "Limited semantic similarity with "
            "the expected answer."
        )

    if keyword < 0.50:

        weaknesses.append(
            "Several important keywords are missing."
        )

    if concept < 0.50:

        weaknesses.append(
            "Important concepts are missing or incomplete."
        )

    if overlap < 0.40:

        weaknesses.append(
            "The answer has limited textual alignment "
            "with the expected answer."
        )

    if missing:

        missing_text = ", ".join(
            safe_string(item)
            for item in missing[:8]
            if safe_string(item)
        )

        if missing_text:

            weaknesses.append(
                "Missing concepts/terms: "
                + missing_text
            )

    if not weaknesses:

        weaknesses.append(
            "No major weakness was detected."
        )

    # Remove duplicates
    weaknesses = list(
        dict.fromkeys(
            weaknesses
        )
    )

    # ========================================================
    # SUGGESTIONS
    # ========================================================

    suggestions = []

    if missing:

        missing_text = ", ".join(
            safe_string(item)
            for item in missing[:6]
            if safe_string(item)
        )

        if missing_text:

            suggestions.append(
                "Include key concepts such as: "
                + missing_text
            )

    if semantic < 0.70:

        suggestions.append(
            "Provide a clearer and more complete explanation."
        )

    if concept < 0.70:

        suggestions.append(
            "Cover the main conceptual points from "
            "the expected answer."
        )

    if keyword < 0.70:

        suggestions.append(
            "Use important technical terms relevant "
            "to the question."
        )

    if overlap < 0.50:

        suggestions.append(
            "Structure the answer more directly around "
            "the question."
        )

    if not suggestions:

        suggestions.append(
            "Maintain the current level of conceptual clarity."
        )

    suggestions = list(
        dict.fromkeys(
            suggestions
        )
    )

    # ========================================================
    # RUBRIC ANALYSIS
    # ========================================================

    rubric_analysis = evaluate_rubric(
        rubric,
        student_answer,
        expected_answer
    )

    # ========================================================
    # RUBRIC SUMMARY
    # ========================================================

    rubric_covered = 0
    rubric_partial = 0
    rubric_missing = 0

    for item in rubric_analysis:

        status = safe_string(
            item.get(
                "status",
                ""
            )
        ).lower()

        if status == "covered":
            rubric_covered += 1

        elif status == "partially covered":
            rubric_partial += 1

        elif status == "missing":
            rubric_missing += 1

    rubric_total = len(
        rubric_analysis
    )

    rubric_percentage = 0.0

    if rubric_total > 0:

        weighted_rubric = (

            rubric_covered

            +

            0.5 *
            rubric_partial
        )

        rubric_percentage = round(
            (
                weighted_rubric /
                rubric_total
            ) * 100,
            2
        )

    # ========================================================
    # STATISTICS
    # ========================================================

    student_statistics = _safe_statistics(
        student_answer
    )

    expected_statistics = _safe_statistics(
        expected_answer
    )

    # ========================================================
    # EXPLAINABLE AI
    # ========================================================

    signal_percentages = {

        "semantic":
            percentage(
                semantic
            ),

        "keyword":
            percentage(
                keyword
            ),

        "concept":
            percentage(
                concept
            ),

        "overlap":
            percentage(
                overlap
            )
    }

    # Find strongest signal
    strongest_signal = max(
        signal_percentages,
        key=signal_percentages.get
    )

    # Find weakest signal
    weakest_signal = min(
        signal_percentages,
        key=signal_percentages.get
    )

    explainable_reason = (
        f"Overall score is {overall_percentage}%. "
        f"Strongest signal: {strongest_signal} "
        f"({signal_percentages[strongest_signal]}%). "
        f"Weakest signal: {weakest_signal} "
        f"({signal_percentages[weakest_signal]}%)."
    )

    explainable_ai = {

        "decision":
            quality,

        "reason":
            explainable_reason,

        "confidence":
            confidence_percentage,

        "weights":
            {
                "semantic":
                    SEMANTIC_WEIGHT,

                "keyword":
                    KEYWORD_WEIGHT,

                "concept":
                    CONCEPT_WEIGHT,

                "overlap":
                    OVERLAP_WEIGHT
            },

        "signals":
            signal_percentages,

        "strongest_signal":
            strongest_signal,

        "weakest_signal":
            weakest_signal,

        "rubric_percentage":
            rubric_percentage
    }

    # ========================================================
    # FINAL RESULT
    # ========================================================

    return {

        "question":
            question,

        # ----------------------------------------------------
        # Scores
        # ----------------------------------------------------

        "semantic_score":
            percentage(
                semantic
            ),

        "keyword_score":
            percentage(
                keyword
            ),

        "concept_score":
            percentage(
                concept
            ),

        "overlap_score":
            percentage(
                overlap
            ),

        "overall_score":
            overall_percentage,

        "confidence_score":
            confidence_percentage,

        # ----------------------------------------------------
        # Classification
        # ----------------------------------------------------

        "quality":
            quality,

        # ----------------------------------------------------
        # Keyword analysis
        # ----------------------------------------------------

        "matched_keywords":
            matched,

        "missing_keywords":
            missing,

        "extra_keywords":
            extra,

        # ----------------------------------------------------
        # Explainability
        # ----------------------------------------------------

        "strengths":
            strengths,

        "weaknesses":
            weaknesses,

        "suggestions":
            suggestions,

        # ----------------------------------------------------
        # Rubric
        # ----------------------------------------------------

        "rubric":
            rubric,

        "rubric_analysis":
            rubric_analysis,

        "rubric_summary":
            {
                "total_criteria":
                    rubric_total,

                "covered":
                    rubric_covered,

                "partially_covered":
                    rubric_partial,

                "missing":
                    rubric_missing,

                "score":
                    rubric_percentage
            },

        # ----------------------------------------------------
        # Statistics
        # ----------------------------------------------------

        "student_statistics":
            student_statistics,

        "expected_statistics":
            expected_statistics,

        # ----------------------------------------------------
        # Explainable AI
        # ----------------------------------------------------

        "explainable_ai":
            explainable_ai
    }


# ============================================================
# SIMPLE SCORE HELPER
# ============================================================

def get_overall_score(evaluation):
    """
    Return overall score from an evaluation result.

    Always returns 0-100.
    """

    if not isinstance(
        evaluation,
        dict
    ):
        return 0.0

    return safe_percentage_value(
        evaluation.get(
            "overall_score",
            0
        )
    )


# ============================================================
# EVALUATION SUMMARY
# ============================================================

def summarize_evaluation(evaluation):
    """
    Generate a compact evaluation summary.

    Useful for:
        - dashboards
        - result cards
        - API consumers
        - frontend
    """

    if not isinstance(
        evaluation,
        dict
    ):
        return {

            "score":
                0.0,

            "quality":
                "Very Weak",

            "confidence":
                0.0,

            "strength":
                "No evaluation available.",

            "improvement":
                "Provide a complete answer."
        }

    score = safe_percentage_value(
        evaluation.get(
            "overall_score",
            0
        )
    )

    confidence = safe_percentage_value(
        evaluation.get(
            "confidence_score",
            0
        )
    )

    quality = safe_string(
        evaluation.get(
            "quality",
            classify_answer(score)
        )
    )

    strengths = safe_list(
        evaluation.get(
            "strengths",
            []
        ),
        limit=3
    )

    suggestions = safe_list(
        evaluation.get(
            "suggestions",
            []
        ),
        limit=3
    )

    return {

        "score":
            score,

        "quality":
            quality,

        "confidence":
            confidence,

        "strength":
            (
                strengths[0]
                if strengths
                else "No major strength detected."
            ),

        "improvement":
            (
                suggestions[0]
                if suggestions
                else "Maintain the current answer quality."
            )
    }


# ============================================================
# EXPORTS
# ============================================================

__all__ = [

    "clamp",

    "percentage",

    "safe_percentage_value",

    "classify_answer",

    "calculate_confidence",

    "parse_rubric",

    "evaluate_rubric",

    "evaluate_answer",

    "get_overall_score",

    "summarize_evaluation",
]
