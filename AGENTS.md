# AGENTS.md

## Project
AImprov is a real-time improvisation assistant. A player plays notes, and the system checks each note against the current musical context. If a note doesn't fit, the system changes it.

- **Pitch only (for now):** The player controls rhythm completely. A key press starts a note and a key release ends it. Rhythm changes may come later.
- **Musical context:** Still being decided. The first version uses a scale given as input.
- **"Sounds good" logic:** Still being decided. Simple statistical methods are planned first.

## Architecture
The project is strictly modular. Users assemble a pipeline from interchangeable modules:

    Input -> Corrector(s) -> Output(s)

- **Inputs:** pre-recorded MIDI files, MIDI instruments (e.g. a keyboard), the PC keyboard
- **Correctors:** take a note event plus the context and return the adjusted note. There can be several types (scale snapping, statistical, ML, ...).
- **Outputs:** MIDI file, speakers/synth, ...

## Guidelines
- Modules share common interfaces and must not depend on each other's internals.
- New inputs, correctors, and outputs should plug in without changes to existing modules.
- Keep latency low, because the pipeline runs in real time.
- Python. Current dependencies: mido and python-rtmidi (MIDI), pygame (playback), numpy, tkinter (GUI).
