import unittest

from globalsim.structures.graph import Graph


class GraphVertexTests(unittest.TestCase):
    def setUp(self):
        self.graph = Graph()

    def test_empty_graph(self):
        self.assertEqual(self.graph.vertices(), [])
        self.assertEqual(self.graph.vertex_count(), 0)

    def test_add_vertex(self):
        self.graph.add_vertex("BR")

        self.assertEqual(self.graph.vertices(), ["BR"])
        self.assertEqual(self.graph.vertex_count(), 1)

    def test_add_multiple_vertices(self):
        self.graph.add_vertex("BR")
        self.graph.add_vertex("PT")
        self.graph.add_vertex("IT")

        self.assertEqual(
            self.graph.vertices(),
            ["BR", "PT", "IT"]
        )

        self.assertEqual(self.graph.vertex_count(), 3)

    def test_normalizes_country_code(self):
        self.graph.add_vertex(" br ")

        self.assertEqual(self.graph.vertices(), ["BR"])

    def test_has_vertex(self):
        self.graph.add_vertex("BR")

        self.assertTrue(self.graph.has_vertex("BR"))
        self.assertTrue(self.graph.has_vertex("br"))
        self.assertFalse(self.graph.has_vertex("PT"))

    def test_rejects_duplicate_vertex(self):
        self.graph.add_vertex("BR")

        with self.assertRaises(ValueError):
            self.graph.add_vertex("br")

        self.assertEqual(self.graph.vertex_count(), 1)

    def test_rejects_invalid_country_codes(self):
        invalid_codes = ["", "Brasil", "123", None, 10]

        for code in invalid_codes:
            with self.subTest(code=code):
                with self.assertRaises(ValueError):
                    self.graph.add_vertex(code)

        self.assertEqual(self.graph.vertex_count(), 0)

    def test_vertices_returns_independent_list(self):
        self.graph.add_vertex("BR")

        vertices = self.graph.vertices()
        vertices.append("PT")

        self.assertEqual(self.graph.vertices(), ["BR"])
        self.assertEqual(self.graph.vertex_count(), 1)


class GraphEdgeTests(unittest.TestCase):

    def setUp(self):
        self.graph = Graph()

        for code in ["BR", "PT", "ES", "FR", "IT"]:
            self.graph.add_vertex(code)

    def test_empty_edges(self):
        self.assertEqual(self.graph.edges(), [])
        self.assertEqual(self.graph.edge_count(), 0)

    def test_add_edge(self):
        self.graph.add_edge("BR", "PT", 120)

        self.assertTrue(self.graph.has_edge("BR", "PT"))
        self.assertEqual(self.graph.edge_count(), 1)

    def test_add_multiple_edges(self):
        self.graph.add_edge("BR", "PT", 120)
        self.graph.add_edge("PT", "FR", 40)

        self.assertEqual(
            self.graph.edges(),
            [
                ("BR", "PT", 120),
                ("PT", "FR", 40)
            ]
        )

        self.assertEqual(self.graph.edge_count(), 2)

    def test_undirected_edge(self):
        self.graph.add_edge("BR", "PT", 120)

        self.assertTrue(self.graph.has_edge("BR", "PT"))
        self.assertTrue(self.graph.has_edge("PT", "BR"))

        self.assertEqual(self.graph.edge_count(), 1)

    def test_normalizes_edge_codes(self):
        self.graph.add_edge(" br ", "pt", 120)

        self.assertTrue(self.graph.has_edge("BR", "PT"))
        self.assertEqual(self.graph.get_weight("br", "pt"), 120)

    def test_rejects_unknown_vertices(self):
        for origin, destination in [
            ("BR", "JP"),
            ("JP", "BR"),
            ("JP", "CA")
        ]:
            with self.subTest(
                origin=origin,
                destination=destination
            ):
                with self.assertRaises(ValueError):
                    self.graph.add_edge(
                        origin,
                        destination,
                        120
                    )

        self.assertEqual(self.graph.edge_count(), 0)

    def test_rejects_self_loop(self):
        with self.assertRaises(ValueError):
            self.graph.add_edge("BR", "BR", 120)

        self.assertEqual(self.graph.edge_count(), 0)

    def test_rejects_duplicate_edges(self):
        self.graph.add_edge("BR", "PT", 120)

        with self.assertRaises(ValueError):
            self.graph.add_edge("BR", "PT", 100)

        with self.assertRaises(ValueError):
            self.graph.add_edge("PT", "BR", 100)

        self.assertEqual(self.graph.edge_count(), 1)
        self.assertEqual(self.graph.get_weight("BR", "PT"), 120)

    def test_rejects_invalid_weights(self):
        invalid_weights = [
            -10,
            0,
            20.5,
            "120",
            True,
            None
        ]

        for weight in invalid_weights:
            with self.subTest(weight=weight):
                with self.assertRaises(ValueError):
                    self.graph.add_edge(
                        "BR",
                        "PT",
                        weight
                    )

        self.assertEqual(self.graph.edge_count(), 0)

    def test_missing_edge(self):
        self.assertFalse(self.graph.has_edge("BR", "PT"))
        self.assertFalse(self.graph.has_edge("BR", "JP"))

        with self.assertRaises(ValueError):
            self.graph.get_weight("BR", "PT")

        with self.assertRaises(ValueError):
            self.graph.get_weight("BR", "JP")

    def test_get_weight_in_both_directions(self):
        self.graph.add_edge("BR", "PT", 120)

        self.assertEqual(
            self.graph.get_weight("BR", "PT"),
            120
        )

        self.assertEqual(
            self.graph.get_weight("PT", "BR"),
            120
        )

    def test_neighbors(self):
        self.graph.add_edge("PT", "FR", 40)
        self.graph.add_edge("PT", "ES", 30)
        self.graph.add_edge("BR", "PT", 120)

        self.assertCountEqual(
            self.graph.neighbors("PT"),
            ["BR", "ES", "FR"]
        )

        self.assertEqual(
            self.graph.neighbors("BR"),
            ["PT"]
        )

    def test_isolated_vertex(self):
        self.graph.add_edge("BR", "PT", 120)

        self.assertEqual(self.graph.neighbors("IT"), [])

    def test_neighbors_rejects_unknown_vertex(self):
        with self.assertRaises(ValueError):
            self.graph.neighbors("JP")

    def test_edges_returns_independent_list(self):
        self.graph.add_edge("BR", "PT", 120)

        edges = self.graph.edges()
        edges.append(("PT", "IT", 65))

        self.assertEqual(
            self.graph.edges(),
            [("BR", "PT", 120)]
        )

        self.assertEqual(self.graph.edge_count(), 1)

    def test_neighbors_returns_independent_list(self):
        self.graph.add_edge("BR", "PT", 120)

        neighbors = self.graph.neighbors("BR")
        neighbors.append("IT")

        self.assertEqual(
            self.graph.neighbors("BR"),
            ["PT"]
        )

    def test_rejects_invalid_edge_codes(self):
        with self.assertRaises(ValueError):
            self.graph.add_edge("Brasil", "PT", 120)

        with self.assertRaises(ValueError):
            self.graph.has_edge("BR", None)

        with self.assertRaises(ValueError):
            self.graph.get_weight("BR", "123")

        self.assertEqual(self.graph.edge_count(), 0)


if __name__ == "__main__":
    unittest.main()
