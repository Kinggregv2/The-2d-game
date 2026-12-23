"""A stalker that walks up to the player, but only while the player can't see it."""
import math
import random
from collections import deque

from combat import touches_tile
from core import Entity

ENABLED = True
FIRST_WAIT = 60        # seconds before the first one shows up
NEXT_WAIT = (60, 120)  # seconds before it returns, min and max
DISTANCE = (18, 26)    # walking distance in tiles at which it appears
GIVE_UP_DISTANCE = 32  # walking distance in tiles; it starts over from here
SPEED = 2.0            # tiles per second; the player walks 3
TOUCH_TIME = 1.0       # seconds it pushes against the player before leaving
SIDES = 3
RADIUS = 0.35
HP = 10
PATH_EVERY = 0.5       # seconds between looking for a new path


class Extra:
    def __init__(self, game):
        self.game = game
        self.body = None
        self.wait = FIRST_WAIT
        self.touched = 0.0
        self.steps = {}  # tile -> walking distance to the player
        self.path_timer = 0.0

    def update(self, dt):
        game = self.game
        if self.body and self.body not in game.entities:  # something killed it
            self._leave()
        if not self.body:
            self.wait -= dt
            if self.wait <= 0:
                self._appear()
            return
        # Exactly what the 1D view showed: walls and fog hide it too.
        if any(hit.entity is self.body for hit in game.sight):
            return
        self.path_timer -= dt
        if self.path_timer <= 0:
            self._find_paths()
        self._walk(dt * game.pace)  # slower while right click is held

    def _find_paths(self):
        """Walking distance to the player from every open tile nearby."""
        self.path_timer = PATH_EVERY
        world, player = self.game.world, self.game.player
        start = (math.floor(player.x), math.floor(player.y))
        self.steps = {start: 0}
        queue = deque([start])
        while queue:
            x, y = queue.popleft()
            steps = self.steps[x, y] + 1
            if steps > GIVE_UP_DISTANCE:
                break
            for tile in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if tile not in self.steps and not world.is_solid(*tile):
                    self.steps[tile] = steps
                    queue.append(tile)

    def _appear(self):
        self._find_paths()
        seen = {hit.tile for hit in self.game.sight}
        player = self.game.player
        spots = []
        for (x, y), steps in self.steps.items():
            if not DISTANCE[0] <= steps <= DISTANCE[1] or (x, y) in seen:
                continue
            # Never pop up in front of the player.
            to_spot = math.atan2(y + 0.5 - player.y, x + 0.5 - player.x)
            if abs(math.remainder(to_spot - player.angle, math.tau)) < math.pi / 2:
                continue
            if all(math.hypot(e.x - x - 0.5, e.y - y - 0.5) > e.radius + RADIUS
                   for e in self.game.entities):
                spots.append((x, y))
        if not spots:
            self.wait = 5  # try again soon
            return
        x, y = random.choice(spots)
        self.body = Entity("stalker", x + 0.5, y + 0.5, SIDES, RADIUS, hp=HP)
        self.game.entities.append(self.body)

    def _leave(self):
        if self.body in self.game.entities:
            self.game.entities.remove(self.body)
        self.body = None
        self.touched = 0.0
        self.wait = random.uniform(*NEXT_WAIT)

    def _walk(self, dt):
        body, player = self.body, self.game.player
        here = (math.floor(body.x), math.floor(body.y))
        steps = self.steps.get(here)
        if steps is None:  # too far away, or walled in
            self._leave()
            return
        gap = math.hypot(player.x - body.x, player.y - body.y) - player.radius - body.radius
        if gap <= 0.02:
            self.touched += dt
            if self.touched >= TOUCH_TIME:
                self._leave()
                return
        if steps <= 1:
            x, y = player.x, player.y  # walks right in, so its corner hurts
        else:
            tx, ty = here
            tx, ty = min(((tx + 1, ty), (tx - 1, ty), (tx, ty + 1), (tx, ty - 1)),
                         key=lambda tile: self.steps.get(tile, math.inf))
            if self.game.world.is_solid(tx, ty):  # built over since the last look
                self.path_timer = 0
                return
            x, y = tx + 0.5, ty + 0.5
        dx, dy = x - body.x, y - body.y
        dist = math.hypot(dx, dy)
        step = min(SPEED * dt, dist)
        if not step:
            return
        nx, ny = self._clear_step(dx / dist * step, dy / dist * step, step, steps <= 1)
        for other in self.game.entities:
            if other is body or other is player:
                continue
            after = math.hypot(other.x - nx, other.y - ny)
            if (after < other.radius + body.radius
                    and after < math.hypot(other.x - body.x, other.y - body.y)):
                return  # an NPC is in the way
        body.x, body.y = nx, ny
        body.angle = math.atan2(player.y - ny, player.x - nx)  # corner first

    def _clear_step(self, dx, dy, step, slide):
        """Where a step ends without cutting into a block: straight on, or back
        towards the middle of its own tile. Next to the player it may slide."""
        body, world = self.body, self.game.world
        cx = math.floor(body.x) + 0.5 - body.x
        cy = math.floor(body.y) + 0.5 - body.y
        back = min(1.0, step / (math.hypot(cx, cy) or 1.0))
        for mx, my in ((dx, dy), (dx, 0), (0, dy)) if slide else ((dx, dy),):
            if math.hypot(mx, my) > step / 4 and not touches_tile(
                    world, body.x + mx, body.y + my, body.radius):
                return body.x + mx, body.y + my
        return body.x + cx * back, body.y + cy * back
