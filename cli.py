from __future__ import annotations

import sys
import traceback
from pathlib import Path


def main(argv: list[str]) -> int:
    if len(argv) < 2:
        print(
            "Usage: python \"voice separation/cli.py\" <video_path>",
            file=sys.stderr,
        )
        return 2

    video_path = Path(argv[1])

    if not video_path.is_file():
        print(f"Input file not found: {video_path}", file=sys.stderr)
        return 2

    from lib.layout import create_layout

    layout = create_layout(video_path)
    print(f"[out] {layout.out_dir}")

    from lib.audio import extract_audio
    from lib.demucs_wrapper import separate_demucs
    from lib.common import write_text

    try:
        _ = extract_audio(layout, sample_rate=44100, channels=2)
        vocals_path = separate_demucs(layout)
    except Exception as exc:
        write_text(
            layout.out_dir / "error_log.txt",
            "=== ERROR ===\n" + traceback.format_exc(),
        )
        print(str(exc), file=sys.stderr)
        return 1

    print(f"[done] {vocals_path}")
    return 0


if __name__ == "__main__":
    this_dir = Path(__file__).resolve().parent
    sys.path.insert(0, str(this_dir))
    raise SystemExit(main(sys.argv))
