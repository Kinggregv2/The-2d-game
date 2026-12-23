"""Raycasting and the 1D line view. Darker = further; nothing else is shaded."""
import math
from types import SimpleNamespace

import pygame

VIEW_DISTANCE = 16.0  # tiles; fully black from here on
FOV = math.radians(100)
COLUMNS = 320  # rays per frame; the line is stretched to the window width
LINE_HEIGHT = 48  # pixels; only so the line is visible on screen
COLORS = {
    "stone": (190, 190, 190),
    "wood": (165, 100, 45),
    "water": (50, 120, 255),
    "entity": (255, 40, 40),
}

RAY_OFFSETS = [
    math.atan(((i + 0.5) / COLUMNS * 2 - 1) * math.tan(FOV / 2)) for i in range(COLUMNS)
]
_line = None


def _hit_polygon(ox, oy, dx, dy, e):
    """Distance along the ray to a shape's outline, and that side's direction.

    The distance is infinity for a miss."""
    cx, cy, r = e.x - ox, e.y - oy, e.radius
    if abs(cx * dy - cy * dx) > r or cx * dx + cy * dy < -r:
        return math.inf, None
    hits = []
    corners = []
    for i in range(e.sides):
        a = e.angle + i * 2 * math.pi / e.sides
        corners.append((cx + math.cos(a) * r, cy + math.sin(a) * r))
    ax, ay = corners[-1]
    side_a = ax * dy - ay * dx
    for bx, by in corners:
        side_b = bx * dy - by * dx
        if (side_a > 0) != (side_b > 0):
            t = side_a / (side_a - side_b)
            dist = (ax + (bx - ax) * t) * dx + (ay + (by - ay) * t) * dy
            if dist >= 0:
                hits.append((dist, (bx - ax, by - ay)))
        ax, ay, side_a = bx, by, side_b
    # One hit ahead means the ray starts inside the shape: that is the viewer.
    return min(hits) if len(hits) == 2 else (math.inf, None)


def raycast(game, x, y, angle, max_dist=VIEW_DISTANCE, entities=None):
    """First thing along a ray. `entities` limits which entities are checked.

    `edge` of the result is the direction (x, y) of the surface that was hit.
    """
    dx, dy = math.cos(angle), math.sin(angle)
    tx, ty = math.floor(x), math.floor(y)
    prev = (tx, ty)
    step_x = -1 if dx < 0 else 1
    step_y = -1 if dy < 0 else 1
    delta_x = abs(1 / dx) if dx else math.inf
    delta_y = abs(1 / dy) if dy else math.inf
    next_x = (x - tx if dx < 0 else tx + 1 - x) * delta_x if dx else math.inf
    next_y = (y - ty if dy < 0 else ty + 1 - y) * delta_y if dy else math.inf

    get = game.world.get
    dist, material, edge = max_dist, None, None
    while True:
        t = min(next_x, next_y)
        if t >= max_dist:
            break
        prev = (tx, ty)
        crossed_x = next_x < next_y
        if crossed_x:
            tx += step_x
            next_x += delta_x
        else:
            ty += step_y
            next_y += delta_y
        material = get(tx, ty)
        if material:
            dist = t
            edge = (0, 1) if crossed_x else (1, 0)
            break

    entity = None
    for e in game.entities if entities is None else entities:
        for shape in e.shapes():
            d, side = _hit_polygon(x, y, dx, dy, shape)
            if d < dist:
                dist, entity, edge = d, e, side
    if entity:
        material = None
        tx, ty = prev = (math.floor(x + dx * dist), math.floor(y + dy * dist))
    kind = "entity" if entity else "material" if material else None
    return SimpleNamespace(
        dist=dist, type=kind, material=material, entity=entity, tile=(tx, ty), prev=prev,
        edge=edge,
    )


def setup(game):
    global _line
    _line = pygame.Surface((COLUMNS, 1))  # truly one-dimensional


def look(game):
    """What each ray of the view hits, left to right."""
    p = game.player
    near = [
        e for e in game.entities
        if e is not p and math.hypot(e.x - p.x, e.y - p.y) < VIEW_DISTANCE + e.reach
    ]
    return [raycast(game, p.x, p.y, p.angle + offset, entities=near) for offset in RAY_OFFSETS]


def line_colors(hits):
    """The colors the player sees, left to right."""
    colors = []
    for hit in hits:
        if hit.type is None:
            colors.append((0, 0, 0))
            continue
        light = max(0.0, 1 - hit.dist / VIEW_DISTANCE)
        r, g, b = COLORS[hit.material or "entity"]
        colors.append((int(r * light), int(g * light), int(b * light)))
    return colors


def draw(game, screen):
    game.sight = look(game)
    for i, color in enumerate(line_colors(game.sight)):
        _line.set_at((i, 0), color)
    screen.fill((0, 0, 0))
    width, height = screen.get_size()
    line = pygame.transform.scale(_line, (width, LINE_HEIGHT))
    screen.blit(line, (0, (height - LINE_HEIGHT) // 2))
