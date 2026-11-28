
"""
Answer Parser for AI-Driven Examination & On-Screen Marking.

Purpose:
- Convert OCR text into question/answer pairs.
- Support multiple answer-sheet formats.
- Handle multiline answers.
- Clean common OCR formatting artifacts.
- Merge duplicate question markers safely.
- Provide structured output for the upload pipeline.
"""

import re


# ============================================================
# CONFIGURATION
# ============================================================

MAX_QUESTION_NUMBER = 999

# Common OCR substitutions for question labels.
OCR_QUESTION_PREFIXES = (
    "q",
    "question",
    "ques",
)


# ============================================================
# TEXT NORMALIZATION
# ============================================================

def normalize_text(text):
    """
    Normalize raw OCR text while preserving useful line breaks.
    """

    if text is None:
        return ""

    text = str(text)

    # Normalize different newline formats.
    text = text.replace(
        "\r\n",
        "\n"
    )

    text = text.replace(
        "\r",
        "\n"
    )

    # Replace tabs with spaces.
    text = text.replace(
        "\t",
        " "
    )

    # Remove null characters.
    text = text.replace(
        "\x00",
        ""
    )

    # Normalize non-breaking spaces.
    text = text.replace(
        "\u00a0",
        " "
    )

    # Remove trailing spaces from each line.
    lines = []

    for line in text.split("\n"):

        line = line.strip()

        lines.append(line)

    # Remove excessive blank lines.
    normalized = "\n".join(lines)

    normalized = re.sub(
        r"\n{3,}",
        "\n\n",
        normalized
    )

    return normalized.strip()


# ============================================================
# QUESTION MARKER DETECTION
# ============================================================

def _question_marker_pattern():
    """
    Return the main regex used to identify question markers.

    Supported examples:

        Q1: Answer
        Q1. Answer
        Q1) Answer
        Q1 - Answer

        Question 1: Answer
        Question 1. Answer
        Question 1) Answer

        Ques 1: Answer
        1: Answer
        1. Answer
        1) Answer
        1 - Answer
    """

    return re.compile(
        r"""
        ^\s*

        (?:
            # ----------------------------------------------
            # Question prefix
            # ----------------------------------------------

            (?:
                q
                |
                ques
                |
                question
            )

            \s*

        )?

        # ----------------------------------------------
        # Question number
        # ----------------------------------------------

        (\d{1,3})

        \s*

        # ----------------------------------------------
        # Separator
        # ----------------------------------------------

        (?:
            :
            |
            \.
            |
            \)
            |
            -
            |
            –
            |
            —
        )

        \s*

        # ----------------------------------------------
        # Optional answer content
        # ----------------------------------------------

        (.*)$

        """,
        re.IGNORECASE |
        re.VERBOSE
    )


# ============================================================
# QUESTION MARKER PARSER
# ============================================================

def parse_question_marker(line):
    """
    Detect whether a line begins a new question.

    Returns
    -------
    tuple | None

    Example:

        "Q1: Explain AI"

    becomes:

        (1, "Explain AI")

    """

    if not line:
        return None

    line = str(line).strip()

    if not line:
        return None

    pattern = _question_marker_pattern()

    match = pattern.match(
        line
    )

    if not match:
        return None

    try:

        question_number = int(
            match.group(1)
        )

    except (
        TypeError,
        ValueError
    ):

        return None

    if (
        question_number <= 0
        or question_number > MAX_QUESTION_NUMBER
    ):

        return None

    answer_start = (
        match.group(2)
        or ""
    ).strip()

    return (
        question_number,
        answer_start
    )


# ============================================================
# MAIN PARSER
# ============================================================

def parse_answers(text):
    """
    Parse OCR text into question-answer pairs.

    Supported formats:

        Q1: Answer
        Q2: Answer

        Q1. Answer
        Q2. Answer

        Q1) Answer
        Q2) Answer

        Question 1: Answer
        Question 2: Answer

        Question 1. Answer

        1. Answer
        2. Answer

        1) Answer
        2) Answer

        1: Answer
        2: Answer

        1 - Answer
        2 - Answer

    Multiline answers are supported.

    Returns
    -------
    list[dict]

    Example:

        [
            {
                "question_number": 1,
                "answer": "Artificial Intelligence is..."
            },
            {
                "question_number": 2,
                "answer": "Machine learning is..."
            }
        ]
    """

    text = normalize_text(
        text
    )

    if not text:
        return []

    lines = text.split(
        "\n"
    )

    parsed_answers = []

    current_question = None
    current_lines = []

    # ========================================================
    # PROCESS EACH LINE
    # ========================================================

    for line in lines:

        stripped_line = line.strip()

        # ----------------------------------------------------
        # Empty line
        # ----------------------------------------------------

        if not stripped_line:

            if current_question is not None:

                # Preserve paragraph separation.
                if (
                    current_lines
                    and current_lines[-1] != ""
                ):

                    current_lines.append("")

            continue

        # ----------------------------------------------------
        # Check for question marker
        # ----------------------------------------------------

        marker = parse_question_marker(
            stripped_line
        )

        if marker is not None:

            # Save previous question.
            if current_question is not None:

                _append_parsed_answer(
                    parsed_answers,
                    current_question,
                    current_lines
                )

            question_number, first_answer = marker

            current_question = (
                question_number
            )

            current_lines = []

            if first_answer:

                current_lines.append(
                    first_answer
                )

            continue

        # ----------------------------------------------------
        # Normal answer line
        # ----------------------------------------------------

        if current_question is not None:

            current_lines.append(
                stripped_line
            )

    # ========================================================
    # SAVE LAST ANSWER
    # ========================================================

    if current_question is not None:

        _append_parsed_answer(
            parsed_answers,
            current_question,
            current_lines
        )

    # ========================================================
    # CLEAN / MERGE DUPLICATES
    # ========================================================

    return _finalize_answers(
        parsed_answers
    )


# ============================================================
# APPEND PARSED ANSWER
# ============================================================

def _append_parsed_answer(
    answers,
    question_number,
    lines
):
    """
    Convert collected answer lines into one answer object.
    """

    if not lines:
        return

    answer = "\n".join(
        lines
    )

    answer = clean_answer(
        answer
    )

    if not answer:
        return

    answers.append({
        "question_number": int(
            question_number
        ),
        "answer": answer
    })


# ============================================================
# FINALIZE ANSWERS
# ============================================================

def _finalize_answers(
    answers
):
    """
    Remove invalid entries and merge duplicate question
    numbers instead of silently losing content.
    """

    if not answers:
        return []

    merged = {}

    order = []

    for item in answers:

        if not isinstance(
            item,
            dict
        ):
            continue

        try:

            number = int(
                item.get(
                    "question_number"
                )
            )

        except (
            TypeError,
            ValueError
        ):

            continue

        answer = clean_answer(
            item.get(
                "answer",
                ""
            )
        )

        if not answer:
            continue

        # ----------------------------------------------------
        # First occurrence
        # ----------------------------------------------------

        if number not in merged:

            merged[number] = answer

            order.append(
                number
            )

            continue

        # ----------------------------------------------------
        # Duplicate occurrence
        # ----------------------------------------------------

        existing = merged[number]

        # Avoid exact duplicate OCR content.
        if normalize_for_comparison(
            existing
        ) == normalize_for_comparison(
            answer
        ):

            continue

        merged[number] = (
            existing
            + "\n"
            + answer
        )

    # ========================================================
    # RETURN IN QUESTION ORDER
    # ========================================================

    result = []

    for number in order:

        result.append({
            "question_number": number,
            "answer": merged[number]
        })

    return result


# ============================================================
# ANSWER CLEANING
# ============================================================

def clean_answer(answer):
    """
    Clean common OCR formatting artifacts.

    Keeps meaningful line breaks and paragraph structure.
    """

    if answer is None:
        return ""

    answer = str(
        answer
    )

    # --------------------------------------------------------
    # Normalize newlines
    # --------------------------------------------------------

    answer = answer.replace(
        "\r\n",
        "\n"
    )

    answer = answer.replace(
        "\r",
        "\n"
    )

    # --------------------------------------------------------
    # Remove null characters
    # --------------------------------------------------------

    answer = answer.replace(
        "\x00",
        ""
    )

    # --------------------------------------------------------
    # Replace tabs
    # --------------------------------------------------------

    answer = answer.replace(
        "\t",
        " "
    )

    # --------------------------------------------------------
    # Normalize non-breaking spaces
    # --------------------------------------------------------

    answer = answer.replace(
        "\u00a0",
        " "
    )

    # --------------------------------------------------------
    # Remove excessive spaces
    # --------------------------------------------------------

    answer = re.sub(
        r"[ ]{2,}",
        " ",
        answer
    )

    # --------------------------------------------------------
    # Remove spaces around newlines
    # --------------------------------------------------------

    answer = re.sub(
        r"[ ]*\n[ ]*",
        "\n",
        answer
    )

    # --------------------------------------------------------
    # Limit excessive blank lines
    # --------------------------------------------------------

    answer = re.sub(
        r"\n{3,}",
        "\n\n",
        answer
    )

    # --------------------------------------------------------
    # Remove accidental spaces before punctuation
    # --------------------------------------------------------

    answer = re.sub(
        r"\s+([,.;:!?])",
        r"\1",
        answer
    )

    # --------------------------------------------------------
    # Normalize common OCR bullet characters
    # --------------------------------------------------------

    answer = answer.replace(
        "•",
        "- "
    )

    answer = answer.replace(
        "▪",
        "- "
    )

    answer = answer.replace(
        "◦",
        "- "
    )

    return answer.strip()


# ============================================================
# COMPARISON NORMALIZATION
# ============================================================

def normalize_for_comparison(text):
    """
    Create a normalized representation for duplicate detection.
    """

    if text is None:
        return ""

    text = str(text).lower()

    # Keep only alphanumeric characters.
    text = re.sub(
        r"[^a-z0-9]+",
        " ",
        text
    )

    # Normalize spaces.
    text = re.sub(
        r"\s+",
        " ",
        text
    )

    return text.strip()


# ============================================================
# ANSWER STATISTICS
# ============================================================

def get_answer_statistics(
    answers
):
    """
    Return basic statistics for parsed answers.

    Useful for dashboard and upload response.
    """

    if not isinstance(
        answers,
        list
    ):

        return {
            "question_count": 0,
            "total_words": 0,
            "total_characters": 0,
            "average_words_per_answer": 0
        }

    total_words = 0
    total_characters = 0

    valid_answers = 0

    for item in answers:

        if not isinstance(
            item,
            dict
        ):
            continue

        answer = str(
            item.get(
                "answer",
                ""
            )
        ).strip()

        if not answer:
            continue

        valid_answers += 1

        total_characters += len(
            answer
        )

        total_words += len(
            re.findall(
                r"\b[\w'-]+\b",
                answer
            )
        )

    average_words = (
        total_words / valid_answers
        if valid_answers
        else 0
    )

    return {
        "question_count": len(
            answers
        ),
        "valid_answer_count": valid_answers,
        "total_words": total_words,
        "total_characters": total_characters,
        "average_words_per_answer": round(
            average_words,
            2
        )
    }


# ============================================================
# FALLBACK PARSER
# ============================================================

def parse_unstructured_answers(
    text
):
    """
    Fallback parser for OCR text where no question markers
    were detected.

    Each non-empty line becomes a separate answer.

    Example:

        "Artificial intelligence..."
        "Machine learning..."
        "Neural networks..."

    becomes:

        Q1 -> first line
        Q2 -> second line
        Q3 -> third line

    This should only be used when structured parsing
    returns no results.
    """

    text = normalize_text(
        text
    )

    if not text:
        return []

    lines = []

    for line in text.split(
        "\n"
    ):

        line = clean_answer(
            line
        )

        if line:

            lines.append(
                line
            )

    result = []

    for index, answer in enumerate(
        lines,
        start=1
    ):

        result.append({
            "question_number": index,
            "answer": answer
        })

    return result


# ============================================================
# SMART PARSER
# ============================================================

def smart_parse_answers(
    text,
    use_fallback=True
):
    """
    Parse OCR text using the structured parser first.

    If no question markers are detected and fallback is
    enabled, parse non-empty lines as sequential answers.

    Returns
    -------
    dict

    Example:

        {
            "answers": [...],
            "question_count": 5,
            "parser_mode": "structured"
        }
    """

    structured_answers = parse_answers(
        text
    )

    if structured_answers:

        return {
            "answers": structured_answers,
            "question_count": len(
                structured_answers
            ),
            "parser_mode": "structured",
            "statistics": get_answer_statistics(
                structured_answers
            )
        }

    if use_fallback:

        fallback_answers = (
            parse_unstructured_answers(
                text
            )
        )

        return {
            "answers": fallback_answers,
            "question_count": len(
                fallback_answers
            ),
            "parser_mode": (
                "fallback"
                if fallback_answers
                else "none"
            ),
            "statistics": get_answer_statistics(
                fallback_answers
            )
        }

    return {
        "answers": [],
        "question_count": 0,
        "parser_mode": "none",
        "statistics": get_answer_statistics(
            []
        )
    }


# ============================================================
# QUESTION NUMBERS
# ============================================================

def get_question_numbers(
    answers
):
    """
    Return question numbers from parsed answers.
    """

    if not isinstance(
        answers,
        list
    ):

        return []

    numbers = []

    for item in answers:

        if not isinstance(
            item,
            dict
        ):
            continue

        try:

            number = int(
                item.get(
                    "question_number"
                )
            )

        except (
            TypeError,
            ValueError
        ):

            continue

        if number not in numbers:

            numbers.append(
                number
            )

    return numbers


# ============================================================
# MISSING QUESTION DETECTION
# ============================================================

def find_missing_questions(
    answers,
    expected_question_count
):
    """
    Detect missing question numbers.

    Example:

        Parsed: 1, 2, 4, 5
        Expected: 5

        Returns: [3]
    """

    try:

        expected_count = int(
            expected_question_count
        )

    except (
        TypeError,
        ValueError
    ):

        return []

    if expected_count <= 0:

        return []

    existing_numbers = set(
        get_question_numbers(
            answers
        )
    )

    return [
        number
        for number in range(
            1,
            expected_count + 1
        )
        if number not in existing_numbers
    ]


# ============================================================
# EXPORTS
# ============================================================

__all__ = [
    "parse_answers",
    "smart_parse_answers",
    "parse_unstructured_answers",
    "parse_question_marker",
    "clean_answer",
    "normalize_text",
    "get_answer_statistics",
    "get_question_numbers",
    "find_missing_questions"
]
