from unittest import TestCase
from unittest.mock import Mock, call
from tempfile import TemporaryDirectory
from pathlib import Path

from globalsim.app import create_app


class TripPlannerConnectivityRoutesTests(TestCase):

    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)

        self.app = create_app({
            "TESTING": True,
            "CLIENTS_PATH": Path(directory.name) / "clients.json",
        })

        self.web = self.app.test_client()
        self.graph = Mock()
        self.graph.has_vertex.return_value = True
        self.planner = self.app.extensions["trip_planner"]

    def post_trip(self, **overrides):
        data = {
            "origin": "BR",
            "destinations": "PT,FR,IT",
            "duration_days": "25",
            "data_gb": "8",
        }

        data.update(overrides)

        return self.web.post("/trip-planner", data=data)

    def test_connectivity_without_graph(self):
        self.planner._graph = None

        response = self.post_trip()

        self.assertEqual(response.status_code, 200)
        self.assertIn('id="connectivity"', response.text)
        self.assertIn(
            "Consulta de conectividade indisponível",
            response.text,
        )
        self.assertIn("Europa Plus (102)", response.text)

    def test_connected_itinerary(self):
        self.planner._graph = self.graph

        self.graph.dijkstra.side_effect = lambda a, b: {
            "caminho": [a, b],
            "latencia_total": 50,
        }

        response = self.post_trip()

        self.assertEqual(response.status_code, 200)
        self.assertIn("150 ms", response.text)
        self.assertIn("Conectado", response.text)
        self.assertIn("Europa Plus (102)", response.text)

        self.assertEqual(
            self.graph.dijkstra.call_args_list,
            [
                call("BR", "PT"),
                call("PT", "FR"),
                call("FR", "IT"),
            ],
        )

    def test_disconnected_itinerary(self):
        self.planner._graph = self.graph
        self.graph.dijkstra.return_value = None

        response = self.post_trip(destinations="PT")

        self.assertEqual(response.status_code, 200)
        self.assertIn("Sem conexão", response.text)
        self.assertIn(
            "O roteiro possui trechos sem conectividade",
            response.text,
        )
        self.assertIn("Europa Plus (102)", response.text)

    def test_missing_country(self):
        self.planner._graph = self.graph

        self.graph.has_vertex.side_effect = (
            lambda code: code != "ZZ"
        )

        response = self.post_trip(
            origin="ZZ",
            destinations="PT",
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn("País ausente no grafo", response.text)
        self.graph.dijkstra.assert_not_called()

    def test_intermediate_countries(self):
        self.planner._graph = self.graph

        self.graph.dijkstra.return_value = {
            "caminho": ["BR", "PT", "FR"],
            "latencia_total": 120,
        }

        response = self.post_trip(destinations="FR")

        self.assertEqual(response.status_code, 200)
        self.assertIn("BR → PT → FR", response.text)
        self.assertIn("120 ms", response.text)

    def test_invalid_input_does_not_call_dijkstra(self):
        self.planner._graph = self.graph

        response = self.post_trip(duration_days="-1")

        self.assertEqual(response.status_code, 400)
        self.graph.dijkstra.assert_not_called()