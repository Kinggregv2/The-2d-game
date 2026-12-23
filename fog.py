"""Fog rolls in now and then: the line gets dark sooner, so things look further."""
import random

import pygame

import view

ENABLED = True
CLEAR_TIME = (90, 180)  # seconds between fogs, min and max
FOG_TIME = (25, 40)     # seconds at full thickness
FADE_TIME = 6           # seconds to roll in, and again to clear
FOG_DISTANCE = 7.0      # tiles; fully black from here on in thick fog


class Extra:
    def __init__(self, game):
        self.game = game
        self.thickness = 0.0  # 0 is clear, 1 is thick
        self.foggy = False
        self.timer = random.uniform(*CLEAR_TIME)
        self._shade = pygame.Surface((view.COLUMNS, 1))

    def update(self, dt):
        self.timer -= dt
        if self.timer <= 0:
            self.foggy = not self.foggy
            self.timer = FADE_TIME + random.uniform(*(FOG_TIME if self.foggy else CLEAR_TIME))
        change = dt / FADE_TIME if self.foggy else -dt / FADE_TIME
        self.thickness = max(0.0, min(1.0, self.thickness + change))

    def draw(self, screen):
        """Darken the line. Runs right after the view, before anything else."""
        if not self.thickness:
            return
        limit = view.VIEW_DISTANCE + (FOG_DISTANCE - view.VIEW_DISTANCE) * self.thickness
        for i, hit in enumerate(self.game.sight):
            light = 0.0
            if hit.dist < limit:
                light = (1 - hit.dist / limit) / (1 - hit.dist / view.VIEW_DISTANCE)
            else:
                # Hidden by the fog, so the minimap must not show it either.
                hit.type = hit.material = hit.entity = None
                hit.dist = limit
            self._shade.set_at((i, 0), (round(255 * light),) * 3)
        width, height = screen.get_size()
        shade = pygame.transform.scale(self._shade, (width, view.LINE_HEIGHT))
        top = (height - view.LINE_HEIGHT) // 2
        screen.blit(shade, (0, top), special_flags=pygame.BLEND_RGB_MULT)
