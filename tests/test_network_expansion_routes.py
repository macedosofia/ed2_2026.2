
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from globalsim.app import create_app
from globalsim.services.network_expansion import NetworkExpansionService


DATA_PATH = (
    Path(__file__).resolve().parents[1]
    / "globalsim"
    / "data"
)


class NetworkExpansionRouteTests(TestCase):

    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)

        base = Path(directory.name)

        self.countries_path = base / "countries.json"
        self.packages_path = base / "packages.json"
        self.clients_path = base / "clients.json"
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
            "PACKAGES_PATH": self.packages_path,
            "CLIENTS_PATH": self.clients_path,
            "NETWORK_PATH": self.network_path,
        })

        self.graph = self.app.extensions["graph"]

        self.web = self.app.test_client()

    def _post_proposals(self, origins, destinations, weights):
        return self.web.post(
            "/network-expansion",
            data={
                "origin": origins,
                "destination": destinations,
                "weight": weights,
            },
        )

    def test_get_displays_network_expansion_page(self):
        response = self.web.get("/network-expansion")

        self.assertEqual(response.status_code, 200)

        self.assertIn(
            "Simulador Inteligente de Expansão",
            response.text,
        )

        self.assertIn("Rede original", response.text)
        self.assertIn("Propostas de expansão", response.text)
        self.assertIn("Comparar propostas", response.text)

    def test_get_displays_original_network_metrics(self):
        response = self.web.get("/network-expansion")

        self.assertEqual(response.status_code, 200)

        self.assertIn("4995 ms", response.text)
        self.assertIn("178.39 ms", response.text)
        self.assertIn("Pares alcançáveis", response.text)

    def test_get_uses_shared_country_service(self):
        countries = self.app.extensions["countries"]

        lookups_before = countries.statistics()["lookups"]

        response = self.web.get("/network-expansion")

        self.assertEqual(response.status_code, 200)

        lookups_after = countries.statistics()["lookups"]

        self.assertEqual(
            lookups_after - lookups_before,
            self.graph.vertex_count(),
        )

        self.assertIn('value="BR"', response.text)
        self.assertIn('value="IT"', response.text)

    def test_post_simulates_valid_proposal(self):
        response = self._post_proposals(
            ["BR"],
            ["IT"],
            ["90"],
        )

        self.assertEqual(response.status_code, 200)

        self.assertIn(
            "Resultado da simulação",
            response.text,
        )

        self.assertIn(
            "Proposta recomendada",
            response.text,
        )

        self.assertIn("560 ms", response.text)
        self.assertIn("Ranking das propostas", response.text)

    def test_post_compares_multiple_proposals(self):
        response = self._post_proposals(
            ["BR", "BR"],
            ["IT", "ES"],
            ["90", "1000"],
        )

        self.assertEqual(response.status_code, 200)

        self.assertIn("Proposta recomendada", response.text)
        self.assertIn("Ranking das propostas", response.text)
        self.assertIn("560 ms", response.text)
        self.assertIn("1000 ms", response.text)

    def test_post_ignores_empty_optional_rows(self):
        response = self._post_proposals(
            ["BR", "", ""],
            ["IT", "", ""],
            ["90", "", ""],
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn("560 ms", response.text)

    def test_post_rejects_invalid_proposals(self):
        proposals = [
            ("BR", "BR", "90"),
            ("BR", "XX", "90"),
            ("BR", "PT", "90"),
            ("BR", "IT", "0"),
            ("BR", "IT", "-10"),
            ("BR", "IT", "90.5"),
            ("BR", "IT", "abc"),
            ("BR", "IT", "True"),
        ]

        for origin, destination, weight in proposals:
            with self.subTest(
                origin=origin,
                destination=destination,
                weight=weight,
            ):
                response = self._post_proposals(
                    [origin],
                    [destination],
                    [weight],
                )

                self.assertEqual(response.status_code, 400)
                self.assertIn('role="alert"', response.text)

    def test_post_rejects_duplicate_proposals(self):
        response = self._post_proposals(
            ["BR", "IT"],
            ["IT", "BR"],
            ["90", "100"],
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("Proposta duplicada", response.text)

    def test_post_rejects_incomplete_or_empty_form(self):
        cases = [
            (["BR"], ["IT"], []),
            (["BR"], [""], ["90"]),
            ([""], [""], [""]),
        ]

        for origins, destinations, weights in cases:
            with self.subTest(
                origins=origins,
                destinations=destinations,
                weights=weights,
            ):
                response = self._post_proposals(
                    origins,
                    destinations,
                    weights,
                )

                self.assertEqual(response.status_code, 400)

    def test_post_does_not_recommend_without_benefit(self):
        response = self._post_proposals(
            ["BR"],
            ["IT"],
            ["1000"],
        )

        self.assertEqual(response.status_code, 200)

        self.assertIn(
            "Nenhuma proposta apresentou benefícios.",
            response.text,
        )

        self.assertNotIn(
            "Proposta recomendada",
            response.text,
        )

    def test_post_preserves_original_graph_and_files(self):
        original_vertices = self.graph.vertices()
        original_edges = self.graph.edges()

        files = {
            path: path.read_bytes()
            for path in (
                self.network_path,
                self.countries_path,
                self.packages_path,
            )
        }

        response = self._post_proposals(
            ["BR"],
            ["IT"],
            ["90"],
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            self.graph.vertices(),
            original_vertices,
        )

        self.assertEqual(
            self.graph.edges(),
            original_edges,
        )

        self.assertFalse(
            self.graph.has_edge("BR", "IT")
        )

        for path, content in files.items():
            self.assertEqual(
                path.read_bytes(),
                content,
            )

        self.assertFalse(self.clients_path.exists())


    def test_get_displays_dynamic_proposal_controls(self):
        response = self.web.get("/network-expansion")

        self.assertEqual(response.status_code, 200)
        self.assertIn('id="proposal-list"', response.text)
        self.assertIn('id="proposal-template"', response.text)
        self.assertIn('id="add-proposal"', response.text)
        self.assertIn('data-max-proposals="20"', response.text)
        self.assertIn(
            "/static/js/network_expansion.js",
            response.text,
        )

    def test_post_preserves_submitted_proposal(self):
        response = self._post_proposals(
            ["BR"],
            ["IT"],
            ["90"],
        )

        self.assertEqual(response.status_code, 200)

        self.assertIn('value="BR" selected', response.text)
        self.assertIn('value="IT" selected', response.text)
        self.assertIn('value="90"', response.text)

    def test_invalid_post_preserves_submitted_values(self):
        response = self._post_proposals(
            ["BR"],
            ["IT"],
            ["0"],
        )

        self.assertEqual(response.status_code, 400)

        self.assertIn('value="BR" selected', response.text)
        self.assertIn('value="IT" selected', response.text)
        self.assertIn('value="0"', response.text)

    def test_post_rejects_more_than_maximum_proposals(self):
        from itertools import combinations

        proposals = [
            (origin, destination)
            for origin, destination in combinations(
                self.graph.vertices(), 2
            )
            if not self.graph.has_edge(origin, destination)
        ]

        self.assertEqual(len(proposals), 21)

        response = self._post_proposals(
            [origin for origin, _ in proposals],
            [destination for _, destination in proposals],
            ["90"] * len(proposals),
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("no máximo 20 propostas", response.text)


    def test_get_displays_original_graph_svg(self):
        response = self.web.get("/network-expansion")

        self.assertEqual(response.status_code, 200)
        self.assertIn('data-graph="original"', response.text)

        self.assertEqual(
            response.text.count('data-code="'),
            self.graph.vertex_count(),
        )

        self.assertEqual(
            response.text.count('data-edge-kind="existing"'),
            len(self.graph.edges()),
        )

        self.assertNotIn(
            'data-edge-kind="new"',
            response.text,
        )

    def test_post_displays_each_expanded_graph(self):
        response = self._post_proposals(
            ["BR", "BR"],
            ["IT", "ES"],
            ["90", "1000"],
        )

        self.assertEqual(response.status_code, 200)

        self.assertIn('data-graph="original"', response.text)
        self.assertIn('data-graph="expanded-1"', response.text)
        self.assertIn('data-graph="expanded-2"', response.text)

        self.assertEqual(
            response.text.count('data-edge-kind="new"'),
            2,
        )

        self.assertEqual(
            response.text.count('data-edge-kind="existing"'),
            len(self.graph.edges()) * 3,
        )

        self.assertIn('data-weight="90"', response.text)
        self.assertIn('data-weight="1000"', response.text)

    def test_graph_visualization_includes_new_isolated_vertex(self):
        self.graph.add_vertex("ZZ")

        response = self.web.get("/network-expansion")

        self.assertEqual(response.status_code, 200)
        self.assertIn('data-code="ZZ"', response.text)

        self.assertEqual(
            response.text.count('data-code="'),
            self.graph.vertex_count(),
        )

    def test_network_expansion_static_assets_are_available(self):
        paths = [
            "/static/css/network_expansion.css",
            "/static/js/network_expansion.js",
        ]

        for path in paths:
            with self.subTest(path=path):
                response = self.web.get(path)

                try:
                    self.assertEqual(response.status_code, 200)
                    self.assertTrue(response.data.strip())
                finally:
                    response.close()


    def test_post_displays_comparative_metrics(self):
        response = self._post_proposals(
            ["BR"],
            ["IT"],
            ["90"],
        )

        self.assertEqual(response.status_code, 200)

        self.assertIn(
            "Indicadores comparativos de desempenho",
            response.text,
        )

        self.assertIn("178.39 ms", response.text)
        self.assertIn("158.39 ms", response.text)
        self.assertIn("4995 ms", response.text)
        self.assertIn("4435 ms", response.text)
        self.assertIn("395 ms", response.text)
        self.assertIn("360 ms", response.text)
        self.assertIn("560 ms", response.text)
        self.assertIn("11.21 %", response.text)

        self.assertEqual(
            response.text.count("<progress"),
            6,
        )

    def test_post_displays_improved_shortest_paths(self):
        response = self._post_proposals(
            ["BR"],
            ["IT"],
            ["90"],
        )

        self.assertEqual(response.status_code, 200)

        self.assertIn(
            "Caminhos beneficiados pelo Dijkstra",
            response.text,
        )

        self.assertIn(
            "BR → PT → FR → IT",
            response.text,
        )

        self.assertIn("BR → IT", response.text)
        self.assertIn("185 ms", response.text)
        self.assertIn("95 ms", response.text)

        self.assertEqual(
            response.text.count(
                'data-pair-kind="improved"'
            ),
            8,
        )

    def test_post_displays_each_scenario_metrics(self):
        response = self._post_proposals(
            ["BR", "BR"],
            ["IT", "ES"],
            ["90", "1000"],
        )

        self.assertEqual(response.status_code, 200)

        self.assertIn(
            'data-scenario-rank="1"',
            response.text,
        )

        self.assertIn(
            'data-scenario-rank="2"',
            response.text,
        )

        self.assertEqual(
            response.text.count(
                'class="expansion-recommended"'
            ),
            1,
        )

        self.assertEqual(
            response.text.count("<progress"),
            12,
        )

    def test_post_displays_newly_connected_paths(self):
        self.graph.add_vertex("ZZ")

        response = self._post_proposals(
            ["BR"],
            ["ZZ"],
            ["40"],
        )

        self.assertEqual(response.status_code, 200)

        self.assertIn(
            "Novos caminhos alcançáveis",
            response.text,
        )

        self.assertEqual(
            response.text.count(
                'data-pair-kind="newly-connected"'
            ),
            8,
        )

        self.assertNotIn(
            'data-pair-kind="improved"',
            response.text,
        )

        self.assertIn("BR → ZZ", response.text)

        self.assertFalse(
            self.graph.has_edge("BR", "ZZ")
        )

    def test_post_displays_no_benefit_details(self):
        response = self._post_proposals(
            ["BR"],
            ["IT"],
            ["1000"],
        )

        self.assertEqual(response.status_code, 200)

        self.assertIn(
            "Esta expansão não apresenta benefícios.",
            response.text,
        )

        self.assertIn(
            "Nenhum par apresentou redução de latência.",
            response.text,
        )

        self.assertNotIn(
            'data-pair-kind="improved"',
            response.text,
        )

        self.assertNotIn(
            'data-pair-kind="newly-connected"',
            response.text,
        )

        self.assertNotIn(
            'class="expansion-recommended"',
            response.text,
        )


    def test_app_registers_network_expansion_service(self):
        self.assertIn(
            "network_expansion",
            self.app.extensions,
        )

        service = self.app.extensions["network_expansion"]

        self.assertIsInstance(
            service,
            NetworkExpansionService,
        )

        self.graph.add_vertex("ZZ")

        result = service.get_original_network()

        self.assertIn("ZZ", result["vertices"])

    def test_main_menu_displays_network_expansion_link(self):
        response = self.web.get("/")

        self.assertEqual(response.status_code, 200)

        self.assertIn(
            'href="/network-expansion"',
            response.text,
        )

        self.assertIn(
            "Simulador de Expansão",
            response.text,
        )

        self.assertIn(
            "Planejador Multidestinos",
            response.text,
        )
