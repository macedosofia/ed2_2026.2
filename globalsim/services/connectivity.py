from globalsim.models.client import normalize_id
from globalsim.models.country import normalize_code


class ConnectivityService:
    def __init__(
        self,
        client_service,
        country_service,
        package_service,
        graph,
    ):
        self.client_service = client_service
        self.country_service = country_service
        self.package_service = package_service
        self.graph = graph

    def consult(self, client_id, origin, destination):
        client_id = normalize_id(client_id)
        origin = normalize_code(origin)
        destination = normalize_code(destination)

        # Consulta pela Árvore B.
        client = self.client_service.find(client_id)

        if client is None:
            raise LookupError("Cliente não encontrado.")

        # Consulta pela Tabela Hash.
        country = self.country_service.find(destination)

        # Identificação do pacote contratado.
        package = None
        package_covered = None

        if client["pacote"] is not None:
            package = self.package_service.find(
                client["pacote"]
            )

        if package is not None:
            package_covered = destination in package["paises"]

        # Verificação dos vértices.
        missing_vertices = []

        for code in dict.fromkeys((origin, destination)):
            if not self.graph.has_vertex(code):
                missing_vertices.append(code)

        # Cálculo da rota de menor latência.
        route = None

        if not missing_vertices:
            route = self.graph.dijkstra(
                origin,
                destination,
            )

        return {
            "cliente": client,
            "pais": country,
            "cobertura": country is not None,
            "pacote": package,
            "pacote_cobre_destino": package_covered,
            "origem": origin,
            "destino": destination,
            "vertices_ausentes": missing_vertices,
            "rota": route,
        }
