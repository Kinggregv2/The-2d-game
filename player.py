"""Player movement, turning, spin attack and health display."""
import math

import pygame

import combat
from view import LINE_HEIGHT

MOVE_SPEED = 3.0  # tiles per second
TURN_SPEED = 2.4  # radians per second
MOUSE_TURN = 0.003  # radians per pixel
SPIN_KEY = pygame.K_SPACE
SLOW_BUTTON = 3    # right mouse button
SLOW_PACE = 0.15   # speed of all creatures while it is held
CROSSHAIR = (0, 255, 0)  # lime
CROSSHAIR_WIDTH = 2       # pixels

_font = None


def setup(game):
    game.combat = combat.Combat()


def _capture_mouse(on):
    pygame.event.set_grab(on)
    pygame.mouse.set_visible(not on)
    pygame.mouse.get_rel()


def handle_event(game, event):
    """Click to turn with the mouse, Esc to let go of it, Space to spin.

    Holding right click slows down every creature, but not looking around."""
    if event.type in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP):
        if event.button == SLOW_BUTTON:
            game.pace = SLOW_PACE if event.type == pygame.MOUSEBUTTONDOWN else 1.0
    if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
        if not pygame.event.get_grab():
            _capture_mouse(True)
    elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
        _capture_mouse(False)
    elif event.type == pygame.KEYDOWN and event.key == SPIN_KEY:
        if not game.paused:
            combat.start_spin(game.player)
    elif event.type == pygame.WINDOWFOCUSLOST:
        game.pace = 1.0  # letting go of the button would go unnoticed
        _capture_mouse(False)
    elif event.type == pygame.MOUSEMOTION:
        if pygame.event.get_grab() and not game.paused:
            game.player.angle += event.rel[0] * MOUSE_TURN


def _blocked(game, x, y):
    p = game.player
    r = p.radius
    for ty in range(math.floor(y - r), math.floor(y + r) + 1):
        for tx in range(math.floor(x - r), math.floor(x + r) + 1):
            if game.world.is_solid(tx, ty):
                dx = x - max(tx, min(x, tx + 1))
                dy = y - max(ty, min(y, ty + 1))
                if dx * dx + dy * dy < r * r:
                    return True
    return False


def move(game, forward, side, dt):
    """Walk relative to the facing direction; forward and side are -1, 0 or 1."""
    if not forward and not side:
        return
    p = game.player
    step = MOVE_SPEED * dt / math.hypot(forward, side)
    facing = combat.heading(p)  # keep a straight course while spinning
    cos, sin = math.cos(facing), math.sin(facing)
    nx = p.x + (cos * forward - sin * side) * step
    ny = p.y + (sin * forward + cos * side) * step
    # Separate axes so the player slides along walls.
    if not _blocked(game, nx, p.y):
        p.x = nx
    if not _blocked(game, p.x, ny):
        p.y = ny


def update(game, dt):
    keys = pygame.key.get_pressed()
    game.player.angle += (keys[pygame.K_RIGHT] - keys[pygame.K_LEFT]) * TURN_SPEED * dt
    forward = (keys[pygame.K_w] or keys[pygame.K_UP]) - (keys[pygame.K_s] or keys[pygame.K_DOWN])
    move(game, forward, keys[pygame.K_d] - keys[pygame.K_a], dt * game.pace)
    game.combat.update(game, dt)  # after everyone has moved


def _draw_crosshair(screen):
    """Marks straight ahead. Drawn here, not in view, so fog does not darken it."""
    width, height = screen.get_size()
    screen.fill(CROSSHAIR, ((width - CROSSHAIR_WIDTH) // 2, (height - LINE_HEIGHT) // 2,
                            CROSSHAIR_WIDTH, LINE_HEIGHT))


def draw(game, screen):
    global _font
    if not game.blind_mode:  # there is no picture to aim in
        _draw_crosshair(screen)
    if _font is None:
        _font = pygame.font.Font(None, 26)
    p = game.player
    screen.blit(_font.render(f"Health {p.hp}/{p.max_hp}", True, (255, 255, 255)), (16, 14))
