
"use strict";

document.addEventListener("DOMContentLoaded", function () {

    // ========================================================
    // ELEMENTS
    // ========================================================

    const uploadForm = document.getElementById("uploadForm");
    const fileInput = document.getElementById("fileInput");
    const uploadArea = document.getElementById("uploadArea");

    const filePreview = document.getElementById("filePreview");
    const fileName = document.getElementById("fileName");
    const fileSize = document.getElementById("fileSize");
    const removeFileButton = document.getElementById("removeFile");

    const openCameraButton = document.getElementById("openCameraButton");
    const stopCameraButton = document.getElementById("stopCameraButton");
    const captureButton = document.getElementById("captureButton");
    const retakeButton = document.getElementById("retakeButton");

    const cameraPanel = document.getElementById("cameraPanel");
    const cameraVideo = document.getElementById("cameraVideo");
    const cameraCanvas = document.getElementById("cameraCanvas");
    const scanPreviewImage = document.getElementById("scanPreviewImage");

    const uploadButton = document.getElementById("uploadButton");

    const progressContainer = document.getElementById("progressContainer");
    const progressLabel = document.getElementById("progressLabel");
    const progressPercent = document.getElementById("progressPercent");
    const progressFill = document.getElementById("progressFill");

    const messageBox = document.getElementById("messageBox");

    const resultSection = document.getElementById("resultSection");
    const submissionIdValue = document.getElementById("submissionIdValue");
    const processingStatusValue = document.getElementById("processingStatusValue");
    const answerCountValue = document.getElementById("answerCountValue");
    const ocrTextOutput = document.getElementById("ocrTextOutput");

    const evaluationResult = document.getElementById("evaluationResult");
    const evaluationMarks = document.getElementById("evaluationMarks");
    const evaluationScore = document.getElementById("evaluationScore");
    const evaluationId = document.getElementById("evaluationId");
    const evaluationFeedback = document.getElementById("evaluationFeedback");


    // ========================================================
    // STATE
    // ========================================================

    let selectedFile = null;
    let cameraStream = null;
    let capturedFile = null;
    let uploading = false;


    // ========================================================
    // HELPERS
    // ========================================================

    function showMessage(message, type) {
        messageBox.textContent = message;
        messageBox.className = "message " + (type || "info");
    }

    function clearMessage() {
        messageBox.textContent = "";
        messageBox.className = "message";
    }

    function formatBytes(bytes) {
        if (!Number.isFinite(bytes) || bytes < 0) {
            return "Unknown size";
        }

        if (bytes < 1024) {
            return bytes + " B";
        }

        if (bytes < 1024 * 1024) {
            return (bytes / 1024).toFixed(1) + " KB";
        }

        return (bytes / (1024 * 1024)).toFixed(2) + " MB";
    }

    function setProgress(percent, label) {
        const safePercent = Math.max(0, Math.min(100, percent));

        progressContainer.style.display = "block";
        progressFill.style.width = safePercent + "%";
        progressPercent.textContent = Math.round(safePercent) + "%";

        if (label) {
            progressLabel.textContent = label;
        }
    }

    function resetProgress() {
        progressContainer.style.display = "none";
        progressFill.style.width = "0%";
        progressPercent.textContent = "0%";
        progressLabel.textContent = "Processing...";
    }

    function validateFile(file) {
        if (!file) {
            return "Please select or scan an answer sheet.";
        }

        const extension = file.name.split(".").pop().toLowerCase();

        const allowed = ["png", "jpg", "jpeg", "pdf"];

        if (!allowed.includes(extension)) {
            return "Unsupported file type. Select a PDF, PNG, JPG or JPEG file.";
        }

        if (file.size <= 0) {
            return "The selected file is empty.";
        }

        return "";
    }

    function setSelectedFile(file) {
        const error = validateFile(file);

        if (error) {
            selectedFile = null;
            capturedFile = null;
            fileInput.value = "";
            filePreview.style.display = "none";

            showMessage(error, "error");
            return false;
        }

        selectedFile = file;
        capturedFile = null;

        fileInput.value = "";

        fileName.textContent = file.name;
        fileSize.textContent = formatBytes(file.size);

        filePreview.style.display = "block";

        clearMessage();

        return true;
    }

    function clearSelectedFile() {
        selectedFile = null;
        capturedFile = null;

        fileInput.value = "";

        filePreview.style.display = "none";
        fileName.textContent = "";
        fileSize.textContent = "";

        scanPreviewImage.removeAttribute("src");
        scanPreviewImage.hidden = true;

        cameraVideo.style.display = "block";
        captureButton.hidden = false;
        retakeButton.hidden = true;
    }

    function readJSON(text) {
        try {
            return text ? JSON.parse(text) : {};
        } catch (error) {
            throw new Error(
                "The server returned an invalid response. Check the Flask logs."
            );
        }
    }


    // ========================================================
    // FILE PICKER
    // ========================================================

    fileInput.addEventListener("change", function () {
        const file = fileInput.files && fileInput.files[0];

        if (file) {
            stopCamera(false);
            setSelectedFile(file);
        }
    });

    removeFileButton.addEventListener("click", function () {
        clearSelectedFile();
        clearMessage();
    });


    // ========================================================
    // DRAG AND DROP
    // ========================================================

    uploadArea.addEventListener("dragover", function (event) {
        event.preventDefault();
        uploadArea.classList.add("dragover");
    });

    uploadArea.addEventListener("dragleave", function () {
        uploadArea.classList.remove("dragover");
    });

    uploadArea.addEventListener("drop", function (event) {
        event.preventDefault();
        uploadArea.classList.remove("dragover");

        const file = event.dataTransfer.files &&
            event.dataTransfer.files[0];

        if (file) {
            stopCamera(false);
            setSelectedFile(file);
        }
    });


    // ========================================================
    // CAMERA
    // ========================================================

    async function openCamera() {
        if (!navigator.mediaDevices ||
            !navigator.mediaDevices.getUserMedia) {

            showMessage(
                "Camera access is unavailable in this browser. " +
                "Use localhost, allow camera permission, or upload an image.",
                "error"
            );

            return;
        }

        try {
            clearMessage();

            stopCamera(false);

            cameraPanel.style.display = "block";
            openCameraButton.disabled = true;

            cameraStream = await navigator.mediaDevices.getUserMedia({
                audio: false,
                video: {
                    facingMode: {
                        ideal: "environment"
                    }
                }
            });

            cameraVideo.srcObject = cameraStream;
            cameraVideo.style.display = "block";

            scanPreviewImage.hidden = true;

            captureButton.disabled = false;
            stopCameraButton.disabled = false;

            await cameraVideo.play();

            showMessage(
                "Camera ready. Position the answer sheet and capture it.",
                "info"
            );

        } catch (error) {
            stopCamera(false);

            let message = "Unable to open the camera.";

            if (error && error.name === "NotAllowedError") {
                message = "Camera permission was denied. Allow camera access in your browser settings.";
            } else if (error && error.name === "NotFoundError") {
                message = "No camera was found on this device.";
            } else if (error && error.name === "NotReadableError") {
                message = "The camera may already be in use by another application.";
            }

            showMessage(message, "error");

            console.error("Camera error:", error);
        }
    }

    function stopCamera(showStatus) {
        if (cameraStream) {
            cameraStream.getTracks().forEach(function (track) {
                track.stop();
            });

            cameraStream = null;
        }

        cameraVideo.srcObject = null;

        openCameraButton.disabled = false;
        stopCameraButton.disabled = true;
        captureButton.disabled = true;

        if (showStatus) {
            showMessage("Camera stopped.", "info");
        }
    }

    async function capturePhoto() {
        if (!cameraStream ||
            !cameraVideo.videoWidth ||
            !cameraVideo.videoHeight) {

            showMessage(
                "The camera is not ready. Wait a moment and try again.",
                "error"
            );

            return;
        }

        const width = cameraVideo.videoWidth;
        const height = cameraVideo.videoHeight;

        cameraCanvas.width = width;
        cameraCanvas.height = height;

        const context = cameraCanvas.getContext("2d");

        if (!context) {
            showMessage(
                "Unable to capture the image in this browser.",
                "error"
            );

            return;
        }

        context.drawImage(
            cameraVideo,
            0,
            0,
            width,
            height
        );

        cameraCanvas.toBlob(function (blob) {
            if (!blob) {
                showMessage(
                    "Could not create the scanned image. Try again.",
                    "error"
                );

                return;
            }

            capturedFile = new File(
                [blob],
                "scanned_answer_sheet_" + Date.now() + ".jpg",
                {
                    type: "image/jpeg",
                    lastModified: Date.now()
                }
            );

            const accepted = setSelectedFile(capturedFile);

            if (!accepted) {
                capturedFile = null;
                return;
            }

            const previewURL = URL.createObjectURL(blob);

            scanPreviewImage.src = previewURL;
            scanPreviewImage.hidden = false;

            cameraVideo.style.display = "none";

            captureButton.hidden = true;
            retakeButton.hidden = false;

            showMessage(
                "Scan captured successfully. You can retake it or process it.",
                "success"
            );

        }, "image/jpeg", 0.92);
    }

    async function retakePhoto() {
        if (!cameraStream) {
            await openCamera();
            return;
        }

        clearSelectedFile();

        cameraVideo.style.display = "block";

        captureButton.hidden = false;
        retakeButton.hidden = true;

        captureButton.disabled = false;

        showMessage(
            "Camera ready. Capture the answer sheet again.",
            "info"
        );
    }

    openCameraButton.addEventListener("click", openCamera);

    stopCameraButton.addEventListener("click", function () {
        stopCamera(true);
    });

    captureButton.addEventListener("click", capturePhoto);

    retakeButton.addEventListener("click", retakePhoto);


    // ========================================================
    // UPLOAD REQUEST
    // ========================================================

    function uploadFile(file, formData) {
        return new Promise(function (resolve, reject) {
            const xhr = new XMLHttpRequest();

            xhr.open(
                "POST",
                "/api/upload/answer-sheet",
                true
            );

            xhr.setRequestHeader(
                "Accept",
                "application/json"
            );

            xhr.upload.addEventListener("progress", function (event) {
                if (event.lengthComputable) {
                    const percent = (event.loaded / event.total) * 70;

                    setProgress(
                        percent,
                        "Uploading answer sheet..."
                    );
                }
            });

            xhr.addEventListener("load", function () {
                try {
                    const data = readJSON(xhr.responseText);

                    if (xhr.status < 200 || xhr.status >= 300) {
                        reject(new Error(
                            data.error ||
                            "Upload failed with status " + xhr.status
                        ));

                        return;
                    }

                    if (!data.success) {
                        reject(new Error(
                            data.error || "Upload failed."
                        ));

                        return;
                    }

                    resolve(data);

                } catch (error) {
                    reject(error);
                }
            });

            xhr.addEventListener("error", function () {
                reject(new Error(
                    "Network error. Check that the Flask server is running."
                ));
            });

            xhr.addEventListener("abort", function () {
                reject(new Error("Upload was cancelled."));
            });

            xhr.send(formData);
        });
    }


    // ========================================================
    // AI EVALUATION REQUEST
    // ========================================================

    async function evaluateAnswer(ocrText) {
        const question = document.getElementById("question").value.trim();
        const expectedAnswer = document.getElementById("expectedAnswer").value.trim();
        const rubric = document.getElementById("rubric").value.trim();

        const studentId = document.getElementById("studentId").value.trim();
        const examId = document.getElementById("examId").value.trim();
        const questionId = document.getElementById("questionId").value.trim();

        const maxMarks = Number(
            document.getElementById("maxMarks").value
        );

        if (!question || !expectedAnswer) {
            return {
                skipped: true,
                message: (
                    "OCR completed. Enter the Question and Expected Answer " +
                    "to run AI evaluation."
                )
            };
        }

        if (!ocrText || !ocrText.trim()) {
            return {
                skipped: true,
                message: (
                    "AI evaluation was skipped because OCR did not extract text."
                )
            };
        }

        if (!Number.isFinite(maxMarks) || maxMarks <= 0) {
            throw new Error("Maximum marks must be greater than zero.");
        }

        const payload = {
            question: question,
            expected_answer: expectedAnswer,
            student_answer: ocrText,
            max_marks: maxMarks,
            rubric: rubric,
            student_id: studentId || "demo-student"
        };

        if (examId) {
            payload.exam_id = Number(examId);
        }

        if (questionId) {
            payload.question_id = Number(questionId);
        }

        setProgress(80, "Running AI evaluation...");

        const response = await fetch(
            "/api/evaluation/evaluate",
            {
                method: "POST",
                headers: {
                    "Content-Type": "application/json",
                    "Accept": "application/json"
                },
                body: JSON.stringify(payload)
            }
        );

        const responseText = await response.text();
        const data = readJSON(responseText);

        if (!response.ok || data.success === false) {
            throw new Error(
                data.error ||
                data.message ||
                "AI evaluation request failed."
            );
        }

        return {
            skipped: false,
            data: data
        };
    }


    // ========================================================
    // DISPLAY RESULTS
    // ========================================================

    function displayUploadResults(data) {
        resultSection.hidden = false;

        submissionIdValue.textContent =
            data.submission_id === null ||
            data.submission_id === undefined
                ? "Not saved"
                : String(data.submission_id);

        processingStatusValue.textContent =
            data.status || "Processed";

        answerCountValue.textContent =
            String(data.answer_count || 0);

        ocrTextOutput.textContent =
            data.ocr_text || "No text was extracted by OCR.";
    }

    function displayEvaluationResults(result) {
        evaluationResult.hidden = false;

        const data = result.data || {};

        const marks = data.marks !== undefined
            ? data.marks
            : data.awarded_marks;

        const maxMarks = data.max_marks !== undefined
            ? data.max_marks
            : document.getElementById("maxMarks").value;

        const score = data.overall_score !== undefined
            ? data.overall_score
            : data.score;

        evaluationMarks.textContent =
            marks === undefined || marks === null
                ? "—"
                : String(marks) + " / " + String(maxMarks);

        evaluationScore.textContent =
            score === undefined || score === null
                ? "—"
                : String(score) + "%";

        evaluationId.textContent =
            data.evaluation_id === undefined ||
            data.evaluation_id === null
                ? "—"
                : String(data.evaluation_id);

        let feedback = data.feedback;

        if (Array.isArray(feedback)) {
            feedback = feedback.join("\n");
        } else if (feedback && typeof feedback === "object") {
            feedback = JSON.stringify(feedback, null, 2);
        }

        evaluationFeedback.textContent =
            feedback === undefined || feedback === null || feedback === ""
                ? "No feedback returned by the evaluation API."
                : String(feedback);
    }


    // ========================================================
    // FORM SUBMISSION
    // ========================================================

    uploadForm.addEventListener("submit", async function (event) {
        event.preventDefault();

        if (uploading) {
            return;
        }

        clearMessage();

        const file = selectedFile ||
            (fileInput.files && fileInput.files[0]);

        const validationError = validateFile(file);

        if (validationError) {
            showMessage(validationError, "error");
            return;
        }

        const studentId = document.getElementById("studentId").value.trim();

        if (!studentId) {
            showMessage("Please enter a Student ID.", "error");
            return;
        }

        const maxMarks = Number(
            document.getElementById("maxMarks").value
        );

        if (!Number.isFinite(maxMarks) || maxMarks <= 0) {
            showMessage(
                "Maximum marks must be greater than zero.",
                "error"
            );

            return;
        }

        const formData = new FormData();

        formData.append("file", file);
        formData.append("student_id", studentId);

        const examId = document.getElementById("examId").value.trim();
        const questionId = document.getElementById("questionId").value.trim();

        if (examId) {
            formData.append("exam_id", examId);
        }

        if (questionId) {
            formData.append("question_id", questionId);
        }

        uploading = true;

        uploadButton.disabled = true;
        openCameraButton.disabled = true;
        captureButton.disabled = true;

        resultSection.hidden = true;
        evaluationResult.hidden = true;

        setProgress(0, "Preparing upload...");

        try {
            const uploadResult = await uploadFile(file, formData);

            setProgress(75, "OCR processing completed...");

            displayUploadResults(uploadResult);

            const ocrText = uploadResult.ocr_text || "";

            try {
                const evaluation = await evaluateAnswer(ocrText);

                if (evaluation.skipped) {
                    setProgress(100, "Upload and OCR completed.");

                    showMessage(
                        uploadResult.message + " " + evaluation.message,
                        "success"
                    );
                } else {
                    displayEvaluationResults(evaluation);

                    setProgress(100, "AI evaluation completed.");

                    showMessage(
                        "Answer sheet uploaded and AI evaluation completed successfully.",
                        "success"
                    );
                }

            } catch (evaluationError) {
                setProgress(100, "Upload completed; evaluation failed.");

                showMessage(
                    "Upload/OCR completed, but AI evaluation failed: " +
                    evaluationError.message,
                    "error"
                );

                console.error(
                    "AI evaluation error:",
                    evaluationError
                );
            }

        } catch (error) {
            showMessage(
                error.message || "Could not process the answer sheet.",
                "error"
            );

            console.error(
                "Answer sheet processing error:",
                error
            );

        } finally {
            uploading = false;

            uploadButton.disabled = false;
            openCameraButton.disabled = false;

            if (cameraStream) {
                captureButton.disabled = false;
            } else {
                captureButton.disabled = true;
            }

            resetProgress();
        }
    });


    // ========================================================
    // CLEANUP CAMERA ON PAGE EXIT
    // ========================================================

    window.addEventListener("pagehide", function () {
        stopCamera(false);
    });

});

