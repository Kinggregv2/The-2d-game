"""Mimics: stone blocks that turn into a red NPC when the player gets close."""
import math
import random

ENABLED = True
COUNT = 8
DISTANCE = (8, 45)     # tiles from the start, min and max
REVEAL_DISTANCE = 3.3  # tiles; beyond collecting reach, so none can be picked up
SIDES = 4


class Extra:
    def __init__(self, game):
        self.game = game
        self.tiles = []
        # Uses the seed, so the same world always hides them in the same places.
        rng = random.Random(f"mimic {game.seed}")
        for _ in range(COUNT * 100):
            if len(self.tiles) == COUNT:
                break
            angle, dist = rng.uniform(0, math.tau), rng.uniform(*DISTANCE)
            x = math.floor(game.player.x + math.cos(angle) * dist)
            y = math.floor(game.player.y + math.sin(angle) * dist)
            # Only with free ground all around, so a mimic never blocks a path.
            free = all(game.world.get(x + dx, y + dy) is None
                       for dx in (-1, 0, 1) for dy in (-1, 0, 1))
            if free and game.world.set(x, y, "stone"):
                self.tiles.append((x, y))

    def update(self, dt):
        player, world = self.game.player, self.game.world
        for tile in self.tiles[:]:
            x, y = tile[0] + 0.5, tile[1] + 0.5
            if math.hypot(player.x - x, player.y - y) < REVEAL_DISTANCE:
                self.tiles.remove(tile)
                if world.get(*tile) == "stone":
                    world.set(*tile, None)
                    self.game.npcs.spawn(x, y, SIDES)
