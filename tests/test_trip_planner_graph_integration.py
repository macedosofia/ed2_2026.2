from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from globalsim.app import create_app


class TripPlannerGraphIntegrationTests(TestCase):

    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)

        self.app = create_app({
            "TESTING": True,
            "CLIENTS_PATH": Path(directory.name) / "clients.json",
        })

        self.planner = self.app.extensions["trip_planner"]
        self.graph = self.app.extensions["graph"]
        self.clients = self.app.extensions["clients"]
        self.countries = self.app.extensions["countries"]
        self.web = self.app.test_client()

    def test_shared_graph(self):
        self.assertIs(self.planner._graph, self.graph)
        self.assertEqual(self.graph.vertex_count(), 8)
        self.assertEqual(self.graph.edge_count(), 7)

    def test_real_itinerary_latency(self):
        result = self.planner.recommend(
            "BR", ["PT", "FR", "IT"], 25, 8
        )

        connectivity = result["conectividade"]

        self.assertEqual(connectivity["status"], "conectado")
        self.assertEqual(connectivity["latencia_total"], 185)

        self.assertEqual(
            [
                segment["latencia_total"]
                for segment in connectivity["trechos"]
            ],
            [120, 40, 25],
        )

        self.assertEqual(
            result["pacote_recomendado"]["codigo"],
            102,
        )

    def test_real_intermediate_countries(self):
        result = self.planner.recommend(
            "BR", ["IT"], 25, 8
        )

        segment = result["conectividade"]["trechos"][0]

        self.assertEqual(
            segment["caminho"],
            ["BR", "PT", "FR", "IT"],
        )

        self.assertEqual(segment["latencia_total"], 185)

    def test_missing_country(self):
        result = self.planner.recommend(
            "BR", ["ZZ"], 25, 8
        )

        connectivity = result["conectividade"]

        self.assertEqual(connectivity["status"], "incompleto")
        self.assertEqual(
            connectivity["trechos"][0]["status"],
            "pais_ausente",
        )
        self.assertIsNone(connectivity["latencia_total"])
        self.assertEqual(result["status"], "sem_cobertura")

    def test_real_web_integration(self):
        response = self.web.post(
            "/trip-planner",
            data={
                "origin": "BR",
                "destinations": "PT,FR,IT",
                "duration_days": "25",
                "data_gb": "8",
            },
        )

        self.assertEqual(response.status_code, 200)

        for expected in (
            "185 ms",
            "120 ms",
            "40 ms",
            "25 ms",
            "Europa Plus (102)",
        ):
            self.assertIn(expected, response.text)

    def test_three_data_structures_integration(self):
        self.clients.create({
            "id": 58372,
            "nome": "Maria Silva",
            "email": "maria@example.com",
            "esim": "ESIM-83921",
            "pacote": 101,
            "status": "ativo",
        })

        with (
            patch.object(
                self.countries,
                "find",
                wraps=self.countries.find,
            ) as hash_find,
            patch.object(
                self.clients,
                "find",
                wraps=self.clients.find,
            ) as client_find,
            patch.object(
                self.graph,
                "dijkstra",
                wraps=self.graph.dijkstra,
            ) as dijkstra,
        ):
            result = self.planner.recommend(
                "BR",
                ["PT", "FR", "IT"],
                25,
                8,
                client_id=58372,
            )

        self.assertEqual(hash_find.call_count, 3)
        client_find.assert_called_once_with(58372)
        self.assertEqual(dijkstra.call_count, 3)

        self.assertEqual(
            result["cliente"]["nome"],
            "Maria Silva",
        )
        self.assertEqual(result["pacote_atual"]["codigo"], 101)
        self.assertEqual(result["pacote_recomendado"]["codigo"], 102)
        self.assertEqual(
            result["conectividade"]["latencia_total"],
            185,
        )

    def test_same_country_zero_latency(self):
        result = self.planner.recommend(
            "BR", ["BR"], 10, 3
        )

        connectivity = result["conectividade"]

        self.assertEqual(connectivity["status"], "conectado")
        self.assertEqual(connectivity["latencia_total"], 0)

    def test_graph_is_not_modified(self):
        vertices_before = self.graph.vertices()
        edges_before = self.graph.edges()

        self.planner.recommend(
            "BR", ["PT", "FR", "IT"], 25, 8
        )

        self.assertEqual(
            self.graph.vertices(),
            vertices_before,
        )
        self.assertEqual(
            self.graph.edges(),
            edges_before,
        )