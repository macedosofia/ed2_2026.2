from unittest import TestCase
from unittest.mock import Mock, call

from globalsim.services.trip_planner import TripPlannerService


class TripPlannerConnectivityTests(TestCase):

    def setUp(self):
        self.graph = Mock()
        self.graph.has_vertex.return_value = True

        self.planner = TripPlannerService(
            None, None, graph=self.graph
        )

    def test_without_graph(self):
        planner = TripPlannerService(None, None)

        result = planner._calculate_connectivity(
            "BR", ["PT"]
        )

        self.assertEqual(result["status"], "indisponivel")
        self.assertEqual(result["trechos"], [])
        self.assertIsNone(result["latencia_total"])

    def test_connected_itinerary(self):
        self.graph.dijkstra.side_effect = lambda a, b: {
            "caminho": [a, b],
            "latencia_total": 50,
        }

        result = self.planner._calculate_connectivity(
            "BR", ["PT", "FR", "IT"]
        )

        self.assertEqual(result["status"], "conectado")
        self.assertEqual(len(result["trechos"]), 3)
        self.assertEqual(result["latencia_total"], 150)

        self.assertEqual(
            self.graph.dijkstra.call_args_list,
            [
                call("BR", "PT"),
                call("PT", "FR"),
                call("FR", "IT"),
            ],
        )

    def test_disconnected_segment(self):
        self.graph.dijkstra.return_value = None

        result = self.planner._calculate_connectivity(
            "BR", ["PT"]
        )

        self.assertEqual(result["status"], "incompleto")
        self.assertEqual(
            result["trechos"][0]["status"],
            "sem_conexao",
        )
        self.assertIsNone(result["latencia_total"])

    def test_missing_country(self):
        self.graph.has_vertex.side_effect = (
            lambda code: code != "ZZ"
        )

        result = self.planner._calculate_connectivity(
            "BR", ["ZZ"]
        )

        self.assertEqual(result["status"], "incompleto")
        self.assertEqual(
            result["trechos"][0]["status"],
            "pais_ausente",
        )
        self.graph.dijkstra.assert_not_called()

    def test_intermediate_countries(self):
        self.graph.dijkstra.return_value = {
            "caminho": ["BR", "PT", "FR"],
            "latencia_total": 120,
        }

        result = self.planner._calculate_connectivity(
            "BR", ["FR"]
        )

        self.assertEqual(
            result["trechos"][0]["caminho"],
            ["BR", "PT", "FR"],
        )
        self.assertEqual(result["latencia_total"], 120)

    def test_partially_connected_itinerary(self):
        self.graph.dijkstra.side_effect = [
            {
                "caminho": ["BR", "PT"],
                "latencia_total": 50,
            },
            None,
            {
                "caminho": ["FR", "IT"],
                "latencia_total": 30,
            },
        ]

        result = self.planner._calculate_connectivity(
            "BR", ["PT", "FR", "IT"]
        )

        self.assertEqual(result["status"], "incompleto")
        self.assertEqual(len(result["trechos"]), 3)
        self.assertIsNone(result["latencia_total"])

        self.assertEqual(
            [segment["status"] for segment in result["trechos"]],
            ["conectado", "sem_conexao", "conectado"],
        )

    def test_same_origin_and_destination(self):
        self.graph.dijkstra.return_value = {
            "caminho": ["BR"],
            "latencia_total": 0,
        }

        result = self.planner._calculate_connectivity(
            "BR", ["BR"]
        )

        self.assertEqual(result["status"], "conectado")
        self.assertEqual(result["latencia_total"], 0)