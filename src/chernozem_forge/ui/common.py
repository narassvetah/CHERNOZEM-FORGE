from __future__ import annotations

from PySide6.QtWidgets import QFrame, QLabel, QPushButton, QVBoxLayout, QWidget

from chernozem_forge.services.i18n import t


def eyebrow(text: str) -> QLabel:
    label = QLabel(t(text).upper())
    label.setObjectName("Eyebrow")
    return label


def title(text: str) -> QLabel:
    label = QLabel(t(text))
    label.setObjectName("PageTitle")
    return label


def subtle(text: str, wrap: bool = True) -> QLabel:
    label = QLabel(t(text))
    label.setObjectName("Subtle")
    label.setWordWrap(wrap)
    return label


def card(
    parent: QWidget | None = None,
    name: str = "ContentCard",
) -> tuple[QFrame, QVBoxLayout]:
    frame = QFrame(parent)
    frame.setObjectName(name)
    layout = QVBoxLayout(frame)
    layout.setContentsMargins(18, 16, 18, 16)
    layout.setSpacing(11)
    return frame, layout


def action_button(
    text: str,
    primary: bool = False,
    quiet: bool = False,
    parent: QWidget | None = None,
) -> QPushButton:
    button = QPushButton(t(text), parent)
    if primary:
        button.setObjectName("PrimaryButton")
    elif quiet:
        button.setObjectName("QuietButton")
    return button
