# encoding: utf-8
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

from gui_app import run_gui


if __name__ == "__main__":
    run_gui()
