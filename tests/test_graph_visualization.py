import unittest
from io import BytesIO
from pathlib import Path
from unittest.mock import patch

from globalsim.persistence.network_json import load_network
from globalsim.services.graph_visualization import render_graph
from globalsim.structures.graph import Graph


PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"

DATA_PATH = (
    Path(__file__).resolve().parents[1]
    / "globalsim"
    / "data"
    / "network.json"
)


class GraphVisualizationTests(unittest.TestCase):
    def setUp(self):
        self.graph = load_network(DATA_PATH)

    def test_render_returns_bytes_buffer(self):
        buffer = render_graph(self.graph)

        self.addCleanup(buffer.close)

        self.assertIsInstance(buffer, BytesIO)

    def test_render_generates_png(self):
        buffer = render_graph(self.graph)

        self.addCleanup(buffer.close)

        self.assertEqual(
            buffer.read(8),
            PNG_SIGNATURE
        )

    def test_render_starts_at_beginning_of_buffer(self):
        buffer = render_graph(self.graph)

        self.addCleanup(buffer.close)

        self.assertEqual(buffer.tell(), 0)

    def test_render_preserves_original_graph(self):
        vertices_before = self.graph.vertices()
        edges_before = self.graph.edges()

        buffer = render_graph(self.graph)

        self.addCleanup(buffer.close)

        self.assertEqual(
            self.graph.vertices(),
            vertices_before
        )

        self.assertEqual(
            self.graph.edges(),
            edges_before
        )

        self.assertEqual(
            self.graph.vertex_count(),
            8
        )

        self.assertEqual(
            self.graph.edge_count(),
            7
        )

    def test_render_uses_vertices_and_latency_labels(self):
        with patch(
            "globalsim.services.graph_visualization.ig.plot"
        ) as plot:
            buffer = render_graph(self.graph)

            self.addCleanup(buffer.close)

            plot.assert_called_once()

            options = plot.call_args.kwargs

            self.assertEqual(
                options["vertex_label"],
                self.graph.vertices()
            )

            self.assertEqual(
                options["edge_label"],
                [
                    f"{weight} ms"
                    for _, _, weight in self.graph.edges()
                ]
            )

    def test_render_empty_graph(self):
        graph = Graph()

        buffer = render_graph(graph)

        self.addCleanup(buffer.close)

        self.assertEqual(
            buffer.read(8),
            PNG_SIGNATURE
        )

    def test_render_isolated_vertex(self):
        graph = Graph()

        graph.add_vertex("BR")

        buffer = render_graph(graph)

        self.addCleanup(buffer.close)

        self.assertEqual(
            buffer.read(8),
            PNG_SIGNATURE
        )

    def test_render_creates_independent_buffers(self):
        first_buffer = render_graph(self.graph)
        second_buffer = render_graph(self.graph)

        self.addCleanup(first_buffer.close)
        self.addCleanup(second_buffer.close)

        self.assertIsNot(
            first_buffer,
            second_buffer
        )

        first_buffer.close()

        self.assertEqual(
            second_buffer.read(8),
            PNG_SIGNATURE
        )


if __name__ == "__main__":
    unittest.main()
