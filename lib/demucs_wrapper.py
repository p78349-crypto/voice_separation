from __future__ import annotations

import sys
import os
from pathlib import Path

try:
    from .common import project_root
    from .layout import VoiceSeparationLayout
except ImportError:
    from common import project_root
    from layout import VoiceSeparationLayout


def _patch_demucs_save() -> None:
    """demucs의 save_audio를 soundfile 사용으로 패치"""
    try:
        import demucs.audio
        import soundfile as sf
        import numpy as np

        original_save = demucs.audio.save_audio

        def patched_save_audio(
            wav,
            path: str,
            samplerate: int = 44100,
            **kwargs
        ):
            """soundfile로 WAV 저장 (torchaudio 우회)"""
            try:
                import torch
                if isinstance(wav, torch.Tensor):
                    data = wav.detach().cpu().numpy()
                else:
                    data = np.asarray(wav)
            except Exception:
                data = np.asarray(wav)

            if data.ndim == 1:
                data = data[None, :]

            # (channels, samples) -> (samples, channels)
            data = data.T

            # soundfile로 저장
            sf.write(path, data, samplerate, subtype='PCM_16')

        demucs.audio.save_audio = patched_save_audio
    except ImportError:
        pass  # demucs나 soundfile이 없으면 무시


def separate_demucs(
    layout: VoiceSeparationLayout,
    device: str = "cpu",
) -> Path:
    # demucs.audio.save_audio를 패치 (torchaudio 우회)
    _patch_demucs_save()

    # FFmpeg 경로를 PATH에 추가 (프로젝트 루트: voice separation/ 의 상위)
    root = project_root().parent
    ffmpeg_bin_dir = root / "ffmpeg" / "ffmpeg-8.1-full_build" / "bin"

    if ffmpeg_bin_dir.exists():
        os.environ["PATH"] = str(ffmpeg_bin_dir) + os.pathsep + os.environ.get("PATH", "")

    # demucs를 직접 import하여 실행 (subprocess 우회)
    import demucs.separate

    # 원래 sys.argv 백업
    original_argv = sys.argv.copy()

    try:
        sys.argv = [
            "demucs",
            "--out", str(layout.demucs_out),
            "-d", device,
            str(layout.audio_wav),
        ]
        demucs.separate.main()

        nested_vocals = (
            layout.demucs_out
            / layout.demucs_model
            / layout.audio_wav.stem
            / "vocals.wav"
        )
        if nested_vocals.exists():
            import shutil
            shutil.move(str(nested_vocals), str(layout.vocals_wav))

        nested_no_vocals = (
            layout.demucs_out
            / layout.demucs_model
            / layout.audio_wav.stem
            / "no_vocals.wav"
        )
        if nested_no_vocals.exists():
            import shutil
            shutil.move(str(nested_no_vocals), str(layout.out_dir / "no_vocals.wav"))

    except SystemExit as e:
        if e.code != 0:
            raise RuntimeError(f"demucs failed with exit code: {e.code}")
    finally:
        sys.argv = original_argv

    vocals_path = layout.vocals_wav
    if not vocals_path.exists():
        raise RuntimeError(f"vocals not found: {vocals_path}")

    print(f"[demucs] vocals: {vocals_path}")
    return vocals_path
