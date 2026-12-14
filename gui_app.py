from __future__ import annotations

import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import threading
import traceback
from tkinter import (
    BOTH,
    DISABLED,
    END,
    Menu,
    NORMAL,
    BooleanVar,
    StringVar,
    Tk,
    filedialog,
    messagebox,
)
from tkinter import ttk
from tkinter.scrolledtext import ScrolledText

from i18n import (
    SUPPORTED_LANGUAGES,
    get_theme_display_name,
    get_ui_language,
    get_ui_language_name,
    set_ui_language,
    t,
)
from lib.audio import extract_audio
from lib.common import find_ffmpeg, project_root, run_cmd
from lib.layout import VoiceSeparationLayout, create_layout, shorten_filename
from lib.stems import separate_demucs_stems
from theme import THEMES, RoundedButton, apply_ttk_theme


VIDEO_EXTENSIONS = {".mp4", ".avi", ".mkv", ".mov", ".webm"}
AUDIO_EXTENSIONS = {".mp3", ".wav", ".flac", ".m4a", ".ogg", ".aac", ".opus", ".webm"}
STEM_MODEL = "htdemucs_6s"
SETTINGS_FILE = project_root() / "settings.json"


def _has_cuda() -> bool:
    try:
        import torch
        return bool(torch.cuda.is_available())
    except Exception:
        return False


class ProcessingCancelled(Exception):
    pass


class App:
    def __init__(self, root: Tk):
        self.root = root
        self.current_theme = "다크"
        self.cuda_available = _has_cuda()
        self._load_settings()

        self.root.title(t("app_title"))
        self.root.geometry("840x720")
        self.root.minsize(740, 640)
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

        header = ttk.Frame(root, padding=(20, 14, 20, 10))
        header.pack(fill="x")
        title_col = ttk.Frame(header)
        title_col.pack(side="left", fill="x", expand=True)
        self.title_label = ttk.Label(title_col, text=t("app_title"), style="Title.TLabel")
        self.title_label.pack(anchor="w")
        self.subtitle_label = ttk.Label(title_col, text=t("app_subtitle"), style="Sub.TLabel")
        self.subtitle_label.pack(anchor="w", pady=(3, 0))

        top_controls = ttk.Frame(header)
        top_controls.pack(side="right", anchor="ne")

        self.theme_menu = Menu(root, tearoff=0)
        self.theme_menu_btn = RoundedButton(
            top_controls, text=f"{t('theme_btn')} ▾", width=116, height=30, menu=self.theme_menu
        )
        self.theme_menu_btn.pack(side="right")

        self.lang_menu = Menu(root, tearoff=0)
        for code, name in SUPPORTED_LANGUAGES:
            self.lang_menu.add_command(
                label=name, command=lambda c=code: self._select_language(c)
            )
        self.lang_menu_btn = RoundedButton(
            top_controls, text=f"{get_ui_language_name()} ▾", width=124, height=30, menu=self.lang_menu
        )
        self.lang_menu_btn.pack(side="right", padx=(0, 8))

        content = ttk.Frame(root, padding=(20, 0, 20, 14))
        content.pack(fill=BOTH, expand=True)

        self.task_box = ttk.LabelFrame(
            content, text=t("sec_video"), style="Section.TLabelframe", padding=10
        )
        self.task_box.pack(fill="x", pady=(0, 8))
        self.select_button = RoundedButton(
            self.task_box, text=t("btn_pick_video"), width=136, height=30,
            command=lambda: self.select_file("video")
        )
        self.select_button.pack(anchor="w", pady=(0, 6))
        self.mode = StringVar(value="all")
        self.all_radio = ttk.Radiobutton(
            self.task_box, text=t("rad_all"), value="all",
            variable=self.mode, style="Task.TRadiobutton", command=self._mode_changed,
        )
        self.all_radio.pack(anchor="w", pady=(0, 2))
        self.desc_all_label = ttk.Label(self.task_box, text=t("desc_all"), style="CardMuted.TLabel")
        self.desc_all_label.pack(anchor="w", padx=(24, 0), pady=(0, 6))
        self.video_radio = ttk.Radiobutton(
            self.task_box, text=t("rad_video"), value="video",
            variable=self.mode, style="Task.TRadiobutton", command=self._mode_changed,
        )
        self.video_radio.pack(anchor="w", pady=(0, 2))
        self.desc_video_label = ttk.Label(self.task_box, text=t("desc_video"), style="CardMuted.TLabel")
        self.desc_video_label.pack(anchor="w", padx=(24, 0), pady=(0, 6))
        self.video_start_button = RoundedButton(
            self.task_box, text=t("btn_start_video"), width=144, height=32,
            accent=True, state=DISABLED, command=lambda: self.start("video"),
        )
        self.video_start_button.pack(anchor="w")

        self.audio_box = ttk.LabelFrame(
            content, text=t("sec_audio"), style="Section.TLabelframe", padding=10
        )
        self.audio_box.pack(fill="x", pady=(0, 8))
        self.select_audio_button = RoundedButton(
            self.audio_box, text=t("btn_pick_audio"), width=136, height=30,
            command=lambda: self.select_file("audio")
        )
        self.select_audio_button.pack(anchor="w", pady=(0, 6))
        self.audio_radio = ttk.Radiobutton(
            self.audio_box, text=t("rad_stems"), value="stems",
            variable=self.mode, style="Task.TRadiobutton", command=self._mode_changed,
        )
        self.audio_radio.pack(anchor="w", pady=(0, 2))
        self.desc_stems_label = ttk.Label(self.audio_box, text=t("desc_stems"), style="CardMuted.TLabel")
        self.desc_stems_label.pack(anchor="w", padx=(24, 0), pady=(0, 6))
        self.vocals_radio = ttk.Radiobutton(
            self.audio_box, text=t("rad_vocals"), value="vocals",
            variable=self.mode, style="Task.TRadiobutton", command=self._mode_changed,
        )
        self.vocals_radio.pack(anchor="w", pady=(0, 6))
        self.audio_start_button = RoundedButton(
            self.audio_box, text=t("btn_start_audio"), width=144, height=32,
            accent=True, state=DISABLED, command=lambda: self.start("audio"),
        )
        self.audio_start_button.pack(anchor="w")

        self.file_label = ttk.Label(content, text=t("no_file"), wraplength=760)
        self.file_label.pack(fill="x", pady=(0, 6))

        self.settings_box = ttk.LabelFrame(
            content, text=t("sec_settings"), style="Section.TLabelframe", padding=10
        )
        self.settings_box.pack(fill="x", pady=(0, 8))
        self.desc_wav_label = ttk.Label(self.settings_box, text=t("desc_wav"), style="Card.TLabel")
        self.desc_wav_label.pack(anchor="w")
        self.desc_naming_label = ttk.Label(self.settings_box, text=t("desc_naming"), style="CardMuted.TLabel")
        self.desc_naming_label.pack(anchor="w", pady=(2, 6))
        self.use_gpu = BooleanVar(value=False)
        self.gpu_check = ttk.Checkbutton(
            self.settings_box,
            text=t("chk_cuda") if self.cuda_available else t("chk_cuda_na"),
            variable=self.use_gpu,
        )
        self.gpu_check.pack(anchor="w")

        action_row = ttk.Frame(content)
        action_row.pack(fill="x", pady=(0, 8))
        self.stop_button = RoundedButton(
            action_row, text=t("btn_stop"), width=104, height=30,
            command=self.stop, state=DISABLED,
        )
        self.stop_button.pack(side="left", padx=(0, 8))
        self.open_folder_button = RoundedButton(
            action_row, text=t("btn_open_dir"), width=140, height=30,
            command=self.open_output_folder, state=DISABLED,
        )
        self.open_folder_button.pack(side="left")
        self.progress = ttk.Progressbar(action_row, mode="indeterminate", length=240)
        self.progress.pack(side="left", fill="x", expand=True, padx=(12, 0))
        self.progress_label = ttk.Label(action_row, text=t("status_idle"))
        self.progress_label.pack(side="left", padx=(8, 0))

        self.log_box = ttk.LabelFrame(
            content, text=t("sec_log"), style="Section.TLabelframe", padding=8
        )
        self.log_box.pack(fill=BOTH, expand=True)
        self.log = ScrolledText(
            self.log_box,
            height=9,
            wrap="word",
            font=("Consolas", 9),
            state=DISABLED,
        )
        self.log.pack(fill=BOTH, expand=True)

        self.input_path: Path | None = None
        self.input_kind: str | None = None
        self.output_dir: Path | None = None
        self.running = False
        self.cancel_event = threading.Event()

        self._rebuild_theme_menu()
        self._apply_theme(self.current_theme)
        self._apply_language()

    def _load_settings(self) -> None:
        if not SETTINGS_FILE.is_file():
            return
        try:
            data = json.loads(SETTINGS_FILE.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                if data.get("language"):
                    set_ui_language(str(data["language"]))
                if data.get("theme") in THEMES:
                    self.current_theme = str(data["theme"])
        except Exception:
            pass

    def _save_settings(self) -> None:
        try:
            data = {"language": get_ui_language(), "theme": self.current_theme}
            SETTINGS_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        except Exception:
            pass

    def _rebuild_theme_menu(self) -> None:
        self.theme_menu.delete(0, END)
        for key in THEMES:
            label = get_theme_display_name(key)
            if key == self.current_theme:
                label = f"✓ {label}"
            self.theme_menu.add_command(
                label=label, command=lambda k=key: self._select_theme(k)
            )

    def _select_theme(self, name: str) -> None:
        if name in THEMES:
            self.current_theme = name
            self._apply_theme(name)
            self._rebuild_theme_menu()
            self._save_settings()

    def _apply_theme(self, name: str) -> None:
        colors = apply_ttk_theme(self.root, name)
        for btn in (self.lang_menu_btn, self.theme_menu_btn, self.stop_button, self.open_folder_button):
            btn.apply_theme(colors, colors["bg"])
        for btn in (
            self.select_button, self.video_start_button,
            self.select_audio_button, self.audio_start_button,
        ):
            btn.apply_theme(colors, colors["panel"])
        self.log.configure(
            bg=colors["input"],
            fg=colors["fg"],
            insertbackground=colors["fg"],
            selectbackground=colors["accent"],
            selectforeground=colors["accent_fg"],
            highlightthickness=1,
            highlightbackground=colors["border"],
            relief="flat",
        )

    def _select_language(self, code: str) -> None:
        set_ui_language(code)
        self._apply_language()
        self._rebuild_theme_menu()
        self._save_settings()

    def _apply_language(self) -> None:
        self.root.title(t("app_title"))
        self.title_label.config(text=t("app_title"))
        self.subtitle_label.config(text=t("app_subtitle"))
        self.lang_menu_btn.config(text=f"{get_ui_language_name()} ▾")
        self.theme_menu_btn.config(text=f"{t('theme_btn')} ▾")
        self.task_box.config(text=t("sec_video"))
        self.select_button.config(text=t("btn_pick_video"))
        self.all_radio.config(text=t("rad_all"))
        self.desc_all_label.config(text=t("desc_all"))
        self.video_radio.config(text=t("rad_video"))
        self.desc_video_label.config(text=t("desc_video"))
        self.video_start_button.config(text=t("btn_start_video"))
        self.audio_box.config(text=t("sec_audio"))
        self.select_audio_button.config(text=t("btn_pick_audio"))
        self.audio_radio.config(text=t("rad_stems"))
        self.desc_stems_label.config(text=t("desc_stems"))
        self.vocals_radio.config(text=t("rad_vocals"))
        self.audio_start_button.config(text=t("btn_start_audio"))
        if self.input_path is None:
            self.file_label.config(text=t("no_file"))
        self.settings_box.config(text=t("sec_settings"))
        self.desc_wav_label.config(text=t("desc_wav"))
        self.desc_naming_label.config(text=t("desc_naming"))
        self.gpu_check.config(text=t("chk_cuda") if self.cuda_available else t("chk_cuda_na"))
        self.stop_button.config(text=t("btn_stop"))
        self.open_folder_button.config(text=t("btn_open_dir"))
        if not self.running:
            self.progress_label.config(text=t("status_idle"))
        self.log_box.config(text=t("sec_log"))

    def _on_close(self) -> None:
        if self.running:
            if not messagebox.askyesno(
                t("warn_running_title"), t("warn_running_exit"), parent=self.root
            ):
                return
            self.cancel_event.set()
        self._save_settings()
        self.root.destroy()

    def _mode_changed(self) -> None:
        if self.input_path and not self._is_valid_for_mode(self.input_path):
            self.input_path = None
            self.input_kind = None
            self.file_label.config(text=t("no_file"))
            self._update_start_buttons()
            self._reset_progress()
            self.output_dir = None
            self.open_folder_button.config(state=DISABLED)
            self._add_log(t("log_reselect"))

    def _is_valid_for_mode(self, path: Path) -> bool:
        mode = self.mode.get()
        if self.input_kind == "video":
            return mode in ("all", "video") and path.suffix.lower() in VIDEO_EXTENSIONS
        if self.input_kind == "audio":
            return mode in ("stems", "vocals") and path.suffix.lower() in AUDIO_EXTENSIONS
        return False

    def select_file(self, kind: str) -> None:
        if kind == "video":
            filetypes = [
                (t("ft_video"), "*.mp4 *.avi *.mkv *.mov *.webm"),
                (t("ft_all"), "*.*"),
            ]
            title = t("dlg_video")
            extensions = VIDEO_EXTENSIONS
        else:
            filetypes = [
                (t("ft_audio"), "*.mp3 *.wav *.flac *.m4a *.ogg *.aac *.opus *.webm"),
                (t("ft_all"), "*.*"),
            ]
            title = t("dlg_audio")
            extensions = AUDIO_EXTENSIONS

        selected = filedialog.askopenfilename(title=title, filetypes=filetypes)
        if not selected:
            return

        if Path(selected).suffix.lower() not in extensions:
            messagebox.showwarning(t("warn_file_title"), t("warn_file_ext"), parent=self.root)
            return
        self.input_kind = kind
        if kind == "audio" and self.mode.get() not in ("stems", "vocals"):
            self.mode.set("stems")
        elif kind == "video" and self.mode.get() not in ("all", "video"):
            self.mode.set("all")
        self.input_path = Path(selected)
        self.file_label.config(text=str(self.input_path))
        self._update_start_buttons()
        self._reset_progress()
        self.output_dir = None
        self.open_folder_button.config(state=DISABLED)
        self._add_log(t("log_selected", self.input_path))

    def _add_log(self, message: str) -> None:
        self.root.after(0, self._append_log, message)

    def _append_log(self, message: str) -> None:
        self.log.config(state=NORMAL)
        self.log.insert(END, message + "\n")
        self.log.see(END)
        self.log.config(state=DISABLED)

    def open_output_folder(self) -> None:
        if self.output_dir is None or not self.output_dir.is_dir():
            self.open_folder_button.config(state=DISABLED)
            self._add_log(t("log_no_dir"))
            return

        try:
            subprocess.Popen(["explorer.exe", str(self.output_dir)])
        except OSError as exc:
            self._add_log(t("log_open_err", exc))
            return
        self._add_log(t("log_open_ok", self.output_dir))

    def _update_start_buttons(self) -> None:
        for kind, button in (("video", self.video_start_button), ("audio", self.audio_start_button)):
            enabled = not self.running and self.input_path is not None and self.input_kind == kind
            button.config(state=NORMAL if enabled else DISABLED)

    def start(self, kind: str) -> None:
        if self.running or self.input_path is None:
            return
        if self.input_kind != kind:
            self._add_log(t("log_need_kind"))
            return
        if not self.input_path.is_file():
            self._add_log(t("log_no_file", self.input_path))
            return
        if self.input_kind not in ("video", "audio") or not self._is_valid_for_mode(self.input_path):
            self._add_log(t("log_bad_mode"))
            return

        input_path = self.input_path
        mode = self.mode.get()
        use_gpu = self.use_gpu.get()
        input_kind = self.input_kind
        self.cancel_event.clear()
        self.running = True
        self._update_start_buttons()
        self.stop_button.config(state=NORMAL)
        self.select_button.config(state=DISABLED)
        self.select_audio_button.config(state=DISABLED)
        self.open_folder_button.config(state=DISABLED)
        self.video_radio.config(state=DISABLED)
        self.audio_radio.config(state=DISABLED)
        self.vocals_radio.config(state=DISABLED)
        self.gpu_check.config(state=DISABLED)
        self.all_radio.config(state=DISABLED)
        self._show_indeterminate(t("status_checking"))
        threading.Thread(
            target=self._process,
            args=(input_path, mode, use_gpu, input_kind),
            daemon=True,
        ).start()

    def stop(self) -> None:
        if not self.running or self.cancel_event.is_set():
            return
        self.cancel_event.set()
        self.stop_button.config(state=DISABLED)
        self.progress_label.config(text=t("status_stopping"))
        self._add_log(t("log_stop_req"))

    def _check_cancelled(self) -> None:
        if self.cancel_event.is_set():
            raise ProcessingCancelled()

    def _process(self, input_path: Path, mode: str, use_gpu: bool, input_kind: str) -> None:
        succeeded = False
        cancelled = False
        try:
            self._check_cancelled()
            has_audio = self._has_stream(input_path, "a:0")
            self._check_cancelled()
            if not has_audio:
                message = t("msg_no_audio_v") if input_kind == "video" else t("msg_no_audio_a")
                self._add_log("[Error] " + message)
                self.root.after(0, lambda: messagebox.showwarning(t("warn_no_audio_title"), message, parent=self.root))
                return
            if input_kind == "video":
                has_video = self._has_stream(input_path, "v:0")
                self._check_cancelled()
                if not has_video:
                    self._add_log(t("log_no_vtrack"))
                    return
            layout = create_layout(input_path)
            self.output_dir = layout.out_dir
            self._add_log(t("log_out_dir", layout.out_dir))
            self._check_cancelled()

            if mode == "video":
                self._split_video(input_path, layout)
            elif mode == "stems":
                self._split_audio(input_path, layout, use_gpu)
            elif mode == "vocals":
                self._split_audio(input_path, layout, use_gpu, two_stems=True)
            elif input_kind == "video":
                audio_wav = self._split_video(input_path, layout)
                self._split_audio(
                    audio_wav,
                    layout,
                    use_gpu,
                    output_stem=shorten_filename(input_path.stem, max_length=50),
                )
            else:
                self._split_audio(input_path, layout, use_gpu)

            self._check_cancelled()
            self._add_log(t("log_done"))
            succeeded = True
        except ProcessingCancelled:
            cancelled = True
            self._add_log(t("log_stopped"))
        except (OSError, RuntimeError, ValueError, TypeError, ImportError):
            self._add_log("[Error]\n" + traceback.format_exc())
        finally:
            self.root.after(0, self._finish, succeeded, cancelled)

    def _show_indeterminate(self, label: str) -> None:
        if self.cancel_event.is_set():
            return
        self.progress.stop()
        self.progress.config(mode="indeterminate")
        self.progress_label.config(text=label)
        self.progress.start(10)

    def _reset_progress(self) -> None:
        self.progress.stop()
        self.progress.config(mode="determinate", value=0)
        self.progress_label.config(text=t("status_idle"))

    def _show_audio_progress(self, percent: int) -> None:
        if self.cancel_event.is_set():
            return
        self.progress.stop()
        self.progress.config(mode="determinate", value=percent)
        label = t("status_a_done") if percent == 100 else t("status_a_pct", percent)
        self.progress_label.config(text=label)

    def _audio_progress(self, percent: int) -> None:
        self.root.after(0, self._show_audio_progress, percent)

    def _has_stream(self, input_path: Path, stream: str) -> bool:
        ffmpeg = find_ffmpeg()
        if not ffmpeg:
            raise RuntimeError(t("err_no_ffmpeg"))
        probe = Path(ffmpeg).with_name("ffprobe.exe" if Path(ffmpeg).suffix else "ffprobe")
        ffprobe = str(probe) if probe.is_file() else shutil.which("ffprobe")
        if not ffprobe:
            raise RuntimeError(t("err_no_ffprobe"))
        result = run_cmd([
            ffprobe, "-v", "error", "-select_streams", stream,
            "-show_entries", "stream=index", "-of", "csv=p=0", str(input_path),
        ])
        if result.returncode != 0:
            raise RuntimeError(result.stderr)
        return bool(result.stdout.strip())

    def _split_video(
        self, input_path: Path, layout: VoiceSeparationLayout
    ) -> Path:
        self._check_cancelled()
        ffmpeg = find_ffmpeg()
        if not ffmpeg:
            raise RuntimeError(t("err_no_ffmpeg"))

        stem = shorten_filename(input_path.stem, max_length=50)
        silent_video = layout.out_dir / f"{stem}_무음영상{input_path.suffix.lower()}"
        music_wav = layout.out_dir / f"{stem}_음악.wav"

        self._add_log(t("log_v_step1"))
        self.root.after(0, self._show_indeterminate, t("status_v_split"))
        result = run_cmd(
            [
                ffmpeg,
                "-hide_banner",
                "-y",
                "-i",
                str(input_path),
                "-map",
                "0:v:0",
                "-c:v",
                "copy",
                "-an",
                str(silent_video),
            ]
        )
        if result.returncode != 0:
            raise RuntimeError(result.stderr)
        self._check_cancelled()

        self._add_log(t("log_v_step2"))
        self.root.after(0, self._show_indeterminate, t("status_wav_conv"))
        result = run_cmd(
            [
                ffmpeg,
                "-hide_banner",
                "-y",
                "-i",
                str(input_path),
                "-map",
                "0:a:0",
                "-vn",
                "-ac",
                "2",
                "-ar",
                "44100",
                "-c:a",
                "pcm_s16le",
                str(music_wav),
            ]
        )
        if result.returncode != 0:
            raise RuntimeError(result.stderr)
        self._check_cancelled()

        self._add_log(t("log_saved", silent_video.name))
        self._add_log(t("log_saved", music_wav.name))
        return music_wav

    def _split_audio(
        self,
        input_path: Path,
        layout: VoiceSeparationLayout,
        use_gpu: bool,
        *,
        output_stem: str | None = None,
        two_stems: bool = False,
    ) -> None:
        self._check_cancelled()
        device = "cuda" if use_gpu else "cpu"
        self._add_log(t("log_a_step1", device))
        self.root.after(0, self._show_indeterminate, t("status_a_prep"))

        with tempfile.TemporaryDirectory(prefix="voice-separation-") as work_dir:
            work_path = Path(work_dir)
            audio_layout = VoiceSeparationLayout(
                video_path=input_path,
                out_dir=work_path,
                audio_wav=work_path / "input_audio.wav",
                demucs_out=work_path,
                demucs_model=STEM_MODEL,
            )
            extract_audio(audio_layout, sample_rate=44100, channels=2)
            self._check_cancelled()

            self._add_log(t("log_a_step2_2") if two_stems else t("log_a_step2_6"))
            self.root.after(0, self._show_indeterminate, t("status_m_prep"))
            results = separate_demucs_stems(
                audio_layout.audio_wav,
                layout.out_dir,
                output_stem or shorten_filename(input_path.stem, max_length=50),
                device=device,
                model=STEM_MODEL,
                progress_callback=self._audio_progress,
                two_stems=two_stems,
                cancel_check=self._check_cancelled,
            )

        for path in results.values():
            self._add_log(t("log_saved", path.name))

    def _finish(self, succeeded: bool, cancelled: bool = False) -> None:
        self.progress.stop()
        self.progress.config(mode="determinate", value=100 if succeeded else 0)
        self.progress_label.config(
            text=t("status_done") if succeeded else t("status_stopped") if cancelled else t("status_error")
        )
        self.running = False
        self.stop_button.config(state=DISABLED)
        self._update_start_buttons()
        self.select_button.config(state=NORMAL)
        self.select_audio_button.config(state=NORMAL)
        self.open_folder_button.config(
            state=NORMAL if self.output_dir and self.output_dir.is_dir() else DISABLED
        )
        self.all_radio.config(state=NORMAL)
        self.video_radio.config(state=NORMAL)
        self.audio_radio.config(state=NORMAL)
        self.vocals_radio.config(state=NORMAL)
        self.gpu_check.config(state=NORMAL)


def run_gui() -> None:
    root = Tk()
    App(root)
    root.mainloop()


if __name__ == "__main__":
    run_gui()
