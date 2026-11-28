/**
 * ============================================================
 * AI-DRIVEN EXAMINATION & ON-SCREEN MARKING
 * ============================================================
 *
 * MANAGEMENT DASHBOARD
 *
 * API PREFIX:
 *     /api/management
 *
 * Features:
 *     - Dashboard statistics
 *     - Student CRUD
 *     - Exam management
 *     - Question management
 *     - Submission monitoring
 *     - AI evaluation monitoring
 *     - Search/filter
 *     - Toast notifications
 *     - System health
 * ============================================================
 */

"use strict";


/* ============================================================
   CONFIGURATION
============================================================ */

const API = "/api/management";


/* ============================================================
   GLOBAL STATE
============================================================ */

let currentQuestionExamId = null;

let studentsCache = [];
let examsCache = [];
let submissionsCache = [];
let evaluationsCache = [];

let isRefreshing = false;


/* ============================================================
   DOM READY
============================================================ */

document.addEventListener("DOMContentLoaded", () => {

    bindForms();
    bindQuestionSelect();
    bindKeyboardEvents();

    refreshAll();

});


/* ============================================================
   API HELPER
============================================================ */

async function apiRequest(
    url,
    options = {}
) {

    const config = {
        ...options,
        headers: {
            ...(options.body
                ? {
                    "Content-Type":
                        "application/json"
                }
                : {}),
            ...(options.headers || {})
        }
    };


    let response;

    try {

        response = await fetch(
            url,
            config
        );

    } catch (error) {

        throw new Error(
            "Cannot connect to the Flask server."
        );

    }


    let data = null;

    const contentType =
        response.headers.get("content-type") || "";


    if (
        contentType.includes("application/json")
    ) {

        try {

            data = await response.json();

        } catch (error) {

            throw new Error(
                `Invalid JSON response (${response.status}).`
            );

        }

    } else {

        const text =
            await response.text();

        throw new Error(
            `Server returned non-JSON response (${response.status}).`
            + (
                text
                    ? ` ${text.substring(0, 120)}`
                    : ""
            )
        );

    }


    if (
        !response.ok ||
        data?.success === false
    ) {

        throw new Error(
            data?.error ||
            data?.message ||
            `Request failed (${response.status}).`
        );

    }


    return data;

}


/* ============================================================
   REFRESH ALL
============================================================ */

async function refreshAll() {

    if (isRefreshing) {
        return;
    }

    isRefreshing = true;

    setHealth(
        "Refreshing...",
        "warning"
    );

    try {

        await Promise.allSettled([
            loadStats(),
            loadStudents(),
            loadExams(),
            loadSubmissions(),
            loadEvaluations()
        ]);

        await populateExamSelect();

        updateLastUpdated();

        setHealth(
            "System Healthy",
            "success"
        );

    } catch (error) {

        console.error(
            "Management refresh error:",
            error
        );

        setHealth(
            "Partial System Error",
            "danger"
        );

    } finally {

        isRefreshing = false;

    }

}


/* ============================================================
   FORM BINDING
============================================================ */

function bindForms() {

    const studentForm =
        document.getElementById(
            "studentForm"
        );


    if (studentForm) {

        studentForm.addEventListener(
            "submit",
            async event => {

                event.preventDefault();

                const dbId =
                    getValue("studentDbId");

                if (dbId) {

                    await updateStudent(
                        Number(dbId)
                    );

                } else {

                    await addStudent();

                }

            }
        );

    }


    const examForm =
        document.getElementById(
            "examForm"
        );


    if (examForm) {

        examForm.addEventListener(
            "submit",
            async event => {

                event.preventDefault();

                await createExam();

            }
        );

    }

}


/* ============================================================
   QUESTION SELECT
============================================================ */

function bindQuestionSelect() {

    const select =
        document.getElementById(
            "questionExamSelect"
        );


    if (!select) {
        return;
    }


    select.addEventListener(
        "change",
        async () => {

            const examId =
                select.value;


            if (!examId) {

                currentQuestionExamId = null;

                clearQuestionWorkspace();

                return;

            }


            currentQuestionExamId =
                examId;


            await loadQuestions(
                examId
            );

        }
    );

}


/* ============================================================
   KEYBOARD EVENTS
============================================================ */

function bindKeyboardEvents() {

    document.addEventListener(
        "keydown",
        event => {

            if (
                event.key === "Escape"
            ) {

                closeModal(
                    "studentModal"
                );

                closeModal(
                    "examModal"
                );

            }

        }
    );

}


/* ============================================================
   STATS
============================================================ */

async function loadStats() {

    try {

        const response =
            await apiRequest(
                `${API}/stats`
            );


        const data =
            response?.data || {};


        const students =
            toNumber(
                data.students
            );


        const exams =
            toNumber(
                data.exams
            );


        const questions =
            toNumber(
                data.questions
            );


        const submissions =
            toNumber(
                data.submissions
            );


        const evaluations =
            toNumber(
                data.evaluations
            );


        const averageMarks =
            toNumber(
                data.average_marks
            );


        const anomalies =
            toNumber(
                data.anomalies
            );


        setText(
            "studentCount",
            students
        );


        setText(
            "examCount",
            exams
        );


        setText(
            "questionCount",
            questions
        );


        setText(
            "submissionCount",
            submissions
        );


        setText(
            "evaluationCount",
            evaluations
        );


        setText(
            "averageMarks",
            `${averageMarks.toFixed(1)}%`
        );


        setText(
            "studentTabCount",
            students
        );


        setText(
            "examTabCount",
            exams
        );


        setText(
            "submissionTabCount",
            submissions
        );


        setText(
            "evaluationTabCount",
            evaluations
        );


        const anomalyElement =
            document.getElementById(
                "anomalyStatus"
            );


        if (anomalyElement) {

            anomalyElement.className =
                anomalies > 0
                    ? "status-badge status-danger"
                    : "status-badge status-success";


            anomalyElement.textContent =
                anomalies > 0
                    ? `${anomalies} anomalies`
                    : "0 anomalies";

        }


    } catch (error) {

        console.error(
            "Stats error:",
            error
        );

        showToast(
            "Dashboard Error",
            error.message,
            "error"
        );

    }

}


/* ============================================================
   STUDENTS
============================================================ */

async function loadStudents() {

    const table =
        document.getElementById(
            "studentsTable"
        );


    if (!table) {
        return;
    }


    setLoading(
        table,
        7,
        "Loading students..."
    );


    try {

        const response =
            await apiRequest(
                `${API}/students`
            );


        studentsCache =
            normalizeArray(
                response?.data
            );


        renderStudents(
            studentsCache
        );


    } catch (error) {

        studentsCache = [];

        table.innerHTML =
            emptyRow(
                7,
                error.message,
                true
            );

    }

}


/* ============================================================
   RENDER STUDENTS
============================================================ */

function renderStudents(
    students
) {

    const table =
        document.getElementById(
            "studentsTable"
        );


    if (!table) {
        return;
    }


    if (!students.length) {

        table.innerHTML =
            emptyRow(
                7,
                "No students registered yet."
            );

        return;

    }


    table.innerHTML =
        students.map(
            student => {

                const id =
                    toNumber(
                        student.id
                    );


                return `
                    <tr>

                        <td>
                            <span class="cell-primary">
                                ${escapeHTML(
                                    student.student_id || "-"
                                )}
                            </span>
                        </td>

                        <td>
                            <span class="cell-primary">
                                ${escapeHTML(
                                    student.name || "-"
                                )}
                            </span>
                        </td>

                        <td>
                            <span class="cell-muted">
                                ${escapeHTML(
                                    student.email || "-"
                                )}
                            </span>
                        </td>

                        <td>
                            ${escapeHTML(
                                student.course || "-"
                            )}
                        </td>

                        <td>
                            ${escapeHTML(
                                student.semester || "-"
                            )}
                        </td>

                        <td>
                            <span class="cell-muted">
                                ${formatDate(
                                    student.created_at
                                )}
                            </span>
                        </td>

                        <td>

                            <div
                                style="
                                    display:flex;
                                    gap:6px;
                                    flex-wrap:wrap;
                                "
                            >

                                <button
                                    type="button"
                                    class="mg-btn mg-btn-sm"
                                    onclick="editStudent(${id})"
                                >
                                    Edit
                                </button>

                                <button
                                    type="button"
                                    class="mg-btn mg-btn-danger mg-btn-sm"
                                    onclick="deleteStudent(${id})"
                                >
                                    Delete
                                </button>

                            </div>

                        </td>

                    </tr>
                `;

            }
        ).join("");

}


/* ============================================================
   ADD STUDENT
============================================================ */

async function addStudent() {

    const studentId =
        getValue("studentId");

    const name =
        getValue("studentName");

    const email =
        getValue("studentEmail");

    const course =
        getValue("studentCourse");

    const semester =
        getValue("studentSemester");


    if (!studentId || !name) {

        showToast(
            "Validation",
            "Student ID and name are required.",
            "error"
        );

        return;

    }


    try {

        await apiRequest(
            `${API}/students`,
            {
                method: "POST",

                body: JSON.stringify({
                    student_id:
                        studentId,

                    name:
                        name,

                    email:
                        email,

                    course:
                        course,

                    semester:
                        semester
                })
            }
        );


        closeModal(
            "studentModal"
        );


        resetStudentForm();


        showToast(
            "Student Added",
            "Student created successfully.",
            "success"
        );


        await Promise.all([
            loadStudents(),
            loadStats()
        ]);


    } catch (error) {

        showToast(
            "Unable to Add Student",
            error.message,
            "error"
        );

    }

}


/* ============================================================
   EDIT STUDENT
============================================================ */

function editStudent(
    id
) {

    const student =
        studentsCache.find(
            item =>
                toNumber(item.id) ===
                toNumber(id)
        );


    if (!student) {

        showToast(
            "Student Not Found",
            "Unable to load selected student.",
            "error"
        );

        return;

    }


    setValue(
        "studentDbId",
        student.id
    );


    setValue(
        "studentId",
        student.student_id || ""
    );


    setValue(
        "studentName",
        student.name || ""
    );


    setValue(
        "studentEmail",
        student.email || ""
    );


    setValue(
        "studentCourse",
        student.course || ""
    );


    setValue(
        "studentSemester",
        student.semester || ""
    );


    const title =
        document.getElementById(
            "studentModalTitle"
        );


    if (title) {
        title.textContent =
            "Edit Student";
    }


    const button =
        document.getElementById(
            "studentSubmitButton"
        );


    if (button) {
        button.textContent =
            "Update Student";
    }


    openStudentModal();

}


/* ============================================================
   UPDATE STUDENT
============================================================ */

async function updateStudent(
    id
) {

    const name =
        getValue("studentName");

    const email =
        getValue("studentEmail");

    const course =
        getValue("studentCourse");

    const semester =
        getValue("studentSemester");


    if (!name) {

        showToast(
            "Validation",
            "Student name is required.",
            "error"
        );

        return;

    }


    try {

        await apiRequest(
            `${API}/students/${id}`,
            {
                method: "PUT",

                body: JSON.stringify({
                    name,
                    email,
                    course,
                    semester
                })
            }
        );


        closeModal(
            "studentModal"
        );


        resetStudentForm();


        showToast(
            "Student Updated",
            "Student information updated successfully.",
            "success"
        );


        await Promise.all([
            loadStudents(),
            loadStats()
        ]);


    } catch (error) {

        showToast(
            "Update Failed",
            error.message,
            "error"
        );

    }

}


/* ============================================================
   DELETE STUDENT
============================================================ */

async function deleteStudent(
    id
) {

    const confirmed =
        window.confirm(
            "Delete this student and related submissions/evaluations?"
        );


    if (!confirmed) {
        return;
    }


    try {

        await apiRequest(
            `${API}/students/${id}`,
            {
                method: "DELETE"
            }
        );


        showToast(
            "Student Deleted",
            "Student and related records were removed.",
            "success"
        );


        await Promise.all([
            loadStudents(),
            loadSubmissions(),
            loadEvaluations(),
            loadStats()
        ]);


    } catch (error) {

        showToast(
            "Delete Failed",
            error.message,
            "error"
        );

    }

}


/* ============================================================
   RESET STUDENT FORM
============================================================ */

function resetStudentForm() {

    const form =
        document.getElementById(
            "studentForm"
        );


    if (form) {
        form.reset();
    }


    setValue(
        "studentDbId",
        ""
    );


    const title =
        document.getElementById(
            "studentModalTitle"
        );


    if (title) {
        title.textContent =
            "Add Student";
    }


    const button =
        document.getElementById(
            "studentSubmitButton"
        );


    if (button) {
        button.textContent =
            "Add Student";
    }

}


/* ============================================================
   EXAMS
============================================================ */

async function loadExams() {

    const table =
        document.getElementById(
            "examsTable"
        );


    if (!table) {
        return;
    }


    setLoading(
        table,
        8,
        "Loading examinations..."
    );


    try {

        const response =
            await apiRequest(
                `${API}/exams`
            );


        examsCache =
            normalizeArray(
                response?.data
            );


        renderExams(
            examsCache
        );


    } catch (error) {

        examsCache = [];

        table.innerHTML =
            emptyRow(
                8,
                error.message,
                true
            );

    }

}


/* ============================================================
   RENDER EXAMS
============================================================ */

function renderExams(
    exams
) {

    const table =
        document.getElementById(
            "examsTable"
        );


    if (!table) {
        return;
    }


    if (!exams.length) {

        table.innerHTML =
            emptyRow(
                8,
                "No examinations created yet."
            );

        return;

    }


    table.innerHTML =
        exams.map(
            exam => {

                return `
                    <tr>

                        <td>
                            <span class="cell-primary">
                                ${escapeHTML(
                                    exam.exam_code || "-"
                                )}
                            </span>
                        </td>

                        <td>
                            <span class="cell-primary">
                                ${escapeHTML(
                                    exam.title || "-"
                                )}
                            </span>
                        </td>

                        <td>
                            ${escapeHTML(
                                exam.subject || "-"
                            )}
                        </td>

                        <td>
                            ${toNumber(
                                exam.duration
                            )} min
                        </td>

                        <td>
                            ${toNumber(
                                exam.total_marks
                            )}
                        </td>

                        <td>
                            ${toNumber(
                                exam.question_count
                            )}
                        </td>

                        <td>
                            ${statusBadge(
                                exam.status || "active"
                            )}
                        </td>

                        <td>

                            <button
                                type="button"
                                class="mg-btn mg-btn-danger mg-btn-sm"
                                onclick="deleteExam(${toNumber(exam.id)})"
                            >
                                Delete
                            </button>

                        </td>

                    </tr>
                `;

            }
        ).join("");

}


/* ============================================================
   CREATE EXAM
============================================================ */

async function createExam() {

    const examCode =
        getValue("examCode");

    const title =
        getValue("examTitle");

    const subject =
        getValue("examSubject");

    const duration =
        getValue("examDuration");

    const totalMarks =
        getValue("examMarks");


    if (!title || !subject) {

        showToast(
            "Validation",
            "Exam title and subject are required.",
            "error"
        );

        return;

    }


    try {

        await apiRequest(
            `${API}/exams`,
            {
                method: "POST",

                body: JSON.stringify({

                    exam_code:
                        examCode,

                    title:
                        title,

                    subject:
                        subject,

                    duration:
                        toNumber(
                            duration,
                            60
                        ),

                    total_marks:
                        toNumber(
                            totalMarks,
                            100
                        )

                })
            }
        );


        closeModal(
            "examModal"
        );


        document
            .getElementById(
                "examForm"
            )
            ?.reset();


        showToast(
            "Exam Created",
            "Examination created successfully.",
            "success"
        );


        await Promise.all([
            loadExams(),
            loadStats()
        ]);


        await populateExamSelect();


    } catch (error) {

        showToast(
            "Unable to Create Exam",
            error.message,
            "error"
        );

    }

}


/* ============================================================
   DELETE EXAM
============================================================ */

async function deleteExam(
    id
) {

    const confirmed =
        window.confirm(
            "Delete this examination and its questions, submissions and evaluations?"
        );


    if (!confirmed) {
        return;
    }


    try {

        await apiRequest(
            `${API}/exams/${id}`,
            {
                method: "DELETE"
            }
        );


        showToast(
            "Exam Deleted",
            "Examination and related records were removed.",
            "success"
        );


        await Promise.all([
            loadExams(),
            loadSubmissions(),
            loadEvaluations(),
            loadStats()
        ]);


        await populateExamSelect();


        if (
            String(currentQuestionExamId) ===
            String(id)
        ) {

            currentQuestionExamId =
                null;

            clearQuestionWorkspace();

        }


    } catch (error) {

        showToast(
            "Delete Failed",
            error.message,
            "error"
        );

    }

}


/* ============================================================
   POPULATE EXAM SELECT
============================================================ */

async function populateExamSelect() {

    const select =
        document.getElementById(
            "questionExamSelect"
        );


    if (!select) {
        return;
    }


    try {

        if (!examsCache.length) {
            await loadExams();
        }


        const currentValue =
            select.value;


        select.innerHTML =
            `
                <option value="">
                    Select an exam to manage questions
                </option>
            `;


        examsCache.forEach(
            exam => {

                const option =
                    document.createElement(
                        "option"
                    );


                option.value =
                    exam.id;


                option.textContent =
                    `${exam.exam_code || "EXAM"} — ${exam.title || "Untitled Exam"}`;


                select.appendChild(
                    option
                );

            }
        );


        if (
            currentValue &&
            examsCache.some(
                exam =>
                    String(exam.id) ===
                    String(currentValue)
            )
        ) {

            select.value =
                currentValue;

        }


    } catch (error) {

        select.innerHTML =
            `
                <option value="">
                    Unable to load exams
                </option>
            `;

    }

}


/* ============================================================
   QUESTIONS
============================================================ */

async function loadQuestions(
    examId = null
) {

    const selectedId =
        examId ||
        document.getElementById(
            "questionExamSelect"
        )?.value;


    const table =
        document.getElementById(
            "questionsTable"
        );


    if (!selectedId) {

        clearQuestionWorkspace();

        return;

    }


    currentQuestionExamId =
        selectedId;


    if (table) {

        setLoading(
            table,
            6,
            "Loading questions..."
        );

    }


    try {

        const response =
            await apiRequest(
                `${API}/exams/${selectedId}/questions`
            );


        const payload =
            response?.data || {};


        const questions =
            Array.isArray(
                payload.questions
            )
                ? payload.questions
                : [];


        renderQuestionForm(
            selectedId
        );


        renderQuestions(
            questions
        );


    } catch (error) {

        if (table) {

            table.innerHTML =
                emptyRow(
                    6,
                    error.message,
                    true
                );

        }

    }

}


/* ============================================================
   RENDER QUESTION FORM
============================================================ */

function renderQuestionForm(
    examId
) {

    const area =
        document.getElementById(
            "questionFormArea"
        );


    if (!area) {
        return;
    }


    area.innerHTML = `

        <div class="question-workspace">

            <div class="question-form">

                <div class="form-grid">

                    <div class="form-field">

                        <label>
                            Question No.
                        </label>

                        <input
                            type="number"
                            id="qNumber"
                            class="form-control"
                            placeholder="Auto"
                            min="1"
                        >

                    </div>


                    <div class="form-field">

                        <label>
                            Max Marks
                        </label>

                        <input
                            type="number"
                            id="qMarks"
                            class="form-control"
                            value="10"
                            min="1"
                            step="0.5"
                        >

                    </div>


                    <div class="form-field">

                        <label>
                            AI Evaluation Rubric
                        </label>

                        <input
                            type="text"
                            id="qRubric"
                            class="form-control"
                            placeholder="Key concepts, expected points..."
                        >

                    </div>

                </div>


                <div class="form-field">

                    <label>
                        Question
                    </label>

                    <textarea
                        id="qText"
                        class="form-control"
                        placeholder="Enter the examination question..."
                    ></textarea>

                </div>


                <div class="form-field">

                    <label>
                        Expected Answer
                    </label>

                    <textarea
                        id="qExpected"
                        class="form-control"
                        placeholder="Enter the ideal/reference answer used by AI evaluation..."
                    ></textarea>

                </div>


                <div>

                    <button
                        type="button"
                        class="mg-btn mg-btn-primary"
                        onclick="addQuestion(${toNumber(examId)})"
                    >
                        + Add Question
                    </button>

                </div>

            </div>

        </div>

    `;

}


/* ============================================================
   RENDER QUESTIONS
============================================================ */

function renderQuestions(
    questions
) {

    const table =
        document.getElementById(
            "questionsTable"
        );


    if (!table) {
        return;
    }


    if (!questions.length) {

        table.innerHTML =
            emptyRow(
                6,
                "No questions added to this examination yet."
            );

        return;

    }


    table.innerHTML =
        questions.map(
            question => {

                const questionText =
                    question.question ||
                    question.question_text ||
                    "";


                return `
                    <tr>

                        <td>
                            <strong>
                                ${escapeHTML(
                                    question.question_number ?? "-"
                                )}
                            </strong>
                        </td>

                        <td>

                            <div
                                class="truncate"
                                title="${escapeAttribute(
                                    questionText
                                )}"
                            >
                                ${escapeHTML(
                                    questionText
                                )}
                            </div>

                        </td>

                        <td>

                            <div
                                class="truncate"
                                title="${escapeAttribute(
                                    question.expected_answer || ""
                                )}"
                            >
                                ${escapeHTML(
                                    question.expected_answer || "-"
                                )}
                            </div>

                        </td>

                        <td>
                            ${toNumber(
                                question.max_marks
                            )}
                        </td>

                        <td>

                            <div
                                class="truncate"
                                title="${escapeAttribute(
                                    question.rubric || ""
                                )}"
                            >
                                ${escapeHTML(
                                    question.rubric || "-"
                                )}
                            </div>

                        </td>

                        <td>

                            <button
                                type="button"
                                class="mg-btn mg-btn-danger mg-btn-sm"
                                onclick="deleteQuestion(${toNumber(question.id)})"
                            >
                                Delete
                            </button>

                        </td>

                    </tr>
                `;

            }
        ).join("");

}


/* ============================================================
   ADD QUESTION
============================================================ */

async function addQuestion(
    examId
) {

    const questionNumber =
        getValue("qNumber");

    const maxMarks =
        getValue("qMarks");

    const question =
        getValue("qText");

    const expectedAnswer =
        getValue("qExpected");

    const rubric =
        getValue("qRubric");


    if (!question) {

        showToast(
            "Validation",
            "Question text is required.",
            "error"
        );

        return;

    }


    if (!expectedAnswer) {

        showToast(
            "Validation",
            "Expected answer is required for AI evaluation.",
            "error"
        );

        return;

    }


    try {

        await apiRequest(
            `${API}/exams/${examId}/questions`,
            {
                method: "POST",

                body: JSON.stringify({

                    question_number:
                        questionNumber
                            ? Number(
                                questionNumber
                            )
                            : null,

                    question:
                        question,

                    expected_answer:
                        expectedAnswer,

                    max_marks:
                        toNumber(
                            maxMarks,
                            10
                        ),

                    rubric:
                        rubric

                })
            }
        );


        showToast(
            "Question Added",
            "Question added successfully.",
            "success"
        );


        await loadQuestions(
            examId
        );


        await Promise.all([
            loadExams(),
            loadStats()
        ]);

    } catch (error) {

        showToast(
            "Unable to Add Question",
            error.message,
            "error"
        );

    }

}


/* ============================================================
   DELETE QUESTION
============================================================ */

async function deleteQuestion(
    questionId
) {

    const confirmed =
        window.confirm(
            "Delete this question?"
        );


    if (!confirmed) {
        return;
    }


    try {

        await apiRequest(
            `${API}/questions/${questionId}`,
            {
                method: "DELETE"
            }
        );


        showToast(
            "Question Deleted",
            "Question removed successfully.",
            "success"
        );


        await loadQuestions(
            currentQuestionExamId
        );


        await Promise.all([
            loadExams(),
            loadStats(),
            loadEvaluations()
        ]);

    } catch (error) {

        showToast(
            "Delete Failed",
            error.message,
            "error"
        );

    }

}


/* ============================================================
   CLEAR QUESTION WORKSPACE
============================================================ */

function clearQuestionWorkspace() {

    const area =
        document.getElementById(
            "questionFormArea"
        );


    if (area) {
        area.innerHTML = "";
    }


    const table =
        document.getElementById(
            "questionsTable"
        );


    if (table) {

        table.innerHTML =
            emptyRow(
                6,
                "Select an examination above."
            );

    }

}


/* ============================================================
   SUBMISSIONS
============================================================ */

async function loadSubmissions() {

    const table =
        document.getElementById(
            "submissionsTable"
        );


    if (!table) {
        return;
    }


    setLoading(
        table,
        7,
        "Loading submissions..."
    );


    try {

        const response =
            await apiRequest(
                `${API}/submissions`
            );


        submissionsCache =
            normalizeArray(
                response?.data
            );


        renderSubmissions(
            submissionsCache
        );


    } catch (error) {

        submissionsCache = [];

        table.innerHTML =
            emptyRow(
                7,
                error.message,
                true
            );

    }

}


/* ============================================================
   RENDER SUBMISSIONS
============================================================ */

function renderSubmissions(
    submissions
) {

    const table =
        document.getElementById(
            "submissionsTable"
        );


    if (!table) {
        return;
    }


    if (!submissions.length) {

        table.innerHTML =
            emptyRow(
                7,
                "No submissions found."
            );

        return;

    }


    table.innerHTML =
        submissions.map(
            submission => {

                return `
                    <tr>

                        <td>
                            <strong>
                                ${escapeHTML(
                                    submission.student_id || "-"
                                )}
                            </strong>
                        </td>

                        <td>
                            ${escapeHTML(
                                submission.student_name || "-"
                            )}
                        </td>

                        <td>
                            <span
                                class="truncate"
                                title="${escapeAttribute(
                                    submission.exam_title || ""
                                )}"
                            >
                                ${escapeHTML(
                                    submission.exam_title || "-"
                                )}
                            </span>
                        </td>

                        <td>
                            <span
                                class="truncate"
                                title="${escapeAttribute(
                                    submission.filename || ""
                                )}"
                            >
                                ${escapeHTML(
                                    submission.filename || "-"
                                )}
                            </span>
                        </td>

                        <td>
                            ${statusBadge(
                                submission.ocr_status || "pending"
                            )}
                        </td>

                        <td>
                            ${statusBadge(
                                submission.evaluation_status || "pending"
                            )}
                        </td>

                        <td>
                            <span class="cell-muted">
                                ${formatDate(
                                    submission.uploaded_at
                                )}
                            </span>
                        </td>

                    </tr>
                `;

            }
        ).join("");

}


/* ============================================================
   EVALUATIONS
============================================================ */

async function loadEvaluations() {

    const table =
        document.getElementById(
            "evaluationsTable"
        );


    if (!table) {
        return;
    }


    setLoading(
        table,
        9,
        "Loading AI evaluations..."
    );


    try {

        const response =
            await apiRequest(
                `${API}/evaluations`
            );


        evaluationsCache =
            normalizeArray(
                response?.data
            );


        renderEvaluations(
            evaluationsCache
        );


    } catch (error) {

        evaluationsCache = [];

        table.innerHTML =
            emptyRow(
                9,
                error.message,
                true
            );

    }

}


/* ============================================================
   RENDER EVALUATIONS
============================================================ */

function renderEvaluations(
    evaluations
) {

    const table =
        document.getElementById(
            "evaluationsTable"
        );


    if (!table) {
        return;
    }


    if (!evaluations.length) {

        table.innerHTML =
            emptyRow(
                9,
                "No AI evaluations available."
            );

        return;

    }


    table.innerHTML =
        evaluations.map(
            evaluation => {

                const overall =
                    toNumber(
                        evaluation.overall_score
                    );


                const anomaly =
                    evaluation.anomaly ||
                    "Normal";


                return `
                    <tr>

                        <td>
                            <strong>
                                #${toNumber(
                                    evaluation.id
                                )}
                            </strong>
                        </td>

                        <td>
                            <span class="cell-primary">
                                ${escapeHTML(
                                    evaluation.student_id || "-"
                                )}
                            </span>

                            ${
                                evaluation.student_name
                                    ? `
                                        <div
                                            class="cell-muted"
                                            style="margin-top:3px;"
                                        >
                                            ${escapeHTML(
                                                evaluation.student_name
                                            )}
                                        </div>
                                    `
                                    : ""
                            }

                        </td>

                        <td>

                            <span
                                class="truncate"
                                title="${escapeAttribute(
                                    evaluation.exam_title || ""
                                )}"
                            >
                                ${escapeHTML(
                                    evaluation.exam_title || "-"
                                )}
                            </span>

                        </td>

                        <td>
                            ${scoreBadge(
                                evaluation.semantic_score
                            )}
                        </td>

                        <td>
                            ${scoreBadge(
                                evaluation.keyword_score
                            )}
                        </td>

                        <td>
                            ${scoreBadge(
                                evaluation.concept_score
                            )}
                        </td>

                        <td>

                            <span
                                class="score-value"
                            >
                                ${overall.toFixed(1)}%
                            </span>

                        </td>

                        <td>

                            <strong>
                                ${toNumber(
                                    evaluation.marks
                                ).toFixed(1)}
                            </strong>

                            <span class="cell-muted">
                                /
                                ${toNumber(
                                    evaluation.max_marks
                                ).toFixed(1)}
                            </span>

                        </td>

                        <td>
                            ${statusBadge(
                                anomaly
                            )}
                        </td>

                    </tr>
                `;

            }
        ).join("");

}


/* ============================================================
   TABS
============================================================ */

function showTab(
    tabId,
    button = null
) {

    document
        .querySelectorAll(
            ".management-tab"
        )
        .forEach(
            tab => {

                tab.classList.remove(
                    "active"
                );

            }
        );


    document
        .querySelectorAll(
            ".tab-content"
        )
        .forEach(
            content => {

                content.classList.remove(
                    "active"
                );

            }
        );


    const target =
        document.getElementById(
            tabId
        );


    if (target) {

        target.classList.add(
            "active"
        );

    }


    if (button) {

        button.classList.add(
            "active"
        );

    }


    switch (tabId) {

        case "students":
            loadStudents();
            break;

        case "exams":
            loadExams();
            break;

        case "questions":
            populateExamSelect();
            break;

        case "submissions":
            loadSubmissions();
            break;

        case "evaluations":
            loadEvaluations();
            break;

    }

}


/* ============================================================
   STUDENT MODAL
============================================================ */

function openStudentModal() {

    const modal =
        document.getElementById(
            "studentModal"
        );


    if (!modal) {
        return;
    }


    modal.classList.add(
        "show"
    );


    setTimeout(
        () => {

            document
                .getElementById(
                    "studentName"
                )
                ?.focus();

        },
        50
    );

}


/* ============================================================
   EXAM MODAL
============================================================ */

function openExamModal() {

    const modal =
        document.getElementById(
            "examModal"
        );


    if (!modal) {
        return;
    }


    modal.classList.add(
        "show"
    );


    setTimeout(
        () => {

            document
                .getElementById(
                    "examTitle"
                )
                ?.focus();

        },
        50
    );

}


/* ============================================================
   CLOSE MODAL
============================================================ */

function closeModal(
    modalId
) {

    const modal =
        document.getElementById(
            modalId
        );


    if (modal) {

        modal.classList.remove(
            "show"
        );

    }


    if (
        modalId ===
        "studentModal"
    ) {

        resetStudentForm();

    }

}


/* ============================================================
   OUTSIDE MODAL CLICK
============================================================ */

window.addEventListener(
    "click",
    event => {

        document
            .querySelectorAll(
                ".modal"
            )
            .forEach(
                modal => {

                    if (
                        event.target ===
                        modal
                    ) {

                        modal.classList.remove(
                            "show"
                        );


                        if (
                            modal.id ===
                            "studentModal"
                        ) {

                            resetStudentForm();

                        }

                    }

                }
            );

    }
);


/* ============================================================
   TABLE SEARCH
============================================================ */

function filterTable(
    tableId,
    searchValue
) {

    const table =
        document.getElementById(
            tableId
        );


    if (!table) {
        return;
    }


    const query =
        String(
            searchValue || ""
        )
            .toLowerCase()
            .trim();


    const rows =
        table.querySelectorAll(
            "tr"
        );


    rows.forEach(
        row => {

            const text =
                String(
                    row.textContent || ""
                ).toLowerCase();


            row.style.display =
                !query ||
                text.includes(query)
                    ? ""
                    : "none";

        }
    );

}


/* ============================================================
   STATUS BADGE
============================================================ */

function statusBadge(
    status
) {

    const value =
        String(
            status ||
            "pending"
        ).trim();


    const normalized =
        value.toLowerCase();


    let className =
        "status-warning";


    const successValues = [
        "completed",
        "complete",
        "ready",
        "normal",
        "active",
        "success",
        "evaluated",
        "connected",
        "healthy",
        "done",
        "passed",
        "processed"
    ];


    const dangerValues = [
        "failed",
        "error",
        "rejected",
        "critical",
        "anomaly",
        "flagged",
        "danger"
    ];


    const infoValues = [
        "processing",
        "running",
        "pending",
        "uploaded",
        "queued"
    ];


    if (
        successValues.includes(
            normalized
        )
    ) {

        className =
            "status-success";

    } else if (
        dangerValues.some(
            value =>
                normalized.includes(value)
        )
    ) {

        className =
            "status-danger";

    } else if (
        infoValues.includes(
            normalized
        )
    ) {

        className =
            "status-info";

    }


    return `
        <span
            class="status-badge ${className}"
        >
            ${escapeHTML(value)}
        </span>
    `;

}


/* ============================================================
   SCORE BADGE
============================================================ */

function scoreBadge(
    value
) {

    const score =
        toNumber(value);


    let className =
        "status-danger";


    if (score >= 75) {

        className =
            "status-success";

    } else if (score >= 50) {

        className =
            "status-warning";

    }


    return `
        <span
            class="status-badge ${className}"
        >
            ${score.toFixed(1)}%
        </span>
    `;

}


/* ============================================================
   HEALTH
============================================================ */

function setHealth(
    text,
    type = "success"
) {

    const pill =
        document.getElementById(
            "healthPill"
        );


    if (!pill) {
        return;
    }


    let background =
        "rgba(37,214,149,0.1)";


    let color =
        "#72eab9";


    let dotColor =
        "#25d695";


    if (type === "warning") {

        background =
            "rgba(246,183,60,0.1)";

        color =
            "#ffd078";

        dotColor =
            "#f6b73c";

    }


    if (type === "danger") {

        background =
            "rgba(255,93,115,0.1)";

        color =
            "#ff8c9e";

        dotColor =
            "#ff5d73";

    }


    pill.style.background =
        background;

    pill.style.color =
        color;


    pill.innerHTML = `
        <span
            class="health-dot"
            style="
                background:${dotColor};
            "
        ></span>
        ${escapeHTML(text)}
    `;

}


/* ============================================================
   LOADING
============================================================ */

function setLoading(
    table,
    colspan,
    message
) {

    table.innerHTML = `
        <tr>

            <td
                colspan="${Number(colspan)}"
                class="table-message"
            >

                <div class="loading-spinner"></div>

                ${escapeHTML(message)}

            </td>

        </tr>
    `;

}


/* ============================================================
   EMPTY ROW
============================================================ */

function emptyRow(
    colspan,
    message,
    isError = false
) {

    return `
        <tr>

            <td
                colspan="${Number(colspan)}"
                class="table-message"
                style="${
                    isError
                        ? "color:#ff8c9e !important;"
                        : ""
                }"
            >

                ${isError ? "⚠️" : "ℹ️"}

                <div
                    style="margin-top:8px;"
                >
                    ${escapeHTML(message)}
                </div>

            </td>

        </tr>
    `;

}


/* ============================================================
   TOAST
============================================================ */

function showToast(
    title,
    message,
    type = "success"
) {

    const container =
        document.getElementById(
            "toastContainer"
        );


    if (!container) {
        return;
    }


    const toast =
        document.createElement(
            "div"
        );


    toast.className =
        `toast ${type}`;


    toast.innerHTML = `

        <div class="toast-title">
            ${escapeHTML(title)}
        </div>

        <div class="toast-message">
            ${escapeHTML(message)}
        </div>

    `;


    container.appendChild(
        toast
    );


    setTimeout(
        () => {

            toast.style.opacity =
                "0";

            toast.style.transform =
                "translateX(10px)";


            setTimeout(
                () => toast.remove(),
                220
            );

        },
        3500
    );

}


/* ============================================================
   LAST UPDATED
============================================================ */

function updateLastUpdated() {

    const element =
        document.getElementById(
            "lastUpdated"
        );


    if (!element) {
        return;
    }


    element.textContent =
        `Last updated ${new Date().toLocaleTimeString()}`;

}


/* ============================================================
   DOM HELPERS
============================================================ */

function getValue(
    id
) {

    const element =
        document.getElementById(
            id
        );


    return element
        ? String(
            element.value || ""
        ).trim()
        : "";

}


function setValue(
    id,
    value
) {

    const element =
        document.getElementById(
            id
        );


    if (element) {

        element.value =
            value ?? "";

    }

}


function setText(
    id,
    value
) {

    const element =
        document.getElementById(
            id
        );


    if (element) {

        element.textContent =
            value;

    }

}


/* ============================================================
   NUMBER HELPERS
============================================================ */

function toNumber(
    value,
    fallback = 0
) {

    const number =
        Number(value);


    return Number.isFinite(
        number
    )
        ? number
        : fallback;

}


/* ============================================================
   ARRAY NORMALIZATION
============================================================ */

function normalizeArray(
    value
) {

    if (Array.isArray(value)) {
        return value;
    }


    if (
        value &&
        Array.isArray(value.items)
    ) {

        return value.items;

    }


    if (
        value &&
        Array.isArray(value.data)
    ) {

        return value.data;

    }


    return [];

}


/* ============================================================
   DATE
============================================================ */

function formatDate(
    value
) {

    if (!value) {
        return "-";
    }


    const date =
        new Date(value);


    if (
        Number.isNaN(
            date.getTime()
        )
    ) {

        return escapeHTML(
            value
        );

    }


    return date.toLocaleString();

}


/* ============================================================
   HTML ESCAPING
============================================================ */

function escapeHTML(
    value
) {

    if (
        value === null ||
        value === undefined
    ) {

        return "";

    }


    return String(value)
        .replace(
            /&/g,
            "&amp;"
        )
        .replace(
            /</g,
            "&lt;"
        )
        .replace(
            />/g,
            "&gt;"
        )
        .replace(
            /"/g,
            "&quot;"
        )
        .replace(
            /'/g,
            "&#039;"
        );

}


function escapeAttribute(
    value
) {

    return escapeHTML(
        value
    );

}


/* ============================================================
   GLOBAL EXPORTS
============================================================ */

window.refreshAll =
    refreshAll;

window.loadStats =
    loadStats;

window.loadStudents =
    loadStudents;

window.addStudent =
    addStudent;

window.editStudent =
    editStudent;

window.updateStudent =
    updateStudent;

window.deleteStudent =
    deleteStudent;

window.loadExams =
    loadExams;

window.createExam =
    createExam;

window.deleteExam =
    deleteExam;

window.populateExamSelect =
    populateExamSelect;

window.loadQuestions =
    loadQuestions;

window.addQuestion =
    addQuestion;

window.deleteQuestion =
    deleteQuestion;

window.loadSubmissions =
    loadSubmissions;

window.loadEvaluations =
    loadEvaluations;

window.showTab =
    showTab;

window.openStudentModal =
    openStudentModal;

window.openExamModal =
    openExamModal;

window.closeModal =
    closeModal;

window.filterTable =
    filterTable;