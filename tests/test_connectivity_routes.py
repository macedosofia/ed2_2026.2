import unittest

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from globalsim.app import create_app


DATA_PATH = (
    Path(__file__).resolve().parents[1]
    / "globalsim"
    / "data"
)

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


class ConnectivityRoutesTests(unittest.TestCase):

    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)

        base = Path(directory.name)

        self.config = {
            "TESTING": True,
            "SECRET_KEY": "test",
            "COUNTRIES_PATH": base / "countries.json",
            "CLIENTS_PATH": base / "clients.json",
            "PACKAGES_PATH": base / "packages.json",
            "NETWORK_PATH": base / "network.json",
        }

        for key in (
            "COUNTRIES_PATH",
            "PACKAGES_PATH",
            "NETWORK_PATH",
        ):
            path = self.config[key]

            path.write_bytes(
                (DATA_PATH / path.name).read_bytes()
            )

        self.app = create_app(self.config)
        self.web = self.app.test_client()

        self.clients = self.app.extensions["clients"]
        self.countries = self.app.extensions["countries"]
        self.graph = self.app.extensions["graph"]

        self.connectivity = self.app.extensions[
            "connectivity"
        ]

        self.clients.create({
            "id": 58372,
            "nome": "Maria Silva",
            "email": "maria@example.com",
            "esim": "ESIM-83921",
            "pacote": 102,
            "status": "ativo",
        })

    def consult(self, **overrides):
        params = {
            "client_id": "58372",
            "origin": "BR",
            "destination": "IT",
        }

        params.update(overrides)

        return self.web.get(
            "/connectivity",
            query_string=params,
        )

    def test_connectivity_page(self):
        response = self.web.get("/connectivity")

        self.assertEqual(response.status_code, 200)

        self.assertIn(
            "Consulta de conectividade",
            response.text,
        )

        for field in (
            "client_id",
            "origin",
            "destination",
        ):
            self.assertIn(
                f'name="{field}"',
                response.text,
            )

    def test_navigation_link(self):
        response = self.web.get("/")

        self.assertEqual(response.status_code, 200)

        self.assertIn(
            'href="/connectivity"',
            response.text,
        )

    def test_shared_services(self):
        self.assertIs(
            self.connectivity.client_service,
            self.app.extensions["clients"],
        )

        self.assertIs(
            self.connectivity.country_service,
            self.app.extensions["countries"],
        )

        self.assertIs(
            self.connectivity.package_service,
            self.app.extensions["packages"],
        )

        self.assertIs(
            self.connectivity.graph,
            self.app.extensions["graph"],
        )

    def test_complete_query(self):
        response = self.consult()

        self.assertEqual(response.status_code, 200)

        expected = (
            "Maria Silva",
            "ESIM-83921",
            "Ativo",
            "Europa Plus",
            "10 GB",
            "30 dias",
            "Itália",
            "Disponível",
            "5G",
            "BR → PT → FR → IT",
            "185 ms",
        )

        for text in expected:
            with self.subTest(text=text):
                self.assertIn(text, response.text)

    def test_query_uses_connectivity_service(self):
        with patch.object(
            self.connectivity,
            "consult",
            wraps=self.connectivity.consult,
        ) as consult:

            response = self.consult()

            self.assertEqual(
                response.status_code,
                200,
            )

            consult.assert_called_once_with(
                58372,
                "BR",
                "IT",
            )

    def test_highlighted_route_image(self):
        response = self.consult()

        self.assertEqual(response.status_code, 200)

        self.assertIn(
            "/network/image?path=BR&amp;path=PT"
            "&amp;path=FR&amp;path=IT",
            response.text,
        )

        image_response = self.web.get(
            "/network/image",
            query_string=[
                ("path", "BR"),
                ("path", "PT"),
                ("path", "FR"),
                ("path", "IT"),
            ],
        )

        self.addCleanup(image_response.close)

        self.assertEqual(
            image_response.status_code,
            200,
        )

        self.assertEqual(
            image_response.mimetype,
            "image/png",
        )

        self.assertTrue(
            image_response.data.startswith(
                PNG_SIGNATURE
            )
        )

    def test_invalid_inputs(self):
        cases = (
            {"client_id": ""},
            {"client_id": "0"},
            {"client_id": "-1"},
            {"client_id": "abc"},
            {"origin": "Brasil"},
            {"destination": ""},
            {"destination": "123"},
        )

        for overrides in cases:
            with self.subTest(overrides=overrides):
                response = self.consult(**overrides)

                self.assertEqual(
                    response.status_code,
                    400,
                )

    def test_missing_client(self):
        response = self.consult(
            client_id="99999"
        )

        self.assertEqual(response.status_code, 404)

        self.assertIn(
            "Cliente não encontrado.",
            response.text,
        )

    def test_incompatible_package(self):
        response = self.consult(
            destination="JP"
        )

        self.assertEqual(response.status_code, 200)

        self.assertIn(
            "O país não está incluído no pacote contratado.",
            response.text,
        )

        self.assertIn(
            "210 ms",
            response.text,
        )

    def test_client_without_package_or_esim(self):
        self.clients.update(
            58372,
            {
                "pacote": None,
                "esim": None,
            },
        )

        response = self.consult()

        self.assertEqual(response.status_code, 200)

        self.assertIn(
            "O cliente não possui eSIM associado.",
            response.text,
        )

        self.assertIn(
            "O cliente não possui pacote associado.",
            response.text,
        )

    def test_missing_package_from_catalog(self):
        self.clients.update(
            58372,
            {"pacote": 999},
        )

        response = self.consult()

        self.assertEqual(response.status_code, 200)

        self.assertIn(
            "O pacote associado não foi encontrado no catálogo.",
            response.text,
        )

    def test_missing_coverage(self):
        self.countries.remove("IT")

        response = self.consult()

        self.assertEqual(response.status_code, 200)

        self.assertIn(
            "Não existe cobertura cadastrada",
            response.text,
        )

        self.assertIn(
            "185 ms",
            response.text,
        )

    def test_missing_graph_vertex(self):
        response = self.consult(
            destination="DE"
        )

        self.assertEqual(response.status_code, 200)

        self.assertIn(
            "Países ausentes da rede internacional:",
            response.text,
        )

        self.assertNotIn(
            'src="/network/image',
            response.text,
        )

    def test_unreachable_destination(self):
        self.graph.add_vertex("DE")

        response = self.consult(
            destination="DE"
        )

        self.assertEqual(response.status_code, 200)

        self.assertIn(
            "Não existe caminho entre os países informados.",
            response.text,
        )

    def test_same_origin_and_destination(self):
        response = self.consult(
            origin="IT",
            destination="IT",
        )

        self.assertEqual(response.status_code, 200)

        self.assertIn(
            "0 ms",
            response.text,
        )

    def test_query_without_json_files(self):
        for key in (
            "CLIENTS_PATH",
            "COUNTRIES_PATH",
            "PACKAGES_PATH",
            "NETWORK_PATH",
        ):
            self.config[key].unlink()

        response = self.consult()

        self.assertEqual(response.status_code, 200)

        self.assertIn(
            "185 ms",
            response.text,
        )

    def test_query_preserves_json_files(self):
        paths = [
            self.config[key]
            for key in (
                "CLIENTS_PATH",
                "COUNTRIES_PATH",
                "PACKAGES_PATH",
                "NETWORK_PATH",
            )
        ]

        before = {
            path: path.read_bytes()
            for path in paths
        }

        response = self.consult()

        self.assertEqual(response.status_code, 200)

        for path in paths:
            self.assertEqual(
                path.read_bytes(),
                before[path],
            )

    def test_rejects_post(self):
        response = self.web.post("/connectivity")

        self.assertEqual(
            response.status_code,
            405,
        )


if __name__ == "__main__":
    unittest.main()