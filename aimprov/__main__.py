import tkinter as tk

from aimprov.correctors.scale_snap import *
from aimprov.gui.piano_window import PianoWindow
from aimprov.inputs.pc_keyboard import PcKeyboardInput
from aimprov.outputs.synth import INSTRUMENTS, SynthOutput
from aimprov.pipeline import Pipeline

LOW_PITCH, HIGH_PITCH = 48, 83  # C3..B5


def main() -> None:
    root = tk.Tk()
    root.title("AImprov")
    root.resizable(False, False)

    window = PianoWindow(root, LOW_PITCH, HIGH_PITCH)
    synth = SynthOutput()
    pipeline = Pipeline([ScaleSnapCorrector(C_MAJOR)], [synth, window])
    window.on_note = pipeline
    window.add_selector(
        "Sound:", list(INSTRUMENTS), "Piano", lambda name: synth.set_program(INSTRUMENTS[name]),
    )

    sound = f"Sound: {synth.port_name}" if synth.available else "WARNING: no MIDI output found, sound disabled"

    def show_status(base_pitch: int) -> None:
        window.set_status(f"Octave: C{base_pitch // 12 - 1} (Z/X to shift)   |   {sound}")

    keyboard = PcKeyboardInput(root, pipeline, max_pitch=HIGH_PITCH, on_octave_change=show_status)
    show_status(keyboard.base_pitch)

    def on_close() -> None:
        keyboard.release_all()
        window.close()
        synth.close()
        root.destroy()

    root.protocol("WM_DELETE_WINDOW", on_close)
    root.focus_force()
    root.mainloop()


if __name__ == "__main__":
    main()
