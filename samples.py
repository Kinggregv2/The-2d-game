"""The sounds themselves: plain placeholders made in code, or recordings.

A recording replaces a placeholder when a file with the same name, such as
step.wav or step.ogg, is in one of the folders below. See sounds/README.md.
"""
import math
import os
import random
import sys
from array import array
from pathlib import Path

import pygame

from audio import SAMPLE_RATE

MAX_LENGTH = 3.0  # seconds; longer recordings are cut off
CUTOFFS = (None, 2500, 1000, 400)  # hertz kept at each step of muffling


def folders():
    """Where recordings can be, the first one that has a file wins."""
    data = os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share"
    found = [Path(data) / "1d-game/sounds"]
    if getattr(sys, "frozen", False):  # the packaged program
        found.append(Path(sys.executable).parent / "sounds")
    found.append(Path(__file__).parent / "sounds")
    return found


# ---- Placeholders: lists of numbers from -1 to 1 ----

def _tone(length, start, end, fade, noise=0.0):
    """A pitch sliding from start to end hertz, dying out in about `fade` seconds."""
    rng = random.Random(0)
    count = int(length * SAMPLE_RATE)
    phase, samples = 0.0, []
    for i in range(count):
        phase += (start + (end - start) * i / count) * math.tau / SAMPLE_RATE
        value = math.sin(phase) * (1 - noise) + rng.uniform(-1, 1) * noise
        attack = min(1.0, i / 40)
        samples.append(value * attack * math.exp(-i / SAMPLE_RATE / fade) * (1 - i / count))
    return samples


def _whoosh(length):
    rng = random.Random(0)
    count = int(length * SAMPLE_RATE)
    noise = _low_pass([rng.uniform(-1, 1) for _ in range(count)], 1800)
    return [v * 2 * math.sin(math.pi * i / count) ** 2 for i, v in enumerate(noise)]


PLACEHOLDERS = {
    "step": lambda: _tone(0.09, 140, 70, 0.025, noise=0.4),
    "spin": lambda: _whoosh(0.35),
    "hit": lambda: _tone(0.2, 260, 60, 0.06, noise=0.3),
    "collect_stone": lambda: _tone(0.12, 1500, 1900, 0.03, noise=0.3),
    "collect_wood": lambda: _tone(0.12, 420, 560, 0.03, noise=0.15),
    "collect_water": lambda: _tone(0.18, 500, 1300, 0.07),
    "place_stone": lambda: _tone(0.12, 1100, 800, 0.03, noise=0.3),
    "place_wood": lambda: _tone(0.12, 330, 240, 0.03, noise=0.15),
    "place_water": lambda: _tone(0.18, 1000, 400, 0.07),
}


# ---- Loading ----

def _low_pass(samples, cutoff):
    keep = 1 - math.exp(-math.tau * cutoff / SAMPLE_RATE)
    a = b = 0.0
    out = []
    for value in samples:
        a += (value - a) * keep
        b += (a - b) * keep  # twice, for a clearly duller sound
        out.append(b)
    return out


def _recording(name):
    for folder in folders():
        for ending in (".wav", ".ogg"):
            path = folder / (name + ending)
            if not path.is_file():
                continue
            try:
                raw = array("h", pygame.mixer.Sound(str(path)).get_raw())
            except pygame.error as error:
                print(f"Can't use {path}: {error}")
                continue
            raw = raw[:int(MAX_LENGTH * SAMPLE_RATE) * 2]
            return [(raw[i] + raw[i + 1]) / 65536 for i in range(0, len(raw) - 1, 2)]
    return None


def _one_ear(samples, ear):
    data = array("h", bytes(len(samples) * 4))
    data[ear::2] = array("h", [int(max(-1.0, min(1.0, v)) * 32767) for v in samples])
    return data.tobytes()


def load():
    """name -> one (left ear, right ear) pair of stereo samples per step of muffling."""
    sounds = {}
    for name, make in PLACEHOLDERS.items():
        clear = _recording(name) or make()
        sounds[name] = [
            tuple(_one_ear(version, ear) for ear in (0, 1))
            for version in (_low_pass(clear, c) if c else clear for c in CUTOFFS)
        ]
    return sounds
