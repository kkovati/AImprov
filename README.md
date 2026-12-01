# AImprov

THIS PROJECT IS UNDER DEVELOPMENT!

AImprov is a real-time improvisation assistant. You play notes, the system checks each one against the current musical context, and if a note doesn't fit, it changes it. For now only the pitch is changed; the rhythm stays fully in your hands. The project is modular: an **input** feeds notes through one or more **correctors** into one or more **outputs**.

## Setup

Requires Python 3.10+ on Windows (sound uses the built-in Microsoft GS Wavetable Synth).

```
pip install python-rtmidi
```

## Usage

```
python -m aimprov
```

A single window opens with piano keys (C3-B5) at the bottom and a piano roll above. Every note is snapped to C major and played through the synth.

| Keys | Notes |
| --- | --- |
| `A S D F G H J K L ;` | white keys C D E F G A B C' D' E' |
| `W E T Y U O P` | black keys C# D# F# G# A# C#' D#' |
| `Z` / `X` | octave down / up (C3, C4, C5) |

- Keys are mapped by physical position, so the layout is the same on QWERTY and QWERTZ.
- You can also click the on-screen keys with the mouse.
- On a black key, the note snaps up or down depending on whether your melody is moving up or down.
- Colors: orange is the key you pressed, teal is the note that sounds. In the roll, solid bars are the played notes and faint bars are the original ones.
- If no MIDI output is found, the window still runs and shows a warning in the status bar.

## Project structure

```
aimprov/
  __main__.py            connects the modules into a pipeline and starts the app
  events.py              NoteEvent and the Corrector / Output interfaces
  pipeline.py            input event -> correctors -> outputs
  inputs/pc_keyboard.py  PC keyboard input (physical key mapping, octave shift)
  correctors/scale_snap.py  snaps notes to a scale (C major by default)
  outputs/synth.py       MIDI synth output via python-rtmidi
  gui/piano_window.py    window with piano keys, piano roll and mouse input
obsolete/                early experiments, kept for reference only
```

New inputs, correctors and outputs plug in by following the interfaces in `events.py`. See [AGENTS.md](AGENTS.md) for design guidelines.
