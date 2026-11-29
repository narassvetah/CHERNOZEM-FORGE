"""CHERNOZEM FORGE visual system: refined industrial workstation."""

DARK_THEME = r"""
/* Base canvas: widgets stay transparent unless they are an intentional surface.
   This avoids the dark rectangular backgrounds previously painted behind labels. */
QWidget {
    background: transparent;
    color: #D6D3C7;
    font-family: 'Segoe UI';
    font-size: 9.5pt;
    selection-background-color: #566149;
    selection-color: #F2F0E7;
}
QMainWindow, QDialog {
    background: #171B18;
}
QLabel {
    background: transparent;
    border: none;
    padding: 0;
}
QFrame { background: transparent; }

/* Main application regions */
QFrame#TopBar {
    background: #202621;
    border: none;
    border-bottom: 1px solid #394239;
}
QFrame#StatusBar {
    background: #202621;
    border: none;
    border-top: 1px solid #394239;
}
QFrame#Sidebar {
    background: #1C221E;
    border: none;
    border-right: 1px solid #354036;
}
QFrame#BrandMark {
    background: #A2A58A;
    border: 1px solid #BEC1A6;
    border-radius: 5px;
}
QLabel#BrandMonogram {
    background: transparent;
    color: #171B18;
    font-size: 11pt;
    font-weight: 900;
    letter-spacing: 0.6px;
}
QLabel#Brand {
    color: #E5E2D7;
    font-size: 16pt;
    font-weight: 850;
    letter-spacing: 1.6px;
}
QLabel#BrandAccent {
    color: #AEB394;
    font-size: 16pt;
    font-weight: 850;
    letter-spacing: 1.6px;
}
QLabel#PageTitle {
    color: #E9E6DB;
    font-size: 22pt;
    font-weight: 740;
}
QLabel#CardTitle {
    color: #E3E0D5;
    font-size: 11pt;
    font-weight: 700;
}
QLabel#Eyebrow {
    color: #AEB394;
    font-size: 7.5pt;
    font-weight: 750;
    letter-spacing: 1.35px;
}
QLabel#Subtle { color: #B8BBAF; }
QLabel#Muted { color: #879084; }
QLabel#Mono, QLabel#ResultName {
    color: #C5C9B6;
    font-family: Consolas, 'Cascadia Mono', monospace;
    font-size: 9pt;
}
QLabel#ResultName {
    color: #ECE9DE;
    font-size: 15pt;
    font-weight: 700;
}
QLabel#StatusReady {
    color: #AEB394;
    font-family: Consolas, 'Cascadia Mono', monospace;
    font-size: 8pt;
    font-weight: 650;
}
QLabel#FooterMeta {
    color: #768071;
    font-family: Consolas, 'Cascadia Mono', monospace;
    font-size: 8pt;
    letter-spacing: 0.8px;
}
QLabel#HeroBrand {
    color: #E9E6DB;
    font-size: 17pt;
    font-weight: 760;
}
QLabel#HeroTagline {
    color: #AEB394;
    font-size: 11pt;
    font-weight: 650;
}

/* Cards and contextual information */
QFrame#ContentCard {
    background: #222923;
    border: 1px solid #3B463B;
    border-radius: 8px;
}
QFrame#InfoCard {
    background: #202721;
    border: 1px solid #354036;
    border-radius: 8px;
}
QWidget#AboutPage QLabel#Eyebrow {
    color: #D6B65F;
}
QLabel#AboutPageTitle {
    color: #FFFFFF;
    font-size: 22pt;
    font-weight: 780;
}
QFrame#AboutHero {
    background: #202A22;
    border: 1px solid #596B52;
    border-radius: 10px;
}
QWidget#AboutPage QLabel#HeroBrand {
    color: #FFFFFF;
}
QWidget#AboutPage QLabel#HeroTagline {
    color: #B8C39F;
}
QWidget#AboutPage QLabel#FooterMeta {
    color: #929B8C;
}
QFrame#AboutSupportCard {
    background: transparent;
    border: none;
}
QFrame#AboutCommunityCard {
    background: #202721;
    border: 1px solid #4C4635;
    border-radius: 8px;
}
QFrame#HeroMark {
    background: #A2A58A;
    border: 1px solid #BBC0A2;
    border-radius: 7px;
}
QLabel#HeroMonogram {
    color: #171B18;
    font-size: 19pt;
    font-weight: 900;
}
QLabel#TexturePreview {
    background: #171D18;
    color: #929B8C;
    border: 1px solid #465346;
    border-radius: 6px;
    padding: 6px;
}
QFrame#AccentRule {
    background: #A2A58A;
    border: none;
    max-width: 3px;
}

/* Buttons */
QPushButton, QToolButton {
    background: #30392F;
    color: #DAD8CC;
    border: 1px solid #4A5847;
    border-radius: 5px;
    padding: 8px 13px;
    min-height: 19px;
    font-weight: 650;
}
QPushButton:hover, QToolButton:hover {
    background: #394438;
    border-color: #929B79;
    color: #F0EEE4;
}
QPushButton:pressed, QToolButton:pressed {
    background: #262E27;
    border-color: #788268;
}
QPushButton:disabled, QToolButton:disabled {
    color: #687064;
    background: #252B26;
    border-color: #343D35;
}
QPushButton#PrimaryButton {
    background: #737D5D;
    border: 1px solid #929D76;
    color: #F5F3E9;
}
QPushButton#PrimaryButton:hover {
    background: #818B69;
    border-color: #B3BC94;
}
QPushButton#PrimaryButton:pressed { background: #626D4E; }
QPushButton#QuietButton {
    background: #252D26;
    border: 1px solid #3E493D;
    color: #C4C8B8;
}
QPushButton#QuietButton:hover {
    background: #303A30;
    border-color: #788568;
}
QPushButton#NavButton {
    text-align: left;
    padding: 10px 12px;
    background: #202721;
    border: 1px solid #394439;
    border-radius: 8px;
    color: #AAB1A3;
    min-height: 23px;
    font-weight: 620;
}
QPushButton#NavButton:hover {
    background: #293329;
    border: 1px solid #68775C;
    color: #E5E2D7;
}
QPushButton#NavButton:checked {
    background: #303B30;
    border: 1px solid #83916F;
    color: #F0EEE5;
    font-weight: 720;
}
QPushButton#NavButton:checked:hover {
    background: #354233;
    border: 1px solid #9BA987;
}
QPushButton#NavButton:focus {
    border: 1px solid #9BA987;
}
QPushButton#NavButton:pressed {
    background: #222B23;
    border: 1px solid #788568;
}

QPushButton#AboutNavButton {
    text-align: left;
    padding: 10px 12px;
    background: #302819;
    border: 1px solid #806A3E;
    border-radius: 8px;
    color: #DCC58A;
    min-height: 23px;
    font-weight: 700;
}
QPushButton#AboutNavButton:hover {
    background: #41351F;
    border: 1px solid #B99B58;
    color: #FFF0C0;
}
QPushButton#AboutNavButton:checked {
    background: #594725;
    border: 1px solid #D6B65F;
    color: #FFF3C9;
    font-weight: 780;
}
QPushButton#AboutNavButton:checked:hover {
    background: #66522A;
    border: 1px solid #E2C778;
}
QPushButton#AboutNavButton:focus {
    border: 1px solid #E2C778;
}
QPushButton#AboutNavButton:pressed {
    background: #302719;
    border: 1px solid #A58A4E;
}

/* Inputs */
QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox,
QPlainTextEdit, QTextEdit {
    background: #181E19;
    color: #E0DED3;
    border: 1px solid #465346;
    border-radius: 6px;
    padding: 8px 10px;
    selection-background-color: #566149;
    min-height: 19px;
}
QLineEdit:hover, QComboBox:hover, QSpinBox:hover,
QDoubleSpinBox:hover, QPlainTextEdit:hover, QTextEdit:hover {
    border-color: #69765F;
}
QLineEdit:focus, QComboBox:focus, QSpinBox:focus,
QDoubleSpinBox:focus, QPlainTextEdit:focus, QTextEdit:focus {
    border: 1px solid #A2A58A;
    background: #1B221C;
}
QLineEdit:disabled, QComboBox:disabled, QSpinBox:disabled,
QDoubleSpinBox:disabled {
    color: #697166;
    background: #202620;
    border-color: #343E35;
}
/* Engine / language / category selectors */
QComboBox {
    background: #202720;
    border: 1px solid #4B5847;
    border-radius: 8px;
    padding: 8px 34px 8px 12px;
    min-height: 19px;
}
QComboBox:hover {
    background: #252E26;
    border-color: #788568;
}
QComboBox:focus {
    background: #222B23;
    border: 1px solid #A2A58A;
}
QComboBox::drop-down {
    subcontrol-origin: padding;
    subcontrol-position: top right;
    width: 32px;
    border: none;
    border-left: none;
    border-top-right-radius: 8px;
    border-bottom-right-radius: 8px;
    background: #293329;
}
QComboBox::drop-down:hover {
    background: #354133;
}
/* Combo chevron is supplied by the packaged PNG subcontrol asset. */
QComboBox QAbstractItemView {
    background: #252E26;
    color: #E0DED3;
    selection-background-color: #43503E;
    selection-color: #FFFFFF;
    border: none; /* the popup frame owns the single rounded outline */
    border-radius: 10px;
    outline: 0;
    padding: 2px;
    show-decoration-selected: 1;
}
QComboBox QAbstractItemView::item {
    background: transparent;
    color: #D6D3C7;
    min-height: 23px;
    padding: 8px 12px;
    border: none;
    border-radius: 6px;
    margin: 2px;
}
QComboBox QAbstractItemView::item:hover {
    background: #303B30;
    color: #F0EEE4;
}
QComboBox QAbstractItemView::item:selected {
    background: #43503E;
    color: #FFFFFF;
}
QAbstractSpinBox::up-button, QAbstractSpinBox::down-button {
    background: #252D26;
    border: none;
    width: 18px;
}

/* Checkboxes and radio buttons */
QCheckBox, QRadioButton {
    spacing: 8px;
    color: #C9CBBF;
    background: transparent;
}
/* Checkboxes are painted by IndustrialCheckStyle: outlined boxes with a crisp tick,
   never a solid olive square. Radio buttons retain their circular indicators. */
QRadioButton::indicator {
    width: 16px;
    height: 16px;
}
QRadioButton::indicator:unchecked {
    background: #181E19;
    border: 1px solid #66715F;
    border-radius: 8px;
}
QRadioButton::indicator:checked {
    background: #A2A58A;
    border: 4px solid #30392F;
    border-radius: 8px;
}

/* Tables */
QSplitter#TextureAssignmentSplitter::handle:vertical {
    background: #53614B;
    height: 14px;
    min-height: 14px;
    margin: 0 8px;
    border: 1px solid #718064;
    border-radius: 6px;
}
QSplitter#TextureAssignmentSplitter::handle:vertical:hover {
    background: #83916F;
    border-color: #A0AD8D;
}
QTableWidget, QTableView {
    background: #1B211C;
    alternate-background-color: #202820;
    color: #D6D3C7;
    border: 1px solid #3B463B;
    border-radius: 6px;
    gridline-color: #303A31;
    selection-background-color: #46513F;
    selection-color: #F4F2E9;
    outline: 0;
}
QTableWidget::item, QTableView::item {
    padding: 7px 8px;
    border: none;
}
QTableWidget::item:selected, QTableView::item:selected {
    background: #46513F;
    color: #FFFFFF;
}
QHeaderView::section {
    background: #293229;
    color: #B3BB9A;
    border: none;
    border-bottom: 1px solid #465243;
    border-right: 1px solid #394439;
    padding: 10px 9px;
    font-size: 7.5pt;
    font-weight: 750;
    letter-spacing: 0.5px;
}
QTableCornerButton::section { background: #293229; border: none; }

/* Tabs, group boxes, menus, progress indicators */
QGroupBox {
    color: #B3BB9A;
    border: 1px solid #3B463B;
    border-radius: 7px;
    margin-top: 12px;
    padding: 12px 10px 10px 10px;
    font-weight: 700;
}
QGroupBox::title {
    subcontrol-origin: margin;
    left: 12px;
    padding: 0 5px;
}
QTabWidget::pane {
    border: 1px solid #3B463B;
    border-radius: 6px;
    background: #202721;
}
QTabWidget#MapConversionTabs::tab-bar {
    left: 12px;
}
QTabWidget#SettingsTabs::pane {
    border: 1px solid #4A513B;
    border-radius: 8px;
    background: #202721;
    top: -1px;
}
QTabWidget#SettingsTabs::tab-bar {
    left: 10px;
}
QTabBar::tab {
    background: #202721;
    color: #929B8C;
    border: 1px solid #354036;
    padding: 8px 13px;
    margin-right: 3px;
}
QTabBar::tab:selected {
    background: #30392F;
    color: #E5E2D7;
    border-bottom: 2px solid #A2A58A;
}
QMenu {
    background: #242C25;
    color: #D6D3C7;
    border: 1px solid #52604B;
    padding: 4px;
}
QMenu::item { padding: 7px 24px 7px 10px; border-radius: 3px; }
QMenu::item:selected { background: #46513F; color: #FFFFFF; }
QProgressBar {
    background: #181E19;
    color: #D6D3C7;
    border: 1px solid #3B463B;
    border-radius: 4px;
    text-align: center;
}
QProgressBar::chunk { background: #818B69; border-radius: 3px; }

/* Scrollbars */
QScrollArea, QScrollArea > QWidget > QWidget { background: transparent; border: none; }
QScrollBar:vertical {
    background: #1A201B;
    width: 10px;
    margin: 2px 1px 2px 1px;
}
QScrollBar::handle:vertical {
    background: #4B5848;
    min-height: 34px;
    border-radius: 4px;
}
QScrollBar::handle:vertical:hover { background: #66745B; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
QScrollBar:horizontal {
    background: #1A201B;
    height: 10px;
    margin: 1px 2px 1px 2px;
}
QScrollBar::handle:horizontal {
    background: #4B5848;
    min-width: 34px;
    border-radius: 4px;
}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal { width: 0; }

QToolTip {
    background: #293229;
    color: #ECE9DE;
    border: 1px solid #68745D;
    border-radius: 4px;
    padding: 6px 8px;
}
QStatusBar { background: #202621; color: #879084; }
QMessageBox { background: #202721; }
QFormLayout QLabel { color: #BFC2B5; background: transparent; }
"""

GRAPHITE_THEME = (
    DARK_THEME
    .replace("#171B18", "#111512")
    .replace("#1C221E", "#181E19")
    .replace("#202621", "#1B211C")
    .replace("#222923", "#1D241E")
    .replace("#737D5D", "#697753")
    .replace("#A2A58A", "#AEB99A")
)
