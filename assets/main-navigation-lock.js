(() => {
    const controllerKey = "__mapeoMainSectionNavigationLock";
    const app = document.querySelector('[data-testid="stApp"]');

    if (!app) {
        console.error("Streamlit app container was not found.");
        return;
    }

    const controller = window[controllerKey] || {
        pending: false,
        pendingChoice: null,
        runStarted: false,
        originalAttributes: new Map(),
        bootstrapObserver: null,
        appObserver: null,
        groupObserver: null,
        group: null,
        clickHandler: null,
        keydownHandler: null,
    };
    window[controllerKey] = controller;

    const restoreRadio = (radio) => {
        const original = controller.originalAttributes.get(radio);
        if (!original) {
            return;
        }

        if (radio.disabled !== original.disabled) {
            radio.disabled = original.disabled;
        }
        if (original.ariaDisabled === null) {
            if (radio.hasAttribute("aria-disabled")) {
                radio.removeAttribute("aria-disabled");
            }
        } else if (
            radio.getAttribute("aria-disabled") !== original.ariaDisabled
        ) {
            radio.setAttribute("aria-disabled", original.ariaDisabled);
        }
        if (original.tabIndex === null) {
            if (radio.hasAttribute("tabindex")) {
                radio.removeAttribute("tabindex");
            }
        } else if (radio.getAttribute("tabindex") !== original.tabIndex) {
            radio.setAttribute("tabindex", original.tabIndex);
        }
        if (radio.hasAttribute("data-mapeo-loading-disabled")) {
            radio.removeAttribute("data-mapeo-loading-disabled");
        }
        controller.originalAttributes.delete(radio);
    };

    const releaseObservers = () => {
        controller.bootstrapObserver?.disconnect();
        controller.appObserver?.disconnect();
        controller.groupObserver?.disconnect();
        controller.bootstrapObserver = null;
        controller.appObserver = null;
        controller.groupObserver = null;
    };

    const detachGroup = () => {
        if (controller.group && controller.clickHandler) {
            controller.group.removeEventListener(
                "click",
                controller.clickHandler,
                true
            );
            controller.group.removeEventListener(
                "keydown",
                controller.keydownHandler,
                true
            );
        }
        for (const radio of controller.originalAttributes.keys()) {
            restoreRadio(radio);
        }
        controller.originalAttributes.clear();
        controller.group = null;
    };

    releaseObservers();
    detachGroup();

    const attachToGroup = (group) => {
        controller.group = group;

        const radios = () =>
            Array.from(
                controller.group.querySelectorAll('button[role="radio"]')
            );
        const selectedRadio = () =>
            radios().find(
                (radio) => radio.getAttribute("aria-checked") === "true"
            );
        const labelOf = (radio) => radio.textContent.trim();

        const updateLock = () => {
            if (!controller.pending) {
                for (const radio of controller.originalAttributes.keys()) {
                    restoreRadio(radio);
                }
                return;
            }

            const selected = selectedRadio();
            for (const radio of radios()) {
                const isAllowed =
                    labelOf(radio) === controller.pendingChoice ||
                    radio === selected;
                if (isAllowed) {
                    restoreRadio(radio);
                    continue;
                }

                if (!controller.originalAttributes.has(radio)) {
                    controller.originalAttributes.set(radio, {
                        disabled: radio.disabled,
                        ariaDisabled: radio.getAttribute("aria-disabled"),
                        tabIndex: radio.getAttribute("tabindex"),
                    });
                }

                if (!radio.disabled) {
                    radio.disabled = true;
                }
                if (radio.getAttribute("aria-disabled") !== "true") {
                    radio.setAttribute("aria-disabled", "true");
                }
                if (radio.getAttribute("tabindex") !== "-1") {
                    radio.setAttribute("tabindex", "-1");
                }
                if (
                    radio.getAttribute("data-mapeo-loading-disabled") !==
                    "true"
                ) {
                    radio.setAttribute(
                        "data-mapeo-loading-disabled",
                        "true"
                    );
                }
            }
        };

        const startPendingSelection = (radio) => {
            if (!radio) {
                return;
            }

            controller.pending = true;
            controller.pendingChoice = labelOf(radio);
            updateLock();
        };

        controller.clickHandler = (event) => {
            const radio = event.target.closest('button[role="radio"]');
            if (!radio) {
                return;
            }

            if (controller.pending) {
                if (
                    labelOf(radio) !== controller.pendingChoice &&
                    radio !== selectedRadio()
                ) {
                    event.preventDefault();
                    event.stopImmediatePropagation();
                }
                return;
            }

            if (radio.getAttribute("aria-checked") !== "true") {
                startPendingSelection(radio);
            }
        };

        const selectionKeys = new Set([
            "ArrowDown",
            "ArrowLeft",
            "ArrowRight",
            "ArrowUp",
            "End",
            "Home",
        ]);
        const blockedWhileLoadingKeys = new Set([
            ...selectionKeys,
            " ",
            "Enter",
        ]);

        controller.keydownHandler = (event) => {
            if (controller.pending) {
                if (blockedWhileLoadingKeys.has(event.key)) {
                    event.preventDefault();
                    event.stopImmediatePropagation();
                }
                return;
            }

            if (event.key === " " || event.key === "Enter") {
                const focusedRadio = event.target.closest(
                    'button[role="radio"]'
                );
                if (
                    focusedRadio &&
                    focusedRadio.getAttribute("aria-checked") !== "true"
                ) {
                    startPendingSelection(focusedRadio);
                }
                return;
            }

            if (!selectionKeys.has(event.key)) {
                return;
            }

            const currentRadios = radios();
            const currentIndex = currentRadios.indexOf(selectedRadio());
            let nextIndex = currentIndex;

            if (event.key === "Home") {
                nextIndex = 0;
            } else if (event.key === "End") {
                nextIndex = currentRadios.length - 1;
            } else if (
                event.key === "ArrowLeft" ||
                event.key === "ArrowUp"
            ) {
                nextIndex =
                    (currentIndex - 1 + currentRadios.length) %
                    currentRadios.length;
            } else if (
                event.key === "ArrowRight" ||
                event.key === "ArrowDown"
            ) {
                nextIndex = (currentIndex + 1) % currentRadios.length;
            }

            if (nextIndex !== currentIndex) {
                startPendingSelection(currentRadios[nextIndex]);
            }
        };

        group.addEventListener("click", controller.clickHandler, true);
        group.addEventListener("keydown", controller.keydownHandler, true);

        controller.groupObserver = new MutationObserver(updateLock);
        controller.groupObserver.observe(group, {
            attributes: true,
            attributeFilter: [
                "aria-checked",
                "aria-disabled",
                "disabled",
                "tabindex",
            ],
            subtree: true,
        });

        controller.appObserver = new MutationObserver(() => {
            const running =
                app.getAttribute("data-test-script-state") === "running";
            if (running) {
                controller.runStarted = true;
            } else if (controller.runStarted) {
                controller.runStarted = false;
                controller.pending = false;
                controller.pendingChoice = null;
            }
            updateLock();
        });
        controller.appObserver.observe(app, {
            attributes: true,
            attributeFilter: ["data-test-script-state"],
        });

        if (app.getAttribute("data-test-script-state") === "running") {
            controller.runStarted = true;
        }
        updateLock();
    };

    const connectWhenReady = () => {
        const group = document.querySelector(
            '.st-key-main_sections [role="radiogroup"]'
        );
        if (!group) {
            return false;
        }

        controller.bootstrapObserver?.disconnect();
        controller.bootstrapObserver = null;
        attachToGroup(group);
        return true;
    };

    if (!connectWhenReady()) {
        controller.bootstrapObserver = new MutationObserver(() => {
            connectWhenReady();
        });
        controller.bootstrapObserver.observe(app, {
            childList: true,
            subtree: true,
        });
    }
})();
