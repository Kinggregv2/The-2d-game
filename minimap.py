"""Baby mode only: a small map in the top right corner of what is in view now.

It draws only what the rays of the 1D view hit, so nothing behind the player
or behind a wall shows up.
"""
import math

import pygame

from view import COLORS, LINE_HEIGHT, RAY_OFFSETS, VIEW_DISTANCE

RADIUS = math.ceil(VIEW_DISTANCE)  # tiles shown in each direction
TILE = 5         # pixels per tile; shrinks in small windows
MARGIN = 12
GROUND = (45, 45, 45)
BORDER = (68, 68, 68)
PLAYER = (255, 255, 255)  # white, so the player stands out from the NPCs


def _draw_entity(screen, color, x, y, entity, tile):
    # Larger than life, to be readable.
    scale = max(4 / entity.radius, tile * 2)
    for shape in entity.shapes():
        cx = x + (shape.x - entity.x) * scale
        cy = y + (shape.y - entity.y) * scale
        corners = []
        for i in range(shape.sides):
            a = shape.first_corner + i * math.tau / shape.sides
            corners.append((cx + math.cos(a) * shape.radius * scale,
                            cy + math.sin(a) * shape.radius * scale))
        pygame.draw.polygon(screen, color, corners)


def setup(game):
    pass


def draw(game, screen):
    if not game.baby_mode:
        return
    width, height = screen.get_size()
    room = min(width, (height - LINE_HEIGHT) // 2) - MARGIN * 2
    tile = min(TILE, room // (RADIUS * 2 + 1))
    if tile < 1:
        return
    p = game.player
    size = (RADIUS * 2 + 1) * tile
    area = pygame.Rect(width - size - MARGIN, MARGIN, size, size)

    def to_map(x, y):
        return (area.x + size / 2 + (x - p.x) * tile, area.y + size / 2 + (y - p.y) * tile)

    ground = [to_map(p.x, p.y)]
    tiles, entities = {}, {}
    for offset, hit in zip(RAY_OFFSETS, game.sight):
        a = p.angle + offset
        x, y = hit.start  # the eye that saw it
        ground.append(to_map(x + math.cos(a) * hit.dist, y + math.sin(a) * hit.dist))
        if hit.type == "material":
            tiles[hit.tile] = hit.material
        elif hit.type == "entity":
            entities[hit.entity.id] = hit.entity

    old_clip = screen.get_clip()
    screen.set_clip(area.clip(old_clip))
    screen.fill((0, 0, 0), area)
    pygame.draw.polygon(screen, GROUND, ground)
    for (tx, ty), material in tiles.items():
        left, top = map(round, to_map(tx, ty))
        right, bottom = map(round, to_map(tx + 1, ty + 1))
        screen.fill(COLORS[material], (left, top, right - left, bottom - top))
    for e in entities.values():
        _draw_entity(screen, COLORS["entity"], *to_map(e.x, e.y), e, tile)
    _draw_entity(screen, PLAYER, *to_map(p.x, p.y), p, tile)
    screen.set_clip(old_clip)
    pygame.draw.rect(screen, BORDER, area.inflate(4, 4), 2)
