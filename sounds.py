"""Sounds of the world: footsteps, spins, hits and blocks.

How they travel to the player's ears is worked out in sound_rays.py.
"""
import math

import pygame

import audio
import samples
from sound_rays import HEARING_DISTANCE, SOUND_SPEED, Tracer

VOLUME = 0.6
# How loud each sound is at its source.
LOUDNESS = {"step": 0.6, "spin": 0.7, "hit": 1.0, "collect": 0.8, "place": 0.8}
OWN_STEP = 0.5          # the player's footsteps, compared to those of others
STRIDE = 0.9            # tiles walked per footstep

QUIETEST = 0.008        # anything below this is not played
BEHIND_MUFFLING = 0.7   # straight behind the player, in steps of samples.CUTOFFS
EAR_DELAY = 0.0006      # seconds a sound from the side needs to reach the other ear
EAR_SHADOW = 0.85       # how much quieter it is there; 1 is silent


def at_ears(path, facing):
    """((delay in seconds, loudness) for the left and right ear, step of muffling)."""
    turn = path.angle - facing
    # A sound inside the player's own shape comes from no direction.
    side = math.sin(turn) * min(1.0, path.length)
    behind = max(0.0, -math.cos(turn)) * min(1.0, path.length)
    delay = path.length / SOUND_SPEED
    ears = tuple(
        (delay + max(0.0, away) * EAR_DELAY,
         path.loudness * math.sqrt((1 - away * EAR_SHADOW) / 2))
        for away in (side, -side)
    )
    muffling = path.muffling + behind * BEHIND_MUFFLING
    return ears, min(len(samples.CUTOFFS) - 1, round(muffling))


# ---- Playing ----

class Sounds:
    def __init__(self, game):
        self.game = game
        self.samples = samples.load()
        self.last = {}     # entity -> (x, y, hp, spin) of the last frame
        self.walked = {}   # entity -> tiles since its last footstep

    def update(self):
        heard = self._listen()
        heard += [(name, x, y, LOUDNESS[name.split("_")[0]], None)
                  for name, x, y in self.game.noises]
        self.game.noises.clear()
        player = self.game.player
        heard = [noise for noise in heard
                 if math.hypot(noise[1] - player.x, noise[2] - player.y) < HEARING_DISTANCE]
        if not heard:
            return
        tracer = Tracer(self.game)
        for name, x, y, loudness, source in heard:
            self._play(name, loudness, tracer.paths(x, y, source))

    def _listen(self):
        """Work out from what changed which sounds the creatures make."""
        heard, now, walked = [], {}, {}
        player = self.game.player
        for e in self.game.entities:
            now[e] = (e.x, e.y, e.hp, e.spin)
            x, y, hp, spin = self.last.get(e, now[e])
            moved = math.hypot(e.x - x, e.y - y)
            jumped = moved > 1  # the player died and starts over
            if e.hp < hp or jumped:
                heard.append(("hit", e.x, e.y, LOUDNESS["hit"], e))
            if e.spin > spin:
                heard.append(("spin", e.x, e.y, LOUDNESS["spin"], e))
            total = self.walked.get(e, 0.0) + (0 if jumped else moved)
            if total >= STRIDE:
                total = 0.0
                own = OWN_STEP if e is player else 1
                heard.append(("step", e.x, e.y, LOUDNESS["step"] * own, e))
            walked[e] = total
        for e in self.last:
            if e not in now and e.hp <= 0:
                heard.append(("hit", e.x, e.y, LOUDNESS["hit"], e))
        self.last, self.walked = now, walked
        return heard

    def _play(self, name, loudness, paths):
        for path in paths:
            ears, muffling = at_ears(path, self.game.player.angle)
            for (delay, volume), data in zip(ears, self.samples[name][muffling]):
                volume *= loudness * VOLUME
                if volume < QUIETEST:
                    continue
                silence = bytes(int(delay * audio.SAMPLE_RATE) * 4)
                sound = pygame.mixer.Sound(buffer=silence + data)
                sound.set_volume(volume)
                sound.play()  # does nothing if all channels are busy


# ---- Hooks called by main.py ----

_sounds = None


def setup(game):
    global _sounds
    _sounds = Sounds(game) if audio.start() else None


def update(game, dt):
    if _sounds:
        _sounds.update()
    else:
        game.noises.clear()
