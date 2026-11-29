import json
from pathlib import Path

from globalsim.structures.graph import Graph


def load_network(path):
    path = Path(path)

    with path.open("r", encoding="utf-8") as file:
        data = json.load(file)

    if not isinstance(data, dict):
        raise ValueError(
            "O arquivo da rede deve conter um objeto JSON."
        )

    vertices = data.get("vertices")
    edges = data.get("arestas")

    if not isinstance(vertices, list):
        raise ValueError(
            "Os vértices devem ser armazenados em uma lista."
        )

    if not isinstance(edges, list):
        raise ValueError(
            "As arestas devem ser armazenadas em uma lista."
        )

    graph = Graph()

    for code in vertices:
        graph.add_vertex(code)

    for edge in edges:
        if not isinstance(edge, dict):
            raise ValueError(
                "Cada aresta deve ser representada por um objeto."
            )

        if not all(
            field in edge
            for field in ("origem", "destino", "peso")
        ):
            raise ValueError(
                "Cada aresta deve conter origem, destino e peso."
            )

        graph.add_edge(
            edge["origem"],
            edge["destino"],
            edge["peso"]
        )

    return graph
