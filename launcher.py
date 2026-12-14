"""Console-free launcher for one Python GUI script or Windows executable."""
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import traceback

ROOT = Path(__file__).resolve().parent


def load_config(path):
    with path.open(encoding="utf-8-sig") as file:
        config = json.load(file)
    if not isinstance(config, dict):
        raise ValueError("config.json must contain an object.")
    mode = config.get("mode")
    if mode not in ("python", "program"):
        raise ValueError("mode must be 'python' or 'program'.")
    target = config.get("target")
    workdir = config.get("working_directory", ".")
    arguments = config.get("arguments", [])
    environment = config.get("environment", {})
    if not isinstance(target, str) or not target.strip():
        raise ValueError("target must be a non-empty path.")
    if not isinstance(workdir, str) or not workdir.strip():
        raise ValueError("working_directory must be a non-empty path.")
    if not isinstance(arguments, list) or not all(
        isinstance(argument, str) for argument in arguments
    ):
        raise ValueError("arguments must be a list of strings.")
    if not isinstance(environment, dict) or not all(
        isinstance(key, str) and isinstance(value, str)
        for key, value in environment.items()
    ):
        raise ValueError("environment must contain string keys and values.")
    target_path = (ROOT / target).resolve()
    directory = (ROOT / workdir).resolve()
    if not target_path.is_file():
        raise FileNotFoundError(f"Target not found: {target_path}")
    if not directory.is_dir():
        raise NotADirectoryError(f"Working directory not found: {directory}")
    required_suffix = ".py" if mode == "python" else ".exe"
    if target_path.suffix.lower() != required_suffix:
        raise ValueError(f"{mode} mode requires a {required_suffix} target.")
    return mode, target_path, directory, arguments, environment


def run(config_path, log):
    mode, target, directory, arguments, environment = load_config(config_path)
    os.environ.update(environment)
    os.chdir(directory)
    if mode == "python":
        sys.argv = [str(target), *arguments]
        sys.path.insert(0, str(target.parent))
        runpy.run_path(str(target), run_name="__main__")
    else:
        result = subprocess.run(
            [str(target), *arguments],
            stdin=subprocess.DEVNULL,
            stdout=log,
            stderr=subprocess.STDOUT,
            creationflags=subprocess.CREATE_NO_WINDOW,
            check=False,
        )
        if result.returncode:
            raise RuntimeError(f"Program exited with code {result.returncode}.")


def main(log_path):
    with Path(log_path).open("w", encoding="utf-8", buffering=1) as log:
        stdout, stderr = sys.stdout, sys.stderr
        sys.stdout = sys.stderr = log
        try:
            run(ROOT / "config.json", log)
        except SystemExit as exc:
            if exc.code is None or exc.code == 0:
                return 0
            traceback.print_exc()
            return 1
        except Exception:
            traceback.print_exc()
            return 1
        finally:
            sys.stdout, sys.stderr = stdout, stderr
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Expected the log path.")
    raise SystemExit(main(sys.argv[1]))
