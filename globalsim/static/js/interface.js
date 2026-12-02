const menuToggle = document.querySelector("[data-menu-toggle]");
const menu = document.getElementById("menu");
if (menuToggle && menu) {
    menuToggle.hidden = false;
    menu.classList.add("mobile-collapsed");
    menuToggle.addEventListener("click", () => {
        const collapsed = menu.classList.toggle("mobile-collapsed");
        menuToggle.setAttribute("aria-expanded", String(!collapsed));
    });
}

const networkForm = document.querySelector("[data-network-form]");
if (networkForm) {
    const algorithm = networkForm.elements.namedItem("algorithm");
    const destination = networkForm.elements.namedItem("destination");
    const destinationField = networkForm.querySelector("[data-network-destination]");
    const updateDestination = () => {
        const needsDestination = algorithm.value === "dijkstra";
        destinationField.hidden = !needsDestination;
        destination.disabled = !needsDestination;
        destination.required = needsDestination;
    };
    algorithm.addEventListener("change", updateDestination);
    updateDestination();
}

for (const visual of document.querySelectorAll("[data-network-visual]")) {
    const buttons = visual.querySelectorAll("[data-view-button]");
    const panels = visual.querySelectorAll("[data-view-panel]");
    const showView = (name) => {
        for (const button of buttons) {
            button.setAttribute("aria-pressed", String(button.dataset.viewButton === name));
        }
        for (const panel of panels) {
            panel.hidden = panel.dataset.viewPanel !== name;
        }
    };

    for (const button of buttons) {
        button.addEventListener("click", () => showView(button.dataset.viewButton));
    }
    showView(visual.dataset.initialView);
    visual.querySelector("[data-view-switch]").hidden = false;

    const steps = [...visual.querySelectorAll("[data-visit]")];
    if (!steps.length) continue;

    const nodes = visual.querySelectorAll("[data-graph-node]");
    const previous = visual.querySelector('[data-step-delta="-1"]');
    const next = visual.querySelector('[data-step-delta="1"]');
    const status = visual.querySelector("[data-step-status]");
    let step = 0;

    const showStep = () => {
        const current = steps[step].dataset.visit;
        const visited = new Set(steps.slice(0, step + 1).map((item) => item.dataset.visit));
        steps.forEach((item, index) => {
            item.classList.toggle("is-visited", index <= step);
            if (index === step) item.setAttribute("aria-current", "step");
            else item.removeAttribute("aria-current");
        });
        for (const node of nodes) {
            node.classList.toggle("is-visited", visited.has(node.dataset.graphNode));
            node.classList.toggle("is-current", node.dataset.graphNode === current);
        }
        previous.disabled = step === 0;
        next.disabled = step === steps.length - 1;
        status.textContent = `Visita ${step + 1} de ${steps.length}: ${current}`;
    };

    previous.addEventListener("click", () => { step -= 1; showStep(); });
    next.addEventListener("click", () => { step += 1; showStep(); });
    showStep();
    visual.querySelector("[data-step-controls]").hidden = false;
}
