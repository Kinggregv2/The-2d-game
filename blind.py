"""Blind mode: hear the 1D line instead of seeing it. Nearer = higher pitch.

Twice a second the line is swept from its left end to its right end, and the
sound moves from the left ear to the right ear with it. Nothing there = silence.
"""
import math
from array import array

import pygame

import view

SCANS_PER_SECOND = 2
SCAN_PART = 0.9      # of the time between scans; the rest is a silent gap
HIGH, LOW = 1760, 110  # hertz: touching something, and at the edge of sight
VOLUME = 0.25        # of the loudest possible
FADE_TIME = 0.005    # seconds to get loud or quiet, avoids clicks
SAMPLE_RATE = 22050

_font = None
_next_scan = 0  # milliseconds, on pygame's clock


def pitch(dist):
    """Hertz for a distance in tiles. Equal steps in distance sound equal."""
    return HIGH * (LOW / HIGH) ** min(1.0, dist / view.VIEW_DISTANCE)


def scan(hits):
    """Stereo 16-bit samples of one sweep over the hits, left to right."""
    length = int(SAMPLE_RATE * SCAN_PART / SCANS_PER_SECOND)
    fade = 1 / (FADE_TIME * SAMPLE_RATE)
    steps = [pitch(h.dist) * math.tau / SAMPLE_RATE if h.type else None for h in hits]
    samples = array("h")
    phase = loudness = step = 0.0
    for i in range(length):
        wanted = steps[i * len(steps) // length]
        if wanted is None or (length - i) * fade < 1:
            loudness = max(0.0, loudness - fade)
        else:
            loudness = min(1.0, loudness + fade)
        step = wanted or step  # keep the last pitch while fading out
        phase += step
        value = math.sin(phase) * loudness * VOLUME * 32767
        side = i / length * math.pi / 2
        samples.append(int(value * math.cos(side)))
        samples.append(int(value * math.sin(side)))
    return samples


def setup(game):
    """Start the sound system, only for blind games."""
    global _next_scan
    _next_scan = 0
    if not game.blind_mode:
        pygame.mixer.quit()
    elif not pygame.mixer.get_init():
        try:
            pygame.mixer.init(SAMPLE_RATE, -16, 2, 512, allowedchanges=0)
        except pygame.error as error:
            print("Blind mode has no sound:", error)


def draw(game, screen):
    """Hide the view and play it. Runs after everything that changes the view."""
    global _font, _next_scan
    if not game.blind_mode:
        return
    screen.fill((0, 0, 0))
    if not pygame.mixer.get_init():
        if _font is None:
            _font = pygame.font.Font(None, 26)
        text = _font.render("No sound device found", True, (255, 255, 255))
        screen.blit(text, text.get_rect(center=screen.get_rect().center))
        return
    now = pygame.time.get_ticks()
    if game.paused or now < _next_scan:
        return
    gap = 1000 // SCANS_PER_SECOND
    # Keep a steady beat, but do not catch up after a pause.
    _next_scan = _next_scan + gap if now - _next_scan < gap else now + gap
    pygame.mixer.Channel(0).play(pygame.mixer.Sound(buffer=scan(game.sight)))
