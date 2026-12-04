import rtmidi

from aimprov.events import NoteEvent

NOTE_OFF = 0x80
NOTE_ON = 0x90
CONTROL_CHANGE = 0xB0
PROGRAM_CHANGE = 0xC0
ALL_NOTES_OFF = 123

# General MIDI program numbers; the ones from Organ down keep sounding while the key is held.
INSTRUMENTS = {
    "Piano": 0,
    "Electric Piano": 4,
    "Vibraphone": 11,
    "Nylon Guitar": 24,
    "Organ": 16,
    "Church Organ": 19,
    "Accordion": 21,
    "Strings": 48,
    "Choir": 52,
    "Trumpet": 56,
    "Clarinet": 71,
    "Flute": 73,
    "Square Lead": 80,
    "Saw Lead": 81,
    "Warm Pad": 89,
}


class SynthOutput:
    """Plays corrected notes on a MIDI output port (the Windows GS Wavetable Synth if present)."""

    def __init__(self, port_hint: str = "Microsoft GS Wavetable", channel: int = 0, program: int = 0):
        self._channel = channel
        # Several held notes can be corrected to the same pitch; only the first on / last off reach the synth.
        self._counts: dict[int, int] = {}
        self._midi: rtmidi.MidiOut | None = None
        self.port_name: str | None = None
        try:
            midi = rtmidi.MidiOut()
            ports = midi.get_ports()
            if not ports:
                return
            index = next((i for i, name in enumerate(ports) if port_hint in name), 0)
            midi.open_port(index)
        except rtmidi.RtMidiError:
            return
        self._midi = midi
        self.port_name = ports[index]
        self._send(PROGRAM_CHANGE | channel, program)

    @property
    def available(self) -> bool:
        return self._midi is not None

    def set_program(self, program: int) -> None:
        self._send(PROGRAM_CHANGE | self._channel, program)

    def handle(self, original: NoteEvent, corrected: NoteEvent) -> None:
        pitch = corrected.pitch
        count = self._counts.get(pitch, 0)
        if corrected.kind == "on":
            self._counts[pitch] = count + 1
            if count == 0:
                self._send(NOTE_ON | self._channel, pitch, corrected.velocity)
        elif count > 0:
            if count == 1:
                del self._counts[pitch]
                self._send(NOTE_OFF | self._channel, pitch, 0)
            else:
                self._counts[pitch] = count - 1

    def close(self) -> None:
        if self._midi is None:
            return
        for pitch in self._counts:
            self._send(NOTE_OFF | self._channel, pitch, 0)
        self._counts.clear()
        self._send(CONTROL_CHANGE | self._channel, ALL_NOTES_OFF, 0)
        self._midi.close_port()
        self._midi = None

    def _send(self, *message: int) -> None:
        if self._midi is not None:
            self._midi.send_message(list(message))
