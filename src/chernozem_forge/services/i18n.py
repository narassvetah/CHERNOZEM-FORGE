from __future__ import annotations

import json
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QAbstractButton,
    QComboBox,
    QDialog,
    QGroupBox,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QTabWidget,
    QTableWidget,
    QTextEdit,
    QWidget,
)

# Locale codes are stable settings values. Display names are native-language labels.
SUPPORTED_LANGUAGES: dict[str, str] = {
    'en': 'English',
    'sv': 'Svenska',
    'ja': '日本語',
    'es': 'Español',
    'ca': 'Català',
    'eu': 'Euskara',
    'gl': 'Galego',
    'cs': 'Čeština',
    'nl': 'Nederlands',
    'fy': 'Frysk',
    'tr': 'Türkçe',
    'it': 'Italiano',
    'da': 'Dansk',
    'de': 'Deutsch',
    'fr': 'Français',
    'fi': 'Suomi',
    'et': 'Eesti',
    'lv': 'Latviešu',
    'pl': 'Polski',
    'ru': 'Русский',
    'be': 'Беларуская',
    'uk': 'Українська',
    'sr': 'Српски (ћирилица)',
    'sr_Latn': 'Srpski (latinica)',
    'zh_CN': '简体中文（中国）',
    'zh_TW': '繁體中文（台灣）',
    'ko': '한국어',
    'kk': 'Қазақ тілі',
    'ur_PK': 'اردو（پاکستان）',
    'hi_IN': 'हिन्दी（भारत）',
    'pt_BR': 'Português（Brasil）',
    'en_CA': 'English（Canada）',
    'fr_CA': 'Français（Canada）',
}

# Region headings are deliberately separated from language items in the picker.
LANGUAGE_GROUPS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("LANGUAGE GROUP / INTERNATIONAL", ("en",)),
    ("LANGUAGE GROUP / EUROPE", ("de", "fr", "fi", "sv", "et", "lv", "it", "da", "nl", "fy")),
    ("LANGUAGE GROUP / IBERIAN", ("es", "ca", "eu", "gl")),
    ("LANGUAGE GROUP / SLAVIC", ("pl", "cs", "ru", "be", "uk", "sr", "sr_Latn")),
    ("LANGUAGE GROUP / EAST ASIA", ("ja", "zh_CN", "zh_TW", "ko")),
    ("LANGUAGE GROUP / SOUTH ASIA", ("ur_PK", "hi_IN")),
    ("LANGUAGE GROUP / WEST ASIA", ("tr",)),
    ("LANGUAGE GROUP / AMERICAS", ("pt_BR", "en_CA", "fr_CA")),
)

_CURRENT_LANGUAGE = "en"
_TRANSLATIONS: dict[str, dict[str, str]] = {}
_REVERSE: dict[str, dict[str, str]] = {}
_FALLBACK_KEYS: dict[str, set[str]] = {}


def _load_translations() -> None:
    """Load locale dictionaries and their explicitly recorded English fallbacks."""
    global _TRANSLATIONS, _REVERSE, _FALLBACK_KEYS
    base = Path(__file__).resolve().parents[1] / "resources" / "i18n"
    _TRANSLATIONS = {}
    _FALLBACK_KEYS = {}
    for language in SUPPORTED_LANGUAGES:
        path = base / f"{language}.json"
        try:
            data = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
            if not isinstance(data, dict):
                data = {}
        except (OSError, UnicodeDecodeError, json.JSONDecodeError):
            data = {}
        fallbacks = data.pop("__fallback_to_english__", [])
        _FALLBACK_KEYS[language] = {
            str(key) for key in fallbacks if isinstance(key, str)
        } if isinstance(fallbacks, list) else set()
        _TRANSLATIONS[language] = {
            str(key): str(value)
            for key, value in data.items()
            if isinstance(value, (str, int, float))
        }
    _REVERSE = {
        language: {translated: original for original, translated in values.items()}
        for language, values in _TRANSLATIONS.items()
    }


_load_translations()


def set_language(language: str) -> None:
    global _CURRENT_LANGUAGE
    _CURRENT_LANGUAGE = language if language in SUPPORTED_LANGUAGES else "en"


def current_language() -> str:
    return _CURRENT_LANGUAGE


def _canonical_key(text: str, target: str) -> str:
    """Resolve English keys, Russian UI text and already-translated widget text."""
    english = _TRANSLATIONS.get("en", {})
    russian = _TRANSLATIONS.get("ru", {})
    if text in english or text in russian:
        return text

    # Prefer the active locale, then Russian (the author's source UI), then others.
    for code in (target, "ru", "en", *SUPPORTED_LANGUAGES.keys()):
        original = _REVERSE.get(code, {}).get(text)
        if original:
            return original
    return text


def t(text: str, language: str | None = None) -> str:
    """Translate UI text, accepting English keys or text from another locale.

    When a locale has not received a reviewed translation for a key, use the
    canonical English string rather than leaving a Russian or stale-language
    value in the interface.
    """
    if not isinstance(text, str):
        return text
    target = language or _CURRENT_LANGUAGE
    if target not in SUPPORTED_LANGUAGES:
        target = "en"
    source = _canonical_key(text, target)
    translated = _TRANSLATIONS.get(target, {}).get(source)
    if translated is not None and source not in _FALLBACK_KEYS.get(target, set()):
        return translated
    english = _TRANSLATIONS.get("en", {}).get(source)
    return english if english is not None else text


def locale_coverage(language: str) -> tuple[int, int]:
    """Return reviewed native translation count and total canonical key count."""
    target = language if language in SUPPORTED_LANGUAGES else "en"
    total = len(_TRANSLATIONS.get("en", {}))
    translated = sum(
        1 for key in _TRANSLATIONS.get(target, {})
        if key not in _FALLBACK_KEYS.get(target, set())
    )
    return translated, total


def populate_language_combo(
    combo: QComboBox,
    selected_language: str | None = None,
    interface_language: str | None = None,
) -> None:
    """Populate a flat, scrollable list containing every supported locale."""
    selected = selected_language or combo.currentData() or _CURRENT_LANGUAGE
    previous_block_state = combo.blockSignals(True)
    combo.clear()
    combo.setProperty("forge_skip_item_translation", True)

    # Deliberately no region headers: every visible row is a selectable language.
    for code, native_name in SUPPORTED_LANGUAGES.items():
        combo.addItem(native_name, code)

    index = combo.findData(selected)
    if index < 0:
        index = combo.findData("en")
    combo.setCurrentIndex(max(0, index))
    combo.setMinimumContentsLength(17)
    combo.setMaxVisibleItems(min(12, combo.count()))

    # Keep the popup wider than the compact top-bar control and make overflow explicit.
    view = combo.view()
    view.setMinimumWidth(max(270, combo.minimumWidth(), combo.width()))
    view.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
    view.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
    view.setTextElideMode(Qt.TextElideMode.ElideNone)
    view.setUniformItemSizes(True)
    combo.blockSignals(previous_block_state)


def _translate_widget_text(widget: QWidget, language: str) -> None:
    """Translate every static Qt text surface while leaving user data untouched."""
    if isinstance(widget, QLabel):
        widget.setText(t(widget.text(), language))
    elif isinstance(widget, QAbstractButton):
        widget.setText(t(widget.text(), language))
    if isinstance(widget, QGroupBox):
        widget.setTitle(t(widget.title(), language))
    if isinstance(widget, (QDialog,)) and widget.windowTitle():
        widget.setWindowTitle(t(widget.windowTitle(), language))
    if isinstance(widget, QLineEdit):
        widget.setPlaceholderText(t(widget.placeholderText(), language))
    if isinstance(widget, (QPlainTextEdit, QTextEdit)):
        widget.setPlaceholderText(t(widget.placeholderText(), language))
    if isinstance(widget, QComboBox):
        if not widget.property("forge_skip_item_translation"):
            current = widget.currentIndex()
            for index in range(widget.count()):
                widget.setItemText(index, t(widget.itemText(index), language))
            widget.setCurrentIndex(current)
    if isinstance(widget, QTabWidget):
        for index in range(widget.count()):
            widget.setTabText(index, t(widget.tabText(index), language))
            tip = widget.tabToolTip(index)
            if tip:
                widget.setTabToolTip(index, t(tip, language))
    if widget.toolTip():
        widget.setToolTip(t(widget.toolTip(), language))
    if isinstance(widget, QTableWidget):
        for column in range(widget.columnCount()):
            item = widget.horizontalHeaderItem(column)
            if item:
                item.setText(t(item.text(), language))
        for row in range(widget.rowCount()):
            item = widget.verticalHeaderItem(row)
            if item:
                item.setText(t(item.text(), language))


def translate_widget_tree(root: QWidget, language: str) -> None:
    """Translate visible widget text in place while preserving user-defined values."""
    _translate_widget_text(root, language)
    for widget in root.findChildren(QWidget):
        _translate_widget_text(widget, language)


def language_label(language: str) -> str:
    return SUPPORTED_LANGUAGES.get(language, SUPPORTED_LANGUAGES["en"])


def font_family_for_language(language: str) -> str:
    """Choose a Windows font with suitable coverage for complex scripts."""
    if language == "ja":
        return "Yu Gothic UI"
    if language == "zh_CN":
        return "Microsoft YaHei UI"
    if language == "zh_TW":
        return "Microsoft JhengHei UI"
    if language == "ko":
        return "Malgun Gothic"
    if language == "ur_PK":
        return "Urdu Typesetting"
    if language == "hi_IN":
        return "Nirmala UI"
    if language == "kk":
        return "Segoe UI"
    return "Segoe UI"


def is_right_to_left(language: str) -> bool:
    return language == "ur_PK"
