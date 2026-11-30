"""Deterministic state model; no ROS dependency and no physical actuation."""
import math
from threading import RLock

class YardState:
    ZONES = ('STORAGE', 'CUTTING', 'ASSEMBLY')

    def __init__(self):
        self.lock = RLock()
        self.plates = {'PLATE_001': 'STORAGE', 'PLATE_002': 'STORAGE'}
        self.active = None
        self.progress = 0.0
        self.emergency = False

    def reserve(self, plate, destination, duration):
        with self.lock:
            if self.emergency:
                return False, 'Emergency stop is active'
            if self.active is not None:
                return False, 'Transport resource is busy'
            if plate not in self.plates:
                return False, 'Unknown plate'
            if destination not in self.ZONES:
                return False, 'Unknown destination'
            if destination == self.plates[plate]:
                return False, 'Plate is already at destination'
            if not math.isfinite(duration) or not 1.0 <= duration <= 60.0:
                return False, 'duration_sec must be finite and between 1 and 60'
            self.active = (plate, destination)
            self.progress = 0.0
            return True, 'Goal accepted'

    def set_emergency(self, value):
        with self.lock:
            self.emergency = bool(value)

    def advance(self, fraction):
        with self.lock:
            if self.active is None:
                raise RuntimeError('No active transport')
            if self.emergency:
                raise RuntimeError('Emergency stop activated')
            self.progress = max(0.0, min(1.0, fraction))

    def finish(self, success):
        with self.lock:
            if self.active and success:
                plate, destination = self.active
                self.plates[plate] = destination
                self.progress = 1.0
            self.active = None

    def check(self, plate):
        with self.lock:
            if plate not in self.plates:
                return False, 'UNKNOWN', 'Unknown plate'
            if self.emergency:
                return False, self.plates[plate], 'Emergency stop is active'
            if self.active is not None:
                return False, self.plates[plate], 'Transport resource is busy'
            return True, self.plates[plate], 'Plate available for transport'

    def snapshot(self):
        with self.lock:
            rows = []
            for plate, location in self.plates.items():
                moving = self.active is not None and self.active[0] == plate
                rows.append((plate, location, self.progress if moving else 0.0,
                             moving, self.emergency))
            return rows
