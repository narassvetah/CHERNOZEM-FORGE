from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt, QRectF
from PySide6.QtGui import QColor, QFont, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import (
    QAbstractItemView,
    QAbstractSpinBox,
    QComboBox,
    QSpinBox,
    QFrame,
    QProxyStyle,
    QStyle,
    QStyledItemDelegate,
)


class RoundedComboItemDelegate(QStyledItemDelegate):
    """Paint combo-box popup rows as inset, rounded graphite/olive surfaces."""

    def paint(self, painter, option, index):
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        row = QRectF(option.rect)
        enabled = bool(index.flags() & Qt.ItemFlag.ItemIsEnabled)
        selected = bool(option.state & QStyle.StateFlag.State_Selected)
        hovered = bool(option.state & QStyle.StateFlag.State_MouseOver)
        text = str(index.data(Qt.ItemDataRole.DisplayRole) or "")

        # Keep the popup surface continuous; draw selection/hover as a smaller pill.
        painter.fillRect(option.rect, QColor("#252E26"))
        pill = row.adjusted(5.0, 2.0, -5.0, -2.0)
        if enabled and selected:
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor("#46543F"))
            painter.drawRoundedRect(pill, 7.0, 7.0)
        elif enabled and hovered:
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor("#303B30"))
            painter.drawRoundedRect(pill, 7.0, 7.0)

        font = QFont(option.font)
        if not enabled:
            font.setBold(True)
            font.setPointSizeF(max(7.5, font.pointSizeF() - 0.4))
            color = QColor("#89937F")
        else:
            color = QColor("#FFFFFF" if selected else "#D6D3C7")
        painter.setFont(font)
        painter.setPen(color)

        alignment = Qt.AlignmentFlag.AlignVCenter
        alignment |= (
            Qt.AlignmentFlag.AlignRight
            if option.direction == Qt.LayoutDirection.RightToLeft
            else Qt.AlignmentFlag.AlignLeft
        )
        text_rect = pill.toRect().adjusted(10, 0, -10, 0)
        painter.drawText(text_rect, alignment, text)
        painter.restore()

    def sizeHint(self, option, index):
        size = super().sizeHint(option, index)
        size.setHeight(max(32, size.height() + 7))
        return size


class IndustrialCheckStyle(QProxyStyle):
    """Paint checkbox indicators in the CHERNOZEM graphite/olive style."""

    _CHECK_ELEMENTS = {
        QStyle.PrimitiveElement.PE_IndicatorCheckBox,
        QStyle.PrimitiveElement.PE_IndicatorItemViewItemCheck,
    }

    def drawPrimitive(self, element, option, painter, widget=None):
        if element not in self._CHECK_ELEMENTS:
            return super().drawPrimitive(element, option, painter, widget)

        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        rect = QRectF(option.rect).adjusted(2.0, 2.0, -2.0, -2.0)
        enabled = bool(option.state & QStyle.StateFlag.State_Enabled)
        checked = bool(option.state & QStyle.StateFlag.State_On)
        mixed = bool(option.state & QStyle.StateFlag.State_NoChange)

        outline = QColor("#879477" if enabled else "#4E594B")
        tick = QColor("#C2CCA8" if enabled else "#69745F")
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setPen(QPen(outline, 1.35))
        painter.drawRoundedRect(rect, 2.5, 2.5)

        if checked:
            path = QPainterPath()
            path.moveTo(rect.left() + rect.width() * 0.22, rect.top() + rect.height() * 0.53)
            path.lineTo(rect.left() + rect.width() * 0.43, rect.top() + rect.height() * 0.73)
            path.lineTo(rect.left() + rect.width() * 0.80, rect.top() + rect.height() * 0.29)
            painter.setPen(QPen(
                tick, max(1.7, rect.width() * 0.13), Qt.PenStyle.SolidLine,
                Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin,
            ))
            painter.drawPath(path)
        elif mixed:
            painter.setPen(QPen(tick, 1.8, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            y = rect.center().y()
            painter.drawLine(rect.left() + 3.5, y, rect.right() - 3.5, y)

        painter.restore()


def _apply_combo_chevron(combo: QComboBox) -> None:
    """Use a real PNG asset: QSS border-triangle arrows render as squares on some Windows builds."""
    arrow_path = (
        Path(__file__).resolve().parents[1]
        / "resources" / "branding" / "combo-chevron.png"
    )
    if not arrow_path.is_file():
        return

    # Setting the subcontrol image on the combo itself makes it take priority
    # over Fusion/native primitive drawing while preserving the global control theme.
    if combo.property("forge_chevron_applied"):
        return
    arrow_url = arrow_path.as_posix().replace('"', "%22")
    combo.setStyleSheet(
        combo.styleSheet()
        + f"\nQComboBox::down-arrow {{ image: url(\"{arrow_url}\"); width: 12px; height: 8px; }}"
    )
    combo.setProperty("forge_chevron_applied", True)



def _apply_spinbox_chevrons(spinbox: QSpinBox) -> None:
    """Give range controls inset spacing and bare, asset-backed up/down chevrons."""
    if spinbox.property("forge_spinbox_chevrons_applied"):
        return

    branding_dir = Path(__file__).resolve().parents[1] / "resources" / "branding"
    up_path = branding_dir / "spin-chevron-up.png"
    down_path = branding_dir / "combo-chevron.png"
    if not up_path.is_file() or not down_path.is_file():
        return

    spinbox.setButtonSymbols(QAbstractSpinBox.ButtonSymbols.UpDownArrows)
    spinbox.setAlignment(Qt.AlignmentFlag.AlignCenter)
    spinbox.setMinimumWidth(max(spinbox.minimumWidth(), 96))
    spinbox.setMinimumHeight(max(spinbox.minimumHeight(), 36))
    up_url = up_path.as_posix().replace('"', "%22")
    down_url = down_path.as_posix().replace('"', "%22")
    spinbox.setStyleSheet(
        spinbox.styleSheet()
        + "\nQSpinBox { padding: 6px 32px 6px 12px; }"
        + "\nQSpinBox::up-button { subcontrol-origin: border;"
          " subcontrol-position: top right; width: 22px; height: 14px;"
          " margin: 3px 5px 0 0; background: transparent; border: none; }"
        + "\nQSpinBox::down-button { subcontrol-origin: border;"
          " subcontrol-position: bottom right; width: 22px; height: 14px;"
          " margin: 0 5px 3px 0; background: transparent; border: none; }"
        + f"\nQSpinBox::up-arrow {{ image: url(\"{up_url}\"); width: 10px; height: 6px; }}"
        + f"\nQSpinBox::down-arrow {{ image: url(\"{down_url}\"); width: 10px; height: 6px; }}"
    )
    spinbox.setProperty("forge_spinbox_chevrons_applied", True)


def style_combo_popups(root) -> None:
    """Style combo popups and numeric controls with the Forge graphite/olive theme."""
    for spinbox in root.findChildren(QSpinBox):
        _apply_spinbox_chevrons(spinbox)

    for combo in root.findChildren(QComboBox):
        _apply_combo_chevron(combo)

        view = combo.view()
        view.setItemDelegate(RoundedComboItemDelegate(view))
        view.setMouseTracking(True)
        view.setUniformItemSizes(True)
        view.setSpacing(0)
        view.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        view.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        view.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        view.setFrameShape(QFrame.Shape.NoFrame)
        view.setLineWidth(0)
        view.setMidLineWidth(0)
        view.setContentsMargins(0, 0, 0, 0)
        view.setAutoFillBackground(False)
        view.setStyleSheet(
            "QListView { background: transparent; color: #E0DED3;"
            " border: 0; outline: 0; padding: 0px; }"
            "QListView::item { background: transparent; border: 0; outline: 0; }"
        )
        view.viewport().setAutoFillBackground(False)
        view.viewport().setStyleSheet("background: transparent; border: 0;")

        # The QComboBox private container is a QFrame on supported Qt builds.
        # Let Qt stylesheet painting antialias the single frame border. A hard
        # QRegion mask creates staircase pixels and clips border widths unevenly.
        popup = view.window()
        popup.setObjectName("ForgeComboPopup")
        popup.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        popup.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, False)
        popup.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground, False)
        popup.setAutoFillBackground(False)
        popup.setWindowFlag(Qt.WindowType.NoDropShadowWindowHint, True)
        popup.setContentsMargins(0, 0, 0, 0)
        if isinstance(popup, QFrame):
            popup.setFrameShape(QFrame.Shape.NoFrame)
            popup.setLineWidth(0)
            popup.setMidLineWidth(0)

        popup_layout = popup.layout()
        if popup_layout is not None:
            popup_layout.setContentsMargins(3, 3, 3, 3)
            popup_layout.setSpacing(0)

        popup.setStyleSheet(
            "#ForgeComboPopup {"
            " background-color: #252E26; color: #E0DED3;"
            " border: 1px solid #59674F; border-radius: 10px;"
            " }"
        )
