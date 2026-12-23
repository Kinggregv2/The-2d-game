"""Entry point: python main.py [seed]"""
import os
import sys

import pygame

import inventory
import npcs
import player
import terrain
import view
from core import Game

WINDOW = (960, 540)
FPS = 60
FPS_UNFOCUSED = 20
MAX_DT = 0.05  # seconds; keeps movement stable after a slow frame

MODULES = (terrain, inventory, npcs, player, view)
# The view paints the background, so it draws before everything else.
DRAW_ORDER = (view, terrain, inventory, npcs, player)


def call(modules, hook, *args):
    for module in modules:
        fn = getattr(module, hook, None)
        if fn:
            fn(*args)


def new_game(seed=None):
    game = Game(seed)
    for module in MODULES:
        module.setup(game)
        if module is terrain:
            game.world.generate(game.seed)
            game.player.x, game.player.y = game.world.spawn_point()
    return game


def step(game, screen, events, dt):
    for event in events:
        if event.type == pygame.QUIT:
            game.running = False
        else:
            call(MODULES, "handle_event", game, event)
    if not game.paused:
        call(MODULES, "update", game, min(dt, MAX_DT))
    call(DRAW_ORDER, "draw", game, screen)


def main():
    seed = int(sys.argv[1]) if len(sys.argv) > 1 else None
    # Plain 2D window: skips loading the graphics driver, which saves memory.
    os.environ.setdefault("SDL_FRAMEBUFFER_ACCELERATION", "0")
    pygame.display.init()
    pygame.font.init()
    pygame.display.set_caption("1d game")
    pygame.display.set_mode(WINDOW, pygame.RESIZABLE)
    clock = pygame.time.Clock()
    game = new_game(seed)
    clock.tick()
    while game.running:
        dt = clock.tick(FPS if pygame.key.get_focused() else FPS_UNFOCUSED) / 1000
        step(game, pygame.display.get_surface(), pygame.event.get(), dt)
        pygame.display.flip()
    pygame.quit()


if __name__ == "__main__":
    main()
