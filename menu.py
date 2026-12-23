"""World creation screen: shown before the game starts."""
import pygame

MAX_SEED = 24  # characters
ROWS = ("seed", "baby", "extreme", "blind", "create", "tutorial")
TOGGLES = {  # row: (attribute, label)
    "baby": ("baby_mode", "Baby mode (minimap)"),
    "extreme": ("extreme_mode", "Extreme mode (bouncing rays)"),
    "blind": ("blind_mode", "Blind mode (sound only)"),
}
WHITE, DIM, BOX = (255, 255, 255), (150, 150, 150), (17, 17, 17)
BORDER = (68, 68, 68)
ON, OFF = (60, 170, 80), (68, 68, 68)
ROW_SIZE = (420, 40)
ROW_GAP = 14


class WorldMenu:
    """Handle events and draw until `done`, then read `tutorial`, `seed`,
    `baby_mode`, `extreme_mode` and `blind_mode`."""

    def __init__(self, seed=None):
        self.seed_text = "" if seed is None else str(seed)
        self.baby_mode = False
        self.extreme_mode = False
        self.blind_mode = False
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
        row = ROWS[self.row]
        if row in TOGGLES:
            attribute = TOGGLES[row][0]
            setattr(self, attribute, not getattr(self, attribute))
            # Extreme mode is a picture, so it cannot be on together with blind mode.
            if row == "blind":
                self.extreme_mode = False
            elif row == "extreme":
                self.blind_mode = False
        elif row == "create":
            self.done = True
        elif row == "tutorial":
            self.tutorial = self.done = True

    def _rects(self, size):
        w, h = ROW_SIZE
        x = (size[0] - w) // 2
        y = size[1] // 2 - (len(ROWS) * (h + ROW_GAP) - ROW_GAP) // 2
        return [pygame.Rect(x, y + i * (h + ROW_GAP), w, h) for i in range(len(ROWS))]

    def draw(self, screen):
        screen.fill((0, 0, 0))
        rects = self._rects(screen.get_size())
        title = self.title_font.render("Create world", True, WHITE)
        screen.blit(title, title.get_rect(midbottom=(rects[0].centerx, rects[0].top - 24)))

        for i, (row, rect) in enumerate(zip(ROWS, rects)):
            pygame.draw.rect(screen, BOX, rect)
            pygame.draw.rect(screen, WHITE if i == self.row else BORDER, rect, 2)
            if row == "seed":
                self._text(screen, "Seed", midleft=(rect.left + 12, rect.centery))
                shown = self.seed_text or "random"
                self._text(screen, shown + ("_" if i == self.row else ""),
                           WHITE if self.seed_text else DIM,
                           midright=(rect.right - 12, rect.centery))
            elif row in TOGGLES:
                attribute, label = TOGGLES[row]
                self._text(screen, label, midleft=(rect.left + 12, rect.centery))
                self._switch(screen, rect, getattr(self, attribute))
            else:
                self._text(screen, row.capitalize(), center=rect.center)

    def _text(self, screen, text, color=WHITE, **place):
        image = self.font.render(text, True, color)
        screen.blit(image, image.get_rect(**place))

    def _switch(self, screen, rect, on):
        track = pygame.Rect(0, 0, 44, 22)
        track.midright = (rect.right - 12, rect.centery)
        pygame.draw.rect(screen, ON if on else OFF, track)
        knob = pygame.Rect(0, 0, 18, 18)
        knob.midleft = (track.right - 20 if on else track.left + 2, track.centery)
        pygame.draw.rect(screen, WHITE, knob)
        self._text(screen, "on" if on else "off", midright=(track.left - 10, rect.centery))
