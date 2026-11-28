document.addEventListener("DOMContentLoaded", () => {
    "use strict";

    /* =========================================================
       API
       ========================================================= */

    const API_URL = "/api/evaluation/evaluate";


    /* =========================================================
       FORM ELEMENTS
       ========================================================= */

    const form = document.getElementById("evaluationForm");

    const studentId = document.getElementById("studentId");
    const maxMarks = document.getElementById("maxMarks");

    const question = document.getElementById("question");
    const expectedAnswer = document.getElementById("expectedAnswer");
    const studentAnswer = document.getElementById("studentAnswer");
    const rubric = document.getElementById("rubric");

    const evaluateBtn = document.getElementById("evaluateBtn");
    const evaluateBtnText = document.getElementById("evaluateBtnText");
    const evaluateIcon = document.getElementById("evaluateIcon");

    const clearBtn = document.getElementById("clearBtn");

    const loading = document.getElementById("evaluationLoading");
    const loadingText = document.getElementById("loadingText");

    const errorBox = document.getElementById("evaluationError");


    /* =========================================================
       RESULT ELEMENTS
       ========================================================= */

    const resultEmpty = document.getElementById("resultEmpty");
    const resultData = document.getElementById("resultData");

    const resultStatus = document.getElementById("resultStatus");

    const overallScore = document.getElementById("overallScore");
    const marksObtained = document.getElementById("marksObtained");
    const marksMaximum = document.getElementById("marksMaximum");

    const semanticScore = document.getElementById("semanticScore");
    const keywordScore = document.getElementById("keywordScore");
    const conceptScore = document.getElementById("conceptScore");
    const confidenceScore = document.getElementById("confidenceScore");

    const feedback = document.getElementById("feedback");
    const anomaly = document.getElementById("anomaly");

    const resultStudent = document.getElementById("resultStudent");
    const resultMaxMarks = document.getElementById("resultMaxMarks");

    const evaluationId = document.getElementById("evaluationId");
    const evaluationResultStatus =
        document.getElementById("evaluationResultStatus");

    const performanceMessage =
        document.getElementById("performanceMessage");

    const scoreRing = document.getElementById("scoreRing");


    /* =========================================================
       HELPER FUNCTIONS
       ========================================================= */

    function safeString(value, fallback = "") {

        if (value === null || value === undefined) {
            return fallback;
        }

        if (typeof value === "string") {
            return value;
        }

        if (typeof value === "object") {

            return (
                value.message ||
                value.text ||
                value.status ||
                value.result ||
                JSON.stringify(value)
            );
        }

        return String(value);
    }


    function toNumber(value, fallback = 0) {

        const number = Number(value);

        return Number.isFinite(number)
            ? number
            : fallback;
    }


    function formatScore(value) {

        const score = toNumber(value, 0);

        return `${Math.round(score)}%`;
    }


    function showError(message) {

        console.error("Evaluation Error:", message);

        if (!errorBox) {
            alert(message || "Evaluation failed.");
            return;
        }

        errorBox.textContent =
            message || "Evaluation failed.";

        errorBox.style.display = "block";
        errorBox.classList.add("show");
    }


    function hideError() {

        if (!errorBox) {
            return;
        }

        errorBox.textContent = "";
        errorBox.style.display = "none";
        errorBox.classList.remove("show");
    }


    /* =========================================================
       LOADING
       ========================================================= */

    function setLoading(isLoading) {

        if (evaluateBtn) {
            evaluateBtn.disabled = isLoading;
        }

        if (isLoading) {

            if (evaluateBtnText) {
                evaluateBtnText.textContent = "AI Evaluating...";
            }

            if (evaluateIcon) {
                evaluateIcon.textContent = "⏳";
            }

            if (loading) {
                loading.style.display = "flex";
                loading.classList.add("show");
            }

            if (loadingText) {
                loadingText.textContent =
                    "AI is analyzing the student's answer...";
            }

        } else {

            if (evaluateBtnText) {
                evaluateBtnText.textContent = "Evaluate Answer";
            }

            if (evaluateIcon) {
                evaluateIcon.textContent = "✨";
            }

            if (loading) {
                loading.style.display = "none";
                loading.classList.remove("show");
            }
        }
    }


    /* =========================================================
       VALIDATION
       ========================================================= */

    function validateForm() {

        const student =
            studentId?.value?.trim() || "";

        const questionText =
            question?.value?.trim() || "";

        const expectedText =
            expectedAnswer?.value?.trim() || "";

        const studentText =
            studentAnswer?.value?.trim() || "";

        const max =
            Number(maxMarks?.value);


        if (!student) {

            return {
                valid: false,
                message: "Please enter Student ID."
            };
        }


        if (!Number.isFinite(max) || max <= 0) {

            return {
                valid: false,
                message: "Maximum marks must be greater than 0."
            };
        }


        if (!questionText) {

            return {
                valid: false,
                message: "Please enter the question."
            };
        }


        if (expectedText.length < 2) {

            return {
                valid: false,
                message: "Please enter the expected/model answer."
            };
        }


        if (studentText.length < 2) {

            return {
                valid: false,
                message: "Please enter the student's answer."
            };
        }


        return {
            valid: true,
            message: ""
        };
    }


    /* =========================================================
       RESET RESULT
       ========================================================= */

    function resetResult() {

        if (resultEmpty) {
            resultEmpty.style.display = "block";
        }

        if (resultData) {
            resultData.style.display = "none";
        }

        if (resultStatus) {

            resultStatus.textContent = "Waiting";

            resultStatus.classList.remove("success");
        }

        if (overallScore) {
            overallScore.textContent = "0%";
        }

        if (marksObtained) {
            marksObtained.textContent = "0";
        }

        if (marksMaximum) {
            marksMaximum.textContent = "0";
        }

        if (semanticScore) {
            semanticScore.textContent = "0%";
        }

        if (keywordScore) {
            keywordScore.textContent = "0%";
        }

        if (conceptScore) {
            conceptScore.textContent = "0%";
        }

        if (confidenceScore) {
            confidenceScore.textContent = "0%";
        }

        if (feedback) {
            feedback.textContent = "";
            feedback.classList.remove("active");
        }

        if (anomaly) {
            anomaly.textContent = "—";
            anomaly.classList.remove("safe", "warning");
        }

        if (evaluationId) {
            evaluationId.textContent = "—";
        }

        if (evaluationResultStatus) {
            evaluationResultStatus.textContent = "Waiting";
        }

        if (performanceMessage) {
            performanceMessage.textContent = "";
        }

        if (scoreRing) {
            scoreRing.classList.remove(
                "good",
                "medium",
                "low"
            );
        }
    }


    /* =========================================================
       SHOW RESULT
       ========================================================= */

    function showResult(data) {

        console.log("AI Evaluation Response:", data);


        if (!data || typeof data !== "object") {

            throw new Error(
                "Invalid response received from evaluation server."
            );
        }


        /*
         * Backend can return:
         *
         * {
         *   success: true,
         *   result: {...}
         * }
         *
         * OR
         *
         * {
         *   success: true,
         *   evaluation: {...}
         * }
         *
         * OR directly the evaluation object.
         */

        const result =
            data.result ||
            data.evaluation ||
            data;


        if (!result || typeof result !== "object") {

            throw new Error(
                "Evaluation result is missing from server response."
            );
        }


        /* =====================================================
           SCORES
           ===================================================== */

        const semantic = toNumber(
            result.semantic_score ??
            result.semantic ??
            result.semanticSimilarity ??
            0
        );

        const keyword = toNumber(
            result.keyword_score ??
            result.keyword ??
            0
        );

        const concept = toNumber(
            result.concept_score ??
            result.concept ??
            0
        );

        const overall = toNumber(
            result.overall_score ??
            result.overall ??
            result.score ??
            0
        );


        /* =====================================================
           MAX MARKS
           ===================================================== */

        const max = toNumber(
            result.max_marks ??
            maxMarks?.value ??
            10
        );


        /* =====================================================
           OBTAINED MARKS
           ===================================================== */

        let marks = toNumber(
            result.marks ??
            result.obtained_marks ??
            result.marks_obtained,
            NaN
        );


        /*
         * If backend doesn't send marks,
         * calculate them from overall score.
         */

        if (!Number.isFinite(marks)) {

            marks = (overall / 100) * max;
        }


        /* =====================================================
           CONFIDENCE
           ===================================================== */

        const confidence = toNumber(
            result.confidence ??
            result.confidence_score ??
            overall
        );


        /* =====================================================
           FEEDBACK
           ===================================================== */

        let feedbackText = safeString(
            result.feedback ??
            result.ai_feedback ??
            result.message,
            "Evaluation completed successfully."
        );


        /*
         * IMPORTANT:
         * Prevent:
         *
         * feedback.replace is not a function
         *
         * We use textContent, so HTML injection is also avoided.
         */


        /* =====================================================
           ANOMALY
           ===================================================== */

        let anomalyValue = safeString(
            result.anomaly ??
            result.anomaly_status ??
            result.anomaly_detection,
            "No anomaly detected."
        );


        /* =====================================================
           EVALUATION ID
           ===================================================== */

        const id =
            result.evaluation_id ??
            result.id ??
            data.evaluation_id ??
            data.id ??
            "Saved";


        /* =====================================================
           UPDATE SCORES
           ===================================================== */

        if (overallScore) {
            overallScore.textContent =
                formatScore(overall);
        }


        if (marksObtained) {

            marksObtained.textContent =
                marks.toFixed(2).replace(/\.00$/, "");
        }


        if (marksMaximum) {
            marksMaximum.textContent = max;
        }


        if (semanticScore) {
            semanticScore.textContent =
                formatScore(semantic);
        }


        if (keywordScore) {
            keywordScore.textContent =
                formatScore(keyword);
        }


        if (conceptScore) {
            conceptScore.textContent =
                formatScore(concept);
        }


        if (confidenceScore) {
            confidenceScore.textContent =
                formatScore(confidence);
        }


        /* =====================================================
           FEEDBACK
           ===================================================== */

        if (feedback) {

            feedback.textContent = feedbackText;

            feedback.classList.add("active");
        }


        /* =====================================================
           ANOMALY
           ===================================================== */

        if (anomaly) {

            anomaly.textContent = anomalyValue;

            anomaly.classList.remove(
                "safe",
                "warning"
            );


            const anomalyLower =
                anomalyValue.toLowerCase();


            const isSafe =
                anomalyLower.includes("no anomaly") ||
                anomalyLower.includes("normal") ||
                anomalyLower.includes("safe") ||
                anomalyLower.includes("false") ||
                anomalyLower.includes("not detected");


            if (isSafe) {

                anomaly.classList.add("safe");

            } else {

                anomaly.classList.add("warning");
            }
        }


        /* =====================================================
           STUDENT
           ===================================================== */

        if (resultStudent) {

            resultStudent.textContent =
                safeString(
                    result.student_id ??
                    studentId?.value,
                    "—"
                );
        }


        /* =====================================================
           MAX MARKS
           ===================================================== */

        if (resultMaxMarks) {
            resultMaxMarks.textContent = max;
        }


        /* =====================================================
           EVALUATION ID
           ===================================================== */

        if (evaluationId) {
            evaluationId.textContent =
                safeString(id, "Saved");
        }


        /* =====================================================
           STATUS
           ===================================================== */

        if (evaluationResultStatus) {
            evaluationResultStatus.textContent =
                "Completed";
        }


        if (resultStatus) {

            resultStatus.textContent =
                "Completed";

            resultStatus.classList.add("success");
        }


        /* =====================================================
           PERFORMANCE MESSAGE
           ===================================================== */

        if (performanceMessage) {

            let message =
                "Evaluation completed.";

            if (overall >= 85) {

                message =
                    "Excellent answer. Strong understanding of the expected concepts.";

            } else if (overall >= 70) {

                message =
                    "Good answer. Most important concepts are covered.";

            } else if (overall >= 50) {

                message =
                    "Average answer. Some important concepts need improvement.";

            } else {

                message =
                    "The answer needs significant improvement and better concept coverage.";
            }

            performanceMessage.textContent = message;
        }


        /* =====================================================
           SCORE RING
           ===================================================== */

        if (scoreRing) {

            scoreRing.classList.remove(
                "good",
                "medium",
                "low"
            );


            if (overall >= 70) {

                scoreRing.classList.add("good");

            } else if (overall >= 50) {

                scoreRing.classList.add("medium");

            } else {

                scoreRing.classList.add("low");
            }
        }


        /* =====================================================
           SHOW RESULT PANEL
           ===================================================== */

        if (resultEmpty) {
            resultEmpty.style.display = "none";
        }

        if (resultData) {
            resultData.style.display = "block";
        }


        /* =====================================================
           SCROLL TO RESULT
           ===================================================== */

        if (resultData) {

            setTimeout(() => {

                resultData.scrollIntoView({
                    behavior: "smooth",
                    block: "nearest"
                });

            }, 100);
        }
    }


    /* =========================================================
       MAIN EVALUATION
       ========================================================= */

    async function evaluateAnswer() {

        hideError();


        /* =====================================================
           VALIDATE
           ===================================================== */

        const validation =
            validateForm();


        if (!validation.valid) {

            showError(
                validation.message
            );

            return;
        }


        /* =====================================================
           BACKEND PAYLOAD
           ===================================================== */

        const payload = {

            student_id:
                studentId.value.trim(),

            question:
                question.value.trim(),

            expected_answer:
                expectedAnswer.value.trim(),

            student_answer:
                studentAnswer.value.trim(),

            max_marks:
                Number(maxMarks.value),

            rubric:
                rubric
                    ? rubric.value.trim()
                    : "",

            exam_id:
                null,

            question_id:
                null
        };


        console.log(
            "Sending evaluation request:",
            payload
        );


        setLoading(true);


        try {

            /* =================================================
               SEND REQUEST
               ================================================= */

            const response =
                await fetch(
                    API_URL,
                    {
                        method: "POST",

                        headers: {
                            "Content-Type":
                                "application/json",

                            "Accept":
                                "application/json"
                        },

                        body:
                            JSON.stringify(payload)
                    }
                );


            console.log(
                "Evaluation HTTP Status:",
                response.status
            );


            /* =================================================
               READ RESPONSE
               ================================================= */

            const contentType =
                response.headers.get(
                    "content-type"
                ) || "";


            let data;


            if (
                contentType.includes(
                    "application/json"
                )
            ) {

                data =
                    await response.json();

            } else {

                const text =
                    await response.text();

                console.error(
                    "Non-JSON response:",
                    text
                );

                throw new Error(
                    `Server returned HTTP ${response.status}. Expected JSON response.`
                );
            }


            console.log(
                "Evaluation API Response:",
                data
            );


            /* =================================================
               SERVER ERROR
               ================================================= */

            if (!response.ok) {

                let message =
                    data?.error ||
                    data?.message ||
                    data?.detail ||
                    "Evaluation failed on the server.";


                message =
                    safeString(
                        message,
                        "Evaluation failed on the server."
                    );


                throw new Error(message);
            }


            /* =================================================
               BACKEND SUCCESS CHECK
               ================================================= */

            if (
                data?.success === false ||
                data?.status === "error"
            ) {

                let message =
                    data?.error ||
                    data?.message ||
                    "Evaluation failed.";


                message =
                    safeString(
                        message,
                        "Evaluation failed."
                    );


                throw new Error(message);
            }


            /* =================================================
               DISPLAY RESULT
               ================================================= */

            showResult(data);


        } catch (error) {

            console.error(
                "Evaluation request failed:",
                error
            );


            showError(
                error?.message ||
                "Unable to connect to the AI evaluation server."
            );


        } finally {

            setLoading(false);
        }
    }


    /* =========================================================
       FORM SUBMIT
       ========================================================= */

    if (form) {

        form.addEventListener(
            "submit",
            (event) => {

                event.preventDefault();

                evaluateAnswer();
            }
        );
    }


    /* =========================================================
       DIRECT BUTTON CLICK
       ========================================================= */

    if (evaluateBtn) {

        evaluateBtn.addEventListener(
            "click",
            (event) => {

                /*
                 * If the button is type="submit",
                 * the form submit handler will execute.
                 *
                 * If it is not a submit button,
                 * evaluate directly.
                 */

                if (
                    evaluateBtn.type !== "submit"
                ) {

                    event.preventDefault();

                    evaluateAnswer();
                }
            }
        );
    }


    /* =========================================================
       CLEAR BUTTON
       ========================================================= */

    if (clearBtn) {

        clearBtn.addEventListener(
            "click",
            (event) => {

                event.preventDefault();

                hideError();

                resetResult();


                if (studentId) {
                    studentId.value = "";
                }


                if (maxMarks) {
                    maxMarks.value = "10";
                }


                if (question) {
                    question.value = "";
                }


                if (expectedAnswer) {
                    expectedAnswer.value = "";
                }


                if (studentAnswer) {
                    studentAnswer.value = "";
                }


                if (rubric) {
                    rubric.value = "";
                }


                /*
                 * Remove browser validation messages
                 */

                if (form) {
                    form.classList.remove("was-validated");
                }
            }
        );
    }


    /* =========================================================
       CHARACTER COUNTERS
       ========================================================= */

    function setupCounter(element, counterId) {

        if (!element) {
            return;
        }

        const counter =
            document.getElementById(counterId);

        if (!counter) {
            return;
        }


        const updateCounter = () => {

            counter.textContent =
                `${element.value.length} characters`;
        };


        element.addEventListener(
            "input",
            updateCounter
        );


        updateCounter();
    }


    setupCounter(
        question,
        "questionCounter"
    );

    setupCounter(
        expectedAnswer,
        "expectedAnswerCounter"
    );

    setupCounter(
        studentAnswer,
        "studentAnswerCounter"
    );

    setupCounter(
        rubric,
        "rubricCounter"
    );


    /* =========================================================
       INITIAL STATE
       ========================================================= */

    resetResult();

    console.log(
        "✅ AI Evaluation JS loaded successfully."
    );

});