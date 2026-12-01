from collections.abc import Sequence

from aimprov.events import Corrector, NoteEvent, Output


class Pipeline:
    """Runs each input event through the correctors in order, then hands it to every output."""

    def __init__(self, correctors: Sequence[Corrector], outputs: Sequence[Output]):
        self._correctors = list(correctors)
        self._outputs = list(outputs)

    def __call__(self, event: NoteEvent) -> None:
        corrected = event
        for corrector in self._correctors:
            corrected = corrector.process(corrected)
        for output in self._outputs:
            output.handle(event, corrected)
