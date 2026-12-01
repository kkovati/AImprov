from collections import defaultdict, deque
from collections.abc import Iterable
from dataclasses import replace

from aimprov.events import NoteEvent

__all__ = ["C_MAJOR", "C_MAJOR_PENTATONIC", "C_LYDIAN", "C_NATURAL_MINOR", 
           "C_HARMONIC_MINOR", "C_MELODIC_MINOR", "C_BLUES", 
           "ScaleSnapCorrector"]

C_MAJOR = frozenset({0, 2, 4, 5, 7, 9, 11})
C_MAJOR_PENTATONIC = frozenset({0, 2, 4, 7, 9})
C_LYDIAN = frozenset({0, 2, 4, 6, 7, 9, 11})
C_NATURAL_MINOR = frozenset({0, 2, 3, 5, 7, 8, 10})
C_HARMONIC_MINOR = frozenset({0, 2, 3, 5, 7, 8, 11})
C_MELODIC_MINOR = frozenset({0, 2, 3, 5, 7, 9, 11})  # ascending form
C_BLUES = frozenset({0, 3, 5, 6, 7, 10})


class ScaleSnapCorrector:
    """Snaps out-of-scale notes to the nearest scale note; ties follow the melodic direction."""

    def __init__(self, scale: Iterable[int] = C_MAJOR):
        self._scale = frozenset(pc % 12 for pc in scale)
        if not self._scale:
            raise ValueError("scale must contain at least one pitch class")
        self._prev_original: int | None = None
        # Original pitch -> corrected pitches of its held notes, oldest first.
        self._active: defaultdict[int, deque[int]] = defaultdict(deque)

    def process(self, event: NoteEvent) -> NoteEvent:
        if event.kind == "on":
            corrected = self._snap(event.pitch)
            self._prev_original = event.pitch
            self._active[event.pitch].append(corrected)
        else:
            held = self._active.get(event.pitch)
            if not held:
                return event
            corrected = held.popleft()
            if not held:
                del self._active[event.pitch]
        return event if corrected == event.pitch else replace(event, pitch=corrected)

    def _snap(self, pitch: int) -> int:
        if pitch % 12 in self._scale:
            return pitch
        up = self._nearest(pitch, 1)
        down = self._nearest(pitch, -1)
        if up is None or down is None:
            return down if up is None else up
        if up - pitch != pitch - down:
            return up if up - pitch < pitch - down else down
        going_up = self._prev_original is not None and pitch > self._prev_original
        return up if going_up else down

    def _nearest(self, pitch: int, step: int) -> int | None:
        p = pitch + step
        while 0 <= p <= 127:
            if p % 12 in self._scale:
                return p
            p += step
        return None
