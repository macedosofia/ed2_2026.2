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


    def _calculate_metrics(self, distances):
        latencies = [
            result["latencia_total"]
            for result in distances.values()
            if result is not None
        ]

        total_pairs = len(distances)
        reachable_pairs = len(latencies)
        unreachable_pairs = total_pairs - reachable_pairs
        total_latency = sum(latencies)

        return {
            "total_pairs": total_pairs,
            "reachable_pairs": reachable_pairs,
            "unreachable_pairs": unreachable_pairs,
            "total_latency": total_latency,
            "average_latency": (
                total_latency / reachable_pairs
                if reachable_pairs
                else None
            ),
            "max_latency": (
                max(latencies)
                if latencies
                else None
            ),
        }

    def _compare_distances(self, original, expanded):
        comparable_pairs = 0
        original_total = 0
        expanded_total = 0

        improved_pairs = []
        newly_connected_pairs = []

        for pair, before in original.items():
            after = expanded[pair]

            if before is None:
                if after is not None:
                    newly_connected_pairs.append({
                        "origin": pair[0],
                        "destination": pair[1],
                        "after": after,
                    })

                continue

            if after is None:
                continue

            comparable_pairs += 1

            before_latency = before["latencia_total"]
            after_latency = after["latencia_total"]

            original_total += before_latency
            expanded_total += after_latency

            if after_latency < before_latency:
                improved_pairs.append({
                    "origin": pair[0],
                    "destination": pair[1],
                    "before": before,
                    "after": after,
                    "reduction": before_latency - after_latency,
                })

        total_reduction = original_total - expanded_total

        return {
            "comparable_pairs": comparable_pairs,
            "total_reduction": total_reduction,
            "average_reduction": (
                total_reduction / comparable_pairs
                if comparable_pairs
                else None
            ),
            "percentage_reduction": (
                total_reduction / original_total * 100
                if original_total
                else None
            ),
            "improved_pairs_count": len(improved_pairs),
            "newly_connected_pairs_count": len(newly_connected_pairs),
            "improved_pairs": improved_pairs,
            "newly_connected_pairs": newly_connected_pairs,
        }


    def simulate(self, origin, destination, weight):
        proposal = self._validate_proposal(
            origin, destination, weight
        )

        original_distances = self._calculate_distances(
            self._graph
        )

        original_metrics = self._calculate_metrics(
            original_distances
        )

        return self._simulate_validated(
            proposal,
            original_distances,
            original_metrics,
        )

    def _simulate_validated(
        self,
        proposal,
        original_distances,
        original_metrics,
    ):
        origin, destination, weight = proposal

        expanded_graph = self._clone_graph()

        expanded_graph.add_edge(
            origin, destination, weight
        )

        expanded_distances = self._calculate_distances(
            expanded_graph
        )

        expanded_metrics = self._calculate_metrics(
            expanded_distances
        )

        comparison = self._compare_distances(
            original_distances,
            expanded_distances,
        )

        return {
            "proposal": {
                "origin": origin,
                "destination": destination,
                "weight": weight,
            },
            "original": {
                "vertices": self._graph.vertices(),
                "edges": self._graph.edges(),
                "metrics": original_metrics.copy(),
            },
            "expanded": {
                "vertices": expanded_graph.vertices(),
                "edges": expanded_graph.edges(),
                "metrics": expanded_metrics,
            },
            "comparison": comparison,
            "has_benefit": (
                comparison["improved_pairs_count"] > 0
                or comparison["newly_connected_pairs_count"] > 0
            ),
        }


    def compare_proposals(self, proposals):
        validated_proposals = self._validate_proposals(
            proposals
        )

        original_distances = self._calculate_distances(
            self._graph
        )

        original_metrics = self._calculate_metrics(
            original_distances
        )

        results = []

        for proposal in validated_proposals:
            result = self._simulate_validated(
                proposal,
                original_distances,
                original_metrics,
            )

            results.append(result)

        ranking = self._rank_proposals(results)

        recommended = (
            ranking[0]
            if ranking and ranking[0]["has_benefit"]
            else None
        )

        return {
            "original": {
                "vertices": self._graph.vertices(),
                "edges": self._graph.edges(),
                "metrics": original_metrics,
            },
            "ranking": ranking,
            "recommended": recommended,
        }

    def _rank_proposals(self, results):
        ordered = sorted(
            results,
            key=self._ranking_key,
        )

        return [
            {
                **result,
                "rank": position,
            }
            for position, result in enumerate(
                ordered, start=1
            )
        ]

    @staticmethod
    def _ranking_key(result):
        comparison = result["comparison"]
        proposal = result["proposal"]
        metrics = result["expanded"]["metrics"]

        max_latency = metrics["max_latency"]

        return (
            -comparison["newly_connected_pairs_count"],
            -comparison["total_reduction"],
            -comparison["improved_pairs_count"],
            max_latency if max_latency is not None else float("inf"),
            proposal["origin"],
            proposal["destination"],
            proposal["weight"],
        )

    def get_original_network(self):
        distances = self._calculate_distances(
            self._graph
        )

        return {
            "vertices": self._graph.vertices(),
            "edges": self._graph.edges(),
            "metrics": self._calculate_metrics(distances),
        }
