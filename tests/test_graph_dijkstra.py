import unittest

from globalsim.structures.graph import Graph


class GraphDijkstraTests(unittest.TestCase):
    def setUp(self):
        self.graph = Graph()
        for code in ("BR", "PT", "FR", "IT", "JP"):
            self.graph.add_vertex(code)

        self.graph.add_edge("BR", "PT", 120)
        self.graph.add_edge("PT", "FR", 40)
        self.graph.add_edge("BR", "FR", 200)
        self.graph.add_edge("FR", "IT", 25)

    def test_dijkstra_finds_a_cheaper_indirect_route(self):
        self.assertEqual(
            self.graph.dijkstra(" br ", "fr"),
            {"caminho": ["BR", "PT", "FR"], "latencia_total": 160},
        )

    def test_dijkstra_accumulates_weights_on_the_reverse_route(self):
        self.assertEqual(
            self.graph.dijkstra("IT", "BR"),
            {"caminho": ["IT", "FR", "PT", "BR"], "latencia_total": 185},
        )

    def test_dijkstra_returns_a_shortest_path_when_costs_tie(self):
        self.graph.add_edge("BR", "IT", 135)

        result = self.graph.dijkstra("BR", "FR")

        self.assertIn(result["caminho"], [["BR", "PT", "FR"], ["BR", "IT", "FR"]])
        self.assertEqual(result["latencia_total"], 160)

    def test_dijkstra_returns_none_for_an_unreachable_destination(self):
        self.assertIsNone(self.graph.dijkstra("BR", "JP"))

    def test_dijkstra_from_a_country_to_itself_has_zero_latency(self):
        self.assertEqual(
            self.graph.dijkstra("JP", " jp "),
            {"caminho": ["JP"], "latencia_total": 0},
        )

    def test_dijkstra_rejects_unknown_or_invalid_country_codes(self):
        for origin, destination in (("DE", "BR"), ("BR", "DE"), ("Brasil", "PT")):
            with self.subTest(origin=origin, destination=destination):
                with self.assertRaises(ValueError):
                    self.graph.dijkstra(origin, destination)
