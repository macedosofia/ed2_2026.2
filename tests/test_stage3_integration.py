import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from globalsim.app import create_app
from globalsim.structures.graph import Graph


DATA_PATH = (
    Path(__file__).resolve().parents[1]
    / "globalsim"
    / "data"
)


class Stage3IntegrationTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)

        base = Path(directory.name)

        self.countries_path = base / "countries.json"
        self.clients_path = base / "clients.json"
        self.packages_path = base / "packages.json"
        self.network_path = base / "network.json"

        for path in (
            self.countries_path,
            self.packages_path,
            self.network_path
        ):
            path.write_bytes(
                (DATA_PATH / path.name).read_bytes()
            )

        self.config = {
            "TESTING": True,
            "SECRET_KEY": "test",
            "COUNTRIES_PATH": self.countries_path,
            "CLIENTS_PATH": self.clients_path,
            "PACKAGES_PATH": self.packages_path,
            "NETWORK_PATH": self.network_path,
        }

    def test_graph_is_registered(self):
        app = create_app(self.config)

        self.assertIn("graph", app.extensions)

        graph = app.extensions["graph"]

        self.assertIsInstance(graph, Graph)
        self.assertEqual(graph.vertex_count(), 8)
        self.assertEqual(graph.edge_count(), 7)

    def test_default_network_path(self):
        config = self.config.copy()
        del config["NETWORK_PATH"]

        app = create_app(config)

        graph = app.extensions["graph"]

        self.assertEqual(graph.vertex_count(), 8)
        self.assertEqual(graph.edge_count(), 7)
        self.assertEqual(
            graph.get_weight("BR", "PT"),
            120
        )

    def test_loads_configured_network(self):
        data = {
            "vertices": ["BR", "PT"],
            "arestas": [
                {
                    "origem": "BR",
                    "destino": "PT",
                    "peso": 100
                }
            ]
        }

        self.network_path.write_text(
            json.dumps(data),
            encoding="utf-8"
        )

        app = create_app(self.config)

        graph = app.extensions["graph"]

        self.assertEqual(graph.vertex_count(), 2)
        self.assertEqual(graph.edge_count(), 1)

        self.assertEqual(
            graph.get_weight("BR", "PT"),
            100
        )

    def test_graph_remains_available_without_json(self):
        app = create_app(self.config)

        graph = app.extensions["graph"]

        self.network_path.unlink()

        web = app.test_client()
        response = web.get("/")

        self.assertEqual(response.status_code, 200)

        self.assertIs(
            app.extensions["graph"],
            graph
        )

        self.assertEqual(graph.vertex_count(), 8)

        self.assertEqual(
            graph.get_weight("BR", "US"),
            80
        )

    def test_applications_have_independent_graphs(self):
        first_app = create_app(self.config)
        second_app = create_app(self.config)

        first_graph = first_app.extensions["graph"]
        second_graph = second_app.extensions["graph"]

        self.assertIsNot(
            first_graph,
            second_graph
        )

        first_graph.add_vertex("DE")

        self.assertTrue(first_graph.has_vertex("DE"))
        self.assertFalse(second_graph.has_vertex("DE"))

        self.assertEqual(first_graph.vertex_count(), 9)
        self.assertEqual(second_graph.vertex_count(), 8)

    def test_missing_network_prevents_initialization(self):
        self.network_path.unlink()

        with self.assertRaises(FileNotFoundError):
            create_app(self.config)


if __name__ == "__main__":
    unittest.main()
