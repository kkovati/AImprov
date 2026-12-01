import time
from dataclasses import dataclass, field
from typing import Callable, Literal, Protocol

NoteKind = Literal["on", "off"]


@dataclass(frozen=True, slots=True)
class NoteEvent:
    kind: NoteKind
    pitch: int
    velocity: int = 100
    time: float = field(default_factory=time.monotonic)


EventCallback = Callable[[NoteEvent], None]


class Corrector(Protocol):
    def process(self, event: NoteEvent) -> NoteEvent: ...


class Output(Protocol):
    def handle(self, original: NoteEvent, corrected: NoteEvent) -> None: ...
