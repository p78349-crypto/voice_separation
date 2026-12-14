from __future__ import annotations

import os
from pathlib import Path
import tempfile
from collections.abc import Callable

from .demucs_wrapper import _patch_demucs_save


_STEM_LABELS = {
    "vocals": "음성",
    "drums": "드럼",
    "bass": "베이스",
    "guitar": "기타",
    "piano": "피아노",
    "other": "기타음",
}


def separate_demucs_stems(
    audio_wav: Path,
    output_dir: Path,
    output_stem: str,
    *,
    device: str = "cpu",
    model: str = "htdemucs_6s",
    progress_callback: Callable[[int], None] | None = None,
    two_stems: bool = False,
    cancel_check: Callable[[], None] | None = None,
) -> dict[str, Path]:
    if cancel_check is not None:
        cancel_check()
    if not audio_wav.is_file():
        raise FileNotFoundError(f"오디오 파일을 찾을 수 없습니다: {audio_wav}")

    output_dir.mkdir(parents=True, exist_ok=True)
    _patch_demucs_save()

    from demucs.api import LoadAudioError, LoadModelError, Separator, save_audio
    from demucs.pretrained import ModelLoadingError

    last_percent = -1

    def report_progress(info: dict) -> None:
        nonlocal last_percent
        if cancel_check is not None:
            cancel_check()
        if progress_callback is None or info["state"] != "end":
            return
        length = info["audio_length"]
        if length <= 0:
            return
        # The completed chunk's start is a conservative processed position;
        # Demucs pads the input by a random amount for its default shift.
        percent = min(90, max(0, int(info["segment_offset"] / length * 10) * 10))
        if percent > last_percent:
            last_percent = percent
            progress_callback(percent)

    with tempfile.TemporaryDirectory(prefix=".demucs-", dir=str(output_dir)) as temp_dir:
        try:
            separator = Separator(model=model, device=device, callback=report_progress)
            if cancel_check is not None:
                cancel_check()
            _, sources = separator.separate_audio_file(audio_wav)
        except (LoadAudioError, LoadModelError, ModelLoadingError) as exc:
            raise RuntimeError(f"Demucs 처리 실패: {exc}") from exc
        missing = [source for source in _STEM_LABELS if source not in sources]
        if missing:
            raise RuntimeError("Demucs 분리 결과가 없습니다: " + ", ".join(missing))
        if cancel_check is not None:
            cancel_check()
        if progress_callback is not None:
            progress_callback(100)

        labels = _STEM_LABELS
        if two_stems:
            import torch

            accompaniment = torch.zeros_like(sources["vocals"])
            for source in _STEM_LABELS:
                if source != "vocals":
                    accompaniment += sources[source]
            sources = {"vocals": sources["vocals"], "accompaniment": accompaniment}
            labels = {"vocals": "보컬", "accompaniment": "반주"}

        model_output = Path(temp_dir)
        for source in labels:
            if cancel_check is not None:
                cancel_check()
            save_audio(
                sources[source], str(model_output / f"{source}.wav"),
                samplerate=separator.samplerate, bitrate=320, preset=2,
                clip="rescale", as_float=False, bits_per_sample=16,
            )

        results: dict[str, Path] = {}
        for source, label in labels.items():
            if cancel_check is not None:
                cancel_check()
            destination = output_dir / f"{output_stem}_{label}.wav"
            os.replace(model_output / f"{source}.wav", destination)
            results[source] = destination
        return results
