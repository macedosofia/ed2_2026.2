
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
        result=result,
        error=error,
    ), status
