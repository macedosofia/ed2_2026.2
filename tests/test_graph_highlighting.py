import unittest

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from globalsim.app import create_app
from globalsim.services.graph_visualization import (
    render_graph,
    VERTEX_COLOR,
    EDGE_COLOR,
    PATH_COLOR,
)


PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"

DATA_PATH = (
    Path(__file__).resolve().parents[1]
    / "globalsim"
    / "data"
)


class GraphHighlightingTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)

        base = Path(directory.name)

        self.network_path = base / "network.json"

        config = {
            "TESTING": True,
            "SECRET_KEY": "test",
            "COUNTRIES_PATH": base / "countries.json",
            "CLIENTS_PATH": base / "clients.json",
            "PACKAGES_PATH": base / "packages.json",
            "NETWORK_PATH": self.network_path,
        }

        for key in (
            "COUNTRIES_PATH",
            "PACKAGES_PATH",
            "NETWORK_PATH",
        ):
            path = config[key]

            path.write_bytes(
                (DATA_PATH / path.name).read_bytes()
            )

        self.app = create_app(config)
        self.graph = self.app.extensions["graph"]
        self.web = self.app.test_client()

    def test_highlights_dijkstra_path(self):
        result = self.graph.dijkstra("BR", "IT")

        path = result["caminho"]

        with patch(
            "globalsim.services.graph_visualization.ig.plot"
        ) as plot:
            with render_graph(self.graph, path=path):
                pass

            options = plot.call_args.kwargs

            self.assertEqual(
                options["vertex_color"],
                [
                    PATH_COLOR if code in path else VERTEX_COLOR
                    for code in self.graph.vertices()
                ],
            )

            self.assertEqual(
                options["edge_color"].count(PATH_COLOR),
                3,
            )

            self.assertEqual(
                options["edge_color"].count(EDGE_COLOR),
                4,
            )

            self.assertEqual(
                options["edge_width"].count(3.5),
                3,
            )

            expected_edges = {
                frozenset(("BR", "PT")),
                frozenset(("PT", "FR")),
                frozenset(("FR", "IT")),
            }

            actual_edges = {
                frozenset((origin, destination))
                for (origin, destination, _), color in zip(
                    self.graph.edges(),
                    options["edge_color"],
                )
                if color == PATH_COLOR
            }

            self.assertEqual(
                actual_edges,
                expected_edges,
            )

    def test_reverse_path_highlights_same_edges(self):
        with patch(
            "globalsim.services.graph_visualization.ig.plot"
        ) as plot:

            with render_graph(
                self.graph,
                path=["BR", "PT", "FR", "IT"],
            ):
                pass

            forward_colors = plot.call_args.kwargs["edge_color"]

            with render_graph(
                self.graph,
                path=["IT", "FR", "PT", "BR"],
            ):
                pass

            reverse_colors = plot.call_args.kwargs["edge_color"]

            self.assertEqual(
                forward_colors,
                reverse_colors,
            )

    def test_highlights_single_vertex(self):
        with patch(
            "globalsim.services.graph_visualization.ig.plot"
        ) as plot:

            with render_graph(
                self.graph,
                path=["BR"],
            ):
                pass

            options = plot.call_args.kwargs

            self.assertEqual(
                options["vertex_color"].count(PATH_COLOR),
                1,
            )

            self.assertNotIn(
                PATH_COLOR,
                options["edge_color"],
            )

    def test_rejects_invalid_paths(self):
        invalid_paths = (
            [],
            "BR",
            ["DE"],
            ["Brasil"],
            ["BR", "IT"],
            ["BR", "BR"],
        )

        for path in invalid_paths:
            with self.subTest(path=path):
                with self.assertRaises(ValueError):
                    render_graph(self.graph, path=path)

    def test_highlighting_preserves_original_graph(self):
        vertices_before = self.graph.vertices()
        edges_before = self.graph.edges()
        json_before = self.network_path.read_bytes()

        with render_graph(
            self.graph,
            path=["BR", "PT", "FR", "IT"],
        ) as image:

            self.assertEqual(
                image.read(8),
                PNG_SIGNATURE,
            )

        self.assertEqual(
            self.graph.vertices(),
            vertices_before,
        )

        self.assertEqual(
            self.graph.edges(),
            edges_before,
        )

        self.assertEqual(
            self.network_path.read_bytes(),
            json_before,
        )

    def test_image_route_highlights_path(self):
        path = ["BR", "PT", "FR", "IT"]

        with patch(
            "globalsim.routes.network.render_graph",
            wraps=render_graph,
        ) as renderer:

            response = self.web.get(
                "/network/image",
                query_string=[
                    ("path", code)
                    for code in path
                ],
            )

            self.addCleanup(response.close)

            self.assertEqual(response.status_code, 200)

            self.assertEqual(
                response.mimetype,
                "image/png",
            )

            self.assertTrue(
                response.data.startswith(PNG_SIGNATURE)
            )

            renderer.assert_called_once_with(
                self.graph,
                path=path,
            )

    def test_image_route_rejects_invalid_path(self):
        response = self.web.get(
            "/network/image",
            query_string=[
                ("path", "BR"),
                ("path", "IT"),
            ],
        )

        self.assertEqual(
            response.status_code,
            400,
        )

    def test_highlighting_does_not_recalculate_dijkstra(self):
        result = self.graph.dijkstra("BR", "IT")

        with patch.object(
            self.graph,
            "dijkstra",
            side_effect=AssertionError(
                "A visualização não deve recalcular a rota."
            ),
        ):
            response = self.web.get(
                "/network/image",
                query_string=[
                    ("path", code)
                    for code in result["caminho"]
                ],
            )

            self.addCleanup(response.close)

            self.assertEqual(
                response.status_code,
                200,
            )


if __name__ == "__main__":
    unittest.main()
