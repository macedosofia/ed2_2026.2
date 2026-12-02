
from unittest import TestCase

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
