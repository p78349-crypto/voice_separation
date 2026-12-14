from __future__ import annotations

import hashlib
from dataclasses import dataclass
from pathlib import Path


def ensure_dir(path: Path) -> Path:
    path.mkdir(parents=True, exist_ok=True)
    return path


def shorten_filename(name: str, max_length: int = 50) -> str:
    """파일명이 너무 길면 줄이기 (Windows 경로 길이 제한 대응)"""
    if len(name) <= max_length:
        return name

    # 앞부분만 사용하고 해시 추가로 고유성 보장
    hash_suffix = hashlib.md5(name.encode()).hexdigest()[:8]
    shortened = name[:max_length - 9]  # -9 for "_" + 8 char hash
    return f"{shortened}_{hash_suffix}"


@dataclass(frozen=True)
class VoiceSeparationLayout:
    video_path: Path
    out_dir: Path
    audio_wav: Path
    demucs_out: Path
    demucs_model: str

    @property
    def vocals_wav(self) -> Path:
        return self.out_dir / "vocals.wav"


def create_layout(
    video_path: Path,
    *,
    out_suffix: str = "_separate",
    demucs_model: str = "htdemucs",
) -> VoiceSeparationLayout:
    # 파일명이 너무 길면 줄이기 (Windows 경로 길이 제한: 260자)
    stem = shorten_filename(video_path.stem, max_length=50)

    out_dir = ensure_dir(video_path.parent / f"{stem}{out_suffix}")
    demucs_out = out_dir
    audio_wav = out_dir / f"{stem}_audio.wav"

    return VoiceSeparationLayout(
        video_path=video_path,
        out_dir=out_dir,
        audio_wav=audio_wav,
        demucs_out=demucs_out,
        demucs_model=demucs_model,
    )
