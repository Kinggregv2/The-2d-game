"""Dizziness: spin around too much and the view keeps drifting when you stop."""
import math

ENABLED = True
DIZZY_AFTER = 2 * math.tau  # radians turned one way; turning back undoes it
RECOVERY = 1.0              # radians forgotten per second
STILL_TIME = 0.15           # seconds without turning that count as stopping
STILL_SPEED = 0.5           # radians per second; slower than this is not turning
DRIFT_SPEED = 1.5           # radians per second at the start of the drift
DRIFT_TIME = 1.5            # seconds until the drift has faded out


class Extra:
    def __init__(self, game):
        self.player = game.player
        self.last_angle = game.player.angle
        self.turned = 0.0
        self.still = 0.0
        self.drift_left = 0.0
        self.direction = 1

    def update(self, dt):
        if dt <= 0:
            return
        turn = math.remainder(self.player.angle - self.last_angle, math.tau)
        self.turned += turn
        self.turned -= math.copysign(min(abs(self.turned), RECOVERY * dt), self.turned)
        self.still = self.still + dt if abs(turn) < STILL_SPEED * dt else 0.0

        if self.still >= STILL_TIME and abs(self.turned) >= DIZZY_AFTER:
            self.direction = math.copysign(1, self.turned)
            self.drift_left = DRIFT_TIME
            self.turned = 0.0
        if self.drift_left > 0:
            speed = DRIFT_SPEED * self.drift_left / DRIFT_TIME
            self.player.angle += self.direction * speed * dt
            self.drift_left -= dt
        self.last_angle = self.player.angle  # the drift itself does not count
