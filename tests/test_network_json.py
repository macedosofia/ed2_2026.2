import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from globalsim.persistence.network_json import load_network
from globalsim.structures.graph import Graph


class NetworkJsonTests(unittest.TestCase):
    def setUp(self):
        self.directory = TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)

        self.path = Path(self.directory.name) / "network.json"

    def write_network(self, data):
        with self.path.open("w", encoding="utf-8") as file:
            json.dump(data, file)

    def test_load_valid_network(self):
        self.write_network({
            "vertices": ["BR", "PT", "FR"],
            "arestas": [
                {
                    "origem": "BR",
                    "destino": "PT",
                    "peso": 120
                },
                {
                    "origem": "PT",
                    "destino": "FR",
                    "peso": 40
                }
            ]
        })

        graph = load_network(self.path)

        self.assertIsInstance(graph, Graph)
        self.assertEqual(graph.vertex_count(), 3)
        self.assertEqual(graph.edge_count(), 2)
        self.assertEqual(graph.get_weight("BR", "PT"), 120)
        self.assertEqual(graph.get_weight("PT", "FR"), 40)

    def test_load_empty_network(self):
        self.write_network({
            "vertices": [],
            "arestas": []
        })

        graph = load_network(self.path)

        self.assertEqual(graph.vertex_count(), 0)
        self.assertEqual(graph.edge_count(), 0)

    def test_missing_file(self):
        with self.assertRaises(FileNotFoundError):
            load_network(self.path)

        self.assertFalse(self.path.exists())

    def test_invalid_json(self):
        self.path.write_text(
            "{invalid json",
            encoding="utf-8"
        )

        with self.assertRaises(json.JSONDecodeError):
            load_network(self.path)

    def test_invalid_root(self):
        self.write_network(["BR", "PT"])

        with self.assertRaises(ValueError):
            load_network(self.path)

    def test_invalid_network_fields(self):
        invalid_documents = [
            {},
            {"vertices": ["BR"]},
            {"arestas": []},
            {
                "vertices": "BR",
                "arestas": []
            },
            {
                "vertices": ["BR"],
                "arestas": {}
            }
        ]

        for data in invalid_documents:
            with self.subTest(data=data):
                self.write_network(data)

                with self.assertRaises(ValueError):
                    load_network(self.path)

    def test_invalid_edge_records(self):
        invalid_edges = [
            ["BR", "PT", 120],
            {},
            {
                "origem": "BR",
                "destino": "PT"
            },
            {
                "origem": "BR",
                "peso": 120
            },
            {
                "destino": "PT",
                "peso": 120
            }
        ]

        for edge in invalid_edges:
            with self.subTest(edge=edge):
                self.write_network({
                    "vertices": ["BR", "PT"],
                    "arestas": [edge]
                })

                with self.assertRaises(ValueError):
                    load_network(self.path)

    def test_rejects_duplicate_vertices(self):
        self.write_network({
            "vertices": ["BR", "br"],
            "arestas": []
        })

        with self.assertRaises(ValueError):
            load_network(self.path)

    def test_rejects_unknown_vertex_in_edge(self):
        self.write_network({
            "vertices": ["BR"],
            "arestas": [
                {
                    "origem": "BR",
                    "destino": "PT",
                    "peso": 120
                }
            ]
        })

        with self.assertRaises(ValueError):
            load_network(self.path)

    def test_rejects_invalid_weight(self):
        self.write_network({
            "vertices": ["BR", "PT"],
            "arestas": [
                {
                    "origem": "BR",
                    "destino": "PT",
                    "peso": -120
                }
            ]
        })

        with self.assertRaises(ValueError):
            load_network(self.path)

    def test_rejects_duplicate_edges(self):
        self.write_network({
            "vertices": ["BR", "PT"],
            "arestas": [
                {
                    "origem": "BR",
                    "destino": "PT",
                    "peso": 120
                },
                {
                    "origem": "PT",
                    "destino": "BR",
                    "peso": 120
                }
            ]
        })

        with self.assertRaises(ValueError):
            load_network(self.path)

    def test_loading_preserves_original_file(self):
        self.write_network({
            "vertices": ["BR", "PT"],
            "arestas": [
                {
                    "origem": "BR",
                    "destino": "PT",
                    "peso": 120
                }
            ]
        })

        original_content = self.path.read_bytes()

        graph = load_network(self.path)
        graph.add_vertex("IT")

        self.assertEqual(
            self.path.read_bytes(),
            original_content
        )

    def test_queries_do_not_reload_json(self):
        self.write_network({
            "vertices": ["BR", "PT"],
            "arestas": [
                {
                    "origem": "BR",
                    "destino": "PT",
                    "peso": 120
                }
            ]
        })

        graph = load_network(self.path)

        self.path.unlink()

        self.assertTrue(graph.has_vertex("BR"))
        self.assertTrue(graph.has_edge("BR", "PT"))
        self.assertEqual(graph.get_weight("BR", "PT"), 120)
        self.assertEqual(graph.neighbors("BR"), ["PT"])

    def test_load_globalsim_network(self):
        path = (
            Path(__file__).resolve().parents[1]
            / "globalsim"
            / "data"
            / "network.json"
        )

        graph = load_network(path)

        expected_vertices = [
            "BR", "PT", "ES", "FR",
            "IT", "US", "CA", "JP"
        ]

        expected_edges = [
            ("BR", "US", 80),
            ("BR", "PT", 120),
            ("PT", "ES", 30),
            ("PT", "FR", 40),
            ("FR", "IT", 25),
            ("US", "CA", 20),
            ("CA", "JP", 110)
        ]

        self.assertCountEqual(
            graph.vertices(),
            expected_vertices
        )

        self.assertEqual(graph.vertex_count(), 8)
        self.assertEqual(graph.edge_count(), 7)

        for origin, destination, weight in expected_edges:
            with self.subTest(
                origin=origin,
                destination=destination
            ):
                self.assertTrue(
                    graph.has_edge(origin, destination)
                )

                self.assertEqual(
                    graph.get_weight(origin, destination),
                    weight
                )

                self.assertEqual(
                    graph.get_weight(destination, origin),
                    weight
                )


if __name__ == "__main__":
    unittest.main()
