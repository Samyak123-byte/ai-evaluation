"""
DATABASE MODULE
AI-DRIVEN EXAMINATION & ON-SCREEN MARKING TRANSFORMATION

Provides:
- SQLite database connection
- Automatic database initialization
- Safe migrations
- Students CRUD
- Exams CRUD
- Questions CRUD
- Evaluations CRUD
- Submissions CRUD
- Student results
- Dashboard statistics
- Management statistics
- Database health

IMPORTANT UPDATE:
Evaluations now directly store:
- question_text
- expected_answer
- rubric

This allows direct AI evaluations to work even when
question_id is NULL.
"""

import sqlite3
from pathlib import Path
from datetime import datetime
from contextlib import contextmanager


# ============================================================
# DATABASE CONFIGURATION
# ============================================================

BASE_DIR = Path(__file__).resolve().parent.parent

DATABASE_DIR = BASE_DIR / "database"
DATABASE_DIR.mkdir(parents=True, exist_ok=True)

DATABASE_PATH = DATABASE_DIR / "osm.db"


# ============================================================
# CONNECTION
# ============================================================

def get_db():
    """
    Create and return a SQLite database connection.
    """

    conn = sqlite3.connect(
        str(DATABASE_PATH),
        timeout=30,
        check_same_thread=False
    )

    conn.row_factory = sqlite3.Row

    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA journal_mode = WAL")
    conn.execute("PRAGMA busy_timeout = 30000")

    return conn


def close_db():
    """
    Compatibility helper.

    Connections are explicitly closed by functions
    in this module.
    """

    return None


@contextmanager
def connection_context():
    """
    Safe database connection context manager.
    """

    conn = get_db()

    try:
        yield conn
        conn.commit()

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()


# ============================================================
# DATABASE HELPERS
# ============================================================

def table_exists(conn, table_name):
    """
    Check whether a table exists.
    """

    cursor = conn.execute(
        """
        SELECT name
        FROM sqlite_master
        WHERE type = 'table'
        AND name = ?
        """,
        (table_name,)
    )

    return cursor.fetchone() is not None


def get_table_columns(conn, table_name):
    """
    Return all columns of a table.
    """

    if not table_exists(conn, table_name):
        return []

    cursor = conn.execute(
        f'PRAGMA table_info("{table_name}")'
    )

    return [
        row["name"]
        for row in cursor.fetchall()
    ]


def column_exists(conn, table_name, column_name):
    """
    Check whether a column exists.
    """

    return column_name in get_table_columns(
        conn,
        table_name
    )


def _add_column_if_missing(
    conn,
    table_name,
    column_name,
    column_definition,
    fill_value=None
):
    """
    Safely add a missing SQLite column.

    Existing data is preserved.
    """

    if column_exists(
        conn,
        table_name,
        column_name
    ):
        return

    definition_upper = column_definition.upper()

    # SQLite does not allow non-constant defaults
    # in ALTER TABLE ADD COLUMN.
    if "CURRENT_TIMESTAMP" in definition_upper:
        column_definition = column_definition.replace(
            "DEFAULT CURRENT_TIMESTAMP",
            ""
        )

    if "CURRENT_DATE" in definition_upper:
        column_definition = column_definition.replace(
            "DEFAULT CURRENT_DATE",
            ""
        )

    if "CURRENT_TIME" in definition_upper:
        column_definition = column_definition.replace(
            "DEFAULT CURRENT_TIME",
            ""
        )

    sql = (
        f'ALTER TABLE "{table_name}" '
        f'ADD COLUMN "{column_name}" '
        f'{column_definition}'
    )

    conn.execute(sql)

    if fill_value is not None:
        conn.execute(
            f"""
            UPDATE "{table_name}"
            SET "{column_name}" = ?
            WHERE "{column_name}" IS NULL
            """,
            (fill_value,)
        )


def now_string():
    """
    Return current timestamp.
    """

    return datetime.now().strftime(
        "%Y-%m-%d %H:%M:%S"
    )


def safe_float(value, default=0.0):
    """
    Safely convert a value to float.
    """

    try:
        return float(value)

    except (TypeError, ValueError):
        return default


def safe_int(value, default=0):
    """
    Safely convert a value to integer.
    """

    try:
        return int(value)

    except (TypeError, ValueError):
        return default


def clean_text(value):
    """
    Safely convert a value to trimmed text.
    """

    if value is None:
        return ""

    return str(value).strip()


# ============================================================
# CREATE TABLES
# ============================================================

def create_tables(conn):
    """
    Create all application tables.
    """

    # --------------------------------------------------------
    # Students
    # --------------------------------------------------------

    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS students (

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            student_id TEXT NOT NULL UNIQUE,

            name TEXT NOT NULL,

            email TEXT DEFAULT '',

            course TEXT DEFAULT '',

            semester TEXT DEFAULT '',

            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
        """
    )

    # --------------------------------------------------------
    # Exams
    # --------------------------------------------------------

    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS exams (

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            exam_code TEXT NOT NULL UNIQUE,

            title TEXT NOT NULL,

            subject TEXT DEFAULT '',

            duration INTEGER DEFAULT 0,

            total_marks REAL DEFAULT 0,

            status TEXT DEFAULT 'Draft',

            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
        """
    )

    # --------------------------------------------------------
    # Questions
    # --------------------------------------------------------

    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS questions (

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            exam_id INTEGER,

            question_number INTEGER DEFAULT 0,

            question TEXT DEFAULT '',

            question_text TEXT DEFAULT '',

            expected_answer TEXT DEFAULT '',

            max_marks REAL DEFAULT 0,

            rubric TEXT DEFAULT '',

            created_at TEXT DEFAULT CURRENT_TIMESTAMP,

            FOREIGN KEY (exam_id)
            REFERENCES exams(id)
            ON DELETE CASCADE
        )
        """
    )

    # --------------------------------------------------------
    # Submissions
    # --------------------------------------------------------

    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS submissions (

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            student_id TEXT DEFAULT '',

            exam_id INTEGER,

            file_name TEXT DEFAULT '',

            file_path TEXT DEFAULT '',

            status TEXT DEFAULT 'Uploaded',

            ocr_text TEXT DEFAULT '',

            created_at TEXT DEFAULT CURRENT_TIMESTAMP,

            FOREIGN KEY (exam_id)
            REFERENCES exams(id)
            ON DELETE SET NULL
        )
        """
    )

    # --------------------------------------------------------
    # Evaluations
    # --------------------------------------------------------
    #
    # IMPORTANT:
    # question_text and expected_answer are stored directly.
    # This makes direct AI evaluation independent of question_id.
    # --------------------------------------------------------

    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS evaluations (

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            student_id TEXT DEFAULT '',

            exam_id INTEGER,

            question_id INTEGER,

            question_text TEXT DEFAULT '',

            expected_answer TEXT DEFAULT '',

            rubric TEXT DEFAULT '',

            student_answer TEXT DEFAULT '',

            semantic_score REAL DEFAULT 0,

            keyword_score REAL DEFAULT 0,

            concept_score REAL DEFAULT 0,

            overall_score REAL DEFAULT 0,

            marks REAL DEFAULT 0,

            max_marks REAL DEFAULT 0,

            feedback TEXT DEFAULT '',

            anomaly TEXT DEFAULT '',

            created_at TEXT DEFAULT CURRENT_TIMESTAMP,

            FOREIGN KEY (exam_id)
            REFERENCES exams(id)
            ON DELETE SET NULL,

            FOREIGN KEY (question_id)
            REFERENCES questions(id)
            ON DELETE SET NULL
        )
        """
    )


# ============================================================
# DATABASE MIGRATION
# ============================================================

def migrate_database(conn):
    """
    Upgrade an existing database without destroying data.
    """

    timestamp = now_string()

    # ========================================================
    # STUDENTS
    # ========================================================

    if table_exists(conn, "students"):

        _add_column_if_missing(
            conn,
            "students",
            "student_id",
            "TEXT DEFAULT ''"
        )

        _add_column_if_missing(
            conn,
            "students",
            "name",
            "TEXT DEFAULT ''"
        )

        _add_column_if_missing(
            conn,
            "students",
            "email",
            "TEXT DEFAULT ''"
        )

        _add_column_if_missing(
            conn,
            "students",
            "course",
            "TEXT DEFAULT ''"
        )

        _add_column_if_missing(
            conn,
            "students",
            "semester",
            "TEXT DEFAULT ''"
        )

        _add_column_if_missing(
            conn,
            "students",
            "created_at",
            "TEXT",
            timestamp
        )

    # ========================================================
    # EXAMS
    # ========================================================

    if table_exists(conn, "exams"):

        _add_column_if_missing(
            conn,
            "exams",
            "exam_code",
            "TEXT DEFAULT ''"
        )

        _add_column_if_missing(
            conn,
            "exams",
            "title",
            "TEXT DEFAULT ''"
        )

        _add_column_if_missing(
            conn,
            "exams",
            "subject",
            "TEXT DEFAULT ''"
        )

        _add_column_if_missing(
            conn,
            "exams",
            "duration",
            "INTEGER DEFAULT 0",
            0
        )

        _add_column_if_missing(
            conn,
            "exams",
            "total_marks",
            "REAL DEFAULT 0",
            0
        )

        _add_column_if_missing(
            conn,
            "exams",
            "status",
            "TEXT DEFAULT 'Draft'",
            "Draft"
        )

        _add_column_if_missing(
            conn,
            "exams",
            "created_at",
            "TEXT",
            timestamp
        )

    # ========================================================
    # QUESTIONS
    # ========================================================

    if table_exists(conn, "questions"):

        _add_column_if_missing(
            conn,
            "questions",
            "exam_id",
            "INTEGER"
        )

        _add_column_if_missing(
            conn,
            "questions",
            "question_number",
            "INTEGER DEFAULT 0",
            0
        )

        _add_column_if_missing(
            conn,
            "questions",
            "question",
            "TEXT DEFAULT ''",
            ""
        )

        _add_column_if_missing(
            conn,
            "questions",
            "question_text",
            "TEXT DEFAULT ''",
            ""
        )

        _add_column_if_missing(
            conn,
            "questions",
            "expected_answer",
            "TEXT DEFAULT ''",
            ""
        )

        _add_column_if_missing(
            conn,
            "questions",
            "max_marks",
            "REAL DEFAULT 0",
            0
        )

        _add_column_if_missing(
            conn,
            "questions",
            "rubric",
            "TEXT DEFAULT ''",
            ""
        )

        _add_column_if_missing(
            conn,
            "questions",
            "created_at",
            "TEXT",
            timestamp
        )

    # ========================================================
    # SUBMISSIONS
    # ========================================================

    if table_exists(conn, "submissions"):

        _add_column_if_missing(
            conn,
            "submissions",
            "student_id",
            "TEXT DEFAULT ''",
            ""
        )

        _add_column_if_missing(
            conn,
            "submissions",
            "exam_id",
            "INTEGER"
        )

        _add_column_if_missing(
            conn,
            "submissions",
            "file_name",
            "TEXT DEFAULT ''",
            ""
        )

        _add_column_if_missing(
            conn,
            "submissions",
            "file_path",
            "TEXT DEFAULT ''",
            ""
        )

        _add_column_if_missing(
            conn,
            "submissions",
            "status",
            "TEXT DEFAULT 'Uploaded'",
            "Uploaded"
        )

        _add_column_if_missing(
            conn,
            "submissions",
            "ocr_text",
            "TEXT DEFAULT ''",
            ""
        )

        _add_column_if_missing(
            conn,
            "submissions",
            "created_at",
            "TEXT",
            timestamp
        )

    # ========================================================
    # EVALUATIONS
    # ========================================================

    if table_exists(conn, "evaluations"):

        _add_column_if_missing(
            conn,
            "evaluations",
            "student_id",
            "TEXT DEFAULT ''",
            ""
        )

        _add_column_if_missing(
            conn,
            "evaluations",
            "exam_id",
            "INTEGER"
        )

        _add_column_if_missing(
            conn,
            "evaluations",
            "question_id",
            "INTEGER"
        )

        # ----------------------------------------------------
        # NEW DIRECT QUESTION STORAGE
        # ----------------------------------------------------

        _add_column_if_missing(
            conn,
            "evaluations",
            "question_text",
            "TEXT DEFAULT ''",
            ""
        )

        _add_column_if_missing(
            conn,
            "evaluations",
            "expected_answer",
            "TEXT DEFAULT ''",
            ""
        )

        _add_column_if_missing(
            conn,
            "evaluations",
            "rubric",
            "TEXT DEFAULT ''",
            ""
        )

        _add_column_if_missing(
            conn,
            "evaluations",
            "student_answer",
            "TEXT DEFAULT ''",
            ""
        )

        _add_column_if_missing(
            conn,
            "evaluations",
            "semantic_score",
            "REAL DEFAULT 0",
            0
        )

        _add_column_if_missing(
            conn,
            "evaluations",
            "keyword_score",
            "REAL DEFAULT 0",
            0
        )

        _add_column_if_missing(
            conn,
            "evaluations",
            "concept_score",
            "REAL DEFAULT 0",
            0
        )

        _add_column_if_missing(
            conn,
            "evaluations",
            "overall_score",
            "REAL DEFAULT 0",
            0
        )

        _add_column_if_missing(
            conn,
            "evaluations",
            "marks",
            "REAL DEFAULT 0",
            0
        )

        _add_column_if_missing(
            conn,
            "evaluations",
            "max_marks",
            "REAL DEFAULT 0",
            0
        )

        _add_column_if_missing(
            conn,
            "evaluations",
            "feedback",
            "TEXT DEFAULT ''",
            ""
        )

        _add_column_if_missing(
            conn,
            "evaluations",
            "anomaly",
            "TEXT DEFAULT ''",
            ""
        )

        _add_column_if_missing(
            conn,
            "evaluations",
            "created_at",
            "TEXT",
            timestamp
        )

    # ========================================================
    # QUESTIONS DATA CLEANUP
    # ========================================================

    if table_exists(conn, "questions"):

        # question -> question_text
        conn.execute(
            """
            UPDATE questions
            SET question_text = question
            WHERE
                (
                    question_text IS NULL
                    OR question_text = ''
                )
                AND question IS NOT NULL
                AND question != ''
            """
        )

        # question_text -> question
        conn.execute(
            """
            UPDATE questions
            SET question = question_text
            WHERE
                (
                    question IS NULL
                    OR question = ''
                )
                AND question_text IS NOT NULL
                AND question_text != ''
            """
        )

    # ========================================================
    # EVALUATION DATA BACKFILL
    # ========================================================
    #
    # If old evaluations have question_id, copy question
    # information from questions table into the new direct
    # evaluation columns.
    #
    # This improves compatibility with existing records.
    # ========================================================

    if (
        table_exists(conn, "evaluations")
        and table_exists(conn, "questions")
    ):

        conn.execute(
            """
            UPDATE evaluations
            SET
                question_text = COALESCE(
                    NULLIF(question_text, ''),
                    (
                        SELECT
                            COALESCE(
                                NULLIF(q.question_text, ''),
                                NULLIF(q.question, ''),
                                ''
                            )
                        FROM questions q
                        WHERE q.id = evaluations.question_id
                    ),
                    ''
                ),

                expected_answer = COALESCE(
                    NULLIF(expected_answer, ''),
                    (
                        SELECT
                            COALESCE(
                                q.expected_answer,
                                ''
                            )
                        FROM questions q
                        WHERE q.id = evaluations.question_id
                    ),
                    ''
                ),

                rubric = COALESCE(
                    NULLIF(rubric, ''),
                    (
                        SELECT
                            COALESCE(
                                q.rubric,
                                ''
                            )
                        FROM questions q
                        WHERE q.id = evaluations.question_id
                    ),
                    ''
                )
            WHERE
                question_id IS NOT NULL
            """
        )

    # ========================================================
    # TIMESTAMP NORMALIZATION
    # ========================================================

    tables = [
        "students",
        "exams",
        "questions",
        "submissions",
        "evaluations"
    ]

    for table in tables:

        if (
            table_exists(conn, table)
            and column_exists(conn, table, "created_at")
        ):

            conn.execute(
                f"""
                UPDATE "{table}"
                SET created_at = ?
                WHERE
                    created_at IS NULL
                    OR created_at = ''
                """,
                (timestamp,)
            )


# ============================================================
# INDEXES
# ============================================================

def create_indexes(conn):
    """
    Create indexes for faster queries.
    """

    statements = [

        """
        CREATE INDEX IF NOT EXISTS
        idx_students_student_id
        ON students(student_id)
        """,

        """
        CREATE INDEX IF NOT EXISTS
        idx_exams_exam_code
        ON exams(exam_code)
        """,

        """
        CREATE INDEX IF NOT EXISTS
        idx_questions_exam_id
        ON questions(exam_id)
        """,

        """
        CREATE INDEX IF NOT EXISTS
        idx_submissions_student_id
        ON submissions(student_id)
        """,

        """
        CREATE INDEX IF NOT EXISTS
        idx_submissions_exam_id
        ON submissions(exam_id)
        """,

        """
        CREATE INDEX IF NOT EXISTS
        idx_evaluations_student_id
        ON evaluations(student_id)
        """,

        """
        CREATE INDEX IF NOT EXISTS
        idx_evaluations_exam_id
        ON evaluations(exam_id)
        """,

        """
        CREATE INDEX IF NOT EXISTS
        idx_evaluations_question_id
        ON evaluations(question_id)
        """,

        """
        CREATE INDEX IF NOT EXISTS
        idx_evaluations_created_at
        ON evaluations(created_at)
        """
    ]

    for statement in statements:

        try:
            conn.execute(statement)

        except sqlite3.OperationalError:
            pass


# ============================================================
# INITIALIZE DATABASE
# ============================================================

def init_db():
    """
    Initialize and migrate database.
    """

    conn = get_db()

    try:

        create_tables(conn)

        migrate_database(conn)

        create_indexes(conn)

        conn.commit()

    except Exception:

        conn.rollback()

        raise

    finally:

        conn.close()


# ============================================================
# STUDENT CRUD
# ============================================================

def create_student(
    student_id,
    name,
    email="",
    course="",
    semester=""
):
    """
    Create a new student.
    """

    conn = get_db()

    try:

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
                clean_text(student_id),
                clean_text(name),
                clean_text(email),
                clean_text(course),
                clean_text(semester)
            )
        )

        conn.commit()

        return cursor.lastrowid

    finally:

        conn.close()


def add_student(
    student_id,
    name,
    email="",
    course="",
    semester=""
):
    """
    Compatibility alias.
    """

    return create_student(
        student_id,
        name,
        email,
        course,
        semester
    )


def get_students():
    """
    Get all students.
    """

    conn = get_db()

    try:

        cursor = conn.execute(
            """
            SELECT *
            FROM students
            ORDER BY id DESC
            """
        )

        return cursor.fetchall()

    finally:

        conn.close()


def get_student(student_id):
    """
    Get one student by student_id.
    """

    conn = get_db()

    try:

        cursor = conn.execute(
            """
            SELECT *
            FROM students
            WHERE student_id = ?
            LIMIT 1
            """,
            (clean_text(student_id),)
        )

        return cursor.fetchone()

    finally:

        conn.close()


def update_student(
    student_db_id,
    student_id=None,
    name=None,
    email=None,
    course=None,
    semester=None
):
    """
    Update student information.
    """

    conn = get_db()

    try:

        fields = []
        values = []

        if student_id is not None:
            fields.append("student_id = ?")
            values.append(clean_text(student_id))

        if name is not None:
            fields.append("name = ?")
            values.append(clean_text(name))

        if email is not None:
            fields.append("email = ?")
            values.append(clean_text(email))

        if course is not None:
            fields.append("course = ?")
            values.append(clean_text(course))

        if semester is not None:
            fields.append("semester = ?")
            values.append(clean_text(semester))

        if not fields:
            return False

        values.append(student_db_id)

        query = (
            "UPDATE students SET "
            + ", ".join(fields)
            + " WHERE id = ?"
        )

        cursor = conn.execute(
            query,
            tuple(values)
        )

        conn.commit()

        return cursor.rowcount > 0

    finally:

        conn.close()


def delete_student(student_db_id):
    """
    Delete a student.
    """

    conn = get_db()

    try:

        cursor = conn.execute(
            """
            DELETE FROM students
            WHERE id = ?
            """,
            (student_db_id,)
        )

        conn.commit()

        return cursor.rowcount > 0

    finally:

        conn.close()


def search_students(query=""):
    """
    Search students.
    """

    conn = get_db()

    try:

        search = f"%{clean_text(query)}%"

        cursor = conn.execute(
            """
            SELECT *
            FROM students
            WHERE
                student_id LIKE ?
                OR name LIKE ?
                OR email LIKE ?
                OR course LIKE ?
            ORDER BY id DESC
            """,
            (
                search,
                search,
                search,
                search
            )
        )

        return cursor.fetchall()

    finally:

        conn.close()


# ============================================================
# EXAM CRUD
# ============================================================

def create_exam(
    exam_code,
    title,
    subject="",
    duration=0,
    total_marks=0,
    status="Draft"
):
    """
    Create an exam.
    """

    conn = get_db()

    try:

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
                clean_text(exam_code),
                clean_text(title),
                clean_text(subject),
                safe_int(duration),
                safe_float(total_marks),
                clean_text(status) or "Draft"
            )
        )

        conn.commit()

        return cursor.lastrowid

    finally:

        conn.close()


def get_exams():
    """
    Get all exams.
    """

    conn = get_db()

    try:

        cursor = conn.execute(
            """
            SELECT *
            FROM exams
            ORDER BY id DESC
            """
        )

        return cursor.fetchall()

    finally:

        conn.close()


def get_exam(exam_id):
    """
    Get one exam.
    """

    conn = get_db()

    try:

        cursor = conn.execute(
            """
            SELECT *
            FROM exams
            WHERE id = ?
            LIMIT 1
            """,
            (exam_id,)
        )

        return cursor.fetchone()

    finally:

        conn.close()


def search_exams(query=""):
    """
    Search exams.
    """

    conn = get_db()

    try:

        search = f"%{clean_text(query)}%"

        cursor = conn.execute(
            """
            SELECT *
            FROM exams
            WHERE
                exam_code LIKE ?
                OR title LIKE ?
                OR subject LIKE ?
            ORDER BY id DESC
            """,
            (
                search,
                search,
                search
            )
        )

        return cursor.fetchall()

    finally:

        conn.close()


def delete_exam(exam_id):
    """
    Delete an exam.
    """

    conn = get_db()

    try:

        cursor = conn.execute(
            """
            DELETE FROM exams
            WHERE id = ?
            """,
            (exam_id,)
        )

        conn.commit()

        return cursor.rowcount > 0

    finally:

        conn.close()


# ============================================================
# QUESTION CRUD
# ============================================================

def add_question(
    exam_id,
    question_number,
    question,
    expected_answer="",
    max_marks=0,
    rubric=""
):
    """
    Add a question to an exam.
    """

    conn = get_db()

    try:

        question_text = clean_text(question)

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
                safe_int(question_number),
                question_text,
                question_text,
                clean_text(expected_answer),
                safe_float(max_marks),
                clean_text(rubric)
            )
        )

        conn.commit()

        return cursor.lastrowid

    finally:

        conn.close()


def get_questions(exam_id=None):
    """
    Get questions.

    If exam_id is supplied, return questions
    belonging to that exam.
    """

    conn = get_db()

    try:

        if exam_id is None:

            cursor = conn.execute(
                """
                SELECT *
                FROM questions
                ORDER BY exam_id, question_number, id
                """
            )

        else:

            cursor = conn.execute(
                """
                SELECT *
                FROM questions
                WHERE exam_id = ?
                ORDER BY question_number, id
                """,
                (exam_id,)
            )

        return cursor.fetchall()

    finally:

        conn.close()


def get_question(question_id):
    """
    Get one question.
    """

    conn = get_db()

    try:

        cursor = conn.execute(
            """
            SELECT *
            FROM questions
            WHERE id = ?
            LIMIT 1
            """,
            (question_id,)
        )

        return cursor.fetchone()

    finally:

        conn.close()


def delete_question(question_id):
    """
    Delete a question.
    """

    conn = get_db()

    try:

        cursor = conn.execute(
            """
            DELETE FROM questions
            WHERE id = ?
            """,
            (question_id,)
        )

        conn.commit()

        return cursor.rowcount > 0

    finally:

        conn.close()


# ============================================================
# EVALUATION CRUD
# ============================================================

def save_evaluation(
    student_id,
    exam_id=None,
    question_id=None,

    # NEW
    question_text="",
    expected_answer="",
    rubric="",

    student_answer="",

    semantic_score=0.0,
    keyword_score=0.0,
    concept_score=0.0,
    overall_score=0.0,

    marks=0.0,
    max_marks=0.0,

    feedback="",
    anomaly=""
):
    """
    Save an AI evaluation result.

    IMPORTANT:
    question_text and expected_answer are stored directly
    in evaluations.

    Therefore question_id can safely be NULL.
    """

    conn = get_db()

    try:

        cursor = conn.execute(
            """
            INSERT INTO evaluations (

                student_id,

                exam_id,

                question_id,

                question_text,

                expected_answer,

                rubric,

                student_answer,

                semantic_score,

                keyword_score,

                concept_score,

                overall_score,

                marks,

                max_marks,

                feedback,

                anomaly

            )
            VALUES (
                ?, ?, ?, ?, ?, ?, ?, ?,
                ?, ?, ?, ?, ?, ?, ?
            )
            """,
            (
                clean_text(student_id),

                exam_id,

                question_id,

                clean_text(question_text),

                clean_text(expected_answer),

                clean_text(rubric),

                clean_text(student_answer),

                safe_float(semantic_score),

                safe_float(keyword_score),

                safe_float(concept_score),

                safe_float(overall_score),

                safe_float(marks),

                safe_float(max_marks),

                clean_text(feedback),

                clean_text(anomaly)
            )
        )

        conn.commit()

        return cursor.lastrowid

    finally:

        conn.close()


def get_evaluations(
    student_id=None,
    exam_id=None
):
    """
    Get evaluations.
    """

    conn = get_db()

    try:

        query = """
            SELECT

                e.*,

                COALESCE(
                    NULLIF(q.question_text, ''),
                    NULLIF(q.question, ''),
                    NULLIF(e.question_text, ''),
                    'Question'
                ) AS display_question,

                COALESCE(
                    NULLIF(q.expected_answer, ''),
                    NULLIF(e.expected_answer, ''),
                    ''
                ) AS display_expected_answer,

                COALESCE(
                    q.question_number,
                    ''
                ) AS display_question_number,

                COALESCE(
                    q.rubric,
                    e.rubric,
                    ''
                ) AS display_rubric

            FROM evaluations e

            LEFT JOIN questions q
                ON e.question_id = q.id

            WHERE 1 = 1
        """

        params = []

        if student_id is not None:

            query += """
                AND e.student_id = ?
            """

            params.append(
                clean_text(student_id)
            )

        if exam_id is not None:

            query += """
                AND e.exam_id = ?
            """

            params.append(exam_id)

        query += """
            ORDER BY
                e.created_at DESC,
                e.id DESC
        """

        cursor = conn.execute(
            query,
            tuple(params)
        )

        return cursor.fetchall()

    finally:

        conn.close()


def get_evaluation(evaluation_id):
    """
    Get one evaluation.
    """

    conn = get_db()

    try:

        cursor = conn.execute(
            """
            SELECT

                e.*,

                COALESCE(
                    NULLIF(q.question_text, ''),
                    NULLIF(q.question, ''),
                    NULLIF(e.question_text, ''),
                    'Question'
                ) AS display_question,

                COALESCE(
                    NULLIF(q.expected_answer, ''),
                    NULLIF(e.expected_answer, ''),
                    ''
                ) AS display_expected_answer,

                COALESCE(
                    q.question_number,
                    ''
                ) AS display_question_number,

                COALESCE(
                    q.rubric,
                    e.rubric,
                    ''
                ) AS display_rubric

            FROM evaluations e

            LEFT JOIN questions q
                ON e.question_id = q.id

            WHERE e.id = ?

            LIMIT 1
            """,
            (evaluation_id,)
        )

        return cursor.fetchone()

    finally:

        conn.close()


def delete_evaluation(evaluation_id):
    """
    Delete an evaluation.
    """

    conn = get_db()

    try:

        cursor = conn.execute(
            """
            DELETE FROM evaluations
            WHERE id = ?
            """,
            (evaluation_id,)
        )

        conn.commit()

        return cursor.rowcount > 0

    finally:

        conn.close()


# ============================================================
# STUDENT RESULTS
# ============================================================

def get_student_results(student_id):
    """
    Get complete result records for a student.

    Priority:

    1. Question table question
    2. Evaluation question_text
    3. "Question"

    Expected answer priority:

    1. Question table expected_answer
    2. Evaluation expected_answer
    3. Empty string
    """

    conn = get_db()

    try:

        cursor = conn.execute(
            """
            SELECT

                e.id,

                e.student_id,

                e.exam_id,

                e.question_id,

                e.question_text,

                e.expected_answer AS evaluation_expected_answer,

                e.rubric AS evaluation_rubric,

                e.student_answer,

                e.semantic_score,

                e.keyword_score,

                e.concept_score,

                e.overall_score,

                e.marks,

                e.max_marks,

                e.feedback,

                e.anomaly,

                e.created_at,

                COALESCE(
                    NULLIF(q.question_text, ''),
                    NULLIF(q.question, ''),
                    NULLIF(e.question_text, ''),
                    'Question'
                ) AS question,

                COALESCE(
                    NULLIF(q.expected_answer, ''),
                    NULLIF(e.expected_answer, ''),
                    ''
                ) AS expected_answer,

                COALESCE(
                    q.question_number,
                    ''
                ) AS question_number,

                COALESCE(
                    q.rubric,
                    e.rubric,
                    ''
                ) AS rubric

            FROM evaluations e

            LEFT JOIN questions q
                ON e.question_id = q.id

            WHERE e.student_id = ?

            ORDER BY
                e.created_at DESC,
                e.id DESC
            """,
            (
                clean_text(student_id),
            )
        )

        return cursor.fetchall()

    finally:

        conn.close()


def get_student_summary(student_id):
    """
    Get summary information for one student.
    """

    results = get_student_results(
        student_id
    )

    total_marks = 0.0
    maximum_marks = 0.0

    question_count = len(results)

    for row in results:

        total_marks += safe_float(
            row["marks"]
        )

        maximum_marks += safe_float(
            row["max_marks"]
        )

    percentage = 0.0

    if maximum_marks > 0:

        percentage = (
            total_marks /
            maximum_marks
        ) * 100

    return {

        "student_id":
            str(student_id),

        "total_questions":
            question_count,

        "question_count":
            question_count,

        "obtained_marks":
            round(
                total_marks,
                2
            ),

        "total_marks":
            round(
                total_marks,
                2
            ),

        "maximum_marks":
            round(
                maximum_marks,
                2
            ),

        "percentage":
            round(
                percentage,
                2
            )
    }


# ============================================================
# SUBMISSIONS
# ============================================================

def save_submission(
    student_id,
    exam_id,
    file_name,
    file_path,
    status="Uploaded",
    ocr_text=""
):
    """
    Save uploaded answer-sheet submission.
    """

    conn = get_db()

    try:

        cursor = conn.execute(
            """
            INSERT INTO submissions (
                student_id,
                exam_id,
                file_name,
                file_path,
                status,
                ocr_text
            )
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                clean_text(student_id),
                exam_id,
                clean_text(file_name),
                clean_text(file_path),
                clean_text(status) or "Uploaded",
                str(ocr_text or "")
            )
        )

        conn.commit()

        return cursor.lastrowid

    finally:

        conn.close()


def get_submissions(
    student_id=None,
    exam_id=None
):
    """
    Get submissions.
    """

    conn = get_db()

    try:

        query = """
            SELECT *
            FROM submissions
            WHERE 1 = 1
        """

        params = []

        if student_id is not None:

            query += """
                AND student_id = ?
            """

            params.append(
                clean_text(student_id)
            )

        if exam_id is not None:

            query += """
                AND exam_id = ?
            """

            params.append(exam_id)

        query += """
            ORDER BY
                created_at DESC,
                id DESC
        """

        cursor = conn.execute(
            query,
            tuple(params)
        )

        return cursor.fetchall()

    finally:

        conn.close()


def update_submission_status(
    submission_id,
    status
):
    """
    Update submission status.
    """

    conn = get_db()

    try:

        cursor = conn.execute(
            """
            UPDATE submissions
            SET status = ?
            WHERE id = ?
            """,
            (
                clean_text(status),
                submission_id
            )
        )

        conn.commit()

        return cursor.rowcount > 0

    finally:

        conn.close()


# ============================================================
# EXAM SUMMARY
# ============================================================

def get_exam_summary(exam_id):
    """
    Get exam statistics.
    """

    conn = get_db()

    try:

        # Exam
        exam_cursor = conn.execute(
            """
            SELECT *
            FROM exams
            WHERE id = ?
            LIMIT 1
            """,
            (exam_id,)
        )

        exam = exam_cursor.fetchone()

        # Questions
        question_cursor = conn.execute(
            """
            SELECT COUNT(*) AS count
            FROM questions
            WHERE exam_id = ?
            """,
            (exam_id,)
        )

        question_row = question_cursor.fetchone()

        # Evaluations
        evaluation_cursor = conn.execute(
            """
            SELECT COUNT(*) AS count
            FROM evaluations
            WHERE exam_id = ?
            """,
            (exam_id,)
        )

        evaluation_row = evaluation_cursor.fetchone()

        # Submissions
        submission_cursor = conn.execute(
            """
            SELECT COUNT(*) AS count
            FROM submissions
            WHERE exam_id = ?
            """,
            (exam_id,)
        )

        submission_row = submission_cursor.fetchone()

        return {

            "exam":
                dict(exam)
                if exam
                else None,

            "question_count":
                int(
                    question_row["count"]
                    if question_row
                    else 0
                ),

            "evaluation_count":
                int(
                    evaluation_row["count"]
                    if evaluation_row
                    else 0
                ),

            "submission_count":
                int(
                    submission_row["count"]
                    if submission_row
                    else 0
                )
        }

    finally:

        conn.close()


# ============================================================
# DASHBOARD STATISTICS
# ============================================================

def get_dashboard_stats():
    """
    Return complete dashboard statistics.
    """

    conn = get_db()

    try:

        def count(table):

            cursor = conn.execute(
                f"""
                SELECT COUNT(*) AS count
                FROM "{table}"
                """
            )

            row = cursor.fetchone()

            return int(
                row["count"]
                if row
                else 0
            )

        students = count("students")
        exams = count("exams")
        questions = count("questions")
        submissions = count("submissions")
        evaluations = count("evaluations")

        # ----------------------------------------------------
        # Average AI score
        # ----------------------------------------------------

        cursor = conn.execute(
            """
            SELECT
                AVG(overall_score) AS average_score
            FROM evaluations
            """
        )

        row = cursor.fetchone()

        average_score = safe_float(
            row["average_score"]
            if row
            else 0
        )

        # ----------------------------------------------------
        # Marks
        # ----------------------------------------------------

        cursor = conn.execute(
            """
            SELECT

                SUM(marks) AS obtained_marks,

                SUM(max_marks) AS maximum_marks

            FROM evaluations
            """
        )

        row = cursor.fetchone()

        obtained_marks = safe_float(
            row["obtained_marks"]
            if row
            else 0
        )

        maximum_marks = safe_float(
            row["maximum_marks"]
            if row
            else 0
        )

        percentage = 0.0

        if maximum_marks > 0:

            percentage = (
                obtained_marks /
                maximum_marks
            ) * 100

        return {

            "students":
                students,

            "student_count":
                students,

            "exams":
                exams,

            "exam_count":
                exams,

            "questions":
                questions,

            "question_count":
                questions,

            "submissions":
                submissions,

            "submission_count":
                submissions,

            "evaluations":
                evaluations,

            "evaluation_count":
                evaluations,

            "average_score":
                round(
                    average_score,
                    2
                ),

            "obtained_marks":
                round(
                    obtained_marks,
                    2
                ),

            "maximum_marks":
                round(
                    maximum_marks,
                    2
                ),

            "percentage":
                round(
                    percentage,
                    2
                )
        }

    finally:

        conn.close()


# ============================================================
# DATABASE HEALTH
# ============================================================

def database_health():
    """
    Return database health information.
    """

    conn = get_db()

    try:

        cursor = conn.execute(
            "SELECT 1 AS ok"
        )

        row = cursor.fetchone()

        database_ok = (
            row is not None
            and row["ok"] == 1
        )

        # Avoid opening another connection here.
        table_cursor = conn.execute(
            """
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
            AND name NOT LIKE 'sqlite_%'
            ORDER BY name
            """
        )

        tables = [
            table["name"]
            for table in table_cursor.fetchall()
        ]

        return {

            "status":
                "healthy"
                if database_ok
                else "unhealthy",

            "database":
                "SQLite",

            "path":
                str(DATABASE_PATH),

            "exists":
                DATABASE_PATH.exists(),

            "size_bytes":
                (
                    DATABASE_PATH.stat().st_size
                    if DATABASE_PATH.exists()
                    else 0
                ),

            "tables":
                tables
        }

    except Exception as error:

        return {

            "status":
                "unhealthy",

            "database":
                "SQLite",

            "path":
                str(DATABASE_PATH),

            "exists":
                DATABASE_PATH.exists(),

            "error":
                str(error)
        }

    finally:

        conn.close()


def get_database_info():
    """
    Return database metadata.
    """

    conn = get_db()

    try:

        cursor = conn.execute(
            """
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
            AND name NOT LIKE 'sqlite_%'
            ORDER BY name
            """
        )

        tables = [
            row["name"]
            for row in cursor.fetchall()
        ]

        return {

            "database":
                "SQLite",

            "path":
                str(DATABASE_PATH),

            "tables":
                tables,

            "table_count":
                len(tables)
        }

    finally:

        conn.close()


def health_check():
    """
    Simple database health check.
    """

    conn = get_db()

    try:

        conn.execute(
            "SELECT 1"
        )

        return True

    except Exception:

        return False

    finally:

        conn.close()


# ============================================================
# CLEAR / RESET
# ============================================================

def clear_all_data():
    """
    Delete application data while keeping tables.
    """

    conn = get_db()

    try:

        # Children first
        conn.execute(
            "DELETE FROM evaluations"
        )

        conn.execute(
            "DELETE FROM submissions"
        )

        conn.execute(
            "DELETE FROM questions"
        )

        conn.execute(
            "DELETE FROM exams"
        )

        conn.execute(
            "DELETE FROM students"
        )

        conn.commit()

    finally:

        conn.close()


def reset_database():
    """
    Completely remove application tables
    and recreate the database schema.
    """

    conn = get_db()

    try:

        conn.execute(
            "PRAGMA foreign_keys = OFF"
        )

        tables = [
            "evaluations",
            "submissions",
            "questions",
            "exams",
            "students"
        ]

        for table in tables:

            conn.execute(
                f'DROP TABLE IF EXISTS "{table}"'
            )

        conn.execute(
            "PRAGMA foreign_keys = ON"
        )

        create_tables(conn)

        migrate_database(conn)

        create_indexes(conn)

        conn.commit()

    except Exception:

        conn.rollback()

        raise

    finally:

        conn.close()


# ============================================================
# AUTO INITIALIZATION
# ============================================================

try:

    init_db()

except Exception as initialization_error:

    print(
        "WARNING: Database initialization failed:",
        initialization_error
    )


# ============================================================
# EXPORTS
# ============================================================

__all__ = [

    # Connection
    "get_db",
    "close_db",
    "connection_context",

    # Initialization
    "init_db",
    "create_tables",
    "migrate_database",
    "create_indexes",

    # Students
    "create_student",
    "add_student",
    "get_students",
    "get_student",
    "update_student",
    "delete_student",
    "search_students",

    # Exams
    "create_exam",
    "get_exams",
    "get_exam",
    "delete_exam",
    "search_exams",

    # Questions
    "add_question",
    "get_questions",
    "get_question",
    "delete_question",

    # Evaluations
    "save_evaluation",
    "get_evaluations",
    "get_evaluation",
    "delete_evaluation",

    # Results
    "get_student_results",
    "get_student_summary",

    # Submissions
    "save_submission",
    "get_submissions",
    "update_submission_status",

    # Statistics
    "get_dashboard_stats",
    "get_exam_summary",

    # Health
    "database_health",
    "get_database_info",
    "health_check",

    # Reset
    "clear_all_data",
    "reset_database"
]