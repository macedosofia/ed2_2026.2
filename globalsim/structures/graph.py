from collections import deque

import igraph as ig

from globalsim.models.country import normalize_code


class Graph:
    def __init__(self):
        self._graph = ig.Graph(directed=False)

    def add_vertex(self, code):
        code = normalize_code(code)

        if self.has_vertex(code):
            raise ValueError(
                f"O país {code} já existe no grafo."
            )

        self._graph.add_vertex(name=code)

    def has_vertex(self, code):
        code = normalize_code(code)

        if self.vertex_count() == 0:
            return False

        try:
            self._graph.vs.find(code)
            return True

        except ValueError:
            return False

    def vertices(self):
        return [
            vertex["name"]
            for vertex in self._graph.vs
        ]

    def vertex_count(self):
        return self._graph.vcount()

    def add_edge(self, origin, destination, weight):
        origin = normalize_code(origin)
        destination = normalize_code(destination)

        if not self.has_vertex(origin):
            raise ValueError(
                f"O país {origin} não existe no grafo."
            )

        if not self.has_vertex(destination):
            raise ValueError(
                f"O país {destination} não existe no grafo."
            )

        if origin == destination:
            raise ValueError(
                "Não é permitido conectar um país a ele mesmo."
            )

        if type(weight) is not int or weight <= 0:
            raise ValueError(
                "A latência deve ser um inteiro positivo."
            )

        if self.has_edge(origin, destination):
            raise ValueError(
                f"A conexão entre {origin} e {destination} já existe."
            )

        self._graph.add_edge(
            origin,
            destination,
            peso=weight
        )

    def _edge_id(self, origin, destination):
        origin = normalize_code(origin)
        destination = normalize_code(destination)

        if not self.has_vertex(origin):
            return -1

        if not self.has_vertex(destination):
            return -1

        return self._graph.get_eid(
            origin,
            destination,
            directed=False,
            error=False
        )

    def has_edge(self, origin, destination):
        return self._edge_id(origin, destination) != -1

    def edges(self):
        return [
            (
                self._graph.vs[edge.source]["name"],
                self._graph.vs[edge.target]["name"],
                edge["peso"]
            )
            for edge in self._graph.es
        ]

    def neighbors(self, code):
        code = normalize_code(code)

        if not self.has_vertex(code):
            raise ValueError(
                f"O país {code} não existe no grafo."
            )

        indices = self._graph.neighbors(code)

        return [
            self._graph.vs[index]["name"]
            for index in indices
        ]

    def bfs(self, origin, destination=None):
        """Visita os países alcançáveis em ordem de distância em conexões.

        Sem destino, retorna a lista na ordem de visita. Com destino, retorna
        o caminho com menos conexões e sua contagem, ou None se não houver rota.
        """
        origin, destination = self._traversal_endpoints(origin, destination)
        predecessors = {origin: None}
        queue = deque([origin])

        while queue:
            current = queue.popleft()
            if current == destination:
                break

            for neighbor in self.neighbors(current):
                if neighbor not in predecessors:
                    predecessors[neighbor] = current
                    queue.append(neighbor)

        return self._traversal_result(predecessors, destination)

    def dfs(self, origin, destination=None):
        """Explora cada ramo da rede em profundidade.

        Sem destino, retorna a lista na ordem de visita. Com destino, retorna
        o primeiro caminho encontrado e sua contagem, ou None se não houver rota.
        """
        origin, destination = self._traversal_endpoints(origin, destination)
        predecessors = {}
        stack = [(origin, None)]

        while stack:
            current, parent = stack.pop()
            if current in predecessors:
                continue

            predecessors[current] = parent
            if current == destination:
                break

            # Empilha em ordem inversa para visitar o primeiro vizinho antes dos demais.
            for neighbor in reversed(self.neighbors(current)):
                if neighbor not in predecessors:
                    stack.append((neighbor, current))

        return self._traversal_result(predecessors, destination)

    def _traversal_endpoints(self, origin, destination):
        origin = normalize_code(origin)
        if destination is not None:
            destination = normalize_code(destination)

        for code in (origin, destination):
            if code is not None and not self.has_vertex(code):
                raise ValueError(f"O país {code} não existe no grafo.")

        return origin, destination

    @staticmethod
    def _traversal_result(predecessors, destination):
        if destination is None:
            return list(predecessors)
        if destination not in predecessors:
            return None

        path = []
        current = destination
        while current is not None:
            path.append(current)
            current = predecessors[current]
        path.reverse()

        return {"caminho": path, "conexoes": len(path) - 1}

    def get_weight(self, origin, destination):
        edge_id = self._edge_id(origin, destination)

        if edge_id == -1:
            raise ValueError(
                f"Não existe conexão entre {origin} e {destination}."
            )

        return self._graph.es[edge_id]["peso"]

    def edge_count(self):
        return self._graph.ecount()

    def dijkstra(self, origin, destination):
        """Retorna o caminho de menor latência e o total em milissegundos.

        Levanta ValueError para códigos inválidos ou ausentes do grafo.
        Retorna None quando os países existem, mas não há caminho entre eles.
        """
        from heapq import heappop, heappush

        origin = normalize_code(origin)
        destination = normalize_code(destination)
        for code in (origin, destination):
            if not self.has_vertex(code):
                raise ValueError(f"O país {code} não existe no grafo.")

        distances = {origin: 0}
        predecessors = {}
        pending = [(0, origin)]

        while pending:
            distance, current = heappop(pending)
            if distance != distances[current]:
                continue
            if current == destination:
                break

            for neighbor in self.neighbors(current):
                candidate = distance + self.get_weight(current, neighbor)
                if candidate < distances.get(neighbor, float("inf")):
                    distances[neighbor] = candidate
                    predecessors[neighbor] = current
                    heappush(pending, (candidate, neighbor))

        if destination not in distances:
            return None

        path = [destination]
        while path[-1] != origin:
            path.append(predecessors[path[-1]])
        path.reverse()

        return {"caminho": path, "latencia_total": distances[destination]}
