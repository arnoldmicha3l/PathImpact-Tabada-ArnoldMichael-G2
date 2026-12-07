(function () {
    "use strict";

    const menu = document.querySelector(
        "[data-notification-feed]"
    );

    if (!menu) return;

    const bell = menu.querySelector(".pxe-bell");
    const list = menu.querySelector(".pxe-notification-list");
    const unreadLabel = menu.querySelector("[data-live-unread]");
    const markAll = menu.querySelector("[data-live-mark-all]");
    const filters = menu.querySelector(".pxe-live-filters");
    const error = menu.querySelector(".pxe-live-error");

    const token = markAll.querySelector(
        "[name=csrfmiddlewaretoken]"
    ).value;

    const nextPath = markAll.querySelector("[name=next]").value;

    let timer = null;
    let busy = false;
    let saving = false;
    let stopped = false;
    let failures = 0;
    let selected = "all";
    let currentItems = null;
    let lastSignature = "";

    const known = new Set(
        Array.from(
            list.querySelectorAll("[data-notification-id]")
        ).map(node => Number(node.dataset.notificationId))
    );

    const toast = document.createElement("div");
    toast.className = "pxe-live-toast";
    toast.setAttribute("role", "status");
    toast.hidden = true;
    document.body.appendChild(toast);

    let toastTimer;

    function notify(message) {
        window.clearTimeout(toastTimer);
        toast.textContent = message;
        toast.hidden = false;

        toastTimer = window.setTimeout(() => {
            toast.hidden = true;
        }, 4500);
    }

    function element(tag, className, text) {
        const node = document.createElement(tag);

        if (className) node.className = className;
        if (text !== undefined) node.textContent = text;

        return node;
    }

    function hiddenInput(name, value) {
        const input = document.createElement("input");
        input.type = "hidden";
        input.name = name;
        input.value = value;
        return input;
    }

    function renderCount(count) {
        unreadLabel.textContent = `${count} unread`;

        bell.setAttribute(
            "aria-label",
            `Notifications: ${count} unread`
        );

        let badge = bell.querySelector(".pxe-unread-count");

        if (!badge) {
            badge = element("span", "pxe-unread-count");
            bell.appendChild(badge);
        }

        badge.textContent = count > 99 ? "99+" : String(count);
        badge.hidden = count === 0;
        markAll.hidden = count === 0;
    }

    function renderItems(force = false) {
        if (!currentItems) return;

        const items = currentItems.filter(item =>
            selected === "all" || !item.is_read
        );

        const signature = JSON.stringify(items);

        if (!force && signature === lastSignature) return;

        // Do not remove a notification button being used.
        if (!force && list.contains(document.activeElement)) return;

        lastSignature = signature;

        const fragment = document.createDocumentFragment();

        const symbols = {
            assessment: "\u2713",
            review: "\u2605",
            profile: "\u25cf",
            pathway: "\u2197",
            welcome: "\u2197"
        };

        items.forEach(item => {
            const form = element(
                "form", "pxe-notification-form"
            );

            form.method = "post";
            form.action = item.read_url;
            form.dataset.notificationId = item.id;

            form.append(
                hiddenInput("csrfmiddlewaretoken", token),
                hiddenInput("open", "1"),
                hiddenInput("next", nextPath)
            );

            const button = element(
                "button",
                "pxe-notification" +
                (item.is_read ? "" : " pxe-unread")
            );

            button.type = "submit";

            const icon = element(
                "span",
                "pxe-notification-icon",
                symbols[item.kind] || "\u2197"
            );

            icon.setAttribute("aria-hidden", "true");

            const content = element(
                "span", "pxe-notification-content"
            );

            content.append(
                element("strong", "", item.title),
                element("span", "", item.message),
                element("small", "", item.time)
            );

            button.append(icon, content);

            if (!item.is_read) {
                const dot = element(
                    "span", "pxe-unread-dot"
                );

                dot.setAttribute("aria-label", "Unread");
                button.appendChild(dot);
            }

            form.appendChild(button);
            fragment.appendChild(form);
        });

        if (!items.length) {
            const empty = element("div", "pxe-empty");

            empty.append(
                element(
                    "strong", "",
                    "No recent notifications to display."
                ),
                element(
                    "p", "",
                    "View notification history for all updates."
                )
            );

            fragment.appendChild(empty);
        }

        list.replaceChildren(fragment);
    }

    function schedule() {
        window.clearTimeout(timer);

        if (document.hidden || stopped) return;

        const delay = Math.min(
            15000 * Math.pow(2, failures),
            120000
        );

        timer = window.setTimeout(refresh, delay);
    }

    async function refresh() {
        window.clearTimeout(timer);

        if (document.hidden || stopped || busy || saving) return;

        busy = true;

        const controller = new AbortController();

        const timeout = window.setTimeout(
            () => controller.abort(),
            10000
        );

        try {
            const response = await fetch(
                menu.dataset.notificationFeed,
                {
                    credentials: "same-origin",
                    cache: "no-store",
                    signal: controller.signal,
                    headers: {
                        "Accept": "application/json"
                    }
                }
            );

            if (
                response.redirected ||
                response.status === 401 ||
                response.status === 403
            ) {
                stopped = true;
                return;
            }

            if (!response.ok) {
                throw new Error("Refresh failed");
            }

            const data = await response.json();

            if (saving) return;

            const incoming = data.notifications.filter(
                item => !item.is_read && !known.has(item.id)
            );

            if (incoming.length) {
                notify(
                    incoming.length === 1
                        ? incoming[0].title
                        : `${incoming.length} new academic updates`
                );
            }

            data.notifications.forEach(
                item => known.add(item.id)
            );

            currentItems = data.notifications;

            renderCount(data.unread_count);
            renderItems();

            filters.hidden = false;
            failures = 0;
            error.hidden = true;

        } catch (exception) {
            failures = Math.min(failures + 1, 3);

        } finally {
            window.clearTimeout(timeout);
            busy = false;
            schedule();
        }
    }

    filters.querySelectorAll("button").forEach(button => {
        button.addEventListener("click", () => {
            selected = button.dataset.liveFilter;

            filters.querySelectorAll("button").forEach(item => {
                item.setAttribute(
                    "aria-pressed",
                    String(item === button)
                );
            });

            renderItems(true);
        });
    });

    markAll.addEventListener("submit", async event => {
        event.preventDefault();

        if (saving || busy) {
            error.textContent =
                "Notifications are updating. Please try again.";
            error.hidden = false;
            return;
        }

        saving = true;
        window.clearTimeout(timer);

        const button = markAll.querySelector("button");
        button.disabled = true;

        const controller = new AbortController();

        const timeout = window.setTimeout(
            () => controller.abort(),
            10000
        );

        try {
            const response = await fetch(markAll.action, {
                method: "POST",
                credentials: "same-origin",
                body: new FormData(markAll),
                signal: controller.signal,
                headers: {
                    "Accept": "application/json"
                }
            });

            if (!response.ok || response.redirected) {
                throw new Error("Unable to mark notifications");
            }

            const data = await response.json();

            if (!data.success) {
                throw new Error("Unable to mark notifications");
            }

            error.hidden = true;
            notify("Notifications marked as read.");

        } catch (exception) {
            error.textContent =
                "Unable to update notifications. Please try again.";

            error.hidden = false;

        } finally {
            window.clearTimeout(timeout);
            button.disabled = false;
            saving = false;
            refresh();
        }
    });

    menu.addEventListener("toggle", () => {
        if (menu.open) refresh();
    });

    list.addEventListener("focusout", () => {
        window.setTimeout(() => renderItems(), 0);
    });

    document.addEventListener("visibilitychange", () => {
        if (document.hidden) {
            window.clearTimeout(timer);
        } else {
            refresh();
        }
    });

    window.addEventListener("pagehide", () => {
        window.clearTimeout(timer);
    });

    window.addEventListener("pageshow", () => {
        refresh();
    });

    schedule();
})();
