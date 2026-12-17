# encoding: utf-8
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

from gui_app import run_gui


def _selftest() -> int:
    from tkinter import Tk

    import demucs.api  # noqa: F401
    import demucs.separate  # noqa: F401
    import numpy  # noqa: F401
    import soundfile  # noqa: F401
    import torch  # noqa: F401

    from gui_app import App, SETTINGS_FILE
    from i18n import t

    if not t("app_title"):
        raise RuntimeError("i18n load failed")

    root = Tk()
    try:
        root.withdraw()
        App(root)
        root.update_idletasks()
        if getattr(sys, "frozen", False):
            expected = Path(sys.executable).resolve().parent / "settings.json"
            if SETTINGS_FILE != expected:
                raise RuntimeError(f"Settings path mismatch: {SETTINGS_FILE}")
    finally:
        root.destroy()
    print("SELFTEST OK")
    return 0


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        raise SystemExit(_selftest())
    run_gui()
