"""Player movement, turning and collision."""
import math

import pygame

MOVE_SPEED = 3.0  # tiles per second
TURN_SPEED = 2.4  # radians per second
MOUSE_TURN = 0.003  # radians per pixel


def setup(game):
    pass


def _capture_mouse(on):
    pygame.event.set_grab(on)
    pygame.mouse.set_visible(not on)
    pygame.mouse.get_rel()


def handle_event(game, event):
    """Click to turn with the mouse, Esc to let go of it."""
    if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
        if not pygame.event.get_grab():
            _capture_mouse(True)
    elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
        _capture_mouse(False)
    elif event.type == pygame.WINDOWFOCUSLOST:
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
    for e in game.entities:
        if e is p:
            continue
        dist = math.hypot(e.x - x, e.y - y)
        # Moving apart is always allowed, so overlapping shapes can separate.
        if dist < e.radius + r and dist < math.hypot(e.x - p.x, e.y - p.y):
            return True
    return False


def move(game, forward, side, dt):
    """Walk relative to the facing direction; forward and side are -1, 0 or 1."""
    if not forward and not side:
        return
    p = game.player
    step = MOVE_SPEED * dt / math.hypot(forward, side)
    cos, sin = math.cos(p.angle), math.sin(p.angle)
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
    move(game, forward, keys[pygame.K_d] - keys[pygame.K_a], dt)
