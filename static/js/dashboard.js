/* ================================================================
   EXAMAI OSM DASHBOARD
   AI-DRIVEN EXAMINATION & ON-SCREEN MARKING
================================================================ */


/* ================================================================
   API ENDPOINTS
================================================================ */

const DASHBOARD_API = "/api/analytics/dashboard";
const AI_STATUS_API = "/api/ai/status";
const SYSTEM_HEALTH_API = "/api/system/health";

const REFRESH_INTERVAL = 30000;


/* ================================================================
   DOM HELPER
================================================================ */

function getElement(id) {
    return document.getElementById(id);
}


/* ================================================================
   SAFE NUMBER
================================================================ */

function safeNumber(value, fallback = 0) {

    const number = Number(value);

    return Number.isFinite(number)
        ? number
        : fallback;
}


/* ================================================================
   SAFE TEXT
================================================================ */

function safeText(value, fallback = "") {

    if (
        value === null ||
        value === undefined
    ) {
        return fallback;
    }

    return String(value);
}


/* ================================================================
   FORMAT NUMBER
================================================================ */

function formatNumber(value) {

    return safeNumber(value)
        .toLocaleString("en-IN");
}


/* ================================================================
   FORMAT TIME
================================================================ */

function updateLastUpdated() {

    const element = getElement("lastUpdated");

    if (!element) {
        return;
    }

    const now = new Date();

    element.textContent =
        "Updated " +
        now.toLocaleTimeString(
            "en-IN",
            {
                hour: "2-digit",
                minute: "2-digit",
                second: "2-digit"
            }
        );
}


/* ================================================================
   DASHBOARD STATUS
================================================================ */

function setDashboardStatus(
    message,
    type = "info"
) {

    const box =
        getElement("dashboardStatus");

    if (!box) {
        return;
    }

    box.textContent = message;

    box.className =
        "dashboard-status " + type;
}


/* ================================================================
   ANIMATED NUMBER
================================================================ */

function animateNumber(
    element,
    target,
    decimals = 0
) {

    if (!element) {
        return;
    }

    const finalValue =
        safeNumber(target);

    const startValue =
        safeNumber(
            element.dataset.value || 0
        );

    const difference =
        finalValue - startValue;

    const duration = 650;

    const startTime =
        performance.now();

    function step(currentTime) {

        const progress =
            Math.min(
                (currentTime - startTime) /
                duration,
                1
            );

        const eased =
            1 -
            Math.pow(
                1 - progress,
                3
            );

        const current =
            startValue +
            difference * eased;

        element.textContent =
            decimals > 0
                ? current.toFixed(decimals)
                : formatNumber(
                    Math.round(current)
                );

        if (progress < 1) {

            requestAnimationFrame(step);

        } else {

            element.dataset.value =
                String(finalValue);

        }

    }

    requestAnimationFrame(step);
}


/* ================================================================
   LOAD DASHBOARD STATISTICS
================================================================ */

async function loadDashboardStats() {

    try {

        const response =
            await fetch(
                DASHBOARD_API,
                {
                    method: "GET",
                    headers: {
                        "Accept":
                            "application/json"
                    },
                    cache: "no-store"
                }
            );


        const data =
            await response.json();


        if (!response.ok) {

            throw new Error(
                data.error ||
                `Dashboard API returned HTTP ${response.status}`
            );

        }


        if (!data.success) {

            throw new Error(
                data.error ||
                "Dashboard statistics unavailable."
            );

        }


        const stats =
            data.data || {};


        updateDashboardStats(stats);

        updateLastUpdated();

        setDashboardStatus(
            "Live dashboard data connected.",
            "success"
        );


    } catch (error) {

        console.error(
            "Dashboard statistics error:",
            error
        );


        setDashboardStatus(
            "Dashboard is online, but live statistics are temporarily unavailable.",
            "warning"
        );

    }

}


/* ================================================================
   UPDATE DASHBOARD STATISTICS
================================================================ */

function updateDashboardStats(stats) {

    stats = stats || {};


    const students =
        safeNumber(
            stats.students
        );


    const exams =
        safeNumber(
            stats.exams
        );


    const questions =
        safeNumber(
            stats.questions
        );


    const submissions =
        safeNumber(
            stats.submissions
        );


    const evaluations =
        safeNumber(
            stats.evaluations
        );


    const averageMarks =
        safeNumber(
            stats.average_marks
        );


    const anomalies =
        safeNumber(
            stats.anomalies
        );


    animateNumber(
        getElement("studentsCount"),
        students
    );


    animateNumber(
        getElement("examsCount"),
        exams
    );


    animateNumber(
        getElement("questionsCount"),
        questions
    );


    animateNumber(
        getElement("submissionsCount"),
        submissions
    );


    animateNumber(
        getElement("evaluationsCount"),
        evaluations
    );


    animateNumber(
        getElement("anomaliesCount"),
        anomalies
    );


    animateNumber(
        getElement("averageMarks"),
        averageMarks,
        2
    );

}


/* ================================================================
   LOAD AI STATUS
================================================================ */

async function loadAIStatus() {

    try {

        const response =
            await fetch(
                AI_STATUS_API,
                {
                    method: "GET",
                    headers: {
                        "Accept":
                            "application/json"
                    },
                    cache: "no-store"
                }
            );


        const data =
            await response.json();


        if (!response.ok) {

            throw new Error(
                data.error ||
                `AI API returned HTTP ${response.status}`
            );

        }


        if (!data.success) {

            throw new Error(
                data.error ||
                "AI status unavailable."
            );

        }


        updateAIStatus(data);


    } catch (error) {

        console.error(
            "AI status error:",
            error
        );

        setAIUnavailable();

    }

}


/* ================================================================
   UPDATE AI STATUS
================================================================ */

function updateAIStatus(ai) {

    ai = ai || {};


    const modules =
        ai.modules || {};


    const available =
        safeNumber(
            ai.available_modules
        );


    const total =
        safeNumber(
            ai.total_modules
        );


    let coverage =
        safeNumber(
            ai.coverage
        );


    coverage =
        Math.max(
            0,
            Math.min(
                100,
                coverage
            )
        );


    const status =
        safeText(
            ai.status,
            "unknown"
        ).toLowerCase();


    const ready =
        status === "ready";


    /* ------------------------------------------------------------
       SIDEBAR
    ------------------------------------------------------------ */

    const statusText =
        getElement(
            "aiStatusText"
        );


    if (statusText) {

        statusText.textContent =
            ready
                ? "Online"
                : "Degraded";

    }


    /* ------------------------------------------------------------
       COVERAGE
    ------------------------------------------------------------ */

    const coverageElement =
        getElement(
            "aiCoverage"
        );


    if (coverageElement) {

        coverageElement.textContent =
            `${coverage}%`;

    }


    const engineLabel =
        getElement(
            "aiEngineLabel"
        );


    if (engineLabel) {

        engineLabel.textContent =
            `${available}/${total} AI modules available`;

    }


    /* ------------------------------------------------------------
       AI BADGE
    ------------------------------------------------------------ */

    const badge =
        getElement(
            "aiBadgeText"
        );


    if (badge) {

        badge.textContent =
            ready
                ? "AI Engine Ready"
                : "AI Engine Degraded";

    }


    const description =
        getElement(
            "aiEngineDescription"
        );


    if (description) {

        description.textContent =
            ready
                ? `${available} of ${total} intelligence modules are operational.`
                : "One or more AI modules require attention.";

    }


    /* ------------------------------------------------------------
       AI RING
    ------------------------------------------------------------ */

    const ring =
        getElement(
            "aiRing"
        );


    if (ring) {

        ring.style.setProperty(
            "--coverage",
            `${coverage}%`
        );

    }


    const ringValue =
        getElement(
            "aiRingValue"
        );


    if (ringValue) {

        ringValue.textContent =
            `${coverage}%`;

    }


    /* ------------------------------------------------------------
       MODULES
    ------------------------------------------------------------ */

    updateModuleStatus(
        "moduleAnswerEvaluator",
        modules.answer_evaluator
    );


    updateModuleStatus(
        "moduleSimilarity",
        modules.similarity
    );


    updateModuleStatus(
        "moduleMarks",
        modules.marks_engine
    );


    updateModuleStatus(
        "moduleOCR",
        modules.ocr
    );

}


/* ================================================================
   MODULE STATUS
================================================================ */

function updateModuleStatus(
    elementId,
    available
) {

    const element =
        getElement(elementId);


    if (!element) {
        return;
    }


    element.classList.remove(
        "module-ready",
        "module-offline"
    );


    if (available === true) {

        element.textContent =
            "READY";

        element.classList.add(
            "module-ready"
        );

    } else {

        element.textContent =
            "OFFLINE";

        element.classList.add(
            "module-offline"
        );

    }

}


/* ================================================================
   AI UNAVAILABLE
================================================================ */

function setAIUnavailable() {

    const statusText =
        getElement(
            "aiStatusText"
        );


    if (statusText) {
        statusText.textContent =
            "Unavailable";
    }


    const coverage =
        getElement(
            "aiCoverage"
        );


    if (coverage) {
        coverage.textContent =
            "N/A";
    }


    const label =
        getElement(
            "aiEngineLabel"
        );


    if (label) {
        label.textContent =
            "AI status unavailable";
    }


    const badge =
        getElement(
            "aiBadgeText"
        );


    if (badge) {
        badge.textContent =
            "AI Check Failed";
    }


    const description =
        getElement(
            "aiEngineDescription"
        );


    if (description) {
        description.textContent =
            "The AI status service could not be reached.";
    }


    const ring =
        getElement(
            "aiRing"
        );


    if (ring) {

        ring.style.setProperty(
            "--coverage",
            "0%"
        );

    }


    const ringValue =
        getElement(
            "aiRingValue"
        );


    if (ringValue) {
        ringValue.textContent =
            "N/A";
    }


    [
        "moduleAnswerEvaluator",
        "moduleSimilarity",
        "moduleMarks",
        "moduleOCR"
    ].forEach(
        function(id) {

            const element =
                getElement(id);

            if (!element) {
                return;
            }

            element.textContent =
                "N/A";

            element.classList.remove(
                "module-ready"
            );

            element.classList.add(
                "module-offline"
            );

        }
    );

}


/* ================================================================
   LOAD SYSTEM HEALTH
================================================================ */

async function loadSystemHealth() {

    try {

        const response =
            await fetch(
                SYSTEM_HEALTH_API,
                {
                    method: "GET",
                    headers: {
                        "Accept":
                            "application/json"
                    },
                    cache: "no-store"
                }
            );


        const data =
            await response.json();


        if (!response.ok) {

            throw new Error(
                "System health request failed."
            );

        }


        const badge =
            getElement(
                "systemHealthBadge"
            );


        if (!badge) {
            return;
        }


        const status =
            safeText(
                data.status,
                "unknown"
            ).toLowerCase();


        if (
            status === "healthy" ||
            status === "ok" ||
            status === "ready"
        ) {

            badge.textContent =
                "System Healthy";

        } else {

            badge.textContent =
                "System Degraded";

        }


    } catch (error) {

        console.error(
            "System health error:",
            error
        );


        const badge =
            getElement(
                "systemHealthBadge"
            );


        if (badge) {

            badge.textContent =
                "Health Check Failed";

        }

    }

}


/* ================================================================
   UPDATE AI STATUS DOT
================================================================ */

function updateStatusDot() {

    const dot =
        document.querySelector(
            ".ai-status .status-dot"
        );


    if (!dot) {
        return;
    }


    const text =
        getElement(
            "aiStatusText"
        );


    if (!text) {
        return;
    }


    const value =
        text.textContent
            .toLowerCase();


    if (value === "online") {

        dot.style.background =
            "#16a34a";

        dot.style.boxShadow =
            "0 0 0 5px rgba(22,163,74,.12)";

    } else {

        dot.style.background =
            "#f59e0b";

        dot.style.boxShadow =
            "0 0 0 5px rgba(245,158,11,.12)";

    }

}


/* ================================================================
   REFRESH DASHBOARD
================================================================ */

async function refreshDashboard() {

    await Promise.allSettled([
        loadDashboardStats(),
        loadAIStatus(),
        loadSystemHealth()
    ]);

    updateStatusDot();

}


/* ================================================================
   INITIALIZATION
================================================================ */

async function initializeDashboard() {

    console.log(
        "Initializing ExamAI OSM Dashboard..."
    );


    await refreshDashboard();


    console.log(
        "ExamAI OSM Dashboard initialized."
    );

}


/* ================================================================
   AUTO REFRESH
================================================================ */

function startDashboardRefresh() {

    setInterval(
        function() {

            refreshDashboard();

        },
        REFRESH_INTERVAL
    );

}


/* ================================================================
   DOM READY
================================================================ */

document.addEventListener(
    "DOMContentLoaded",
    function() {

        initializeDashboard();

        startDashboardRefresh();

    }
);