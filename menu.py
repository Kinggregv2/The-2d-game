"""World creation screen: shown before the game starts."""
import pygame

MAX_SEED = 24  # characters
ROWS = ("seed", "baby", "create", "tutorial")
WHITE, DIM, BOX = (255, 255, 255), (150, 150, 150), (17, 17, 17)
BORDER = (68, 68, 68)
ROW_SIZE = (360, 40)
ROW_GAP = 14


class WorldMenu:
    """Handle events and draw until `done`, then read `tutorial`, `seed` and `baby_mode`."""

    def __init__(self, seed=None):
        self.seed_text = "" if seed is None else str(seed)
        self.baby_mode = False
        self.tutorial = False
        self.row = 0
        self.done = False
        self.font = pygame.font.Font(None, 26)
        self.title_font = pygame.font.Font(None, 40)

    @property
    def seed(self):
        """A number, a word, or None for a random world."""
        text = self.seed_text.strip()
        try:
            return int(text)
        except ValueError:
            return text or None

    def handle_event(self, event, size):
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for i, rect in enumerate(self._rects(size)):
                if rect.collidepoint(event.pos):
                    self.row = i
                    self._activate()
        elif event.type == pygame.KEYDOWN:
            self._key(event)

    def _key(self, event):
        row = ROWS[self.row]
        if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
            if row == "seed":
                self.done = True
            else:
                self._activate()
        elif event.key in (pygame.K_DOWN, pygame.K_TAB):
            self.row = (self.row + 1) % len(ROWS)
        elif event.key == pygame.K_UP:
            self.row = (self.row - 1) % len(ROWS)
        elif row == "seed":
            if event.key == pygame.K_BACKSPACE:
                self.seed_text = self.seed_text[:-1]
            elif event.unicode.isprintable():
                self.seed_text = (self.seed_text + event.unicode)[:MAX_SEED]
        elif event.key in (pygame.K_SPACE, pygame.K_LEFT, pygame.K_RIGHT):
            self._activate()

    def _activate(self):
        if ROWS[self.row] == "baby":
            self.baby_mode = not self.baby_mode
        elif ROWS[self.row] == "create":
            self.done = True
        elif ROWS[self.row] == "tutorial":
            self.tutorial = self.done = True

    def _rects(self, size):
        w, h = ROW_SIZE
        x = (size[0] - w) // 2
        y = size[1] // 2 - h - ROW_GAP
        return [pygame.Rect(x, y + i * (h + ROW_GAP), w, h) for i in range(len(ROWS))]

    def draw(self, screen):
        screen.fill((0, 0, 0))
        rects = self._rects(screen.get_size())
        title = self.title_font.render("Create world", True, WHITE)
        screen.blit(title, title.get_rect(midbottom=(rects[0].centerx, rects[0].top - 24)))

        typing = ROWS[self.row] == "seed"
        seed = self.seed_text + ("_" if typing else "")
        texts = (
            ("Seed", seed or "random", WHITE if self.seed_text else DIM),
            ("Baby mode (minimap)", "on" if self.baby_mode else "off", WHITE),
            ("Create", "", WHITE),
            ("Tutorial", "", WHITE),
        )
        for i, (rect, (label, value, color)) in enumerate(zip(rects, texts)):
            pygame.draw.rect(screen, BOX, rect)
            pygame.draw.rect(screen, WHITE if i == self.row else BORDER, rect, 2)
            left = self.font.render(label, True, WHITE)
            if value:
                screen.blit(left, left.get_rect(midleft=(rect.left + 12, rect.centery)))
                right = self.font.render(value, True, color)
                screen.blit(right, right.get_rect(midright=(rect.right - 12, rect.centery)))
            else:
                screen.blit(left, left.get_rect(center=rect.center))
