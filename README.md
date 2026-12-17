# voice-separation-gui v0.3

[한국어 문서 (Korean)](./README.ko.md)

A lightweight Windows Python (Tkinter) GUI for separating video audio tracks and splitting vocals/accompaniment or 6 instrument stems locally using FFmpeg and Demucs (`htdemucs_6s`).

## Features

- **All-in-One Video Separation**: Extracts muted video, audio WAV, and vocal/instrument WAVs in one click while keeping original files untouched.
- **Video-Only Split**: Saves muted video + 44.1 kHz stereo WAV audio track.
- **2-Stem / 6-Stem Audio Separation**: Separates **Vocals + Accompaniment (2 WAVs)** or **Vocals, Drums, Bass, Guitar, Piano, Other (6 WAVs)** via Demucs.
- **Optional NVIDIA CUDA Acceleration**: Auto-detects CUDA availability; works on CPU by default.
- **Safe Stop & Progress Tracking**: Real-time progress `%` bar, safe cancellation between segments, and close-window protection during processing.
- **15 Languages & 5 Themes**: Instant UI switching across 15 languages and 5 themes (Dark, Nord Aurora, Warm Charcoal, Sepia, Light) with auto-saved `settings.json`.

## Standalone Windows Application

Download `VoiceSeparation.exe` from [Releases](https://github.com/p78349-crypto/voice_separation/releases) and run it directly. No Python, PyTorch, or Demucs installation is required.
- `ffmpeg` & `ffprobe` are required for audio/video processing (in `PATH` or `ffmpeg\bin\` next to the executable).
- The `htdemucs_6s` model is downloaded automatically on first separation, and `settings.json` is saved next to the executable.

## Requirements (Run from Source)

- Python 3.10+ (with Tkinter)
- `ffmpeg` & `ffprobe` (in system `PATH` or a local `ffmpeg/bin/` folder)
- `pip install -r requirements.txt`

## Quick Start

```bash
pip install -r requirements.txt
python gui.py
```

On Windows, you can also launch without a console window via `실행.vbs` or `음성분리GUI.bat`.
To build the standalone executable yourself, install dependencies and PyInstaller, then run `powershell -File packaging_vs\build.ps1`.

## License

**Distributed under CC BY-NC-SA 4.0 License. Free for personal/research use. Commercial utilization or proprietary redistribution is strictly prohibited.**
