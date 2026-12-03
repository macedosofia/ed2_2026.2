import unittest

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from globalsim.app import create_app
from globalsim.services.graph_visualization import render_graph
from globalsim.structures.graph import Graph


PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"

DATA_PATH = (
    Path(__file__).resolve().parents[1]
    / "globalsim"
    / "data"
)


class NetworkRoutesTests(unittest.TestCase):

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
            self.network_path,
        ):
            path.write_bytes(
                (DATA_PATH / path.name).read_bytes()
            )

        self.app = create_app({
            "TESTING": True,
            "SECRET_KEY": "test",
            "COUNTRIES_PATH": self.countries_path,
            "CLIENTS_PATH": self.clients_path,
            "PACKAGES_PATH": self.packages_path,
            "NETWORK_PATH": self.network_path,
        })

        self.graph = self.app.extensions["graph"]
        self.web = self.app.test_client()

    def test_network_page_is_accessible(self):
        response = self.web.get("/network")

        self.assertEqual(response.status_code, 200)

        self.assertIn(
            "Rede internacional",
            response.text
        )

        self.assertIn(
            'src="/network/image"',
            response.text
        )

    def test_network_page_displays_graph_data(self):
        response = self.web.get("/network")

        self.assertEqual(response.status_code, 200)

        self.assertIn("<dd>8</dd>", response.text)
        self.assertIn("<dd>7</dd>", response.text)

        for vertex in self.graph.vertices():
            with self.subTest(vertex=vertex):
                self.assertIn(vertex, response.text)

        for origin, destination, weight in self.graph.edges():
            with self.subTest(
                origin=origin,
                destination=destination,
            ):
                self.assertIn(
                    f"<td>{origin}</td>",
                    response.text
                )

                self.assertIn(
                    f"<td>{destination}</td>",
                    response.text
                )

                self.assertIn(
                    f"{weight} ms",
                    response.text
                )

    def test_dijkstra_highlights_the_route_in_both_views(self):
        response = self.web.get("/network?algorithm=dijkstra&origin=BR&destination=IT")

        self.assertEqual(response.status_code, 200)
        self.assertIn("BR → PT → FR → IT", response.text)
        self.assertIn("185 ms", response.text)
        self.assertIn('data-view-panel="map"', response.text)
        self.assertIn('data-view-panel="diagram"', response.text)
        self.assertEqual(response.text.count('class="graph-edge is-highlighted"'), 6)

    def test_traversal_controls_use_the_graphs_visit_order(self):
        for name, traversal in (("bfs", self.graph.bfs), ("dfs", self.graph.dfs)):
            with self.subTest(algorithm=name):
                response = self.web.get(f"/network?algorithm={name}&origin=BR")
                self.assertEqual(response.status_code, 200)
                self.assertIn('data-initial-view="diagram"', response.text)
                self.assertIn("".join(
                    f'<li data-visit="{code}">{code}</li>' for code in traversal("BR")
                ), response.text)

    def test_unmapped_country_remains_available_in_the_diagram(self):
        self.graph.add_vertex("ZZ")

        page = self.web.get("/network")
        no_route = self.web.get("/network?algorithm=dijkstra&origin=BR&destination=ZZ")
        bad_origin = self.web.get("/network?algorithm=bfs&origin=XX")

        self.assertEqual(page.status_code, 200)
        self.assertIn("Sem coordenadas no mapa: ZZ", page.text)
        self.assertEqual(page.text.count('data-graph-node="ZZ"'), 1)
        self.assertEqual(no_route.status_code, 200)
        self.assertIn("Nenhum caminho encontrado", no_route.text)
        self.assertEqual(bad_origin.status_code, 400)

    def test_navigation_contains_network_link(self):
        response = self.web.get("/")

        self.assertEqual(response.status_code, 200)

        self.assertIn(
            'href="/network"',
            response.text
        )

        self.assertIn(
            "Rede Internacional",
            response.text
        )

    def test_network_image_returns_png(self):
        response = self.web.get("/network/image")
        self.addCleanup(response.close)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.mimetype, "image/png")

        self.assertTrue(
            response.data.startswith(PNG_SIGNATURE)
        )

    def test_network_image_uses_shared_graph(self):
        with patch(
            "globalsim.routes.network.render_graph",
            wraps=render_graph,
        ) as renderer:

            response = self.web.get("/network/image")
            self.addCleanup(response.close)

            self.assertEqual(response.status_code, 200)

            renderer.assert_called_once_with(
                self.app.extensions["graph"]
            )

    def test_network_routes_do_not_reload_json(self):
        self.network_path.unlink()

        page_response = self.web.get("/network")
        image_response = self.web.get("/network/image")

        self.addCleanup(image_response.close)

        self.assertEqual(page_response.status_code, 200)
        self.assertEqual(image_response.status_code, 200)

        self.assertTrue(
            image_response.data.startswith(PNG_SIGNATURE)
        )

        self.assertFalse(self.network_path.exists())

    def test_network_routes_preserve_graph_and_json(self):
        vertices_before = self.graph.vertices()
        edges_before = self.graph.edges()
        json_before = self.network_path.read_bytes()

        page_response = self.web.get("/network")
        image_response = self.web.get("/network/image")

        self.addCleanup(image_response.close)

        self.assertEqual(page_response.status_code, 200)
        self.assertEqual(image_response.status_code, 200)

        self.assertEqual(
            self.graph.vertices(),
            vertices_before
        )

        self.assertEqual(
            self.graph.edges(),
            edges_before
        )

        self.assertEqual(
            self.network_path.read_bytes(),
            json_before
        )

    def test_network_routes_reject_post(self):
        for path in ("/network", "/network/image"):
            with self.subTest(path=path):
                response = self.web.post(path)

                self.assertEqual(
                    response.status_code,
                    405
                )

    def test_empty_network_is_displayed(self):
        self.app.extensions["graph"] = Graph()

        response = self.web.get("/network")

        self.assertEqual(response.status_code, 200)

        self.assertIn(
            "Nenhum país presente na rede.",
            response.text
        )

        self.assertIn(
            "Nenhuma conexão cadastrada na rede.",
            response.text
        )


if __name__ == "__main__":
    unittest.main()
