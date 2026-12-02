from itertools import combinations

from globalsim.models.country import normalize_code
from globalsim.structures.graph import Graph


class NetworkExpansionService:

    MAX_PROPOSALS = 20

    def __init__(self, graph):
        self._graph = graph

    def _clone_graph(self):
        cloned_graph = Graph()

        for vertex in self._graph.vertices():
            cloned_graph.add_vertex(vertex)

        for origin, destination, weight in self._graph.edges():
            cloned_graph.add_edge(origin, destination, weight)

        return cloned_graph

    def _validate_proposal(self, origin, destination, weight):
        origin = normalize_code(origin)
        destination = normalize_code(destination)

        if not self._graph.has_vertex(origin):
            raise ValueError(
                f"O país {origin} não existe no grafo."
            )

        if not self._graph.has_vertex(destination):
            raise ValueError(
                f"O país {destination} não existe no grafo."
            )

        if origin == destination:
            raise ValueError(
                "A origem e o destino devem ser diferentes."
            )

        if type(weight) is not int or weight <= 0:
            raise ValueError(
                "A latência deve ser um inteiro positivo."
            )

        if self._graph.has_edge(origin, destination):
            raise ValueError(
                f"A conexão entre {origin} e {destination} já existe."
            )

        origin, destination = sorted((origin, destination))

        return origin, destination, weight

    def _validate_proposals(self, proposals):
        if not isinstance(proposals, (list, tuple)) or not proposals:
            raise ValueError(
                "Informe pelo menos uma proposta de expansão."
            )

        if len(proposals) > self.MAX_PROPOSALS:
            raise ValueError(
                f"Informe no máximo {self.MAX_PROPOSALS} propostas."
            )

        validated = []
        connections = set()

        for proposal in proposals:
            if not isinstance(proposal, (list, tuple)) or len(proposal) != 3:
                raise ValueError(
                    "Cada proposta deve conter origem, destino e latência."
                )

            origin, destination, weight = self._validate_proposal(*proposal)

            connection = (origin, destination)

            if connection in connections:
                raise ValueError(
                    f"Proposta duplicada: {origin}-{destination}."
                )

            connections.add(connection)
            validated.append((origin, destination, weight))

        return validated


    def _calculate_distances(self, graph):
        distances = {}

        vertices = sorted(graph.vertices())

        for origin, destination in combinations(vertices, 2):
            distances[(origin, destination)] = graph.dijkstra(
                origin, destination
            )

        return distances
