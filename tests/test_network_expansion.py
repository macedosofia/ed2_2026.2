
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
