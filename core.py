"""Shared game state."""
import itertools
import random

_ids = itertools.count(1)


class Entity:
    """A regular polygon. Corners sit at `radius`, the first one towards `angle`."""

    def __init__(self, kind, x, y, sides, radius, angle=0.0, hp=10):
        self.id = next(_ids)
        self.kind = kind
        self.x = x
        self.y = y
        self.sides = sides
        self.radius = radius
        self.angle = angle
        self.hp = self.max_hp = hp
        self.spin = 0.0  # radians left of a spin attack, 0 when not spinning


class Game:
    def __init__(self, seed=None):
        self.seed = random.randrange(10**9) if seed is None else seed
        self.world = None
        self.inventory = None
        self.npcs = None
        self.combat = None
        self.player = Entity("player", 0.5, 0.5, sides=3, radius=0.3)
        self.entities = [self.player]
        self.paused = False
        self.running = True
