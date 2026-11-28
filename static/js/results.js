"use strict";

/* ============================================================
   OSM AI - RESULTS PAGE
============================================================ */

document.addEventListener("DOMContentLoaded", () => {
    const studentInput = document.getElementById("studentId");
    const loadButton = document.getElementById("loadStudentResults");
    const refreshButton = document.getElementById("refreshResults");
    const errorBox = document.getElementById("resultsError");
    const loadingBox = document.getElementById("resultsLoading");
    const tableBody = document.getElementById("resultsTableBody");
    const modal = document.getElementById("resultModal");
    const closeModal = document.getElementById("closeResultModal");

    let currentResults = [];

    /* ========================================================
       HELPERS
    ======================================================== */

    function escapeHtml(value) {
        if (value === null || value === undefined) {
            return "";
        }

        return String(value)
            .replace(/&/g, "&amp;")
            .replace(/</g, "&lt;")
            .replace(/>/g, "&gt;")
            .replace(/"/g, "&quot;")
            .replace(/'/g, "&#039;");
    }

    function safeNumber(value, fallback = 0) {
        const number = Number(value);

        return Number.isFinite(number)
            ? number
            : fallback;
    }

    function formatNumber(value, decimals = 2) {
        return safeNumber(value).toFixed(decimals);
    }

    function normalizeText(value, fallback = "--") {
        if (value === null || value === undefined) {
            return fallback;
        }

        if (typeof value === "object") {
            if (value.message) {
                return String(value.message);
            }

            if (value.text) {
                return String(value.text);
            }

            if (value.feedback) {
                return String(value.feedback);
            }

            try {
                return JSON.stringify(value);
            } catch {
                return fallback;
            }
        }

        const text = String(value).trim();

        return text || fallback;
    }

    function showLoading(show) {
        if (loadingBox) {
            loadingBox.style.display = show ? "block" : "none";
        }

        if (loadButton) {
            loadButton.disabled = show;
            loadButton.textContent = show
                ? "Loading..."
                : "Load Results";
        }
    }

    function showError(message) {
        if (!errorBox) {
            return;
        }

        errorBox.textContent = normalizeText(
            message,
            "Unable to load results."
        );

        errorBox.style.display = "block";
    }

    function hideError() {
        if (!errorBox) {
            return;
        }

        errorBox.textContent = "";
        errorBox.style.display = "none";
    }

    function setText(elementId, value, fallback = "--") {
        const element = document.getElementById(elementId);

        if (element) {
            element.textContent = normalizeText(value, fallback);
        }
    }

    function truncate(value, length = 80) {
        const text = normalizeText(value, "");

        return text.length > length
            ? text.substring(0, length) + "..."
            : text;
    }

    function renderEmptyState(message) {
        if (!tableBody) {
            return;
        }

        tableBody.innerHTML = `
            <tr>
                <td colspan="6" class="empty-state">
                    ${escapeHtml(message)}
                </td>
            </tr>
        `;
    }

    /* ========================================================
       STUDENT ID
    ======================================================== */

    function getStudentId() {
        const inputValue = studentInput
            ? studentInput.value.trim()
            : "";

        if (inputValue) {
            return inputValue;
        }

        const initialId = window.RESULTS_STUDENT_ID;

        if (initialId !== undefined && initialId !== null) {
            const value = String(initialId).trim();

            if (value) {
                return value;
            }
        }

        const match = window.location.pathname.match(
            /^\/results\/([^/]+)\/?$/i
        );

        if (match && match[1]) {
            try {
                return decodeURIComponent(match[1]);
            } catch {
                return match[1];
            }
        }

        return "";
    }

    /* ========================================================
       NORMALIZE RECORD
    ======================================================== */

    function normalizeRecord(record, index) {
        const row = record || {};

        const marks = safeNumber(
            row.marks ?? row.obtained_marks
        );

        const maxMarks = safeNumber(
            row.max_marks ?? row.maximum_marks
        );

        let overallScore = safeNumber(
            row.overall_score ?? row.score ?? row.percentage
        );

        // Support evaluators that return scores from 0 to 1.
        if (overallScore > 0 && overallScore <= 1) {
            overallScore *= 100;
        }

        let status = normalizeText(row.status, "")
            .toUpperCase();

        if (!status) {
            status = maxMarks > 0 && marks / maxMarks >= 0.4
                ? "PASS"
                : "FAIL";
        }

        return {
            id: row.id ?? index + 1,

            student_id: normalizeText(
                row.student_id,
                getStudentId()
            ),

            exam_id: row.exam_id ?? null,
            question_id: row.question_id ?? null,

            question_number: row.question_number ?? index + 1,

            question: normalizeText(
                row.question ?? row.question_text,
                "Question unavailable"
            ),

            expected_answer: normalizeText(
                row.expected_answer,
                "Not available"
            ),

            student_answer: normalizeText(
                row.student_answer,
                "Not available"
            ),

            rubric: normalizeText(
                row.rubric,
                "Not available"
            ),

            semantic_score: safeNumber(row.semantic_score),
            keyword_score: safeNumber(row.keyword_score),
            concept_score: safeNumber(row.concept_score),
            overall_score: overallScore,

            marks: marks,
            max_marks: maxMarks,

            feedback: normalizeText(
                row.feedback,
                "No feedback available."
            ),

            anomaly: normalizeText(
                row.anomaly,
                "No anomaly detected."
            ),

            confidence: safeNumber(row.confidence),
            overlap: safeNumber(row.overlap),

            status: status,
            created_at: row.created_at ?? null
        };
    }

    /* ========================================================
       LOAD RESULTS
    ======================================================== */

    async function loadResults() {
        hideError();

        const studentId = getStudentId();

        if (!studentId) {
            showError("Please enter a Student ID.");
            renderEmptyState("Enter a Student ID to load results.");
            return;
        }

        if (studentInput) {
            studentInput.value = studentId;
        }

        showLoading(true);

        try {
            const response = await fetch(
                `/api/result/${encodeURIComponent(studentId)}`,
                {
                    method: "GET",
                    headers: {
                        "Accept": "application/json"
                    },
                    cache: "no-store"
                }
            );

            const contentType = response.headers.get("content-type") || "";

            if (!contentType.includes("application/json")) {
                const responseText = await response.text();

                console.error(
                    "Results API returned non-JSON:",
                    responseText
                );

                throw new Error(
                    `Results API returned a non-JSON response (HTTP ${response.status}).`
                );
            }

            const data = await response.json();

            if (!response.ok || data.success === false) {
                throw new Error(
                    data.message ||
                    data.error ||
                    `Unable to load results (HTTP ${response.status}).`
                );
            }

            renderResults(data, studentId);

        } catch (error) {
            console.error("Results loading error:", error);

            showError(
                error.message || "Unable to load results."
            );

            currentResults = [];

            renderEmptyState(
                "Unable to load results. Check the Results API."
            );
        } finally {
            showLoading(false);
        }
    }

    /* ========================================================
       RENDER RESULTS
    ======================================================== */

    function renderResults(data, studentId) {
        const records = Array.isArray(data.results)
            ? data.results
            : [];

        currentResults = records.map(normalizeRecord);

        const summary = data.summary || data.score_summary || {};

        const total = safeNumber(
            summary.question_count ??
            summary.total_evaluations ??
            data.question_count ??
            currentResults.length
        );

        const totalMarks = safeNumber(summary.total_marks);
        const totalMaxMarks = safeNumber(summary.total_max_marks);

        let percentage = safeNumber(
            summary.percentage ??
            summary.average_score ??
            data.percentage ??
            data.average_percentage
        );

        // Derive percentage from total marks when possible.
        if (totalMaxMarks > 0) {
            percentage = (totalMarks / totalMaxMarks) * 100;
        } else if (
            !summary.percentage &&
            currentResults.length > 0
        ) {
            percentage = currentResults.reduce(
                (sum, record) => sum + record.overall_score,
                0
            ) / currentResults.length;
        }

        const grade = normalizeText(
            summary.grade ?? data.grade,
            currentResults.length ? "--" : "N/A"
        );

        const overallStatus = normalizeText(
            summary.status ?? data.status,
            currentResults.length ? "--" : "NO RESULTS"
        );

        const passed = currentResults.filter(
            record => record.status === "PASS"
        ).length;

        const failed = currentResults.filter(
            record => record.status === "FAIL"
        ).length;

        setText("resultStudentId", studentId);
        setText("resultGrade", `Grade: ${grade}`);
        setText("resultOverallStatus", `Status: ${overallStatus}`);

        setText("totalResults", total);
        setText("averageScore", `${formatNumber(percentage)}%`);
        setText("passedResults", passed);
        setText("failedResults", failed);

        if (currentResults.length === 0) {
            renderEmptyState(
                data.message || "No evaluation records found for this student."
            );
            return;
        }

        renderTable(currentResults);
    }

    /* ========================================================
       TABLE
    ======================================================== */

    function renderTable(records) {
        if (!tableBody) {
            return;
        }

        tableBody.innerHTML = "";

        records.forEach((record, index) => {
            const row = document.createElement("tr");

            const statusClass = record.status === "PASS"
                ? "pass"
                : record.status === "FAIL"
                    ? "fail"
                    : "";

            row.innerHTML = `
                <td>${index + 1}</td>

                <td>
                    ${escapeHtml(truncate(record.question, 80))}
                </td>

                <td class="score">
                    ${formatNumber(record.overall_score)}%
                </td>

                <td>
                    ${formatNumber(record.marks)}
                    /
                    ${formatNumber(record.max_marks)}
                </td>

                <td class="${statusClass}">
                    ${escapeHtml(record.status)}
                </td>

                <td>
                    <button
                        type="button"
                        class="view-btn"
                        data-index="${index}"
                    >
                        View
                    </button>
                </td>
            `;

            tableBody.appendChild(row);
        });

        tableBody.querySelectorAll(".view-btn").forEach(button => {
            button.addEventListener("click", () => {
                const index = Number(button.dataset.index);
                const record = currentResults[index];

                if (record) {
                    openModal(record);
                }
            });
        });
    }

    /* ========================================================
       MODAL
    ======================================================== */

    function openModal(record) {
        if (!modal) {
            return;
        }

        setText("modalStudent", record.student_id);

        setText(
            "modalScore",
            `${formatNumber(record.overall_score)}%`
        );

        setText(
            "modalMarks",
            `${formatNumber(record.marks)} / ${formatNumber(record.max_marks)}`
        );

        setText(
            "modalSemantic",
            `${formatNumber(record.semantic_score)}%`
        );

        setText(
            "modalKeyword",
            `${formatNumber(record.keyword_score)}%`
        );

        setText(
            "modalConcept",
            `${formatNumber(record.concept_score)}%`
        );

        setText(
            "modalOverlap",
            `${formatNumber(record.overlap)}%`
        );

        setText(
            "modalConfidence",
            `${formatNumber(record.confidence)}%`
        );

        setText(
            "modalQuestion",
            record.question,
            "Question unavailable"
        );

        setText(
            "modalExpectedAnswer",
            record.expected_answer,
            "Not available"
        );

        setText(
            "modalStudentAnswer",
            record.student_answer,
            "Not available"
        );

        setText(
            "modalFeedback",
            record.feedback,
            "No feedback available."
        );

        setText(
            "modalAnomaly",
            record.anomaly,
            "No anomaly detected."
        );

        modal.style.display = "block";
        document.body.style.overflow = "hidden";
    }

    function closeResultModal() {
        if (!modal) {
            return;
        }

        modal.style.display = "none";
        document.body.style.overflow = "";
    }

    /* ========================================================
       EVENTS
    ======================================================== */

    if (loadButton) {
        loadButton.addEventListener("click", loadResults);
    }

    if (refreshButton) {
        refreshButton.addEventListener("click", loadResults);
    }

    if (studentInput) {
        studentInput.addEventListener("keydown", event => {
            if (event.key === "Enter") {
                loadResults();
            }
        });
    }

    if (closeModal) {
        closeModal.addEventListener("click", closeResultModal);
    }

    if (modal) {
        modal.addEventListener("click", event => {
            if (event.target === modal) {
                closeResultModal();
            }
        });
    }

    document.addEventListener("keydown", event => {
        if (event.key === "Escape") {
            closeResultModal();
        }
    });

    /* ========================================================
       INITIAL LOAD
    ======================================================== */

    const initialStudentId = getStudentId();

    if (initialStudentId && studentInput) {
        studentInput.value = initialStudentId;
        loadResults();
    }
});