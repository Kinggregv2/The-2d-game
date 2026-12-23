"""Spinning, shapes touching each other, and damage.

Whoever is touched by a corner of another shape takes DAMAGE. It is always the
same, however blunt the corner is and whether or not anyone was attacking.
"""
import math

DAMAGE = 1
SPIN_TIME = 0.6   # seconds for the one full turn of an attack
HIT_GAP = 0.15    # shortest time between two hits from the same shape
CORNER_GAP = 0.3  # a corner must be gone this long before it hurts again


def start_spin(entity):
    """Attack. Returns False if the entity is already spinning."""
    if entity.spin > 0:
        return False
    entity.spin = math.tau
    return True


def heading(entity):
    """Where the entity faces, ignoring the turn of a spin in progress."""
    return entity.angle + entity.spin


# ---- Geometry ----

def tile_blocked(world, tx, ty):
    # The second check also covers water.
    return world.is_solid(tx, ty) or world.get(tx, ty) is not None


def touches_tile(world, x, y, r):
    for ty in range(math.floor(y - r), math.floor(y + r) + 1):
        for tx in range(math.floor(x - r), math.floor(x + r) + 1):
            dx = x - max(tx, min(x, tx + 1))
            dy = y - max(ty, min(y, ty + 1))
            if dx * dx + dy * dy < r * r and tile_blocked(world, tx, ty):
                return True
    return False


def corners(e):
    step = math.tau / e.sides
    return [
        (e.x + math.cos(e.first_corner + i * step) * e.radius,
         e.y + math.sin(e.first_corner + i * step) * e.radius)
        for i in range(e.sides)
    ]


def _normals(e):
    """Outward directions of the sides."""
    step = math.tau / e.sides
    first = e.first_corner + step / 2
    return [
        (math.cos(first + i * step), math.sin(first + i * step))
        for i in range(e.sides)
    ]


def _overlap(a, b, corners_a, corners_b):
    """Shortest (dx, dy) that moves b out of a, or None if they are apart."""
    best, push = math.inf, None
    for nx, ny in _normals(a) + _normals(b):
        on_a = [x * nx + y * ny for x, y in corners_a]
        on_b = [x * nx + y * ny for x, y in corners_b]
        forward = max(on_a) - min(on_b)
        backward = max(on_b) - min(on_a)
        if forward <= 0 or backward <= 0:
            return None
        if forward < best:
            best, push = forward, (nx * forward, ny * forward)
        if backward < best:
            best, push = backward, (-nx * backward, -ny * backward)
    return push


def _inside(points, e):
    """Indexes of the points that are inside the entity's shape."""
    inner = e.radius * math.cos(math.pi / e.sides)
    normals = _normals(e)
    return [
        i for i, (x, y) in enumerate(points)
        if all((x - e.x) * nx + (y - e.y) * ny <= inner for nx, ny in normals)
    ]


# ---- Touching ----

class Combat:
    def __init__(self):
        self.time = 0.0
        self._last_hit = {}    # (hurt id, other id) -> time
        self._last_touch = {}  # (hurt id, other id, part, corner) -> time

    def update(self, game, dt):
        for e in game.entities:
            e.age += dt  # parts keep moving at full speed
        dt *= game.pace
        self.time += dt
        for e in game.entities:
            if e.spin > 0:
                turn = min(e.spin, math.tau / SPIN_TIME * dt)
                e.angle += turn
                e.spin -= turn
        self._last_hit = self._recent(self._last_hit, HIT_GAP)
        self._last_touch = self._recent(self._last_touch, CORNER_GAP)
        entities = list(game.entities)
        for i, a in enumerate(entities):
            for b in entities[i + 1:]:
                if math.hypot(a.x - b.x, a.y - b.y) < a.reach + b.reach:
                    for part_a in range(len(a.parts) + 1):
                        for part_b in range(len(b.parts) + 1):
                            self._touch(game, a, b, part_a, part_b)
        for e in entities:
            if e.hp <= 0:
                _die(game, e)

    def _recent(self, times, gap):
        return {key: t for key, t in times.items() if self.time - t < gap}

    def _touch(self, game, a, b, part_a, part_b):
        """Check one shape of a against one of b. Number 0 is the body."""
        shape_a, shape_b = a.shapes()[part_a], b.shapes()[part_b]
        near = shape_a.radius + shape_b.radius
        if math.hypot(shape_a.x - shape_b.x, shape_a.y - shape_b.y) >= near:
            return
        corners_a, corners_b = corners(shape_a), corners(shape_b)
        push = _overlap(shape_a, shape_b, corners_a, corners_b)
        if push is None:
            return
        self._hurt(a, b, [(part_b, i) for i in _inside(corners_b, shape_a)])
        self._hurt(b, a, [(part_a, i) for i in _inside(corners_a, shape_b)])
        for attacker, other in ((a, b), (b, a)):
            if attacker is game.player and attacker.spin > 0:
                game.npcs.attacked(other)
        _separate(game.world, a, b, *push)

    def _hurt(self, entity, other, touching):
        """Damage the entity if a corner of the other one newly entered it."""
        pair = (entity.id, other.id)
        touches = [(*pair, *corner) for corner in touching]
        is_new = any(touch not in self._last_touch for touch in touches)
        if is_new and pair not in self._last_hit:
            entity.hp -= DAMAGE
            self._last_hit[pair] = self.time
        for touch in touches:
            self._last_touch[touch] = self.time


def _shift(world, e, dx, dy):
    if touches_tile(world, e.x + dx, e.y + dy, e.radius):
        return False
    e.x += dx
    e.y += dy
    return True


def _separate(world, a, b, dx, dy):
    """Push both apart evenly. If one is against a wall, the other moves."""
    if not _shift(world, b, dx / 2, dy / 2):
        _shift(world, a, -dx, -dy)
    elif not _shift(world, a, -dx / 2, -dy / 2):
        _shift(world, b, dx / 2, dy / 2)


def _die(game, entity):
    if entity is not game.player:
        game.entities.remove(entity)
        return
    # The player starts over at the spawn point and keeps the inventory.
    entity.x, entity.y = game.world.spawn_point()
    entity.hp = entity.max_hp
    entity.spin = 0.0
    game.npcs.calm_down()
