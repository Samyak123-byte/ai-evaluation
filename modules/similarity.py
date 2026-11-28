
"""
Similarity and text-analysis utilities
for the AI-Driven Examination & On-Screen Marking system.

This module provides:
- TF-IDF semantic similarity
- Keyword similarity
- Concept coverage
- Matched / missing / extra keywords
- Token overlap
- Answer statistics
- Lightweight text normalization

Designed to work without external NLP downloads.
"""

import re
from collections import Counter

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


# ============================================================
# STOPWORDS
# ============================================================

STOPWORDS = {
    "the",
    "is",
    "a",
    "an",
    "of",
    "to",
    "and",
    "in",
    "on",
    "for",
    "with",
    "by",
    "this",
    "that",
    "are",
    "was",
    "were",
    "as",
    "it",
    "from",
    "at",
    "be",
    "or",
    "which",
    "into",
    "than",
    "their",
    "they",
    "these",
    "those",
    "can",
    "may",
    "will",
    "has",
    "have",
    "had",
    "using",
    "used",
    "use",
    "also",
    "been",
    "being",
    "do",
    "does",
    "did",
    "but",
    "if",
    "then",
    "so",
    "such",
    "through",
    "during",
    "between",
    "both",
    "each",
    "other",
    "some",
    "any",
    "all",
    "more",
    "most",
    "very",
    "often",
    "there",
    "here",
    "when",
    "where",
    "how",
    "what",
    "why",
    "who",
    "whose",
    "its",
    "our",
    "your",
    "my",
    "we",
    "you",
    "he",
    "she",
    "them",
    "us",
    "i",
}


# ============================================================
# BASIC HELPERS
# ============================================================

def clean_text(text):
    """
    Safely convert input into normalized text.

    Returns:
        str
    """

    if text is None:
        return ""

    try:
        return str(text).strip()
    except Exception:
        return ""


def normalize_word(word):
    """
    Normalize a single word.

    Lightweight normalization is intentionally used
    instead of heavy NLP libraries.
    """

    word = clean_text(word).lower()

    if not word:
        return ""

    # Remove non-alphanumeric characters.
    word = re.sub(r"[^a-z0-9]+", "", word)

    if len(word) <= 1:
        return ""

    return word


def tokenize(text):
    """
    Convert text into normalized meaningful tokens.

    Supports:
    - English words
    - numbers
    - mixed alphanumeric terms
    - punctuation removal
    - stopword removal

    Example:
        "Machine Learning is used for weather prediction."

    Returns:
        ["machine", "learning", "weather", "prediction"]
    """

    text = clean_text(text).lower()

    if not text:
        return []

    words = re.findall(
        r"[a-zA-Z0-9]+",
        text
    )

    result = []

    for word in words:

        normalized = normalize_word(word)

        if not normalized:
            continue

        if normalized in STOPWORDS:
            continue

        result.append(normalized)

    return result


def word_set(text):
    """
    Return unique meaningful words.
    """

    return set(
        tokenize(text)
    )


def _safe_score(value):
    """
    Normalize similarity score into 0.0 - 1.0.

    Supports values represented as:
        0.0 - 1.0
    or:
        0 - 100
    """

    try:
        score = float(value)
    except (TypeError, ValueError):
        return 0.0

    if score != score:  # NaN check
        return 0.0

    if score > 1.0:
        score = score / 100.0

    return max(
        0.0,
        min(
            1.0,
            score
        )
    )


# ============================================================
# N-GRAM HELPERS
# ============================================================

def _generate_ngrams(tokens, n=2):
    """
    Generate word n-grams.

    Example:
        ["machine", "learning", "model"]

    n=2 ->
        [
            "machine learning",
            "learning model"
        ]
    """

    if not tokens or n <= 0:
        return []

    if len(tokens) < n:
        return []

    return [
        " ".join(
            tokens[index:index + n]
        )
        for index in range(
            len(tokens) - n + 1
        )
    ]


def _concept_terms(text):
    """
    Extract lightweight concept terms.

    Concepts include:
    - meaningful single words
    - meaningful bigrams

    This improves concept detection compared
    with using only individual tokens.
    """

    tokens = tokenize(text)

    if not tokens:
        return set()

    concepts = set(tokens)

    bigrams = _generate_ngrams(
        tokens,
        n=2
    )

    concepts.update(
        bigrams
    )

    return concepts


# ============================================================
# KEYWORD SIMILARITY
# ============================================================

def keyword_similarity(
    expected,
    student
):
    """
    Measures important keyword coverage.

    The score represents how many meaningful
    expected keywords are present in the
    student's answer.

    Returns:
        float between 0.0 and 1.0
    """

    expected_words = word_set(
        expected
    )

    student_words = word_set(
        student
    )

    if not expected_words:
        return 0.0

    if not student_words:
        return 0.0

    common = (
        expected_words &
        student_words
    )

    score = (
        len(common) /
        len(expected_words)
    )

    return _safe_score(
        score
    )


# ============================================================
# SEMANTIC SIMILARITY
# ============================================================

def semantic_similarity(
    expected,
    student
):
    """
    Calculate TF-IDF cosine similarity.

    Uses:
        TF-IDF
        + unigram
        + bigram features
        + sublinear term frequency

    Returns:
        float between 0.0 and 1.0
    """

    expected = clean_text(
        expected
    )

    student = clean_text(
        student
    )

    if not expected or not student:
        return 0.0

    # Identical normalized answers should receive
    # maximum semantic similarity.
    if expected.lower() == student.lower():
        return 1.0

    try:

        vectorizer = TfidfVectorizer(
            lowercase=True,
            ngram_range=(1, 2),
            sublinear_tf=True,
            strip_accents="unicode"
        )

        matrix = vectorizer.fit_transform(
            [
                expected,
                student
            ]
        )

        if matrix.shape[1] == 0:
            return 0.0

        score = cosine_similarity(
            matrix[0:1],
            matrix[1:2]
        )[0][0]

        return _safe_score(
            score
        )

    except Exception:
        return 0.0


# ============================================================
# CONCEPT COVERAGE
# ============================================================

def concept_coverage(
    expected,
    student
):
    """
    Measures how many important concepts from
    the expected answer are covered by the
    student's answer.

    Concept detection uses:
        - meaningful words
        - meaningful two-word phrases

    Returns:
        float between 0.0 and 1.0
    """

    expected_tokens = tokenize(
        expected
    )

    student_tokens = tokenize(
        student
    )

    if not expected_tokens:
        return 0.0

    if not student_tokens:
        return 0.0

    expected_concepts = _concept_terms(
        expected
    )

    student_concepts = _concept_terms(
        student
    )

    if not expected_concepts:
        return 0.0

    matched = (
        expected_concepts &
        student_concepts
    )

    # Give individual keywords more importance
    # than accidental phrase matches.
    expected_words = set(
        expected_tokens
    )

    student_words = set(
        student_tokens
    )

    word_matches = (
        expected_words &
        student_words
    )

    word_score = (
        len(word_matches) /
        len(expected_words)
    ) if expected_words else 0.0

    phrase_expected = set(
        _generate_ngrams(
            expected_tokens,
            2
        )
    )

    phrase_student = set(
        _generate_ngrams(
            student_tokens,
            2
        )
    )

    phrase_matches = (
        phrase_expected &
        phrase_student
    )

    phrase_score = (
        len(phrase_matches) /
        len(phrase_expected)
    ) if phrase_expected else word_score

    # Weighted concept score.
    score = (
        0.75 * word_score +
        0.25 * phrase_score
    )

    # Keep score safely bounded.
    return _safe_score(
        score
    )


# ============================================================
# MATCHED KEYWORDS
# ============================================================

def matched_keywords(
    expected,
    student
):
    """
    Return keywords present in both answers.

    Returns:
        sorted list[str]
    """

    expected_words = word_set(
        expected
    )

    student_words = word_set(
        student
    )

    return sorted(
        expected_words &
        student_words
    )


# ============================================================
# MISSING KEYWORDS
# ============================================================

def missing_keywords(
    expected,
    student
):
    """
    Return important expected keywords
    missing from the student answer.

    Returns:
        sorted list[str]
    """

    expected_words = word_set(
        expected
    )

    student_words = word_set(
        student
    )

    return sorted(
        expected_words -
        student_words
    )


# ============================================================
# EXTRA KEYWORDS
# ============================================================

def extra_keywords(
    expected,
    student
):
    """
    Return meaningful keywords that appear in
    the student answer but not in the expected answer.

    These can help explain additional content.
    """

    expected_words = word_set(
        expected
    )

    student_words = word_set(
        student
    )

    return sorted(
        student_words -
        expected_words
    )


# ============================================================
# TEXT OVERLAP
# ============================================================

def text_overlap(
    expected,
    student
):
    """
    Calculate Jaccard token overlap.

    Formula:

        intersection / union

    Returns:
        float between 0.0 and 1.0
    """

    expected_words = word_set(
        expected
    )

    student_words = word_set(
        student
    )

    if not expected_words or not student_words:
        return 0.0

    intersection = (
        expected_words &
        student_words
    )

    union = (
        expected_words |
        student_words
    )

    if not union:
        return 0.0

    score = (
        len(intersection) /
        len(union)
    )

    return _safe_score(
        score
    )


# ============================================================
# DICE SIMILARITY
# ============================================================

def dice_similarity(
    expected,
    student
):
    """
    Calculate Sørensen-Dice similarity
    between meaningful token sets.

    This is useful as an additional lightweight
    text comparison metric.
    """

    expected_words = word_set(
        expected
    )

    student_words = word_set(
        student
    )

    if not expected_words or not student_words:
        return 0.0

    intersection = (
        expected_words &
        student_words
    )

    score = (
        2.0 * len(intersection)
    ) / (
        len(expected_words) +
        len(student_words)
    )

    return _safe_score(
        score
    )


# ============================================================
# ANSWER STATISTICS
# ============================================================

def answer_statistics(text):
    """
    Generate useful statistics for an answer.

    Returned fields are intentionally JSON-friendly
    because the result is sent directly through Flask.
    """

    text = clean_text(
        text
    )

    words = tokenize(
        text
    )

    raw_words = re.findall(
        r"[a-zA-Z0-9]+",
        text.lower()
    )

    sentences = [
        sentence.strip()
        for sentence in re.split(
            r"[.!?]+",
            text
        )
        if sentence.strip()
    ]

    paragraphs = [
        paragraph.strip()
        for paragraph in re.split(
            r"\n\s*\n",
            text
        )
        if paragraph.strip()
    ]

    unique_words = set(
        words
    )

    word_lengths = [
        len(word)
        for word in words
    ]

    long_words = [
        word
        for word in words
        if len(word) >= 8
    ]

    average_word_length = (
        sum(word_lengths) /
        len(word_lengths)
        if word_lengths
        else 0.0
    )

    unique_ratio = (
        len(unique_words) /
        len(words)
        if words
        else 0.0
    )

    frequency = Counter(
        words
    )

    repeated_words = sorted(
        [
            word
            for word, count in frequency.items()
            if count > 1
        ]
    )

    return {

        "characters":
            len(text),

        "characters_no_spaces":
            len(
                re.sub(
                    r"\s+",
                    "",
                    text
                )
            ),

        "words":
            len(words),

        "raw_words":
            len(raw_words),

        "sentences":
            len(sentences),

        "paragraphs":
            len(paragraphs),

        "unique_words":
            len(unique_words),

        "unique_ratio":
            round(
                unique_ratio,
                3
            ),

        "average_word_length":
            round(
                average_word_length,
                2
            ),

        "long_words":
            len(long_words),

        "question_marks":
            text.count("?"),

        "exclamation_marks":
            text.count("!"),

        "newline_count":
            text.count("\n"),

        "repeated_words":
            repeated_words[:20]
    }


# ============================================================
# COMPARISON SUMMARY
# ============================================================

def compare_answers(
    expected,
    student
):
    """
    Generate a complete lightweight comparison
    between expected and student answers.

    This function is useful for debugging,
    analytics and future dashboard integration.
    """

    matched = matched_keywords(
        expected,
        student
    )

    missing = missing_keywords(
        expected,
        student
    )

    extra = extra_keywords(
        expected,
        student
    )

    semantic = semantic_similarity(
        expected,
        student
    )

    keyword = keyword_similarity(
        expected,
        student
    )

    concept = concept_coverage(
        expected,
        student
    )

    overlap = text_overlap(
        expected,
        student
    )

    dice = dice_similarity(
        expected,
        student
    )

    return {

        "semantic_score":
            round(
                semantic * 100,
                2
            ),

        "keyword_score":
            round(
                keyword * 100,
                2
            ),

        "concept_score":
            round(
                concept * 100,
                2
            ),

        "overlap_score":
            round(
                overlap * 100,
                2
            ),

        "dice_score":
            round(
                dice * 100,
                2
            ),

        "matched_keywords":
            matched,

        "missing_keywords":
            missing,

        "extra_keywords":
            extra,

        "expected_statistics":
            answer_statistics(
                expected
            ),

        "student_statistics":
            answer_statistics(
                student
            )
    }


# ============================================================
# MODULE EXPORTS
# ============================================================

__all__ = [
    "STOPWORDS",
    "clean_text",
    "normalize_word",
    "tokenize",
    "word_set",
    "keyword_similarity",
    "semantic_similarity",
    "concept_coverage",
    "matched_keywords",
    "missing_keywords",
    "extra_keywords",
    "text_overlap",
    "dice_similarity",
    "answer_statistics",
    "compare_answers",
]

