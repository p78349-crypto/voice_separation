"""
오디오 포맷 변환 모듈
"""
from __future__ import annotations

from pathlib import Path

from .common import find_ffmpeg, run_cmd


def convert_audio(
    input_path: Path,
    output_path: Path,
    *,
    format: str = "wav",
    sample_rate: int = 44100,
    channels: int = 2,
    bitrate: str = "320k",
) -> Path:
    """
    오디오 파일 포맷 변환

    Args:
        input_path: 입력 파일
        output_path: 출력 파일
        format: 출력 포맷 (wav, mp3, flac)
        sample_rate: 샘플레이트 (16000, 44100, 48000)
        channels: 채널 수 (1=모노, 2=스테레오)
        bitrate: MP3 비트레이트 (128k, 192k, 320k)
    """
    ffmpeg = find_ffmpeg()
    if not ffmpeg:
        raise RuntimeError("ffmpeg not found")

    cmd = [
        ffmpeg,
        "-hide_banner",
        "-y",
        "-i", str(input_path),
        "-ar", str(sample_rate),
        "-ac", str(channels),
    ]

    # 포맷별 옵션
    if format == "mp3":
        cmd.extend(["-codec:a", "libmp3lame", "-b:a", bitrate])
    elif format == "flac":
        cmd.extend(["-codec:a", "flac", "-compression_level", "8"])
    else:  # wav
        cmd.extend(["-codec:a", "pcm_s16le"])

    cmd.append(str(output_path))

    res = run_cmd(cmd)
    if res.returncode != 0:
        raise RuntimeError(f"Audio conversion failed:\n{res.stderr}")

    print(f"[convert] {output_path.name} ({sample_rate}Hz, {channels}ch, {format.upper()})")
    return output_path
