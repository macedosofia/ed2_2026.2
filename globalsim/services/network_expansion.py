
from globalsim.structures.graph import Graph


class NetworkExpansionService:
    def __init__(self, graph):
        self._graph = graph

    def _clone_graph(self):
        cloned_graph = Graph()

        for vertex in self._graph.vertices():
            cloned_graph.add_vertex(vertex)

        for origin, destination, weight in self._graph.edges():
            cloned_graph.add_edge(origin, destination, weight)

        return cloned_graph
