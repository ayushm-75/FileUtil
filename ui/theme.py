"""
Dark theme stylesheet.
Clean baseline — no conflicting min-height overrides.
All sizing done at widget level, not globally.
"""

DARK_THEME = """
/* ── Reset / Base ── */
* {
    font-family: "Segoe UI", sans-serif;
    font-size:   13px;
    color:       #dcdcdc;
    outline:     none;
}

QMainWindow, QWidget, QDialog {
    background-color: #1a1a1a;
}

/* ── Labels ── */
QLabel {
    color:   #dcdcdc;
    padding: 1px 2px;
}

/* ── Buttons ── */
QPushButton {
    background-color: #2d2d2d;
    border:           1px solid #444;
    padding:          5px 14px;
    border-radius:    4px;
    color:            #dcdcdc;
}
QPushButton:hover   { background-color: #383838; border-color: #007acc; }
QPushButton:pressed { background-color: #222; }
QPushButton:disabled{ background-color: #252525; color: #555; border-color: #333; }

QPushButton#primary {
    background-color: #007acc;
    border-color:     #005f99;
    color:            #fff;
    font-weight:      bold;
}
QPushButton#primary:hover   { background-color: #0090e0; }
QPushButton#primary:pressed { background-color: #005a99; }

QPushButton#danger {
    background-color: #6e1f1f;
    border-color:     #8a3030;
    color:            #fff;
}
QPushButton#danger:hover { background-color: #8a2828; }

QPushButton#sidebar_btn {
    background-color: transparent;
    border:           none;
    border-radius:    0;
    text-align:       left;
    padding:          10px 16px;
    font-size:        13px;
    color:            #999;
}
QPushButton#sidebar_btn:hover           { background-color: #242424; color: #dcdcdc; }
QPushButton#sidebar_btn[active="true"]  {
    background-color: #2a2a2a;
    border-left:      3px solid #007acc;
    color:            #fff;
    font-weight:      bold;
}

/* ── Input fields ── */
QLineEdit, QTextEdit, QPlainTextEdit {
    background-color: #242424;
    border:           1px solid #444;
    border-radius:    4px;
    padding:          4px 7px;
    color:            #dcdcdc;
    selection-background-color: #007acc;
}
QLineEdit:focus, QTextEdit:focus, QPlainTextEdit:focus {
    border-color: #007acc;
}

/* ── ComboBox ── */
QComboBox {
    background-color: #242424;
    border:           1px solid #444;
    border-radius:    4px;
    padding:          4px 7px;
    color:            #dcdcdc;
}
QComboBox::drop-down          { border: none; width: 22px; }
QComboBox QAbstractItemView   {
    background-color: #2a2a2a;
    border:           1px solid #444;
    selection-background-color: #007acc;
    color:            #dcdcdc;
}

/* ── SpinBox ── */
QSpinBox, QDoubleSpinBox {
    background-color: #242424;
    border:           1px solid #444;
    border-radius:    4px;
    padding:          4px 6px;
    color:            #dcdcdc;
}
QSpinBox::up-button, QSpinBox::down-button,
QDoubleSpinBox::up-button, QDoubleSpinBox::down-button {
    width: 18px;
    border: none;
    background: #333;
}

/* ── CheckBox ── */
QCheckBox                { color: #dcdcdc; spacing: 6px; }
QCheckBox::indicator     { width: 15px; height: 15px; border: 1px solid #555; border-radius: 3px; background: #242424; }
QCheckBox::indicator:checked { background: #007acc; border-color: #007acc; }

/* ── Lists / Trees / Tables ── */
QListWidget, QTreeWidget, QTableWidget {
    background-color:           #202020;
    border:                     1px solid #383838;
    border-radius:              4px;
    color:                      #dcdcdc;
    alternate-background-color: #252525;
}
QListWidget::item:selected,
QTreeWidget::item:selected  { background-color: #007acc; color: #fff; }
QListWidget::item:hover,
QTreeWidget::item:hover     { background-color: #2a2a2a; }

QHeaderView::section {
    background-color: #2a2a2a;
    border:           1px solid #383838;
    padding:          4px;
    color:            #aaa;
}

/* ── TabWidget ── */
QTabWidget::pane { border: 1px solid #383838; border-radius: 4px; }
QTabBar::tab {
    background-color: #242424;
    border:           1px solid #383838;
    padding:          6px 14px;
    margin-right:     2px;
    border-top-left-radius:  4px;
    border-top-right-radius: 4px;
    color:            #999;
}
QTabBar::tab:selected { background-color: #2d2d2d; color: #fff; }
QTabBar::tab:hover    { background-color: #2a2a2a; color: #dcdcdc; }

/* ── Progress bar ── */
QProgressBar {
    border:           1px solid #383838;
    border-radius:    4px;
    background-color: #202020;
    text-align:       center;
    color:            #fff;
    max-height:       18px;
}
QProgressBar::chunk { background-color: #007acc; border-radius: 3px; }

/* ── GroupBox ── */
QGroupBox {
    border:           1px solid #383838;
    border-radius:    5px;
    margin-top:       10px;
    padding:          8px 6px 6px 6px;
    font-weight:      bold;
    color:            #999;
}
QGroupBox::title {
    subcontrol-origin: margin;
    left:              10px;
    padding:           0 4px;
    color:             #007acc;
}

/* ── ScrollBars ── */
QScrollBar:vertical {
    background: #1a1a1a; width: 10px; border-radius: 5px;
}
QScrollBar::handle:vertical {
    background: #383838; border-radius: 5px; min-height: 24px;
}
QScrollBar::handle:vertical:hover { background: #007acc; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }

QScrollBar:horizontal {
    background: #1a1a1a; height: 10px; border-radius: 5px;
}
QScrollBar::handle:horizontal {
    background: #383838; border-radius: 5px; min-width: 24px;
}
QScrollBar::handle:horizontal:hover { background: #007acc; }
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal { width: 0; }

/* ── Splitter ── */
QSplitter::handle { background-color: #2a2a2a; }

/* ── Status bar ── */
QStatusBar { background-color: #007acc; color: #fff; font-size: 12px; }

/* ── Tooltip ── */
QToolTip {
    background-color: #2a2a2a; color: #dcdcdc;
    border: 1px solid #555; padding: 4px; border-radius: 3px;
}

/* ── ScrollArea ── */
QScrollArea { border: none; background-color: transparent; }
QScrollArea > QWidget > QWidget { background-color: transparent; }
"""