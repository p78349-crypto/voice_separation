from __future__ import annotations

import os
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path


def project_root() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parents[1]


def find_ffmpeg(search_root: Path | None = None) -> str | None:
    env = os.environ.get("FFMPEG")
    if env and Path(env).is_file():
        return env

    roots = [search_root] if search_root else [project_root(), project_root().parent]
    if getattr(sys, "frozen", False):
        meipass = getattr(sys, "_MEIPASS", None)
        if meipass:
            roots.append(Path(meipass))
    rel_paths = [
        Path("ffmpeg/ffmpeg-8.1-full_build/bin/ffmpeg.exe"),
        Path("ffmpeg/ffmpeg-8.1-full_build/bin/ffmpeg"),
        Path("ffmpeg/bin/ffmpeg.exe"),
        Path("ffmpeg/bin/ffmpeg"),
        Path("tools/ffmpeg/bin/ffmpeg.exe"),
        Path("tools/ffmpeg/bin/ffmpeg"),
    ]
    for root in roots:
        if root is None:
            continue
        for rel in rel_paths:
            candidate = root / rel
            if candidate.is_file():
                return str(candidate)

    return shutil.which("ffmpeg")


@dataclass(frozen=True)
class RunResult:
    returncode: int
    stdout: str
    stderr: str


def run_cmd(
    cmd: list[str],
    *,
    env: dict[str, str] | None = None,
    timeout_s: int | None = None,
    creationflags: int | None = None,
) -> RunResult:
    if creationflags is None:
        creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    proc = subprocess.run(
        cmd,
        capture_output=True,
        env=env,
        timeout=timeout_s,
        creationflags=creationflags,
    )
    stdout = proc.stdout.decode("utf-8", errors="replace")
    stderr = proc.stderr.decode("utf-8", errors="replace")
    return RunResult(proc.returncode, stdout, stderr)


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", errors="replace")


def format_cmd(cmd: list[str] | tuple[str, ...]) -> str:
    return " ".join(str(x) for x in cmd)
