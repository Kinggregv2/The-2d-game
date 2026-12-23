"""Baby mode only: a small map from above in the top right corner."""
import math

import pygame

from view import COLORS, LINE_HEIGHT

RADIUS = 16      # tiles shown in each direction, the same as the view distance
TILE = 5         # pixels per tile; shrinks in small windows
MARGIN = 12
GROUND = (28, 28, 28)
BORDER = (68, 68, 68)
PLAYER = (255, 255, 255)  # white, so the player stands out from the NPCs


class Minimap:
    def __init__(self):
        self._tiles = None  # terrain picture, redrawn only when it changes
        self._drawn = None

    def _terrain(self, world, cx, cy, tile):
        state = (world, world.version, cx, cy, tile)
        if state != self._drawn:
            # One spare tile on every side lets the map scroll smoothly.
            n = RADIUS * 2 + 3
            self._tiles = pygame.Surface((n * tile, n * tile))
            self._tiles.fill(GROUND)
            for row in range(n):
                for col in range(n):
                    material = world.get(cx - RADIUS - 1 + col, cy - RADIUS - 1 + row)
                    if material:
                        self._tiles.fill(COLORS[material], (col * tile, row * tile, tile, tile))
            self._drawn = state
        return self._tiles

    def draw(self, game, screen):
        width, height = screen.get_size()
        room = min(width, (height - LINE_HEIGHT) // 2) - MARGIN * 2
        tile = min(TILE, room // (RADIUS * 2 + 1))
        if tile < 1:
            return
        p = game.player
        size = (RADIUS * 2 + 1) * tile
        area = pygame.Rect(width - size - MARGIN, MARGIN, size, size)
        cx, cy = math.floor(p.x), math.floor(p.y)
        terrain = self._terrain(game.world, cx, cy, tile)

        old_clip = screen.get_clip()
        screen.set_clip(area.clip(old_clip))
        mid = size / 2
        first = RADIUS + 1  # tiles left of (and above) the player's own tile
        screen.blit(terrain, (area.x + round(mid - (first + p.x - cx) * tile),
                              area.y + round(mid - (first + p.y - cy) * tile)))
        for e in [*(e for e in game.entities if e is not p), p]:
            x = area.x + mid + (e.x - p.x) * tile
            y = area.y + mid + (e.y - p.y) * tile
            r = max(4, e.radius * tile * 2)  # larger than life, to be readable
            if not area.inflate(r * 2, r * 2).collidepoint(x, y):
                continue
            corners = []
            for i in range(e.sides):
                a = e.angle + i * math.tau / e.sides
                corners.append((x + math.cos(a) * r, y + math.sin(a) * r))
            pygame.draw.polygon(screen, PLAYER if e is p else COLORS["entity"], corners)
            if e is p:
                tip = (x + math.cos(e.angle) * r * 2.5, y + math.sin(e.angle) * r * 2.5)
                pygame.draw.line(screen, PLAYER, (x, y), tip)
        screen.set_clip(old_clip)
        pygame.draw.rect(screen, BORDER, area.inflate(4, 4), 2)


def setup(game):
    game.minimap = Minimap() if game.baby_mode else None


def draw(game, screen):
    if game.minimap:
        game.minimap.draw(game, screen)
