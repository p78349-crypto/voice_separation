from __future__ import annotations

from pathlib import Path

try:
    from .common import find_ffmpeg, run_cmd
    from .layout import VoiceSeparationLayout
except ImportError:
    from common import find_ffmpeg, run_cmd
    from layout import VoiceSeparationLayout


_AUDIO_EXTS = {".mp3", ".wav", ".flac", ".m4a", ".ogg", ".aac"}


def extract_audio(
    layout: VoiceSeparationLayout,
    sample_rate: int = 44100,
    channels: int = 2
) -> Path:
    """
    비디오/음성 → WAV 변환
    입력이 이미 WAV이면 그대로 재사용.
    다른 음성 포맷이면 ffmpeg로 WAV 변환만 수행 (영상 스트림 무시).
    """
    if layout.audio_wav.exists():
        print(f"[audio] reuse: {layout.audio_wav}")
        return layout.audio_wav

    # 입력이 WAV면 그대로 링크
    src = layout.video_path
    if src.suffix.lower() == ".wav":
        import shutil
        shutil.copy2(src, layout.audio_wav)
        print(f"[audio] copied wav: {layout.audio_wav}")
        return layout.audio_wav

    ffmpeg = find_ffmpeg()
    if not ffmpeg:
        raise RuntimeError(
            "ffmpeg not found. Set FFMPEG or add ffmpeg to PATH."
        )

    cmd = [
        ffmpeg,
        "-hide_banner",
        "-y",
        "-i",
        str(layout.video_path),
        "-vn",
        "-ac",
        str(channels),
        "-ar",
        str(sample_rate),
        str(layout.audio_wav),
    ]
    res = run_cmd(cmd)
    if res.returncode != 0:
        raise RuntimeError("ffmpeg failed:\n" + res.stderr)

    print(f"[audio] extracted: {layout.audio_wav} ({sample_rate}Hz, {channels}ch)")
    return layout.audio_wav
