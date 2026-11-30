import unittest

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from globalsim.persistence.network_json import load_network
from globalsim.services.clients import ClientService
from globalsim.services.countries import CountryService
from globalsim.services.packages import PackageService
from globalsim.services.connectivity import ConnectivityService


DATA_PATH = (
    Path(__file__).resolve().parents[1]
    / "globalsim"
    / "data"
)


class ConnectivityTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)

        base = Path(directory.name)

        self.clients_path = base / "clients.json"
        self.countries_path = base / "countries.json"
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

        self.clients = ClientService(self.clients_path)
        self.countries = CountryService(self.countries_path)
        self.packages = PackageService(self.packages_path)
        self.graph = load_network(self.network_path)

        self.connectivity = ConnectivityService(
            client_service=self.clients,
            country_service=self.countries,
            package_service=self.packages,
            graph=self.graph,
        )

        self.clients.create({
            "id": 58372,
            "nome": "Maria Silva",
            "email": "maria@example.com",
            "esim": "ESIM-83921",
            "pacote": 102,
            "status": "ativo",
        })

    def test_complete_connectivity_query(self):
        result = self.connectivity.consult(
            58372,
            "BR",
            "IT",
        )

        self.assertEqual(
            result["cliente"]["nome"],
            "Maria Silva",
        )

        self.assertEqual(
            result["cliente"]["esim"],
            "ESIM-83921",
        )

        self.assertEqual(
            result["pais"]["codigo"],
            "IT",
        )

        self.assertTrue(result["cobertura"])

        self.assertEqual(
            result["pacote"]["nome"],
            "Europa Plus",
        )

        self.assertEqual(
            result["pacote"]["dados_gb"],
            10,
        )

        self.assertEqual(
            result["pacote"]["validade_dias"],
            30,
        )

        self.assertTrue(result["pacote_cobre_destino"])

        self.assertEqual(
            result["rota"],
            {
                "caminho": ["BR", "PT", "FR", "IT"],
                "latencia_total": 185,
            },
        )

    def test_uses_existing_data_structures(self):
        with (
            patch.object(
                self.clients.tree,
                "find",
                wraps=self.clients.tree.find,
            ) as tree_find,
            patch.object(
                self.countries.table,
                "find",
                wraps=self.countries.table.find,
            ) as hash_find,
            patch.object(
                self.packages,
                "find",
                wraps=self.packages.find,
            ) as package_find,
            patch.object(
                self.graph,
                "dijkstra",
                wraps=self.graph.dijkstra,
            ) as dijkstra,
        ):
            self.connectivity.consult(
                58372,
                "BR",
                "IT",
            )

            tree_find.assert_called_once_with(58372)
            hash_find.assert_called_once_with("IT")
            package_find.assert_called_once_with(102)
            dijkstra.assert_called_once_with("BR", "IT")

    def test_normalizes_country_codes(self):
        result = self.connectivity.consult(
            58372,
            " br ",
            " it ",
        )

        self.assertEqual(result["origem"], "BR")
        self.assertEqual(result["destino"], "IT")

        self.assertEqual(
            result["rota"]["latencia_total"],
            185,
        )

    def test_rejects_invalid_inputs(self):
        cases = (
            (0, "BR", "IT"),
            (-1, "BR", "IT"),
            ("58372", "BR", "IT"),
            (True, "BR", "IT"),
            (58372, "Brasil", "IT"),
            (58372, "BR", ""),
        )

        for client_id, origin, destination in cases:
            with self.subTest(
                client_id=client_id,
                origin=origin,
                destination=destination,
            ):
                with self.assertRaises(ValueError):
                    self.connectivity.consult(
                        client_id,
                        origin,
                        destination,
                    )

    def test_missing_client(self):
        with self.assertRaises(LookupError):
            self.connectivity.consult(
                99999,
                "BR",
                "IT",
            )

    def test_incompatible_package(self):
        result = self.connectivity.consult(
            58372,
            "BR",
            "JP",
        )

        self.assertTrue(result["cobertura"])

        self.assertFalse(
            result["pacote_cobre_destino"]
        )

        self.assertEqual(
            result["rota"]["latencia_total"],
            210,
        )

    def test_client_without_package_or_esim(self):
        self.clients.update(
            58372,
            {
                "pacote": None,
                "esim": None,
            },
        )

        result = self.connectivity.consult(
            58372,
            "BR",
            "IT",
        )

        self.assertIsNone(result["cliente"]["esim"])
        self.assertIsNone(result["pacote"])

        self.assertIsNone(
            result["pacote_cobre_destino"]
        )

        self.assertEqual(
            result["rota"]["latencia_total"],
            185,
        )

    def test_package_missing_from_catalog(self):
        self.clients.update(
            58372,
            {"pacote": 999},
        )

        result = self.connectivity.consult(
            58372,
            "BR",
            "IT",
        )

        self.assertIsNone(result["pacote"])

        self.assertIsNone(
            result["pacote_cobre_destino"]
        )

        self.assertIsNotNone(result["rota"])

    def test_destination_without_coverage(self):
        self.countries.remove("IT")

        result = self.connectivity.consult(
            58372,
            "BR",
            "IT",
        )

        self.assertIsNone(result["pais"])
        self.assertFalse(result["cobertura"])

        self.assertEqual(
            result["rota"]["latencia_total"],
            185,
        )

    def test_missing_graph_vertices(self):
        cases = (
            ("DE", "IT", ["DE"]),
            ("BR", "DE", ["DE"]),
            ("DE", "MX", ["DE", "MX"]),
            ("DE", "DE", ["DE"]),
        )

        for origin, destination, expected in cases:
            with self.subTest(
                origin=origin,
                destination=destination,
            ):
                with patch.object(
                    self.graph,
                    "dijkstra",
                ) as dijkstra:

                    result = self.connectivity.consult(
                        58372,
                        origin,
                        destination,
                    )

                    self.assertEqual(
                        result["vertices_ausentes"],
                        expected,
                    )

                    self.assertIsNone(result["rota"])

                    dijkstra.assert_not_called()

    def test_unreachable_destination(self):
        self.graph.add_vertex("DE")

        result = self.connectivity.consult(
            58372,
            "BR",
            "DE",
        )

        self.assertEqual(
            result["vertices_ausentes"],
            [],
        )

        self.assertIsNone(result["rota"])

    def test_same_origin_and_destination(self):
        result = self.connectivity.consult(
            58372,
            "IT",
            "IT",
        )

        self.assertEqual(
            result["rota"],
            {
                "caminho": ["IT"],
                "latencia_total": 0,
            },
        )

    def test_query_preserves_records_and_json(self):
        paths = (
            self.clients_path,
            self.countries_path,
            self.packages_path,
            self.network_path,
        )

        files_before = {
            path: path.read_bytes()
            for path in paths
        }

        vertices_before = self.graph.vertices()
        edges_before = self.graph.edges()

        client_before = self.clients.find(58372)
        country_before = self.countries.find("IT")
        package_before = self.packages.find(102)

        self.connectivity.consult(
            58372,
            "BR",
            "IT",
        )

        for path in paths:
            self.assertEqual(
                path.read_bytes(),
                files_before[path],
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
            self.clients.find(58372),
            client_before,
        )

        self.assertEqual(
            self.countries.find("IT"),
            country_before,
        )

        self.assertEqual(
            self.packages.find(102),
            package_before,
        )

    def test_query_does_not_reload_json(self):
        for path in (
            self.clients_path,
            self.countries_path,
            self.packages_path,
            self.network_path,
        ):
            path.unlink()

        result = self.connectivity.consult(
            58372,
            "BR",
            "IT",
        )

        self.assertEqual(
            result["cliente"]["nome"],
            "Maria Silva",
        )

        self.assertEqual(
            result["rota"]["latencia_total"],
            185,
        )


if __name__ == "__main__":
    unittest.main()
