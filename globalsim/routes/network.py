from flask import (
    Blueprint,
    current_app,
    render_template,
    request,
    send_file,
)

from globalsim.services.graph_visualization import render_graph
from globalsim.services.network_views import network_views


blueprint = Blueprint("network", __name__)


def graph():
    return current_app.extensions["graph"]


@blueprint.get("/network")
def index():
    network = graph()

    vertices = network.vertices()
    algorithm = request.args.get("algorithm", "")
    origin = request.args.get("origin", "").strip().upper()
    destination = request.args.get("destination", "").strip().upper()
    route, visits, error = None, [], None
    status = 200

    traversals = {"bfs": network.bfs, "dfs": network.dfs}
    try:
        if algorithm in traversals:
            visits = traversals[algorithm](origin)
        elif algorithm == "dijkstra":
            route = network.dijkstra(origin, destination)
        elif algorithm:
            raise ValueError("Selecione um algoritmo disponível.")
    except ValueError as exc:
        error, status = str(exc), 400

    return render_template(
        "network.html",
        vertices=vertices,
        edges=network.edges(),
        vertex_count=network.vertex_count(),
        edge_count=network.edge_count(),
        views=network_views(network, route["caminho"] if route else ()),
        algorithm=algorithm,
        origin=origin,
        destination=destination,
        route=route,
        visits=visits,
        error=error,
    ), status


@blueprint.get("/network/image")
def image():
    network = graph()

    try:
        if "path" in request.args:
            path = request.args.getlist("path")

            buffer = render_graph(
                network,
                path=path,
            )
        else:
            buffer = render_graph(network)

    except ValueError as error:
        return render_template(
            "error.html",
            message=str(error),
        ), 400

    return send_file(
        buffer,
        mimetype="image/png",
        download_name="network.png",
        max_age=0,
    )
