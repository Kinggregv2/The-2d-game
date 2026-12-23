"""Entry point: python main.py [seed]"""
import os
import sys

import pygame

import blind
import extras
import extreme
import inventory
import menu
import minimap
import npcs
import player
import sounds
import terrain
import tutorial
import view
from core import Game

WINDOW = (960, 540)
FPS = 60
FPS_UNFOCUSED = 20
MAX_DT = 0.05  # seconds; keeps movement stable after a slow frame

# The tutorial reads Esc before player lets go of the mouse.
MODULES = (terrain, inventory, npcs, tutorial, player, view, extreme, blind, minimap, sounds)
# The view paints the background, so it draws before everything else.
# The extras come second, because fog changes what the view shows.
# Blind mode hides all of that, so it comes right after.
DRAW_ORDER = (view, extras, extreme, blind, terrain, inventory, npcs, player, minimap, tutorial)


def call(modules, hook, *args):
    for module in modules:
        fn = getattr(module, hook, None)
        if fn:
            fn(*args)


def new_game(seed=None, baby_mode=False, extreme_mode=False, with_extras=True,
             blind_mode=False):
    game = Game(seed, baby_mode, extreme_mode, blind_mode)
    for module in MODULES:
        module.setup(game)
        if module is terrain:
            game.world.generate(game.seed)
            game.player.x, game.player.y = game.world.spawn_point()
    if with_extras:
        extras.setup(game)
    return game


def new_tutorial():
    game = new_game(with_extras=False)
    tutorial.start(game)
    return game


def step(game, screen, events, dt):
    for event in events:
        if event.type == pygame.QUIT:
            game.running = False
        else:
            call(MODULES, "handle_event", game, event)
    if not game.paused:
        call(MODULES + (extras,), "update", game, min(dt, MAX_DT))
    call(DRAW_ORDER, "draw", game, screen)


def create_world(clock, seed=None):
    """Show the world creation screen. Returns the new game, or None on quit."""
    world_menu = menu.WorldMenu(seed)
    pygame.key.set_repeat(400, 40)
    try:
        while not world_menu.done:
            clock.tick(FPS if pygame.key.get_focused() else FPS_UNFOCUSED)
            screen = pygame.display.get_surface()
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    return None
                world_menu.handle_event(event, screen.get_size())
                if world_menu.done:
                    break
            world_menu.draw(screen)
            pygame.display.flip()
    finally:
        pygame.key.set_repeat()
    if world_menu.tutorial:
        return new_tutorial()
    return new_game(world_menu.seed, world_menu.baby_mode, world_menu.extreme_mode,
                    blind_mode=world_menu.blind_mode)


def main():
    seed = int(sys.argv[1]) if len(sys.argv) > 1 else None
    # Plain 2D window: skips loading the graphics driver, which saves memory.
    os.environ.setdefault("SDL_FRAMEBUFFER_ACCELERATION", "0")
    pygame.display.init()
    pygame.font.init()
    pygame.display.set_caption("1d game")
    pygame.display.set_mode(WINDOW, pygame.RESIZABLE)
    clock = pygame.time.Clock()
    while game := create_world(clock, seed):
        clock.tick()
        while game.running:
            dt = clock.tick(FPS if pygame.key.get_focused() else FPS_UNFOCUSED) / 1000
            step(game, pygame.display.get_surface(), pygame.event.get(), dt)
            pygame.display.flip()
        if not game.back_to_menu:
            break
        pygame.event.set_grab(False)
        pygame.mouse.set_visible(True)
    pygame.quit()


if __name__ == "__main__":
    main()
