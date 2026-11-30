from io import BytesIO
from threading import Lock

import igraph as ig
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure


_render_lock = Lock()


def render_graph(graph):
    vertices = graph.vertices()
    edges = graph.edges()

    visual_graph = ig.Graph(directed=False)

    visual_graph.add_vertices(vertices)

    visual_graph.add_edges([
        (origin, destination)
        for origin, destination, _ in edges
    ])

    visual_graph.es["peso"] = [
        weight
        for _, _, weight in edges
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
                    vertex_color="lightblue",
                    vertex_label_size=11,
                    edge_color="gray",
                    edge_width=1.5,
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

            ax.set_title(
                "Rede Internacional GlobalSIM",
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
