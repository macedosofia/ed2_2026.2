from math import cos, pi, sin
import re

from flask import (
    Blueprint,
    current_app,
    render_template,
    request,
)


blueprint = Blueprint("network_expansion", __name__)


def _parse_proposals():
    origins = request.form.getlist("origin")
    destinations = request.form.getlist("destination")
    weights = request.form.getlist("weight")

    if not (
        len(origins) == len(destinations) == len(weights)
    ):
        raise ValueError(
            "Os dados das propostas estão incompletos."
        )

    proposals = []

    for origin, destination, weight in zip(
        origins, destinations, weights
    ):
        origin = origin.strip()
        destination = destination.strip()
        weight = weight.strip()

        if not origin and not destination and not weight:
            continue

        if not origin or not destination or not weight:
            raise ValueError(
                "Preencha todos os campos da proposta."
            )

        if not re.fullmatch(r"[0-9]+", weight):
            raise ValueError(
                "A latência deve ser um inteiro positivo."
            )

        proposals.append(
            (origin, destination, int(weight))
        )

    return proposals


def _country_names(vertices):
    countries = current_app.extensions["countries"]

    names = {}

    for code in vertices:
        country = countries.find(code)

        names[code] = (
            country["pais"]
            if country is not None
            else code
        )

    return names


def _form_rows(max_proposals):
    if request.method == "GET":
        return [
            {"origin": "", "destination": "", "weight": ""}
            for _ in range(3)
        ]

    origins = request.form.getlist("origin")
    destinations = request.form.getlist("destination")
    weights = request.form.getlist("weight")

    count = min(
        max_proposals,
        max(1, len(origins), len(destinations), len(weights)),
    )

    return [
        {
            "origin": (
                origins[i].strip().upper()
                if i < len(origins) else ""
            ),
            "destination": (
                destinations[i].strip().upper()
                if i < len(destinations) else ""
            ),
            "weight": (
                weights[i].strip()
                if i < len(weights) else ""
            ),
        }
        for i in range(count)
    ]


def _graph_layout(vertices):
    vertices = sorted(vertices)
    count = len(vertices)

    radius = max(170, 12 * count)
    size = 2 * radius + 120
    center = size / 2

    positions = {}

    for index, code in enumerate(vertices):
        angle = (2 * pi * index / count) - pi / 2

        positions[code] = {
            "x": round(center + radius * cos(angle), 2),
            "y": round(center + radius * sin(angle), 2),
        }

    return {
        "size": size,
        "positions": positions,
    }

@blueprint.route(
    "/network-expansion",
    methods=["GET", "POST"],
)
def index():
    service = current_app.extensions[
        "network_expansion"
    ]

    result = None
    error = None
    status = 200

    if request.method == "POST":
        try:
            proposals = _parse_proposals()

            result = service.compare_proposals(
                proposals
            )

            original = result["original"]

        except ValueError as exception:
            error = str(exception)
            status = 400

            original = service.get_original_network()

    else:
        original = service.get_original_network()


    return render_template(
        "network_expansion.html",
        original=original,
        country_names=_country_names(
            original["vertices"]
        ),
        max_proposals=service.MAX_PROPOSALS,
        form_rows=_form_rows(service.MAX_PROPOSALS),
        graph_layout=_graph_layout(
            original["vertices"]
        ),
        result=result,
        error=error,
    ), status
