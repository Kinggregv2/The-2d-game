"""Optional nasty surprises. Each one lives in its own file.

To remove one, delete its file or set ENABLED = False at the top of it.
Nothing else needs to change. Games made with extras=False have none of them.
"""
try:
    import dizziness
except ModuleNotFoundError:
    dizziness = None
try:
    import fog
except ModuleNotFoundError:
    fog = None
try:
    import mimic
except ModuleNotFoundError:
    mimic = None
try:
    import stalker
except ModuleNotFoundError:
    stalker = None

FILES = (mimic, stalker, dizziness, fog)


def setup(game):
    game.extras = [file.Extra(game) for file in FILES if file and file.ENABLED]


def update(game, dt):
    for extra in game.extras:
        extra.update(dt)


def draw(game, screen):
    for extra in game.extras:
        if hasattr(extra, "draw"):
            extra.draw(screen)
