
"use strict";

document.addEventListener("DOMContentLoaded", () => {
    const form = document.getElementById("expansion-form");
    const list = document.getElementById("proposal-list");
    const template = document.getElementById("proposal-template");
    const addButton = document.getElementById("add-proposal");
    const counter = document.getElementById("proposal-count");

    if (!form || !list || !template || !addButton || !counter) {
        return;
    }

    const maxProposals = Number(form.dataset.maxProposals);

    function getRows() {
        return list.querySelectorAll(".expansion-proposal");
    }

    function updateRows() {
        const rows = getRows();

        rows.forEach((row, index) => {
            const title = row.querySelector(".proposal-title");
            const removeButton = row.querySelector(".remove-proposal");

            title.textContent = `Proposta ${index + 1}`;

            removeButton.hidden = false;
            removeButton.disabled = rows.length <= 1;
        });

        counter.textContent = rows.length;

        addButton.hidden = false;
        addButton.disabled = rows.length >= maxProposals;
    }

    addButton.addEventListener("click", () => {
        if (getRows().length >= maxProposals) {
            return;
        }

        const newRow = template.content.cloneNode(true);

        list.appendChild(newRow);

        updateRows();
    });

    list.addEventListener("click", (event) => {
        const button = event.target.closest(".remove-proposal");

        if (!button || getRows().length <= 1) {
            return;
        }

        const row = button.closest(".expansion-proposal");

        if (row) {
            row.remove();
            updateRows();
        }
    });

    updateRows();
});
