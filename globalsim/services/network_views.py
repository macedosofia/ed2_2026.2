import json
from pathlib import Path

from globalsim.services.graph_visualization import make_visual_graph


WIDTH = 1000
MAP_HEIGHT = 475
DIAGRAM_HEIGHT = 430

COORDINATES = json.loads(
    (Path(__file__).resolve().parents[1] / "data" / "country_coordinates.json")
    .read_text(encoding="utf-8")
)
# Separate nearby country labels while keeping the markers at their coordinates.
LABEL_OFFSETS = {
    "PT": (-15, -11),
    "ES": (5, 24),
    "FR": (-1, -15),
    "IT": (16, 16),
}


def _map_positions(vertices):
    positions = {}
    for code in vertices:
        if code in COORDINATES:
            longitude, latitude = COORDINATES[code]
            positions[code] = (
                WIDTH * (longitude + 180) / 360,
                MAP_HEIGHT * (83 - latitude) / 143,
            )
    return positions


def _diagram_positions(vertices, edges):
    if not vertices:
        return {}

    graph = make_visual_graph(vertices, edges)
    layout = graph.layout_kamada_kawai(seed=graph.layout_circle().coords)
    xs, ys = zip(*layout)
    x_span, y_span = max(xs) - min(xs), max(ys) - min(ys)
    scale = min(
        (WIDTH - 124) / max(x_span, 1),
        (DIAGRAM_HEIGHT - 110) / max(y_span, 1),
    )
    x_center = (max(xs) + min(xs)) / 2
    y_center = (max(ys) + min(ys)) / 2
    return {
        code: (WIDTH / 2 + (x - x_center) * scale,
               DIAGRAM_HEIGHT / 2 + (y - y_center) * scale)
        for code, (x, y) in zip(vertices, layout)
    }


def _arc(start, end):
    x1, y1 = start
    x2, y2 = end
    shift = 0
    if abs(x2 - x1) > WIDTH / 2:
        # Draw both halves of a connection across the antimeridian.
        shift = WIDTH if x2 > x1 else -WIDTH
        x2 -= shift

    midpoint = (x1 + x2) / 2
    height = min(y1, y2) - min(104, max(11, abs(x2 - x1) * .27))

    def curve(offset):
        return (
            f"M {x1 + offset:.2f} {y1:.2f} "
            f"Q {midpoint + offset:.2f} {height:.2f} {x2 + offset:.2f} {y2:.2f}"
        )

    return f"{curve(0)} {curve(shift)}" if shift else curve(0)


def network_views(graph, path=()):
    vertices, edges = graph.vertices(), graph.edges()
    geographic = _map_positions(vertices)
    return {
        "map": _view(geographic, edges, path, MAP_HEIGHT, geographic=True),
        "diagram": _view(_diagram_positions(vertices, edges), edges, path, DIAGRAM_HEIGHT),
        "unmapped": [code for code in vertices if code not in geographic],
    }


def _view(positions, edges, path, height, geographic=False):
    path_edges = {frozenset(pair) for pair in zip(path, path[1:])}
    nodes = []
    for code, (x, y) in positions.items():
        dx, dy = LABEL_OFFSETS.get(code, (0, -13)) if geographic else (0, 5)
        nodes.append({
            "code": code, "x": round(x, 2), "y": round(y, 2),
            "label_x": round(x + dx, 2), "label_y": round(y + dy, 2),
            "active": code in path,
        })

    links = []
    for origin, destination, weight in edges:
        if origin not in positions or destination not in positions:
            continue
        start, end = positions[origin], positions[destination]
        x1, y1 = start
        x2, y2 = end
        links.append({
            "origin": origin, "destination": destination, "weight": weight,
            "shape": _arc(start, end) if geographic else f"M {x1:.2f} {y1:.2f} L {x2:.2f} {y2:.2f}",
            "label_x": round((x1 + x2) / 2, 2),
            "label_y": round((y1 + y2) / 2 - 9, 2),
            "active": frozenset((origin, destination)) in path_edges,
        })

    return {"width": WIDTH, "height": height, "nodes": nodes,
            "links": sorted(links, key=lambda link: link["active"])}
