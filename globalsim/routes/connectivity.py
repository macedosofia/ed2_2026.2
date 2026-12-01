from flask import (
    Blueprint,
    current_app,
    flash,
    render_template,
    request,
)


blueprint = Blueprint("connectivity", __name__)


def service():
    return current_app.extensions["connectivity"]


@blueprint.get("/connectivity")
def index():
    raw_id = request.args.get("client_id", "").strip()
    origin = request.args.get("origin", "BR").strip()
    destination = request.args.get("destination", "").strip()

    searched = any(
        field in request.args
        for field in ("client_id", "origin", "destination")
    )

    result = None
    status = 200

    if searched:
        try:
            client_id = int(raw_id)

            if client_id <= 0:
                raise ValueError

        except ValueError:
            flash(
                "O ID deve ser um inteiro positivo.",
                "error",
            )
            status = 400

        if status == 200:
            try:
                result = service().consult(
                    client_id,
                    origin,
                    destination,
                )

            except ValueError as error:
                flash(str(error), "error")
                status = 400

            except LookupError as error:
                flash(str(error), "error")
                status = 404

    return render_template(
        "connectivity.html",
        result=result,
        search_id=raw_id,
        origin=origin,
        destination=destination,
    ), status
