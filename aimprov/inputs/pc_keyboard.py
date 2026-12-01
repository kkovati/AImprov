import sys
import tkinter as tk
from collections.abc import Callable, Sequence

from aimprov.events import EventCallback, NoteEvent

# Set-1 scancodes (physical key positions, named after the US layout) -> semitones above the base C.
NOTE_SCANCODES = {
    0x1E: 0,   # A  C
    0x11: 1,   # W  C#
    0x1F: 2,   # S  D
    0x12: 3,   # E  D#
    0x20: 4,   # D  E
    0x21: 5,   # F  F
    0x14: 6,   # T  F#
    0x22: 7,   # G  G
    0x15: 8,   # Y  G#
    0x23: 9,   # H  A
    0x16: 10,  # U  A#
    0x24: 11,  # J  B
    0x25: 12,  # K  C'
    0x18: 13,  # O  C#'
    0x26: 14,  # L  D'
    0x19: 15,  # P  D#'
    0x27: 16,  # ;  E'
}
OCTAVE_DOWN_SCANCODE = 0x2C  # Z
OCTAVE_UP_SCANCODE = 0x2D    # X

if sys.platform == "win32":
    import ctypes

    _map_virtual_key = ctypes.windll.user32.MapVirtualKeyW
    _map_virtual_key.argtypes = (ctypes.c_uint, ctypes.c_uint)
    _map_virtual_key.restype = ctypes.c_uint
    _MAPVK_VK_TO_VSC = 0

    def _scancode(event: tk.Event) -> int | None:
        # On Windows, Tk's keycode is the virtual-key code, which depends on the layout.
        return _map_virtual_key(event.keycode, _MAPVK_VK_TO_VSC)
else:
    _KEYSYM_SCANCODES = {
        "a": 0x1E, "w": 0x11, "s": 0x1F, "e": 0x12, "d": 0x20, "f": 0x21, "t": 0x14,
        "g": 0x22, "y": 0x15, "h": 0x23, "u": 0x16, "j": 0x24, "k": 0x25, "o": 0x18,
        "l": 0x26, "p": 0x19, "semicolon": 0x27, "z": 0x2C, "x": 0x2D,
    }

    def _scancode(event: tk.Event) -> int | None:
        return _KEYSYM_SCANCODES.get(event.keysym.lower())


class PcKeyboardInput:
    """Plays notes from the PC keyboard using a DAW-style layout, mapped by physical key position."""

    def __init__(
        self,
        widget: tk.Misc,
        emit: EventCallback,
        base_pitches: Sequence[int] = (48, 60, 72),
        default_base: int = 60,
        max_pitch: int = 127,
        on_octave_change: Callable[[int], None] | None = None,
    ):
        self._widget = widget
        self._emit = emit
        self._bases = list(base_pitches)
        self._base_index = self._bases.index(default_base)
        self._max_pitch = max_pitch
        self._on_octave_change = on_octave_change
        # Scancode -> pitch sent at note-on, so note-off is right even after an octave shift.
        self._held: dict[int, int] = {}
        self._held_controls: set[int] = set()
        widget.bind("<KeyPress>", self._on_press, add="+")
        widget.bind("<KeyRelease>", self._on_release, add="+")
        widget.bind("<FocusOut>", self._on_focus_out, add="+")

    @property
    def base_pitch(self) -> int:
        return self._bases[self._base_index]

    def release_all(self) -> None:
        held, self._held = self._held, {}
        self._held_controls.clear()
        for pitch in held.values():
            self._emit(NoteEvent("off", pitch, velocity=0))

    def _on_press(self, event: tk.Event) -> None:
        scan = _scancode(event)
        if scan is None or scan in self._held or scan in self._held_controls:
            return  # OS auto-repeat
        if scan in (OCTAVE_DOWN_SCANCODE, OCTAVE_UP_SCANCODE):
            self._held_controls.add(scan)
            self._shift_octave(-1 if scan == OCTAVE_DOWN_SCANCODE else 1)
            return
        offset = NOTE_SCANCODES.get(scan)
        if offset is None:
            return
        pitch = self.base_pitch + offset
        if pitch > self._max_pitch:
            return
        self._held[scan] = pitch
        self._emit(NoteEvent("on", pitch))

    def _on_release(self, event: tk.Event) -> None:
        scan = _scancode(event)
        if scan is None:
            return
        self._held_controls.discard(scan)
        pitch = self._held.pop(scan, None)
        if pitch is not None:
            self._emit(NoteEvent("off", pitch, velocity=0))

    def _on_focus_out(self, event: tk.Event) -> None:
        if event.widget is self._widget:
            self.release_all()

    def _shift_octave(self, step: int) -> None:
        index = min(max(self._base_index + step, 0), len(self._bases) - 1)
        if index != self._base_index:
            self._base_index = index
            if self._on_octave_change is not None:
                self._on_octave_change(self.base_pitch)
