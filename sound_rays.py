"""Traces how sound travels through the world to the player.

Air, characters, wood, stone and water are all just materials. Wherever one
meets another, part of the sound bounces back and the rest goes on into the new
material. Rays leave the player's head in all directions and split like that a
few times. From every bounce point the sound of a source can come back along the
ray: the length of that way sets how late and quiet it arrives, the materials on
it how dull, and the direction of the ray which ear hears it.
"""
import math
from dataclasses import dataclass

from view import Tiles


@dataclass(frozen=True)
class Material:
    bounce: float       # share thrown back when sound runs into it, 0 to 1
    bounce_dull: float  # muffling of what is thrown back
    keep: float         # loudness left after one tile inside it, 0 to 1
    dull: float         # muffling per tile inside it


# Muffling counts in steps of samples.CUTOFFS.
# Only the material that the sound runs into sets the share that bounces, so from
# wood to air less bounces than from air to wood.
MATERIALS = {
    "air":       Material(bounce=0.08, bounce_dull=0.5, keep=1.0, dull=0.04),
    "character": Material(bounce=0.25, bounce_dull=1.2, keep=0.5, dull=1.5),
    "wood":      Material(bounce=0.4, bounce_dull=0.8, keep=0.7, dull=0.8),
    "water":     Material(bounce=0.6, bounce_dull=0.4, keep=0.8, dull=1.2),
    "stone":     Material(bounce=0.85, bounce_dull=0.1, keep=0.6, dull=1.5),
}

HEARING_DISTANCE = 24  # tiles; also the longest way an echo can take
SOUND_SPEED = 100      # tiles per second; slower than real, so echoes stand out
RAYS = 24
BOUNCES = 4            # in a row
FAINTEST = 0.12        # rays stop when less than this is left of them
MAX_POINTS = 80        # bounce points checked per sound, the loudest ones
ECHO_LOUDNESS = 0.6    # of all echoes, compared to the straight way
ECHO_GAP = 0.012       # seconds; echoes closer together than this become one
MAX_ECHOES = 8         # per sound, the loudest ones


@dataclass
class Path:
    """One way a sound reaches the player."""

    length: float    # tiles
    loudness: float
    muffling: float
    angle: float     # it arrives from here, in the world


@dataclass
class Point:
    """Where a ray bounced, and what is left of it there."""

    x: float
    y: float
    length: float
    loudness: float
    muffling: float
    angle: float     # in which it left the player
    entity: object   # whose surface it is, None for blocks


def _outline_crossings(ox, oy, dx, dy, shape):
    """(distance, direction of that side) wherever a ray crosses a shape's outline."""
    cx, cy, r = shape.x - ox, shape.y - oy, shape.radius
    if abs(cx * dy - cy * dx) > r or cx * dx + cy * dy < -r:
        return []
    found = []
    step = math.tau / shape.sides
    corners = [(cx + math.cos(shape.first_corner + i * step) * r,
                cy + math.sin(shape.first_corner + i * step) * r) for i in range(shape.sides)]
    ax, ay = corners[-1]
    for bx, by in corners:
        side_a, side_b = ax * dy - ay * dx, bx * dy - by * dx
        if (side_a > 0) != (side_b > 0):
            t = side_a / (side_a - side_b)
            dist = (ax + (bx - ax) * t) * dx + (ay + (by - ay) * t) * dy
            if dist >= 0:
                found.append((dist, (bx - ax, by - ay)))
        ax, ay = bx, by
    return found


class Tracer:
    """Traces sounds for one frame, from where the player is now."""

    def __init__(self, game):
        self.player = game.player
        self.tiles = Tiles(game.world)
        near = HEARING_DISTANCE
        self.shapes = [
            (e, shape) for e in game.entities
            if e is not self.player and math.dist((e.x, e.y), (self.player.x, self.player.y)) < near
            for shape in e.shapes()
        ]
        self.points = None

    def _walk(self, x, y, angle, max_dist, source=None, source_tile=None):
        """Yield (distance, material before, material after, edge, entity) at every
        boundary along a ray, and at last once at max_dist with nothing after it.

        The source and the tile it is in count as air: sound starts at their surface."""
        dx, dy = math.cos(angle), math.sin(angle)
        crossings, inside = [], 0
        for e, shape in self.shapes:
            if e is source:
                continue
            found = _outline_crossings(x, y, dx, dy, shape)
            if len(found) == 1:  # the ray starts inside this one
                inside += 1
                crossings.append((*found[0], -1, e))
            elif found:
                found.sort()
                crossings.append((*found[0], 1, e))
                crossings.append((*found[1], -1, e))
        crossings.sort(key=lambda crossing: -crossing[0])

        tiles = self.tiles
        tx, ty = math.floor(x), math.floor(y)
        step_x = -1 if dx < 0 else 1
        step_y = -1 if dy < 0 else 1
        delta_x = abs(1 / dx) if dx else math.inf
        delta_y = abs(1 / dy) if dy else math.inf
        next_x = (x - tx if dx < 0 else tx + 1 - x) * delta_x if dx else math.inf
        next_y = (y - ty if dy < 0 else ty + 1 - y) * delta_y if dy else math.inf
        block = tiles[tx, ty] if (tx, ty) != source_tile else None
        now = block or ("character" if inside else "air")
        while True:
            dist = min(next_x, next_y)
            if crossings and crossings[-1][0] < dist:
                dist, edge, change, entity = crossings.pop()
                if dist >= max_dist:
                    break
                inside += change
            else:
                if dist >= max_dist:
                    break
                entity = None
                if next_x < next_y:
                    tx += step_x
                    next_x += delta_x
                    edge = (0, 1)
                else:
                    ty += step_y
                    next_y += delta_y
                    edge = (1, 0)
                block = tiles[tx, ty] if (tx, ty) != source_tile else None
            after = block or ("character" if inside else "air")
            if after != now:
                yield dist, now, after, edge, entity
                now = after
        yield max_dist, now, None, None, None

    def _bounce_points(self):
        points = []
        # The half step avoids rays that run exactly along the tiles.
        rays = [(self.player.x, self.player.y, angle, 0.0, 1.0, 0.0, angle, BOUNCES)
                for angle in ((i + 0.5) * math.tau / RAYS for i in range(RAYS))]
        while rays:
            x, y, angle, length, loudness, muffling, first, bounces = rays.pop()
            dx, dy = math.cos(angle), math.sin(angle)
            last = 0.0
            for dist, before, after, edge, entity in self._walk(
                    x, y, angle, HEARING_DISTANCE - length):
                if not after:
                    break
                inside, wall = MATERIALS[before], MATERIALS[after]
                loudness *= inside.keep ** (dist - last)
                muffling += inside.dull * (dist - last)
                last = dist
                back = loudness * math.sqrt(wall.bounce)
                if back >= FAINTEST:
                    # Just before the surface, so the next ray starts on this side.
                    px, py = x + dx * (dist - 0.001), y + dy * (dist - 0.001)
                    dull = muffling + wall.bounce_dull
                    points.append(Point(px, py, length + dist, back, dull, first, entity))
                    if bounces > 1:
                        mirrored = 2 * math.atan2(edge[1], edge[0]) - angle
                        rays.append((px, py, mirrored, length + dist, back, dull, first,
                                     bounces - 1))
                loudness *= math.sqrt(1 - wall.bounce)
                if loudness < FAINTEST:
                    break
        points.sort(key=lambda p: -p.loudness / max(1.0, math.sqrt(p.length)))
        return points

    def _through(self, x, y, sx, sy, source, tile, enough=0.0):
        """What is left of a sound going straight to the source: (loudness, muffling).

        Gives up with loudness 0 once it is below `enough`."""
        loudness, muffling, last = 1.0, 0.0, 0.0
        for dist, before, after, _, _ in self._walk(
                x, y, math.atan2(sy - y, sx - x), math.dist((x, y), (sx, sy)), source, tile):
            inside = MATERIALS[before]
            loudness *= inside.keep ** (dist - last)
            muffling += inside.dull * (dist - last)
            last = dist
            if after:
                loudness *= math.sqrt(1 - MATERIALS[after].bounce)
            if loudness < enough:
                return 0.0, muffling
        return loudness, muffling

    def paths(self, sx, sy, source=None):
        """All ways a sound at (sx, sy) reaches the player, the straight one first.

        `source` is the entity that makes the sound, None for a block."""
        x, y = self.player.x, self.player.y
        tile = (math.floor(sx), math.floor(sy))
        loudness, muffling = self._through(x, y, sx, sy, source, tile)
        dist = math.dist((x, y), (sx, sy))
        straight = Path(dist, loudness / max(1.0, dist), muffling, math.atan2(sy - y, sx - x))

        if self.points is None:
            self.points = self._bounce_points()
        share = ECHO_LOUDNESS / math.sqrt(RAYS)
        groups = {}
        for p in self.points[:MAX_POINTS]:
            length = p.length + math.dist((p.x, p.y), (sx, sy))
            if length > HEARING_DISTANCE or (p.entity and p.entity is source):
                continue
            left, dull = self._through(p.x, p.y, sx, sy, source, tile, FAINTEST / p.loudness)
            if not left:
                continue
            path = Path(length, share * p.loudness * left / max(1.0, math.sqrt(length)),
                        p.muffling + dull, p.angle)
            right = math.sin(p.angle - self.player.angle) > 0
            groups.setdefault((int(length / SOUND_SPEED / ECHO_GAP), right), []).append(path)
        echoes = []
        for group in groups.values():
            loudest = max(group, key=lambda path: path.loudness)
            loudest.loudness = math.sqrt(sum(path.loudness ** 2 for path in group))
            echoes.append(loudest)
        echoes.sort(key=lambda path: -path.loudness)
        return [straight, *echoes[:MAX_ECHOES]]
