"""Extreme mode only: the rays of the 1D view bounce, and every bounce is drawn.

The picture sits right under the normal line. Left to right is the field of
view, like the line itself; each row down is one bounce further along the ray.
Darkness is the whole distance the ray has travelled, not the distance from
the player.
"""
import math

import pygame

from view import COLORS, LINE_HEIGHT, RAY_OFFSETS, Tiles, raycast

BOUNCES = 4
MAX_TRAVEL = 48.0  # tiles a ray can travel in total; fully black from here on
RAY_STEP = 2       # bounce every 2nd ray of the view, to stay light on the CPU
REDRAW_EVERY = 2   # frames between new pictures, for the same reason
ROW_HEIGHT = 48    # pixels; shrinks in small windows
BOTTOM = 58        # pixels kept free for the inventory

_picture = None
_frame = 0


def bounce(game, angle, hit, tiles):
    """Follow a ray after its first hit. Yields (hit, distance travelled).

    It starts from the eye that saw the first hit."""
    (x, y), travelled = hit.start, 0.0
    dx, dy = math.cos(angle), math.sin(angle)
    for _ in range(BOUNCES):
        if hit.type is None:
            return
        travelled += hit.dist
        # Stop just short of the surface, so the next ray starts outside it.
        x += dx * (hit.dist - 1e-6)
        y += dy * (hit.dist - 1e-6)
        if game.world.is_solid(x, y):
            return
        # Mirror the direction along the surface.
        ex, ey = hit.edge
        along = 2 * (dx * ex + dy * ey) / (ex * ex + ey * ey)
        dx, dy = along * ex - dx, along * ey - dy
        others = [e for e in game.entities if e is not hit.entity]
        hit = raycast(game, x, y, math.atan2(dy, dx), MAX_TRAVEL - travelled, others, tiles)
        if hit.type:
            yield hit, travelled + hit.dist


def setup(game):
    global _picture, _frame
    _frame = 0
    _picture = pygame.Surface((len(RAY_OFFSETS[::RAY_STEP]), BOUNCES))


def draw(game, screen):
    global _frame
    if not game.extreme_mode:
        return
    width, height = screen.get_size()
    top = (height - LINE_HEIGHT) // 2 + LINE_HEIGHT
    row = min(ROW_HEIGHT, (height - BOTTOM - top) // BOUNCES)
    if row < 1:
        return
    if _frame % REDRAW_EVERY == 0:
        _redraw(game)
    _frame += 1
    screen.blit(pygame.transform.scale(_picture, (width, row * BOUNCES)), (0, top))


def _redraw(game):
    _picture.fill((0, 0, 0))
    tiles, facing = Tiles(game.world), game.player.angle
    rays = zip(RAY_OFFSETS[::RAY_STEP], game.sight[::RAY_STEP])
    for column, (offset, first) in enumerate(rays):
        for i, (hit, travelled) in enumerate(bounce(game, facing + offset, first, tiles)):
            light = max(0.0, 1 - travelled / MAX_TRAVEL)
            r, g, b = COLORS[hit.material or "entity"]
            _picture.set_at((column, i), (int(r * light), int(g * light), int(b * light)))
