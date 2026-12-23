"""Inventory: collect, carry and place stone, wood and water."""
import math

import pygame

MATERIALS = ("stone", "wood", "water")
COLORS = {"stone": (138, 138, 138), "wood": (139, 90, 43), "water": (47, 111, 222)}

# Easy-to-change settings.
REACH = 2.5            # furthest tile you can collect from or build against
OPEN_PLACE_DIST = 1.5  # where a block goes when nothing is within reach
COLLECT_KEY = pygame.K_f
PLACE_KEY = pygame.K_r
SELECT_KEYS = (pygame.K_1, pygame.K_2, pygame.K_3)


class Inventory:
    def __init__(self, game):
        self.game = game
        self.counts = {m: 0 for m in MATERIALS}
        self.selected = MATERIALS[0]
        self.font = None

    def add(self, material, n=1):
        if material not in self.counts or n < 1:
            return False
        self.counts[material] += n
        return True

    def remove(self, material, n=1):
        if n < 1 or self.count(material) < n:
            return False
        self.counts[material] -= n
        return True

    def count(self, material):
        return self.counts.get(material, 0)

    def select(self, material):
        if material not in self.counts:
            return False
        self.selected = material
        return True

    def collect(self):
        """Take the block the player is looking at. True if collected."""
        if not self._can_act():
            return False
        hit = self._look()
        if hit.type != "material" or hit.dist > REACH:
            return False
        world = self.game.world
        x, y = hit.tile
        material = world.get(x, y)
        if material not in self.counts:
            return False
        world.set(x, y, None)
        if world.get(x, y) == material:  # the world refused, e.g. at its border
            return False
        self.game.noises.append((f"collect_{material}", x + 0.5, y + 0.5))
        return self.add(material)

    def place(self):
        """Put the selected material in front of the player. True if placed."""
        material = self.selected
        if not self._can_act() or self.count(material) < 1:
            return False
        player, world = self.game.player, self.game.world
        hit = self._look()
        if hit.type == "material" and hit.dist <= REACH:
            if hit.prev is None:
                return False
            x, y = hit.prev
        elif hit.type == "entity" and hit.dist <= OPEN_PLACE_DIST:
            return False
        else:
            x = math.floor(player.x + math.cos(player.angle) * OPEN_PLACE_DIST)
            y = math.floor(player.y + math.sin(player.angle) * OPEN_PLACE_DIST)
        if world.get(x, y) is not None:
            return False
        # Never build on top of the player or an NPC.
        if any(_touches_tile(e, x, y) for e in [player, *self.game.entities]):
            return False
        world.set(x, y, material)
        if world.get(x, y) != material:
            return False
        self.game.noises.append((f"place_{material}", x + 0.5, y + 0.5))
        return self.remove(material)

    def _can_act(self):
        player = self.game.player
        return player is not None and player.hp > 0

    def _look(self):
        from view import look_ahead  # imported late: view is set up after inventory

        return look_ahead(self.game)


def _touches_tile(entity, tx, ty):
    dx = entity.x - max(tx, min(entity.x, tx + 1))
    dy = entity.y - max(ty, min(entity.y, ty + 1))
    return dx * dx + dy * dy <= entity.radius**2


def setup(game):
    game.inventory = Inventory(game)


def handle_event(game, event):
    if event.type != pygame.KEYDOWN:
        return
    if event.key in SELECT_KEYS:
        game.inventory.select(MATERIALS[SELECT_KEYS.index(event.key)])
    elif event.key == COLLECT_KEY:
        game.inventory.collect()
    elif event.key == PLACE_KEY:
        game.inventory.place()


def draw(game, screen):
    """Plain color swatches and text at the bottom center."""
    inv = game.inventory
    if inv.font is None:
        inv.font = pygame.font.Font(None, 22)
    height, pad, swatch, gap = 34, 10, 16, 8
    labels = [
        inv.font.render(f"{i}  {m} {inv.count(m)}", True, (255, 255, 255))
        for i, m in enumerate(MATERIALS, 1)
    ]
    widths = [pad * 2 + swatch + gap + label.get_width() for label in labels]
    x = (screen.get_width() - sum(widths) - gap * (len(widths) - 1)) // 2
    y = screen.get_height() - height - 16
    for material, label, width in zip(MATERIALS, labels, widths):
        box = pygame.Rect(x, y, width, height)
        border = (255, 255, 255) if material == inv.selected else (68, 68, 68)
        pygame.draw.rect(screen, (17, 17, 17), box)
        pygame.draw.rect(screen, border, box, 2)
        pygame.draw.rect(
            screen, COLORS[material], (x + pad, y + (height - swatch) // 2, swatch, swatch)
        )
        screen.blit(label, (x + pad + swatch + gap, y + (height - label.get_height()) // 2))
        x += width + gap
