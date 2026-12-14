from __future__ import annotations

from i18n_data import UI_LANG_PACKS

SUPPORTED_LANGUAGES: list[tuple[str, str]] = [
    ("ko", "한국어"),
    ("en", "English"),
    ("ja", "日本語"),
    ("zh-CN", "简体中文"),
    ("zh-TW", "繁體中文"),
    ("es", "Español"),
    ("fr", "Français"),
    ("de", "Deutsch"),
    ("ru", "Русский"),
    ("ar", "العربية"),
    ("hi", "हिन्दी"),
    ("pt", "Português"),
    ("id", "Bahasa Indonesia"),
    ("vi", "Tiếng Việt"),
    ("it", "Italiano"),
]

_current_lang = "ko"


def set_ui_language(code: str) -> None:
    global _current_lang
    valid = {c for c, _ in SUPPORTED_LANGUAGES}
    _current_lang = code if code in valid else "ko"


def get_ui_language() -> str:
    return _current_lang


def get_ui_language_name(code: str | None = None) -> str:
    target = code or _current_lang
    for c, name in SUPPORTED_LANGUAGES:
        if c == target:
            return name
    return "한국어"


def get_theme_display_name(theme_key: str) -> str:
    mapping = {
        "다크": "theme_dark",
        "노드 오로라": "theme_nord",
        "웜 차콜": "theme_charcoal",
        "세피아": "theme_sepia",
        "라이트": "theme_light",
    }
    key = mapping.get(theme_key)
    return t(key) if key else theme_key


def t(key: str, *args) -> str:
    pack = UI_LANG_PACKS.get(_current_lang, {})
    text = pack.get(key) or UI_LANG_PACKS["en"].get(key) or UI_LANG_PACKS["ko"].get(key) or key
    if args:
        try:
            return text.format(*args)
        except Exception:
            return text
    return text
