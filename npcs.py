"""NPCs and levels. See DESIGN.md for the shared interfaces."""

import math
import random
from dataclasses import dataclass

from core import Entity

COUNT = 12                    # NPCs placed when the game starts
SPAWN_DISTANCE = (5, 25)      # tiles from the player, min and max
EXTRA_SIDE_CHANCE = 1 / 3     # triangle 2/3, square 2/9, pentagon 2/27, ...
MAX_SPAWN_SIDES = 12
RADIUS = 0.35
HP = 10
SPEED = 1.2                   # tiles per second
TURN_SPEED = 2.5              # radians per second
WALK_TIME = (1.5, 5)          # seconds, min and max
REST_TIME = (0.5, 2.5)


# ---- Levels: triangle = 1, square = 2, ... no upper limit ----

def level_of(entity):
    return entity.sides - 2


def set_level(entity, level):
    entity.sides = max(1, int(level)) + 2
    return level_of(entity)


def level_up(entity):
    return set_level(entity, level_of(entity) + 1)


# ---- Collision ----

def _blocked(world, tx, ty):
    # The second check also keeps NPCs out of water.
    return world.is_solid(tx, ty) or world.get(tx, ty) is not None


def _touches_tile(world, x, y, r):
    for ty in range(math.floor(y - r), math.floor(y + r) + 1):
        for tx in range(math.floor(x - r), math.floor(x + r) + 1):
            dx = x - max(tx, min(x, tx + 1))
            dy = y - max(ty, min(y, ty + 1))
            if dx * dx + dy * dy < r * r and _blocked(world, tx, ty):
                return True
    return False


def _can_move(game, npc, x, y):
    world = game.world
    if _touches_tile(world, x, y, npc.radius):
        # Only allowed when a block was placed on the NPC, so it can step out.
        if not _touches_tile(world, npc.x, npc.y, npc.radius):
            return False
        buried = _blocked(world, math.floor(npc.x), math.floor(npc.y))
        if not buried and _blocked(world, math.floor(x), math.floor(y)):
            return False
    for other in game.entities:
        if other is npc:
            continue
        after = math.hypot(other.x - x, other.y - y)
        before = math.hypot(other.x - npc.x, other.y - npc.y)
        if after < npc.radius + other.radius and after < before:
            return False
    return True


# ---- NPCs ----

@dataclass
class _Mind:
    walking: bool
    timer: float
    heading: float


def _new_mind(walking):
    return _Mind(
        walking,
        random.uniform(*(WALK_TIME if walking else REST_TIME)),
        random.uniform(0, math.tau),
    )


def roll_sides():
    """Start with a triangle and keep adding a side while the roll succeeds."""
    sides = 3
    while sides < MAX_SPAWN_SIDES and random.random() < EXTRA_SIDE_CHANCE:
        sides += 1
    return sides


class Npcs:
    def __init__(self, game):
        self.game = game
        self.populated = False
        self._minds = {}  # entity id -> _Mind

    def spawn(self, x, y, sides=None):
        """Add an NPC. Without sides given, they are rolled."""
        if sides is None:
            sides = roll_sides()
        npc = Entity("npc", x, y, max(3, int(sides)), RADIUS,
                     angle=random.uniform(0, math.tau), hp=HP)
        self.game.entities.append(npc)
        return npc

    def populate(self, count=COUNT):
        """Place NPCs on free ground around the player. Returns how many fit."""
        game = self.game
        if game.player:
            cx, cy = game.player.x, game.player.y
        else:
            cx, cy = game.world.spawn_point()
        placed = 0
        for _ in range(count * 50):
            if placed == count:
                break
            angle = random.uniform(0, math.tau)
            dist = random.uniform(*SPAWN_DISTANCE)
            x = math.floor(cx + math.cos(angle) * dist) + 0.5
            y = math.floor(cy + math.sin(angle) * dist) + 0.5
            taken = any(math.hypot(e.x - x, e.y - y) < e.radius + RADIUS
                        for e in game.entities)
            if taken or _touches_tile(game.world, x, y, RADIUS):
                continue
            self.spawn(x, y)
            placed += 1
        return placed

    def update(self, dt):
        dt = min(dt, 0.1)  # no big jumps after a pause
        npcs = [e for e in self.game.entities if e.kind == "npc"]
        self._minds = {e.id: self._minds.get(e.id) or _new_mind(False)
                       for e in npcs}
        for npc in npcs:
            self._wander(npc, dt)

    def _wander(self, npc, dt):
        """Walk, rest, pick a new direction, repeat."""
        mind = self._minds[npc.id]
        mind.timer -= dt
        if mind.timer <= 0:
            self._minds[npc.id] = _new_mind(not mind.walking)
            return
        if not mind.walking:
            return

        turn = math.remainder(mind.heading - npc.angle, math.tau)
        max_turn = TURN_SPEED * dt
        npc.angle = (npc.angle + max(-max_turn, min(max_turn, turn))) % math.tau
        if abs(turn) > 0.5:
            return  # finish turning before walking

        x = npc.x + math.cos(npc.angle) * SPEED * dt
        y = npc.y + math.sin(npc.angle) * SPEED * dt
        if _can_move(self.game, npc, x, y):
            npc.x, npc.y = x, y
        else:
            self._minds[npc.id] = _new_mind(True)  # bumped, try another way


# ---- Hooks called by main.py ----

def setup(game):
    game.npcs = Npcs(game)


def update(game, dt):
    # Done here rather than in setup because the player is created after us.
    if not game.npcs.populated:
        game.npcs.populated = True
        game.npcs.populate()
    game.npcs.update(dt)
