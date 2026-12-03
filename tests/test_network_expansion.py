
from unittest import TestCase
from unittest.mock import patch
from pathlib import Path

from globalsim.persistence.network_json import load_network
from globalsim.structures.graph import Graph
from globalsim.services.network_expansion import NetworkExpansionService


class NetworkExpansionTests(TestCase):

    def setUp(self):
        self.graph = Graph()

        for code in ("BR", "PT", "IT", "JP"):
            self.graph.add_vertex(code)

        self.graph.add_edge("BR", "PT", 120)
        self.graph.add_edge("PT", "IT", 65)

        self.service = NetworkExpansionService(self.graph)

    def test_clone_creates_independent_object(self):
        cloned = self.service._clone_graph()

        self.assertIsNot(cloned, self.graph)
        self.assertIsInstance(cloned, Graph)

    def test_clone_preserves_vertices(self):
        cloned = self.service._clone_graph()

        self.assertEqual(cloned.vertices(), self.graph.vertices())
        self.assertEqual(cloned.vertex_count(), 4)

    def test_clone_preserves_edges_and_weights(self):
        cloned = self.service._clone_graph()

        self.assertEqual(cloned.edges(), self.graph.edges())
        self.assertEqual(cloned.edge_count(), 2)
        self.assertEqual(cloned.get_weight("BR", "PT"), 120)
        self.assertEqual(cloned.get_weight("PT", "IT"), 65)

    def test_modifying_clone_preserves_original_graph(self):
        original_vertices = self.graph.vertices()
        original_edges = self.graph.edges()

        cloned = self.service._clone_graph()

        cloned.add_edge("BR", "IT", 90)
        cloned.add_vertex("US")

        self.assertTrue(cloned.has_edge("BR", "IT"))
        self.assertTrue(cloned.has_vertex("US"))

        self.assertFalse(self.graph.has_edge("BR", "IT"))
        self.assertFalse(self.graph.has_vertex("US"))

        self.assertEqual(self.graph.vertices(), original_vertices)
        self.assertEqual(self.graph.edges(), original_edges)

    def test_clone_preserves_isolated_vertices(self):
        cloned = self.service._clone_graph()

        self.assertTrue(cloned.has_vertex("JP"))
        self.assertEqual(cloned.neighbors("JP"), [])
        self.assertIsNone(cloned.dijkstra("BR", "JP"))

    def test_clone_handles_empty_graph(self):
        empty_graph = Graph()
        service = NetworkExpansionService(empty_graph)

        cloned = service._clone_graph()

        self.assertEqual(cloned.vertex_count(), 0)
        self.assertEqual(cloned.edge_count(), 0)

    def test_clone_handles_single_vertex(self):
        graph = Graph()
        graph.add_vertex("BR")

        service = NetworkExpansionService(graph)
        cloned = service._clone_graph()

        self.assertEqual(cloned.vertices(), ["BR"])
        self.assertEqual(cloned.edge_count(), 0)

    def test_accepts_valid_proposal(self):
        result = self.service._validate_proposal(
            " it ", "br", 90
        )

        self.assertEqual(result, ("BR", "IT", 90))

    def test_rejects_invalid_country_codes(self):
        for code in ("BRA", "", None, 123, "B1"):
            with self.subTest(code=code):
                with self.assertRaises(ValueError):
                    self.service._validate_proposal(code, "IT", 90)

    def test_rejects_unknown_country(self):
        for origin, destination in (("XX", "IT"), ("BR", "XX")):
            with self.subTest(origin=origin, destination=destination):
                with self.assertRaises(ValueError):
                    self.service._validate_proposal(
                        origin, destination, 90
                    )

    def test_rejects_same_origin_and_destination(self):
        with self.assertRaises(ValueError):
            self.service._validate_proposal("BR", "br", 90)

    def test_rejects_existing_connection(self):
        with self.assertRaises(ValueError):
            self.service._validate_proposal("BR", "PT", 90)

    def test_rejects_invalid_weights(self):
        for weight in (0, -10, 90.5, "90", True, False, None):
            with self.subTest(weight=weight):
                with self.assertRaises(ValueError):
                    self.service._validate_proposal("BR", "IT", weight)

    def test_accepts_multiple_proposals(self):
        proposals = [
            ("BR", "IT", 90),
            ("PT", "JP", 110),
        ]

        result = self.service._validate_proposals(proposals)

        self.assertEqual(
            result,
            [
                ("BR", "IT", 90),
                ("JP", "PT", 110),
            ],
        )

    def test_rejects_reversed_duplicate_proposals(self):
        proposals = [
            ("BR", "IT", 90),
            ("it", "br", 90),
        ]

        with self.assertRaises(ValueError):
            self.service._validate_proposals(proposals)

    def test_rejects_duplicate_connection_with_different_weight(self):
        proposals = [
            ("BR", "IT", 90),
            ("BR", "IT", 100),
        ]

        with self.assertRaises(ValueError):
            self.service._validate_proposals(proposals)

    def test_rejects_empty_or_invalid_proposal_collection(self):
        for proposals in ([], (), None, "BR-IT"):
            with self.subTest(proposals=proposals):
                with self.assertRaises(ValueError):
                    self.service._validate_proposals(proposals)

    def test_rejects_malformed_proposals(self):
        for proposal in (("BR", "IT"), None, "BR-IT"):
            with self.subTest(proposal=proposal):
                with self.assertRaises(ValueError):
                    self.service._validate_proposals([proposal])

    def test_rejects_excessive_proposals(self):
        proposals = [
            ("BR", "IT", 90)
        ] * (self.service.MAX_PROPOSALS + 1)

        with self.assertRaisesRegex(ValueError, "no máximo"):
            self.service._validate_proposals(proposals)


    def test_calculate_distances_returns_unique_pairs(self):
        distances = self.service._calculate_distances(self.graph)

        expected_pairs = {
            ("BR", "IT"),
            ("BR", "JP"),
            ("BR", "PT"),
            ("IT", "JP"),
            ("IT", "PT"),
            ("JP", "PT"),
        }

        self.assertEqual(len(distances), 6)
        self.assertEqual(set(distances), expected_pairs)

    def test_calculate_distances_returns_real_shortest_path(self):
        distances = self.service._calculate_distances(self.graph)

        self.assertEqual(
            distances[("BR", "IT")],
            {
                "caminho": ["BR", "PT", "IT"],
                "latencia_total": 185,
            },
        )

    def test_calculate_distances_handles_unreachable_pairs(self):
        distances = self.service._calculate_distances(self.graph)

        self.assertIsNone(distances[("BR", "JP")])
        self.assertIsNone(distances[("IT", "JP")])
        self.assertIsNone(distances[("JP", "PT")])

    def test_calculate_distances_handles_empty_graph(self):
        graph = Graph()

        distances = self.service._calculate_distances(graph)

        self.assertEqual(distances, {})

    def test_calculate_distances_handles_single_vertex(self):
        graph = Graph()
        graph.add_vertex("BR")

        distances = self.service._calculate_distances(graph)

        self.assertEqual(distances, {})

    def test_calculate_distances_calls_real_dijkstra_for_each_pair(self):
        for code in ("ES", "FR", "US", "CA"):
            self.graph.add_vertex(code)

        with patch.object(
            self.graph,
            "dijkstra",
            wraps=self.graph.dijkstra,
        ) as dijkstra:

            distances = self.service._calculate_distances(
                self.graph
            )

            self.assertEqual(len(distances), 28)
            self.assertEqual(dijkstra.call_count, 28)

            called_pairs = [
                call.args
                for call in dijkstra.call_args_list
            ]

            self.assertEqual(len(set(called_pairs)), 28)
            self.assertEqual(set(called_pairs), set(distances))

            for origin, destination in called_pairs:
                self.assertNotEqual(origin, destination)

    def test_calculate_distances_uses_provided_graph(self):
        cloned = self.service._clone_graph()
        cloned.add_edge("BR", "IT", 90)

        original_distances = self.service._calculate_distances(
            self.graph
        )

        expanded_distances = self.service._calculate_distances(
            cloned
        )

        self.assertEqual(
            original_distances[("BR", "IT")]["latencia_total"],
            185,
        )

        self.assertEqual(
            expanded_distances[("BR", "IT")]["latencia_total"],
            90,
        )

        self.assertEqual(
            expanded_distances[("BR", "IT")]["caminho"],
            ["BR", "IT"],
        )

        self.assertFalse(self.graph.has_edge("BR", "IT"))


    def test_calculate_metrics_for_original_graph(self):
        distances = self.service._calculate_distances(self.graph)
        metrics = self.service._calculate_metrics(distances)

        self.assertEqual(metrics["total_pairs"], 6)
        self.assertEqual(metrics["reachable_pairs"], 3)
        self.assertEqual(metrics["unreachable_pairs"], 3)
        self.assertEqual(metrics["total_latency"], 370)
        self.assertAlmostEqual(metrics["average_latency"], 370 / 3)
        self.assertEqual(metrics["max_latency"], 185)

    def test_calculate_metrics_for_expanded_graph(self):
        cloned = self.service._clone_graph()
        cloned.add_edge("BR", "IT", 90)

        distances = self.service._calculate_distances(cloned)
        metrics = self.service._calculate_metrics(distances)

        self.assertEqual(metrics["total_pairs"], 6)
        self.assertEqual(metrics["reachable_pairs"], 3)
        self.assertEqual(metrics["unreachable_pairs"], 3)
        self.assertEqual(metrics["total_latency"], 275)
        self.assertAlmostEqual(metrics["average_latency"], 275 / 3)
        self.assertEqual(metrics["max_latency"], 120)

    def test_calculate_metrics_without_pairs(self):
        graph = Graph()

        for vertices in ([], ["BR"]):
            with self.subTest(vertices=vertices):
                if vertices:
                    graph.add_vertex(vertices[0])

                distances = self.service._calculate_distances(graph)
                metrics = self.service._calculate_metrics(distances)

                self.assertEqual(metrics["total_pairs"], 0)
                self.assertEqual(metrics["reachable_pairs"], 0)
                self.assertEqual(metrics["unreachable_pairs"], 0)
                self.assertEqual(metrics["total_latency"], 0)
                self.assertIsNone(metrics["average_latency"])
                self.assertIsNone(metrics["max_latency"])

    def test_calculate_metrics_for_fully_disconnected_graph(self):
        graph = Graph()

        for code in ("BR", "PT", "IT"):
            graph.add_vertex(code)

        distances = self.service._calculate_distances(graph)
        metrics = self.service._calculate_metrics(distances)

        self.assertEqual(metrics["total_pairs"], 3)
        self.assertEqual(metrics["reachable_pairs"], 0)
        self.assertEqual(metrics["unreachable_pairs"], 3)
        self.assertEqual(metrics["total_latency"], 0)
        self.assertIsNone(metrics["average_latency"])
        self.assertIsNone(metrics["max_latency"])

    def test_compare_distances_calculates_latency_reduction(self):
        cloned = self.service._clone_graph()
        cloned.add_edge("BR", "IT", 90)

        original = self.service._calculate_distances(self.graph)
        expanded = self.service._calculate_distances(cloned)

        comparison = self.service._compare_distances(
            original, expanded
        )

        self.assertEqual(comparison["comparable_pairs"], 3)
        self.assertEqual(comparison["total_reduction"], 95)
        self.assertAlmostEqual(
            comparison["average_reduction"], 95 / 3
        )
        self.assertAlmostEqual(
            comparison["percentage_reduction"], 95 / 370 * 100
        )
        self.assertEqual(comparison["improved_pairs_count"], 1)
        self.assertEqual(
            comparison["newly_connected_pairs_count"], 0
        )

        improved = comparison["improved_pairs"][0]

        self.assertEqual(improved["origin"], "BR")
        self.assertEqual(improved["destination"], "IT")
        self.assertEqual(improved["reduction"], 95)
        self.assertEqual(
            improved["before"]["caminho"], ["BR", "PT", "IT"]
        )
        self.assertEqual(
            improved["after"]["caminho"], ["BR", "IT"]
        )

    def test_compare_distances_handles_no_improvement(self):
        cloned = self.service._clone_graph()
        cloned.add_edge("BR", "IT", 300)

        original = self.service._calculate_distances(self.graph)
        expanded = self.service._calculate_distances(cloned)

        comparison = self.service._compare_distances(
            original, expanded
        )

        self.assertEqual(comparison["total_reduction"], 0)
        self.assertEqual(comparison["average_reduction"], 0)
        self.assertEqual(comparison["percentage_reduction"], 0)
        self.assertEqual(comparison["improved_pairs_count"], 0)
        self.assertEqual(
            comparison["newly_connected_pairs_count"], 0
        )

    def test_compare_distances_separates_connectivity_gain(self):
        cloned = self.service._clone_graph()
        cloned.add_edge("BR", "JP", 40)

        original = self.service._calculate_distances(self.graph)
        expanded = self.service._calculate_distances(cloned)

        comparison = self.service._compare_distances(
            original, expanded
        )

        self.assertEqual(comparison["comparable_pairs"], 3)
        self.assertEqual(comparison["total_reduction"], 0)
        self.assertEqual(comparison["percentage_reduction"], 0)
        self.assertEqual(comparison["improved_pairs_count"], 0)
        self.assertEqual(
            comparison["newly_connected_pairs_count"], 3
        )

        self.assertEqual(
            len(comparison["newly_connected_pairs"]), 3
        )

    def test_compare_distances_without_comparable_pairs(self):
        graph = Graph()
        graph.add_vertex("BR")
        graph.add_vertex("PT")

        service = NetworkExpansionService(graph)

        cloned = service._clone_graph()
        cloned.add_edge("BR", "PT", 100)

        original = service._calculate_distances(graph)
        expanded = service._calculate_distances(cloned)

        comparison = service._compare_distances(
            original, expanded
        )

        self.assertEqual(comparison["comparable_pairs"], 0)
        self.assertEqual(comparison["total_reduction"], 0)
        self.assertIsNone(comparison["average_reduction"])
        self.assertIsNone(comparison["percentage_reduction"])
        self.assertEqual(
            comparison["newly_connected_pairs_count"], 1
        )


    def test_simulate_real_network_reference_scenario(self):
        network_path = (
            Path(__file__).resolve().parents[1]
            / "globalsim"
            / "data"
            / "network.json"
        )

        original_file = network_path.read_bytes()

        graph = load_network(network_path)
        service = NetworkExpansionService(graph)

        result = service.simulate("BR", "IT", 90)

        original = result["original"]["metrics"]
        expanded = result["expanded"]["metrics"]
        comparison = result["comparison"]

        self.assertEqual(original["total_pairs"], 28)
        self.assertEqual(original["reachable_pairs"], 28)
        self.assertEqual(original["unreachable_pairs"], 0)
        self.assertEqual(original["total_latency"], 4995)
        self.assertAlmostEqual(
            original["average_latency"], 4995 / 28
        )
        self.assertEqual(original["max_latency"], 395)

        self.assertEqual(expanded["total_pairs"], 28)
        self.assertEqual(expanded["reachable_pairs"], 28)
        self.assertEqual(expanded["unreachable_pairs"], 0)
        self.assertEqual(expanded["total_latency"], 4435)
        self.assertAlmostEqual(
            expanded["average_latency"], 4435 / 28
        )
        self.assertEqual(expanded["max_latency"], 360)

        self.assertEqual(comparison["total_reduction"], 560)
        self.assertAlmostEqual(
            comparison["average_reduction"], 20
        )
        self.assertAlmostEqual(
            comparison["percentage_reduction"],
            560 / 4995 * 100,
        )

        self.assertEqual(comparison["improved_pairs_count"], 8)
        self.assertEqual(
            comparison["newly_connected_pairs_count"], 0
        )

        self.assertTrue(result["has_benefit"])
        self.assertEqual(graph.edge_count(), 7)
        self.assertFalse(graph.has_edge("BR", "IT"))

        self.assertEqual(
            network_path.read_bytes(), original_file
        )

    def test_simulate_preserves_original_graph(self):
        vertices = self.graph.vertices()
        edges = self.graph.edges()

        result = self.service.simulate("BR", "IT", 90)

        self.assertEqual(self.graph.vertices(), vertices)
        self.assertEqual(self.graph.edges(), edges)

        self.assertEqual(
            result["original"]["vertices"], vertices
        )
        self.assertEqual(
            result["original"]["edges"], edges
        )

        self.assertEqual(
            result["expanded"]["vertices"], vertices
        )
        self.assertEqual(
            len(result["expanded"]["edges"]), 3
        )

        self.assertFalse(self.graph.has_edge("BR", "IT"))

    def test_simulations_are_independent(self):
        first = self.service.simulate("BR", "IT", 90)
        second = self.service.simulate("BR", "JP", 40)

        self.assertEqual(
            first["original"], second["original"]
        )

        self.assertEqual(
            first["expanded"]["metrics"]["reachable_pairs"],
            3,
        )

        self.assertEqual(
            second["expanded"]["metrics"]["reachable_pairs"],
            6,
        )

        self.assertFalse(self.graph.has_edge("BR", "IT"))
        self.assertFalse(self.graph.has_edge("BR", "JP"))

        self.assertEqual(self.graph.edge_count(), 2)

    def test_simulate_identifies_proposal_without_benefit(self):
        result = self.service.simulate("BR", "IT", 300)

        self.assertFalse(result["has_benefit"])
        self.assertEqual(
            result["comparison"]["total_reduction"], 0
        )
        self.assertEqual(
            result["comparison"]["improved_pairs_count"], 0
        )
        self.assertEqual(
            result["comparison"]["newly_connected_pairs_count"],
            0,
        )

    def test_simulate_identifies_connectivity_benefit(self):
        result = self.service.simulate("BR", "JP", 40)

        self.assertTrue(result["has_benefit"])

        self.assertEqual(
            result["comparison"]["newly_connected_pairs_count"],
            3,
        )

        self.assertEqual(
            result["comparison"]["total_reduction"], 0
        )

        self.assertEqual(
            result["expanded"]["metrics"]["unreachable_pairs"],
            0,
        )

    def test_simulate_validates_before_calculating_distances(self):
        with patch.object(
            self.graph,
            "dijkstra",
            wraps=self.graph.dijkstra,
        ) as dijkstra:

            with self.assertRaises(ValueError):
                self.service.simulate("BR", "BR", 90)

            dijkstra.assert_not_called()

    def test_simulate_calculates_original_distances_once(self):
        with patch.object(
            self.graph,
            "dijkstra",
            wraps=self.graph.dijkstra,
        ) as dijkstra:

            result = self.service.simulate(" it ", "br", 90)

            self.assertEqual(dijkstra.call_count, 6)

            self.assertEqual(
                result["proposal"],
                {
                    "origin": "BR",
                    "destination": "IT",
                    "weight": 90,
                },
            )


    def test_ranking_prioritizes_connectivity_gain(self):
        result = self.service.compare_proposals([
            ("BR", "IT", 90),
            ("BR", "JP", 40),
        ])

        ranking = result["ranking"]

        self.assertEqual(len(ranking), 2)
        self.assertEqual(ranking[0]["rank"], 1)
        self.assertEqual(ranking[1]["rank"], 2)

        self.assertEqual(
            ranking[0]["proposal"]["destination"],
            "JP",
        )

        self.assertEqual(
            ranking[0]["comparison"]["newly_connected_pairs_count"],
            3,
        )

        self.assertEqual(
            ranking[1]["comparison"]["total_reduction"],
            95,
        )

        self.assertEqual(
            result["recommended"], ranking[0]
        )

    def test_ranking_prioritizes_total_latency_reduction(self):
        graph = Graph()

        for code in ("BR", "PT", "FR", "IT"):
            graph.add_vertex(code)

        graph.add_edge("BR", "PT", 100)
        graph.add_edge("PT", "FR", 100)
        graph.add_edge("FR", "IT", 100)

        service = NetworkExpansionService(graph)

        result = service.compare_proposals([
            ("PT", "IT", 80),
            ("BR", "FR", 50),
            ("BR", "IT", 50),
        ])

        reductions = [
            item["comparison"]["total_reduction"]
            for item in result["ranking"]
        ]

        self.assertEqual(reductions, [350, 300, 240])

        self.assertEqual(
            result["recommended"]["proposal"],
            {
                "origin": "BR",
                "destination": "IT",
                "weight": 50,
            },
        )

    def test_ranking_prioritizes_improved_pairs_count(self):
        results = []

        for destination, count in (("IT", 2), ("JP", 3)):
            results.append({
                "proposal": {
                    "origin": "BR",
                    "destination": destination,
                    "weight": 90,
                },
                "comparison": {
                    "newly_connected_pairs_count": 0,
                    "total_reduction": 100,
                    "improved_pairs_count": count,
                },
                "expanded": {
                    "metrics": {
                        "max_latency": 200,
                    },
                },
            })

        ranking = self.service._rank_proposals(results)

        self.assertEqual(
            ranking[0]["comparison"]["improved_pairs_count"],
            3,
        )

        self.assertEqual(
            ranking[0]["proposal"]["destination"],
            "JP",
        )

    def test_ranking_prioritizes_lower_max_latency(self):
        result = self.service.compare_proposals([
            ("BR", "JP", 40),
            ("PT", "JP", 40),
        ])

        ranking = result["ranking"]

        self.assertEqual(
            ranking[0]["expanded"]["metrics"]["max_latency"],
            185,
        )

        self.assertEqual(
            ranking[1]["expanded"]["metrics"]["max_latency"],
            225,
        )

        self.assertEqual(
            ranking[0]["proposal"]["origin"],
            "JP",
        )

        self.assertEqual(
            ranking[0]["proposal"]["destination"],
            "PT",
        )

    def test_ranking_has_deterministic_tie_breaking(self):
        proposals = [
            ("IT", "JP", 40),
            ("BR", "JP", 40),
        ]

        first = self.service.compare_proposals(proposals)

        second = self.service.compare_proposals(
            list(reversed(proposals))
        )

        self.assertEqual(
            first["ranking"], second["ranking"]
        )

        self.assertEqual(
            first["recommended"]["proposal"],
            {
                "origin": "BR",
                "destination": "JP",
                "weight": 40,
            },
        )

    def test_comparison_does_not_recommend_without_benefit(self):
        result = self.service.compare_proposals([
            ("BR", "IT", 300),
        ])

        self.assertEqual(len(result["ranking"]), 1)
        self.assertFalse(
            result["ranking"][0]["has_benefit"]
        )
        self.assertIsNone(result["recommended"])

    def test_comparison_calculates_original_distances_once(self):
        proposals = [
            ("BR", "IT", 90),
            ("BR", "JP", 40),
            ("PT", "JP", 60),
        ]

        with patch.object(
            self.graph,
            "dijkstra",
            wraps=self.graph.dijkstra,
        ) as dijkstra:

            result = self.service.compare_proposals(
                proposals
            )

            self.assertEqual(len(result["ranking"]), 3)
            self.assertEqual(dijkstra.call_count, 6)

    def test_comparison_preserves_independent_simulations(self):
        original_edges = self.graph.edges()

        result = self.service.compare_proposals([
            ("BR", "IT", 90),
            ("BR", "JP", 40),
        ])

        for item in result["ranking"]:
            with self.subTest(proposal=item["proposal"]):
                self.assertEqual(
                    item["original"]["edges"],
                    original_edges,
                )

                self.assertEqual(
                    len(item["expanded"]["edges"]),
                    len(original_edges) + 1,
                )

                self.assertEqual(
                    item["original"],
                    result["original"],
                )

        self.assertEqual(
            self.graph.edges(), original_edges
        )

    def test_comparison_validates_all_proposals_before_dijkstra(self):
        with patch.object(
            self.graph,
            "dijkstra",
            wraps=self.graph.dijkstra,
        ) as dijkstra:

            with self.assertRaises(ValueError):
                self.service.compare_proposals([
                    ("BR", "IT", 90),
                    ("IT", "BR", 100),
                ])

            dijkstra.assert_not_called()


    def test_get_original_network_returns_topology(self):
        result = self.service.get_original_network()

        self.assertEqual(
            result["vertices"], self.graph.vertices()
        )

        self.assertEqual(
            result["edges"], self.graph.edges()
        )

    def test_get_original_network_returns_metrics(self):
        result = self.service.get_original_network()
        metrics = result["metrics"]

        self.assertEqual(metrics["total_pairs"], 6)
        self.assertEqual(metrics["reachable_pairs"], 3)
        self.assertEqual(metrics["unreachable_pairs"], 3)
        self.assertEqual(metrics["total_latency"], 370)
        self.assertEqual(metrics["max_latency"], 185)

        self.assertAlmostEqual(
            metrics["average_latency"], 370 / 3
        )

    def test_get_original_network_preserves_graph(self):
        original_vertices = self.graph.vertices()
        original_edges = self.graph.edges()

        with patch.object(
            self.graph,
            "dijkstra",
            wraps=self.graph.dijkstra,
        ) as dijkstra:

            self.service.get_original_network()

            self.assertEqual(dijkstra.call_count, 6)

        self.assertEqual(
            self.graph.vertices(), original_vertices
        )

        self.assertEqual(
            self.graph.edges(), original_edges
        )
