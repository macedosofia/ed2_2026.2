import unittest

from globalsim.structures.graph import Graph


class GraphTraversalTests(unittest.TestCase):
    def setUp(self):
        self.graph = Graph()
        for code in ("BR", "PT", "FR", "IT", "US", "CA", "JP"):
            self.graph.add_vertex(code)

        self.graph.add_edge("BR", "PT", 120)
        self.graph.add_edge("PT", "FR", 40)
        self.graph.add_edge("BR", "FR", 200)
        self.graph.add_edge("FR", "IT", 25)
        self.graph.add_edge("BR", "US", 80)
        self.graph.add_edge("US", "CA", 20)

    def test_bfs_finds_route_with_fewest_connections(self):
        self.assertEqual(
            self.graph.bfs(" br ", "fr"),
            {"caminho": ["BR", "FR"], "conexoes": 1},
        )

    def test_bfs_visits_each_reachable_country_by_level(self):
        visited = self.graph.bfs("BR")

        self.assertEqual(visited[0], "BR")
        self.assertCountEqual(visited[1:4], ["PT", "FR", "US"])
        self.assertCountEqual(visited[4:], ["IT", "CA"])

    def test_dfs_finishes_one_branch_before_visiting_another(self):
        visited = self.graph.dfs(" br ")

        self.assertEqual(visited[0], "BR")
        self.assertCountEqual(visited, ["BR", "PT", "FR", "IT", "US", "CA"])
        if visited[1] == "US":
            self.assertEqual(visited[1:3], ["US", "CA"])
        else:
            self.assertEqual(visited[-2:], ["US", "CA"])

    def test_dfs_reconstructs_the_route_to_a_destination(self):
        self.assertEqual(
            self.graph.dfs("BR", " ca "),
            {"caminho": ["BR", "US", "CA"], "conexoes": 2},
        )

    def test_search_returns_none_for_an_unreachable_destination(self):
        for search in (self.graph.bfs, self.graph.dfs):
            with self.subTest(search=search.__name__):
                self.assertIsNone(search("BR", "JP"))

    def test_search_from_a_country_to_itself_has_zero_connections(self):
        for search in (self.graph.bfs, self.graph.dfs):
            with self.subTest(search=search.__name__):
                self.assertEqual(
                    search("JP", " jp "),
                    {"caminho": ["JP"], "conexoes": 0},
                )

    def test_search_rejects_unknown_or_invalid_country_codes(self):
        for search in (self.graph.bfs, self.graph.dfs):
            for args in (("DE",), ("DE", "BR"), ("BR", "DE"), ("BR", "França")):
                with self.subTest(search=search.__name__, args=args):
                    with self.assertRaises(ValueError):
                        search(*args)
