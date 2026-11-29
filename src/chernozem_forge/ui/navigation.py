from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QFrame, QPushButton, QVBoxLayout

from chernozem_forge.services.i18n import t


class Sidebar(QFrame):
    page_selected = Signal(str)

    ITEMS = [
        ("texture_naming", "Texture Naming"),
        ("map_conversion", "Map Conversion"),
        ("assets", "Assets"),
        ("settings", "Settings"),
        ("about", "About"),
    ]

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("Sidebar")
        self.setFixedWidth(218)
        self.buttons: dict[str, QPushButton] = {}
        layout = QVBoxLayout(self)
        layout.setContentsMargins(13, 24, 13, 18)
        layout.setSpacing(5)

        for key, name in self.ITEMS:
            button = QPushButton(t(name))
            button.setObjectName("AboutNavButton" if key == "about" else "NavButton")
            button.setCheckable(True)
            button.setMinimumHeight(44)
            button.clicked.connect(lambda checked=False, k=key: self.page_selected.emit(k))
            self.buttons[key] = button
            layout.addWidget(button)

        layout.addStretch(1)


    def set_language(self, language: str | None = None) -> None:
        for key, name in self.ITEMS:
            self.buttons[key].setText(t(name, language))

    def set_active(self, key: str) -> None:
        for name, button in self.buttons.items():
            button.setChecked(name == key)
