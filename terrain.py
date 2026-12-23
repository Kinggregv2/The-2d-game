"""Terrain: a finite tile world. Tile (tx, ty) covers tx..tx+1 by ty..ty+1."""
import math
import random

# Tweak these to change how the world feels.
CONFIG = {
    "size": 160,            # world is size x size tiles, walled by stone
    "lake": 0.72,           # lower = more lakes (0..1)
    "rock": 0.74,           # lower = more rock (0..1)
    "forest": 0.56,         # lower = more forest (0..1)
    "tree_in_forest": 0.7,  # chance per 3x3 cell
    "tree_outside": 0.05,
    "rivers": 2,
    "river_width": 3,
    "ford_every": 22,       # tiles between river crossings
    "structures": 26,       # rooms, huts, pillar rings, towers, walls
    "smallest_pocket": 30,  # sealed areas smaller than this get filled in
}

NAMES = (None, "stone", "wood", "water")
EMPTY, STONE, WOOD, WATER = range(4)
DIRS = ((1, 0), (0, 1), (-1, 0), (0, -1))


class World:
    def __init__(self, seed=None):
        self.config = CONFIG
        self.size = CONFIG["size"]
        self.seed = seed
        self.version = 0  # goes up whenever a tile may have changed
        self._tiles = None  # generated on first use, or by generate()
        self._start = (0, 0)
        self._rng = None

    # ---- interface used by the other modules ----
    def generate(self, seed=None):
        """Build a new world. The same seed always gives the same world."""
        if seed is None:
            seed = random.randrange(10**9)
        self.seed = seed
        self.version += 1
        self._rng = random.Random(str(seed))
        n = self.size = self.config["size"]
        self._tiles = bytearray([STONE]) * (n * n)
        for y in range(1, n - 1):
            self._tiles[y * n + 1:y * n + n - 1] = bytes(n - 2)
        self._nature()
        for _ in range(self.config["rivers"]):
            self._river()
        self._landmarks()
        self._starting_area()
        self._connect()
        return seed

    def get(self, x, y):
        """None, 'stone', 'wood' or 'water'. Outside the world is stone."""
        self._ensure()
        x, y, n = math.floor(x), math.floor(y), self.size
        if 0 <= x < n and 0 <= y < n:
            return NAMES[self._tiles[y * n + x]]
        return "stone"

    def set(self, x, y, material):
        """Returns False if nothing was set: the outer wall is permanent."""
        self._ensure()
        if material not in NAMES:
            return False
        self.version += 1
        return self._put(x, y, NAMES.index(material))

    def is_solid(self, x, y):
        return self.get(x, y) is not None

    def spawn_point(self):
        """Centre of the start tile, or the nearest open tile if built over."""
        self._ensure()
        n = self.size
        sx, sy = self._start
        if self.is_solid(sx, sy):
            open_tiles = (i for i, t in enumerate(self._tiles) if t == EMPTY)
            best = min(open_tiles, default=None,
                       key=lambda i: (i % n - sx) ** 2 + (i // n - sy) ** 2)
            if best is not None:
                sx, sy = best % n, best // n
        return sx + 0.5, sy + 0.5

    def random_open_point(self, min_dist=0):
        """Centre of a random open tile at least min_dist from the start, or None."""
        self._ensure()
        for _ in range(5000):
            x, y = random.randrange(self.size), random.randrange(self.size)
            if not self.is_solid(x, y) and math.dist((x, y), self._start) >= min_dist:
                return x + 0.5, y + 0.5
        return None

    # ---- tile helpers ----
    def _ensure(self):
        if self._tiles is None:
            self.generate(self.seed)

    def _interior(self, x, y):
        return 0 < x < self.size - 1 and 0 < y < self.size - 1

    def _put(self, x, y, tile):
        x, y = math.floor(x), math.floor(y)
        if not self._interior(x, y):
            return False
        self._tiles[y * self.size + x] = tile
        return True

    def _disc(self, cx, cy, r, tile):
        for y in range(math.floor(cy - r), math.floor(cy + r) + 1):
            for x in range(math.floor(cx - r), math.floor(cx + r) + 1):
                if (x - cx) ** 2 + (y - cy) ** 2 <= r * r:
                    self._put(x, y, tile)

    def _noise(self, scale):
        """Smooth random field with values in 0..1."""
        w = math.ceil(self.size / scale) + 2
        grid = [[self._rng.random() for _ in range(w)] for _ in range(w)]

        def at(x, y):
            ix, fx = divmod(x / scale, 1)
            iy, fy = divmod(y / scale, 1)
            ix, iy = int(ix), int(iy)
            fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
            a, b = grid[iy], grid[iy + 1]
            top = a[ix] + (a[ix + 1] - a[ix]) * fx
            bottom = b[ix] + (b[ix + 1] - b[ix]) * fx
            return top + (bottom - top) * fy
        return at

    # ---- natural terrain ----
    def _nature(self):
        n, c, rng = self.size, self.config, self._rng
        lake, rock, forest = self._noise(20), self._noise(13), self._noise(18)
        for y in range(1, n - 1):
            for x in range(1, n - 1):
                if lake(x, y) > c["lake"]:
                    self._put(x, y, WATER)
                elif rock(x, y) > c["rock"]:
                    self._put(x, y, STONE)
        # At most one tree per 3x3 cell, so forests stay walkable.
        for y in range(1, n - 3, 3):
            for x in range(1, n - 3, 3):
                dense = forest(x, y) > c["forest"]
                chance = c["tree_in_forest"] if dense else c["tree_outside"]
                tx, ty = x + rng.randint(0, 2), y + rng.randint(0, 2)
                if rng.random() < chance and self._tiles[ty * n + tx] == EMPTY:
                    self._put(tx, ty, WOOD)

    def _river(self):
        n, c, rng = self.size, self.config, self._rng
        vertical = rng.random() < 0.5
        across, drift = rng.uniform(20, n - 20), 0
        offset = rng.randrange(c["ford_every"])
        for along in range(1, n - 1):
            drift = max(-0.9, min(0.9, drift + rng.uniform(-0.25, 0.25)))
            if across < 12:
                drift = abs(drift)
            elif across > n - 12:
                drift = -abs(drift)
            across += drift
            ford = (along + offset) % c["ford_every"] < 4
            for w in range(c["river_width"]):
                x, y = (across + w, along) if vertical else (along, across + w)
                self._put(x, y, EMPTY if ford else WATER)

    # ---- landmarks: each has its own pattern of colours and gaps seen edge-on ----
    def _landmarks(self):
        n, rng = self.size, self._rng
        kinds = (self._stone_room, self._hut, self._pillar_ring, self._tower, self._broken_wall)
        placed = [(n / 2, n / 2, 10)]  # keep the start clear
        for _ in range(600):
            if len(placed) > self.config["structures"]:
                break
            r = rng.randint(4, 6)
            x, y = rng.randint(r + 4, n - r - 5), rng.randint(r + 4, n - r - 5)
            if any(math.hypot(px - x, py - y) < pr + r + 5 for px, py, pr in placed):
                continue
            self._disc(x, y, r * 1.5 + 1, EMPTY)
            kinds[len(placed) % len(kinds)](x, y, r)
            placed.append((x, y, r))

    def _room(self, cx, cy, r, tile):
        for i in range(-r, r + 1):
            for x, y in ((i, -r), (i, r), (-r, i), (r, i)):
                self._put(cx + x, cy + y, tile)
        for dx, dy in self._rng.sample(DIRS, 2):  # two doorways, two tiles wide
            at = self._rng.randint(1 - r, r - 2)
            for k in (at, at + 1):
                self._put(cx + (dx * r or k), cy + (dy * r or k), EMPTY)

    def _stone_room(self, x, y, r):
        self._room(x, y, r, STONE)
        self._put(x, y, WOOD)

    def _hut(self, x, y, r):
        self._room(x, y, 3, WOOD)

    def _pillar_ring(self, x, y, r):
        other = self._rng.choice((STONE, WOOD))
        for i in range(r * 2):
            a = i / (r * 2) * math.tau
            self._put(x + 0.5 + math.cos(a) * r, y + 0.5 + math.sin(a) * r,
                      other if i % 2 else STONE)
        self._disc(x, y, 1, WATER)

    def _tower(self, x, y, r):
        self._disc(x, y, 2, STONE)
        for dx in (-2, 2):
            for dy in (-2, 2):
                self._put(x + dx, y + dy, WOOD)

    def _broken_wall(self, x, y, r):
        vertical = self._rng.random() < 0.5
        for i in range(-r, r + 1):
            if i % 4 != 3:
                self._put(*((x, y + i) if vertical else (x + i, y)), STONE)

    def _starting_area(self):
        """Open ground in the middle with one of each material in sight."""
        c = self.size // 2
        self._start = (c, c)
        self._disc(c, c, 10, EMPTY)
        turn = self._rng.uniform(0, math.tau)
        for i, tile in enumerate((WOOD, STONE, WATER)):
            a = turn + i * math.tau / 3
            x, y = round(c + math.cos(a) * 7), round(c + math.sin(a) * 7)
            if tile == WOOD:
                for dx, dy in ((0, 0), (2, 0), (0, 2)):
                    self._put(x + dx, y + dy, tile)
            else:
                self._disc(x, y, 2 if tile == WATER else 1, tile)

    # ---- make every open tile reachable from the start ----
    def _flood(self, start, seen):
        """Mark and list the open tiles connected to start."""
        n, found = self.size, [start]
        seen[start] = 1
        for i in found:
            for j in (i + 1, i - 1, i + n, i - n):
                if self._tiles[j] == EMPTY and not seen[j]:
                    seen[j] = 1
                    found.append(j)
        return found

    def _connect(self):
        n = self.size
        home = self._start[1] * n + self._start[0]
        reached = bytearray(n * n)
        self._flood(home, reached)
        for i in range(n * n):
            if self._tiles[i] != EMPTY or reached[i]:
                continue
            pocket = self._flood(i, bytearray(n * n))
            if len(pocket) < self.config["smallest_pocket"]:
                fill = self._tiles[i - 1]  # i is the pocket's first tile, so its left is solid
                for p in pocket:
                    self._tiles[p] = fill
            else:
                self._dig_out(pocket, reached)
                self._flood(home, reached := bytearray(n * n))

    def _dig_out(self, pocket, reached):
        """Dig the shortest way from a pocket to reached ground, two tiles wide."""
        n = self.size
        came_from = dict.fromkeys(pocket)
        queue = list(pocket)
        for i in queue:
            if reached[i]:
                while i is not None:
                    x, y = i % n, i // n
                    for dx, dy in ((0, 0), (1, 0), (0, 1)):
                        self._put(x + dx, y + dy, EMPTY)
                    i = came_from[i]
                return
            for j in (i + 1, i - 1, i + n, i - n):
                if j not in came_from and self._interior(j % n, j // n):
                    came_from[j] = i
                    queue.append(j)


def setup(game):
    game.world = World(getattr(game, "seed", None))
