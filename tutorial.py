"""Tutorial: short lessons in a small closed room, started from the menu.

Each lesson checks its goal every frame. The text is only ever drawn here, never
in a normal game.
"""
import math

import pygame

from combat import heading
from terrain import EMPTY, STONE, World
from view import LINE_HEIGHT, raycast

ROOM_SIZE = 24    # tiles
CLOSE = 1.5       # tiles; counts as having walked up to something
FAR = 7           # tiles; counts as dark in the distance lesson
SLOW_TIME = 800   # milliseconds to watch the shape in the slow motion lesson
DONE_TIME = 1.2   # seconds "Done" shows before the next lesson
SHAPE_SIDES = 4   # the shape in the levels lesson
MAX_TEXT_WIDTH = 640
WHITE, DIM, GREEN = (255, 255, 255), (150, 150, 150), (120, 220, 120)

# Things in the room: (x, y): material
LAYOUT = {
    (6, 6): "wood", (8, 5): "wood", (6, 9): "wood",
    (17, 6): "stone", (18, 6): "stone", (5, 17): "stone",
    **{(x, y): "water" for x in range(16, 19) for y in range(16, 19)},
}


class Room(World):
    """An empty room with a permanent wall around it."""

    def generate(self, seed=None):
        n = self.size = ROOM_SIZE
        self.seed = seed
        self._tiles = bytearray([STONE]) * (n * n)
        for y in range(1, n - 1):
            self._tiles[y * n + 1:y * n + n - 1] = bytes([EMPTY]) * (n - 2)
        self._start = (n // 2, n // 2)
        return seed


def _ahead(game):
    p = game.player
    return raycast(game, p.x, p.y, p.angle)


class Lesson:
    text = ""
    goal = ""

    def start(self, game):
        """Prepare the room."""

    def done(self, game):
        """Checked every frame. True once the goal is reached."""
        return False


class Welcome(Lesson):
    text = ("You are a triangle in a flat world. You can't look at it from above. "
            "The line below is everything you see.")
    goal = "Press Enter to start"


class Turn(Lesson):
    text = "The line shows what is in front of you. Turn with the left and right arrows, or click and use the mouse."
    goal = "Turn all the way around"

    def start(self, game):
        self.last, self.turned = heading(game.player), 0

    def done(self, game):
        now = heading(game.player)  # a spin attack does not count
        self.turned += abs(now - self.last)
        self.last = now
        return self.turned >= math.tau


class Walk(Lesson):
    text = "Walk with W A S D. You always walk relative to where you look."
    goal = "Walk around a bit"

    def start(self, game):
        self.last, self.walked = (game.player.x, game.player.y), 0

    def done(self, game):
        here = (game.player.x, game.player.y)
        self.walked += math.dist(here, self.last)
        self.last = here
        return self.walked >= 4


class Distance(Lesson):
    text = "Darker means further away. Things get brighter as you come closer. The middle of the line is straight ahead."
    goal = "Face something dark, then walk to it until it is bright"

    def start(self, game):
        self.seen_from = None

    def done(self, game):
        here, dist = (game.player.x, game.player.y), _ahead(game).dist
        if dist >= FAR and self.seen_from is None:
            self.seen_from = here
        return (self.seen_from is not None and dist < CLOSE
                and math.dist(here, self.seen_from) >= FAR / 2)


class Colors(Lesson):
    text = "Colors tell you what things are: gray is stone, brown is wood, blue is water. All of them block your way."
    goal = "Find the water and walk up to it"

    def start(self, game):
        _restore(game)

    def done(self, game):
        hit = _ahead(game)
        return hit.material == "water" and hit.dist < CLOSE


class Collect(Lesson):
    text = "You can collect what is right in front of you. Get close, keep it in the middle of the line and press F."
    goal = "Collect some wood"

    def start(self, game):
        _restore(game)
        self.last = game.inventory.count("wood")

    def done(self, game):
        before, self.last = self.last, game.inventory.count("wood")
        return self.last > before


class Place(Lesson):
    text = "Pick a material with 1, 2 or 3 and press R to place it in front of you. The boxes at the bottom show what you have."
    goal = "Place a block"

    def start(self, game):
        if not self._total(game):
            game.inventory.add("wood")
        self.last = self._total(game)

    def done(self, game):
        before, self.last = self.last, self._total(game)
        return self.last < before

    @staticmethod
    def _total(game):
        return sum(game.inventory.counts.values())


class Levels(Lesson):
    text = ("Red is another shape. Its number of sides is its level: a triangle is level 1, "
            "a square is level 2, and every extra side is one more. You are level 1.")
    goal = "Find the red square and walk up to it"

    def start(self, game):
        self.shape = _spawn(game, SHAPE_SIDES)

    def done(self, game):
        if self.shape not in game.entities:  # killed
            self.start(game)
        hit = _ahead(game)
        return hit.entity is self.shape and hit.dist < CLOSE


class SlowMotion(Lesson):
    text = ("Hold the right mouse button to make every shape really slow, you too. You can still look around "
            "at normal speed. Use it to work out what shape something is.")
    goal = "Face the red shape and hold the right mouse button for a moment"

    def start(self, game):
        self.shape = _spawn(game, SHAPE_SIDES)
        self.since = None

    def done(self, game):
        if self.shape not in game.entities:  # killed
            self.start(game)
        if game.pace == 1 or _ahead(game).entity is not self.shape:
            self.since = None
            return False
        now = pygame.time.get_ticks()
        if self.since is None:
            self.since = now
        return now - self.since >= SLOW_TIME


class Attack(Lesson):
    text = ("You attack by spinning, and your view spins with you. Walk into a shape and press Space. "
            "Corners hurt whatever they touch, so its corners hurt you too, even when nobody attacks.")
    goal = "Find the red triangle and hit it with a spin"

    def start(self, game):
        self.shape = _spawn(game, 3)
        self.last_hp, self.was_spinning = self.shape.hp, False

    def done(self, game):
        spinning = game.player.spin > 0
        hit = self.shape.hp < self.last_hp and (spinning or self.was_spinning)
        self.last_hp, self.was_spinning = self.shape.hp, spinning
        if not hit and self.shape not in game.entities:  # killed by bumping into it
            self.start(game)
        return hit


class Danger(Lesson):
    text = ("Attack a shape with a higher level than yours and it fights back. You are faster, so you can run away. "
            "At 0 health you go back to where you started, but you keep your blocks.")
    goal = "Press Enter to continue"


class End(Lesson):
    text = "That's all. In a real world there is no text to help you, only the line."
    goal = "Press Enter to go back and create a world"


LESSONS = (Welcome, Turn, Walk, Distance, Colors, Collect, Place, Levels, SlowMotion, Attack, Danger, End)


def _restore(game):
    """Put missing blocks back, so a goal can always be reached."""
    for (x, y), material in LAYOUT.items():
        clear = all(math.dist((e.x, e.y), (x + 0.5, y + 0.5)) > e.radius + 0.75
                    for e in game.entities)
        if clear and game.world.get(x, y) is None:
            game.world.set(x, y, material)


def _spawn(game, sides):
    """Replace all other shapes with a new one, on open ground away from the player."""
    game.entities[:] = [game.player]
    p, world = game.player, game.world
    spots = [
        (x + 0.5, y + 0.5) for x in range(2, ROOM_SIZE - 2) for y in range(2, ROOM_SIZE - 2)
        if not any(world.is_solid(x + dx, y + dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1))
    ]
    # About 6 tiles away: in reach, but not on top of the player.
    x, y = min(spots, key=lambda s: abs(math.dist(s, (p.x, p.y)) - 6))
    return game.npcs.spawn(x, y, sides)


class Tutorial:
    def __init__(self, game):
        self.game = game
        self.index = -1
        self.font = pygame.font.Font(None, 28)
        self.small_font = pygame.font.Font(None, 22)
        self.next()

    def next(self):
        self.index += 1
        self.done_for = None  # seconds since the goal was reached
        if self.index == len(LESSONS):
            self.leave()
            return
        self.lesson = LESSONS[self.index]()
        self.lesson.start(self.game)

    def leave(self):
        self.game.running = False
        self.game.back_to_menu = True

    def update(self, dt):
        if self.done_for is not None:
            self.done_for += dt
            if self.done_for >= DONE_TIME:
                self.next()
        elif self.lesson.done(self.game):
            self.done_for = 0

    def draw(self, screen):
        # Smaller text in a small window, so it stays above the line.
        if not self._draw_text(screen, self.font):
            self._draw_text(screen, self.small_font)

    def _draw_text(self, screen, font):
        """Returns False, drawing nothing, if large text would cover the line."""
        width = min(MAX_TEXT_WIDTH, screen.get_width() - 40)
        done = self.done_for is not None
        help_text = f"{self.index + 1}/{len(LESSONS)}    Enter: next    Esc: leave"
        images = []
        y = 12
        for part_font, text, color in (
            (self.small_font, help_text, DIM),
            (font, self.lesson.text, WHITE),
            (font, "Done" if done else self.lesson.goal, GREEN),
        ):
            for line in _wrap(part_font, text, width):
                image = part_font.render(line, True, color)
                images.append((image, image.get_rect(midtop=(screen.get_width() // 2, y))))
                y += part_font.get_linesize()
            y += 8
        if font is self.font and y > (screen.get_height() - LINE_HEIGHT) // 2:
            return False
        screen.blits(images)
        return True


def _wrap(font, text, width):
    lines = [""]
    for word in text.split(" "):
        longer = f"{lines[-1]} {word}" if lines[-1] else word
        if lines[-1] and font.size(longer)[0] > width:
            lines.append(word)
        else:
            lines[-1] = longer
    return lines


def start(game):
    """Turn a new game into the tutorial."""
    game.world = Room()
    game.world.generate()
    game.player.x, game.player.y = game.world.spawn_point()
    _restore(game)
    game.npcs.populated = True  # no random NPCs
    game.tutorial = Tutorial(game)


# ---- Hooks called by main.py; they do nothing in a normal game ----

def setup(game):
    pass


def handle_event(game, event):
    if not game.tutorial or event.type != pygame.KEYDOWN:
        return
    if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
        game.tutorial.next()
    elif event.key == pygame.K_ESCAPE and not pygame.event.get_grab():
        game.tutorial.leave()  # while the mouse is captured, Esc only frees it


def update(game, dt):
    if game.tutorial:
        game.tutorial.update(dt)


def draw(game, screen):
    if game.tutorial:
        game.tutorial.draw(screen)
