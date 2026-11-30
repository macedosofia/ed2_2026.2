from flask import (
    Blueprint,
    current_app,
    render_template,
    send_file,
)

from globalsim.services.graph_visualization import render_graph


blueprint = Blueprint("network", __name__)


def graph():
    return current_app.extensions["graph"]


@blueprint.get("/network")
def index():
    network = graph()

    return render_template(
        "network.html",
        vertices=network.vertices(),
        edges=network.edges(),
        vertex_count=network.vertex_count(),
        edge_count=network.edge_count(),
    )


@blueprint.get("/network/image")
def image():
    buffer = render_graph(graph())

    return send_file(
        buffer,
        mimetype="image/png",
        download_name="network.png",
        max_age=0,
    )
