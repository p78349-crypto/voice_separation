# voice-separation-gui v0.3

FFmpeg와 Demucs(`htdemucs_6s`)를 사용해 로컬 PC에서 영상의 오디오를 분리하고, 보컬·반주(2트랙) 또는 보컬·악기별(6트랙) WAV로 추출하는 경량 Python GUI 도구입니다.

## 주요 기능

- **올인원 영상 분리**: 원본 파일은 그대로 보존하고, 무음 영상 + 오디오 WAV + 보컬/악기 WAV를 한 번에 생성합니다.
- **영상 분리 (무음 영상 + 오디오 WAV)**: 재인코딩 없이(`-c:v copy`) 빠르게 무음 영상과 44.1 kHz 스테레오 WAV를 추출합니다.
- **음성·음악 분리 (2트랙 / 6트랙)**:
  - **보컬 + 반주 WAV 2개** 분리
  - **보컬 · 드럼 · 베이스 · 기타 · 피아노 · 기타음 WAV 6개** 분리
- **NVIDIA CUDA 선택 지원**: CUDA 사용 가능 여부를 자동 감지하며, CPU 환경에서도 기본 동작합니다.
- **안전 중지 & 진행률 표시**: 실시간 분리 진행률(`%`) 표시, 작업 중지 및 실행 중 창 닫기 보호를 지원합니다.
- **15개국어 & 5종 테마**: 상단 메뉴에서 15개 언어와 5종 테마(다크 · 노드 오로라 · 웜 차콜 · 세피아 · 라이트)를 즉시 전환하며 `settings.json`에 자동 저장됩니다.

## Windows 단독 실행

[Releases](https://github.com/p78349-crypto/voice_separation/releases)에서 `VoiceSeparation.exe`를 내려받아 바로 실행하세요. Python이나 PyTorch/Demucs 설치가 필요 없습니다.
- 영상/오디오 처리에는 `ffmpeg` / `ffprobe`가 필요합니다 (`PATH` 또는 실행 파일 옆 `ffmpeg\bin\`).
- Demucs 모델(`htdemucs_6s`)은 최초 분리 시 자동 다운로드되며, 설정(`settings.json`)은 실행 파일 옆에 저장됩니다.

## 준비 사항 (소스 코드 실행)

- Python 3.10 이상 (Tkinter 포함)
- `ffmpeg` 및 `ffprobe` (시스템 `PATH` 또는 앱 폴더 내 `ffmpeg/bin/` 위치)
- `pip install -r requirements.txt`

## 실행 방법

```bash
pip install -r requirements.txt
python gui.py
```

Windows에서는 `실행.vbs` 또는 `음성분리GUI.bat`으로 콘솔 창 없이 바로 실행할 수 있습니다.
단독 EXE를 직접 빌드하려면 `pip install -r requirements.txt` 및 PyInstaller 설치 후 `powershell -File packaging_vs\build.ps1`을 실행하세요.

## 라이선스

CC BY-NC-SA 4.0 라이선스에 따라 배포됩니다. 개인 및 연구용으로는 무료이며, 상업적 활용 및 독점적 재배포는 금지됩니다.
