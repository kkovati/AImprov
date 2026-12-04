import time
import tkinter as tk
from collections.abc import Callable, Sequence
from dataclasses import dataclass

from aimprov.events import EventCallback, NoteEvent

BLACK_PITCH_CLASSES = frozenset({1, 3, 6, 8, 10})
WHITE_W, WHITE_H = 40, 160
BLACK_W, BLACK_H = 24, 100
ROLL_H = 480
BAR_INSET = 3
MIN_BAR_H = 2
FRAME_MS = 16

ROLL_BG = "#1e1e1e"
WHITE_KEY, BLACK_KEY = "#ffffff", "#000000"
ORIGINAL_COLOR, CORRECTED_COLOR = "#f4a261", "#2ec4b6"
FAINT_BAR_COLOR = "#6b4a2a"


@dataclass(slots=True)
class _Bar:
    item: int
    pitch: int
    start: float
    end: float | None = None


class PianoWindow:
    """Piano keys at the bottom with an upward-scrolling piano roll above; mouse input plus note display."""

    def __init__(self, root: tk.Tk, low: int = 48, high: int = 83, history_s: float = 5.0):
        self.on_note: EventCallback | None = None
        self._root = root
        self._px_per_s = ROLL_H / history_s
        self._key_x: dict[int, tuple[float, float]] = {}
        self._key_items: dict[int, int] = {}
        self._original_counts: dict[int, int] = {}
        self._corrected_counts: dict[int, int] = {}
        self._bars: list[_Bar] = []
        self._open_solid: dict[int, list[_Bar]] = {}
        self._open_faint: dict[int, list[_Bar]] = {}
        self._mouse_pitch: int | None = None

        white_count = sum(1 for p in range(low, high + 1) if p % 12 not in BLACK_PITCH_CLASSES)
        self._canvas = tk.Canvas(
            root, width=white_count * WHITE_W, height=ROLL_H + WHITE_H,
            bg=ROLL_BG, highlightthickness=0,
        )
        self._canvas.pack()
        self._bottom = tk.Frame(root)
        self._bottom.pack(fill="x")
        self._status = tk.Label(self._bottom, anchor="w", padx=6)
        self._status.pack(side="left", fill="x", expand=True)

        self._draw_keys(low, high)
        self._canvas.bind("<ButtonPress-1>", self._on_mouse_press)
        self._canvas.bind("<ButtonRelease-1>", self._on_mouse_release)
        root.bind("<FocusOut>", self._on_focus_out, add="+")
        self._after_id = root.after(FRAME_MS, self._tick)

    def set_status(self, text: str) -> None:
        self._status.config(text=text)

    def add_selector(
        self, label: str, options: Sequence[str], default: str, on_select: Callable[[str], None],
    ) -> None:
        var = tk.StringVar(value=default)

        def select(value: str) -> None:
            on_select(value)
            self._root.focus_set()  # give the keys back to the PC keyboard input

        menu = tk.OptionMenu(self._bottom, var, *options, command=select)
        menu.config(takefocus=0)
        menu.pack(side="right", padx=6)
        tk.Label(self._bottom, text=label).pack(side="right")

    def handle(self, original: NoteEvent, corrected: NoteEvent) -> None:
        delta = 1 if original.kind == "on" else -1
        self._bump(self._original_counts, original.pitch, delta)
        self._bump(self._corrected_counts, corrected.pitch, delta)
        changed = original.pitch != corrected.pitch
        if original.kind == "on":
            self._open_bar(self._open_solid, corrected.pitch, corrected.time, faint=False)
            if changed:
                self._open_bar(self._open_faint, original.pitch, original.time, faint=True)
        else:
            self._close_bar(self._open_solid, corrected.pitch, corrected.time)
            if changed:
                self._close_bar(self._open_faint, original.pitch, original.time)
        self._recolor(original.pitch)
        self._recolor(corrected.pitch)

    def release_mouse(self) -> None:
        if self._mouse_pitch is not None:
            pitch, self._mouse_pitch = self._mouse_pitch, None
            self._emit(NoteEvent("off", pitch, velocity=0))

    def close(self) -> None:
        self.release_mouse()
        self._root.after_cancel(self._after_id)

    def _draw_keys(self, low: int, high: int) -> None:
        white_index = 0
        blacks = []
        for pitch in range(low, high + 1):
            if pitch % 12 in BLACK_PITCH_CLASSES:
                center = white_index * WHITE_W
                self._key_x[pitch] = (center - BLACK_W / 2, center + BLACK_W / 2)
                blacks.append(pitch)
            else:
                self._key_x[pitch] = (white_index * WHITE_W, (white_index + 1) * WHITE_W)
                white_index += 1
                x0, x1 = self._key_x[pitch]
                self._key_items[pitch] = self._canvas.create_rectangle(
                    x0, ROLL_H, x1, ROLL_H + WHITE_H, fill=WHITE_KEY, outline="#888888",
                )
        for pitch in blacks:
            x0, x1 = self._key_x[pitch]
            self._key_items[pitch] = self._canvas.create_rectangle(
                x0, ROLL_H, x1, ROLL_H + BLACK_H, fill=BLACK_KEY, outline="#444444",
            )

    def _pitch_at(self, x: float, y: float) -> int | None:
        if y < ROLL_H:
            return None
        on_black_row = y < ROLL_H + BLACK_H
        for pitch, (x0, x1) in self._key_x.items():
            is_black = pitch % 12 in BLACK_PITCH_CLASSES
            if x0 <= x < x1 and (is_black and on_black_row):
                return pitch
        for pitch, (x0, x1) in self._key_x.items():
            if x0 <= x < x1 and pitch % 12 not in BLACK_PITCH_CLASSES:
                return pitch
        return None

    def _on_mouse_press(self, event: tk.Event) -> None:
        pitch = self._pitch_at(event.x, event.y)
        if pitch is not None and self._mouse_pitch is None:
            self._mouse_pitch = pitch
            self._emit(NoteEvent("on", pitch))

    def _on_mouse_release(self, event: tk.Event) -> None:
        self.release_mouse()

    def _on_focus_out(self, event: tk.Event) -> None:
        if event.widget is self._root:
            self.release_mouse()

    def _emit(self, event: NoteEvent) -> None:
        if self.on_note is not None:
            self.on_note(event)

    @staticmethod
    def _bump(counts: dict[int, int], pitch: int, delta: int) -> None:
        value = counts.get(pitch, 0) + delta
        if value > 0:
            counts[pitch] = value
        else:
            counts.pop(pitch, None)

    def _recolor(self, pitch: int) -> None:
        item = self._key_items.get(pitch)
        if item is None:
            return
        if pitch in self._corrected_counts:
            color = CORRECTED_COLOR
        elif pitch in self._original_counts:
            color = ORIGINAL_COLOR
        else:
            color = BLACK_KEY if pitch % 12 in BLACK_PITCH_CLASSES else WHITE_KEY
        self._canvas.itemconfig(item, fill=color)

    def _open_bar(self, open_bars: dict[int, list[_Bar]], pitch: int, start: float, faint: bool) -> None:
        if pitch not in self._key_x:
            return
        color = FAINT_BAR_COLOR if faint else CORRECTED_COLOR
        item = self._canvas.create_rectangle(0, 0, 0, 0, fill=color, outline="")
        if faint:
            self._canvas.tag_lower(item)
        bar = _Bar(item, pitch, start)
        self._bars.append(bar)
        open_bars.setdefault(pitch, []).append(bar)

    @staticmethod
    def _close_bar(open_bars: dict[int, list[_Bar]], pitch: int, end: float) -> None:
        bars = open_bars.get(pitch)
        if not bars:
            return
        bars.pop(0).end = end
        if not bars:
            del open_bars[pitch]

    def _tick(self) -> None:
        now = time.monotonic()
        alive = []
        for bar in self._bars:
            bottom = ROLL_H - (now - (bar.end if bar.end is not None else now)) * self._px_per_s
            if bottom <= 0:
                self._canvas.delete(bar.item)
                continue
            top = min(ROLL_H - (now - bar.start) * self._px_per_s, bottom - MIN_BAR_H)
            x0, x1 = self._key_x[bar.pitch]
            self._canvas.coords(bar.item, x0 + BAR_INSET, top, x1 - BAR_INSET, bottom)
            alive.append(bar)
        self._bars = alive
        self._after_id = self._root.after(FRAME_MS, self._tick)
