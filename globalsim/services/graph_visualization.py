from io import BytesIO
from threading import Lock

import igraph as ig
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure

from globalsim.models.country import normalize_code


_render_lock = Lock()

VERTEX_COLOR = "lightblue"
EDGE_COLOR = "gray"
PATH_COLOR = "forestgreen"


def _highlighted_path(graph, path):
    if path is None:
        return set(), set()

    if not isinstance(path, (list, tuple)) or not path:
        raise ValueError("O caminho deve conter pelo menos um país.")

    path = [normalize_code(code) for code in path]

    for code in path:
        if not graph.has_vertex(code):
            raise ValueError(
                f"O país {code} não existe no grafo."
            )

    highlighted_vertices = set(path)
    highlighted_edges = set()

    for origin, destination in zip(path, path[1:]):
        if not graph.has_edge(origin, destination):
            raise ValueError(
                f"Não existe conexão entre {origin} e {destination}."
            )

        highlighted_edges.add(
            frozenset((origin, destination))
        )

    return highlighted_vertices, highlighted_edges


def make_visual_graph(vertices, edges):
    visual_graph = ig.Graph(directed=False)
    visual_graph.add_vertices(vertices)
    visual_graph.add_edges([
        (origin, destination)
        for origin, destination, _ in edges
    ])
    visual_graph.es["peso"] = [weight for _, _, weight in edges]
    return visual_graph

def render_graph(graph, path=None):
    vertices = graph.vertices()
    edges = graph.edges()

    highlighted_vertices, highlighted_edges = _highlighted_path(
        graph,
        path,
    )

    visual_graph = make_visual_graph(vertices, edges)

    vertex_colors = [
        PATH_COLOR if code in highlighted_vertices
        else VERTEX_COLOR
        for code in vertices
    ]

    edge_colors = [
        PATH_COLOR
        if frozenset((origin, destination)) in highlighted_edges
        else EDGE_COLOR
        for origin, destination, _ in edges
    ]

    edge_widths = [
        3.5
        if frozenset((origin, destination)) in highlighted_edges
        else 1.5
        for origin, destination, _ in edges
    ]

    with _render_lock:
        figure = Figure(figsize=(10, 6))
        canvas = FigureCanvasAgg(figure)
        ax = figure.subplots()

        try:
            if vertices:
                layout = visual_graph.layout("fr")

                ig.plot(
                    visual_graph,
                    target=ax,
                    layout=layout,
                    vertex_label=vertices,
                    vertex_size=35,
                    vertex_color=vertex_colors,
                    vertex_label_size=11,
                    edge_color=edge_colors,
                    edge_width=edge_widths,
                    edge_label=[
                        f"{weight} ms"
                        for weight in visual_graph.es["peso"]
                    ],
                    edge_label_size=10,
                )
            else:
                ax.text(
                    0.5,
                    0.5,
                    "Nenhum país na rede.",
                    ha="center",
                    va="center",
                    transform=ax.transAxes,
                )

            title = "Rede Internacional GlobalSIM"

            if highlighted_vertices:
                title += " - Rota destacada"

            ax.set_title(
                title,
                fontsize=15,
                pad=20,
            )

            ax.set_axis_off()

            buffer = BytesIO()

            canvas.print_png(buffer)

            buffer.seek(0)

            return buffer

        finally:
            figure.clear()
