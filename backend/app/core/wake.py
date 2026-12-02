"""Explicitly armed, local wake-word detector for the desktop microphone."""
import time

class WakeGate:
    def __init__(self, threshold=0.65):
        if not 0.5 <= threshold <= 0.95:
            raise ValueError("Sensitivity threshold must be 0.5–0.95")
        self.threshold = threshold
        self.armed = False
        self.hits = 0
        self.last = float("-inf")

    def arm(self):
        self.armed = True
        self.hits = 0

    def disarm(self):
        self.armed = False
        self.hits = 0

    def observe(self, score, now=None):
        now = time.monotonic() if now is None else now
        if not self.armed or now - self.last < 3:
            return False
        self.hits = self.hits + 1 if self.threshold <= score <= 1 else 0
        if self.hits < 2:
            return False
        self.last = now
        self.disarm()
        return True
