
/* =========================================================
   PATHIMPACT
   Premium Academic Interaction Controller
   Phase 15C
   ========================================================= */

(function () {
    "use strict";

    const FORM_SELECTOR = "form[data-pi-loading]";
    const DEFAULT_TITLE = "Processing your request";

    const DEFAULT_MESSAGE =
        "Please wait while PathImpact completes your request.";

    const activeForms = new Set();

    let overlay = null;
    let titleElement = null;
    let messageElement = null;
    let noticeElement = null;

    let loadingTimer = null;
    let noticeTimer = null;

    let previousFocus = null;
    let activeForm = null;

    /* =====================================================
       CREATE ACCESSIBLE LOADING INTERFACE
       ===================================================== */

    function createLoadingInterface() {
        if (overlay) {
            return;
        }

        overlay = document.createElement("div");

        overlay.className = "pi-loading";
        overlay.id = "pi-loading";
        overlay.hidden = true;

        overlay.setAttribute("role", "status");
        overlay.setAttribute("aria-live", "polite");
        overlay.setAttribute("aria-atomic", "true");

        overlay.innerHTML = `
            <div class="pi-loading-panel">
                <div class="pi-loader" aria-hidden="true">
                    <div class="pi-loader-ring"></div>

                    <svg
                        class="pi-loader-symbol"
                        viewBox="0 0 24 24"
                        fill="none"
                        stroke="currentColor"
                        stroke-width="1.7"
                        stroke-linecap="round"
                        stroke-linejoin="round"
                    >
                        <path d="M2 9l10-5 10 5-10 5-10-5z"/>
                        <path d="M6 11v6c3 3 9 3 12 0v-6"/>
                        <path d="M22 9v6"/>
                    </svg>
                </div>

                <p class="pi-loading-brand">
                    PathImpact
                </p>

                <h2
                    class="pi-loading-title"
                    id="pi-loading-title"
                ></h2>

                <p
                    class="pi-loading-message"
                    id="pi-loading-message"
                ></p>

                <p
                    class="pi-loading-notice"
                    id="pi-loading-notice"
                    hidden
                ></p>
            </div>
        `;

        document.body.appendChild(overlay);

        titleElement = overlay.querySelector(
            "#pi-loading-title"
        );

        messageElement = overlay.querySelector(
            "#pi-loading-message"
        );

        noticeElement = overlay.querySelector(
            "#pi-loading-notice"
        );
    }

    /* =====================================================
       TIMER MANAGEMENT
       ===================================================== */

    function clearTimers() {
        window.clearTimeout(loadingTimer);
        window.clearTimeout(noticeTimer);

        loadingTimer = null;
        noticeTimer = null;
    }

    /* =====================================================
       SHOW PROCESSING STATE
       ===================================================== */

    function showLoading(title, message) {
        createLoadingInterface();

        titleElement.textContent =
            title || DEFAULT_TITLE;

        messageElement.textContent =
            message || DEFAULT_MESSAGE;

        noticeElement.textContent = "";
        noticeElement.hidden = true;

        overlay.hidden = false;

        noticeTimer = window.setTimeout(function () {
            noticeElement.textContent =
                "This is taking longer than usual. " +
                "Please avoid submitting the same request again.";

            noticeElement.hidden = false;
        }, 12000);
    }

    /* =====================================================
       RESTORE NORMAL PAGE STATE
       ===================================================== */

    function resetLoading() {
        clearTimers();

        if (overlay) {
            overlay.hidden = true;
        }

        if (noticeElement) {
            noticeElement.hidden = true;
            noticeElement.textContent = "";
        }

        activeForms.forEach(function (form) {
            form.removeAttribute("data-pi-submitting");
            form.removeAttribute("aria-busy");
        });

        activeForms.clear();
        activeForm = null;

        if (
            previousFocus &&
            previousFocus.isConnected &&
            typeof previousFocus.focus === "function"
        ) {
            previousFocus.focus({
                preventScroll: true
            });
        }

        previousFocus = null;
    }

    /* =====================================================
       HANDLE REAL FORM SUBMISSIONS

       Important:
       - Does not replace Django validation.
       - Does not remove CSRF tokens.
       - Does not disable successful form controls.
       - Does not submit forms programmatically.
       - Does not delay the actual request.
       ===================================================== */

    function handleSubmission(event) {
        const form = event.target;

        if (!(form instanceof HTMLFormElement)) {
            return;
        }

        if (!form.matches(FORM_SELECTOR)) {
            return;
        }

        if (event.defaultPrevented) {
            return;
        }

        const submitter = event.submitter;

        const method = (
            (submitter &&
                submitter.getAttribute("formmethod")) ||
            form.getAttribute("method") ||
            "get"
        ).toLowerCase();

        if (method !== "post") {
            return;
        }

        const target = (
            (submitter &&
                submitter.getAttribute("formtarget")) ||
            form.getAttribute("target") ||
            "_self"
        ).toLowerCase();

        if (target !== "_self") {
            return;
        }

        if (activeForm) {
            event.preventDefault();
            return;
        }

        activeForm = form;
        activeForms.add(form);

        previousFocus = document.activeElement;

        form.setAttribute(
            "data-pi-submitting",
            "true"
        );

        form.setAttribute("aria-busy", "true");

        const title =
            form.dataset.piLoadingTitle ||
            DEFAULT_TITLE;

        const message =
            form.dataset.piLoadingMessage ||
            DEFAULT_MESSAGE;

        /*
         * Wait until all synchronous submit handlers finish.
         * If another handler cancels submission, restore
         * the page instead of showing a permanent loader.
         */

        queueMicrotask(function () {
            if (event.defaultPrevented) {
                resetLoading();
                return;
            }

            /*
             * Delay only the visual indicator.
             * The browser submits the form immediately.
             * Fast requests avoid unnecessary flickering.
             */

            loadingTimer = window.setTimeout(
                function () {
                    showLoading(title, message);
                },
                180
            );
        });
    }

    /* =====================================================
       INITIALIZATION
       ===================================================== */

    function initialize() {
        createLoadingInterface();

        document.addEventListener(
            "submit",
            handleSubmission,
            true
        );

        /*
         * Browsers may restore pages from their back/forward
         * cache. Clear stale submission states on restoration.
         */

        window.addEventListener(
            "pageshow",
            resetLoading
        );
    }

    if (document.readyState === "loading") {
        document.addEventListener(
            "DOMContentLoaded",
            initialize,
            { once: true }
        );
    } else {
        initialize();
    }
})();
