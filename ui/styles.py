from PyQt5.QtGui import QColor, QPalette
from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import Qt

# Define color constants
PRIMARY_COLOR = "#1976D2"       # Blue
SECONDARY_COLOR = "#388E3C"     # Green
SUCCESS_COLOR = "#43A047"       # Green
WARNING_COLOR = "#FFA000"       # Amber
DANGER_COLOR = "#E53935"        # Red
INFO_COLOR = "#039BE5"          # Light Blue
BACKGROUND_COLOR = "#FFFFFF"    # White
TEXT_COLOR = "#212121"          # Dark Grey
LIGHT_BG_COLOR = "#F5F5F5"      # Light Grey
BORDER_COLOR = "#BDBDBD"        # Medium Grey
ICON_COLOR = "#757575"          # Grey

# Dark mode colors
DARK_BG_COLOR = "#303030"
DARK_TEXT_COLOR = "#FFFFFF"
DARK_SECONDARY_BG = "#424242"
DARK_BORDER_COLOR = "#616161"

def load_stylesheet(theme="light"):
    """Load stylesheet based on theme"""
    
    if theme.lower() == "dark":
        return dark_stylesheet()
    else:
        return light_stylesheet()

def light_stylesheet():
    """Return the light theme stylesheet"""
    return f"""
        /* Global Styles */
        QWidget {{
            font-family: 'Segoe UI', Arial, sans-serif;
            font-size: 10pt;
            color: {TEXT_COLOR};
            background-color: {BACKGROUND_COLOR};
        }}
        
        /* Main Window */
        QMainWindow {{
            background-color: {BACKGROUND_COLOR};
        }}
        
        /* Frames */
        QFrame {{
            border: 1px solid {BORDER_COLOR};
            border-radius: 4px;
            background-color: {BACKGROUND_COLOR};
        }}
        
        /* Group Box */
        QGroupBox {{
            font-weight: bold;
            border: 1px solid {BORDER_COLOR};
            border-radius: 4px;
            margin-top: 16px;
            padding-top: 16px;
        }}
        
        QGroupBox::title {{
            subcontrol-origin: margin;
            subcontrol-position: top left;
            left: 10px;
            padding: 0 5px;
            color: {PRIMARY_COLOR};
        }}
        
        /* Labels */
        QLabel {{
            padding: 2px;
            border: none;
            background: transparent;
        }}
        
        /* Push Buttons */
        QPushButton {{
            background-color: {PRIMARY_COLOR};
            color: white;
            font-weight: bold;
            border: none;
            border-radius: 4px;
            padding: 8px 16px;
            min-width: 80px;
        }}
        
        QPushButton:hover {{
            background-color: #1565C0;
        }}
        
        QPushButton:pressed {{
            background-color: #0D47A1;
        }}
        
        QPushButton:disabled {{
            background-color: #BDBDBD;
            color: #757575;
        }}
        
        /* Secondary buttons */
        QPushButton[secondary="true"] {{
            background-color: {SECONDARY_COLOR};
        }}
        
        QPushButton[secondary="true"]:hover {{
            background-color: #2E7D32;
        }}
        
        QPushButton[secondary="true"]:pressed {{
            background-color: #1B5E20;
        }}
        
        /* Danger buttons */
        QPushButton[danger="true"] {{
            background-color: {DANGER_COLOR};
        }}
        
        QPushButton[danger="true"]:hover {{
            background-color: #D32F2F;
        }}
        
        QPushButton[danger="true"]:pressed {{
            background-color: #B71C1C;
        }}
        
        /* Line Edit */
        QLineEdit {{
            border: 1px solid {BORDER_COLOR};
            border-radius: 4px;
            padding: 6px;
            background-color: white;
            selection-background-color: {PRIMARY_COLOR};
            selection-color: white;
        }}
        
        QLineEdit:focus {{
            border: 2px solid {PRIMARY_COLOR};
        }}
        
        QLineEdit:disabled {{
            background-color: #F5F5F5;
            color: #9E9E9E;
        }}
        
        /* Text Edit */
        QTextEdit {{
            border: 1px solid {BORDER_COLOR};
            border-radius: 4px;
            padding: 6px;
            background-color: white;
            selection-background-color: {PRIMARY_COLOR};
            selection-color: white;
        }}
        
        QTextEdit:focus {{
            border: 2px solid {PRIMARY_COLOR};
        }}
        
        /* Combo Box */
        QComboBox {{
            border: 1px solid {BORDER_COLOR};
            border-radius: 4px;
            padding: 6px;
            background-color: white;
            selection-background-color: {PRIMARY_COLOR};
            selection-color: white;
            min-width: 6em;
        }}
        
        QComboBox:focus {{
            border: 2px solid {PRIMARY_COLOR};
        }}
        
        QComboBox::drop-down {{
            subcontrol-origin: padding;
            subcontrol-position: top right;
            width: 20px;
            border-left: 1px solid {BORDER_COLOR};
            border-top-right-radius: 3px;
            border-bottom-right-radius: 3px;
        }}
        
        QComboBox::down-arrow {{
            width: 14px;
            height: 14px;
        }}
        
        QComboBox QAbstractItemView {{
            border: 1px solid {BORDER_COLOR};
            border-radius: 0px;
            background-color: white;
            selection-background-color: {PRIMARY_COLOR};
            selection-color: white;
        }}
        
        /* Spin Box */
        QSpinBox, QDoubleSpinBox {{
            border: 1px solid {BORDER_COLOR};
            border-radius: 4px;
            padding: 6px;
            background-color: white;
            selection-background-color: {PRIMARY_COLOR};
            selection-color: white;
        }}
        
        QSpinBox:focus, QDoubleSpinBox:focus {{
            border: 2px solid {PRIMARY_COLOR};
        }}
        
        /* Check Box */
        QCheckBox {{
            spacing: 5px;
            background: transparent;
        }}
        
        QCheckBox::indicator {{
            width: 18px;
            height: 18px;
            border: 1px solid {BORDER_COLOR};
            border-radius: 3px;
        }}
        
        QCheckBox::indicator:unchecked {{
            background-color: white;
        }}
        
        QCheckBox::indicator:checked {{
            background-color: {PRIMARY_COLOR};
            border-color: {PRIMARY_COLOR};
        }}
        
        /* Tab Widget */
        QTabWidget::pane {{ 
            border: 1px solid {BORDER_COLOR};
            border-radius: 4px;
            padding: 5px;
            margin-top: -1px;
        }}
        
        QTabBar::tab {{
            background-color: #F5F5F5;
            border: 1px solid {BORDER_COLOR};
            border-bottom: none;
            border-top-left-radius: 4px;
            border-top-right-radius: 4px;
            padding: 8px 16px;
            margin-right: 2px;
        }}
        
        QTabBar::tab:selected {{
            background-color: white;
            border-bottom: 1px solid white;
            color: {PRIMARY_COLOR};
            font-weight: bold;
        }}
        
        QTabBar::tab:!selected {{
            margin-top: 2px;
        }}
        
        QTabBar::tab:hover {{
            background-color: #E3F2FD;
        }}
        
        /* Progress Bar */
        QProgressBar {{
            border: 1px solid {BORDER_COLOR};
            border-radius: 4px;
            background-color: #F5F5F5;
            text-align: center;
            color: black;
            padding: 1px;
            height: 20px;
        }}
        
        QProgressBar::chunk {{
            background-color: {PRIMARY_COLOR};
            border-radius: 3px;
        }}
        
        /* Table Widget */
        QTableWidget {{
            border: 1px solid {BORDER_COLOR};
            background-color: white;
            gridline-color: #E0E0E0;
            selection-background-color: #E3F2FD;
            selection-color: {TEXT_COLOR};
            alternate-background-color: #F5F5F5;
        }}
        
        QTableWidget::item {{
            padding: 5px;
        }}
        
        QTableWidget::item:selected {{
            background-color: #BBDEFB;
            color: {TEXT_COLOR};
        }}
        
        QHeaderView::section {{
            background-color: #F5F5F5;
            border: 1px solid {BORDER_COLOR};
            padding: 5px;
            font-weight: bold;
        }}
        
        QHeaderView::section:checked {{
            background-color: #E3F2FD;
            color: {PRIMARY_COLOR};
        }}
        
        QHeaderView::section:horizontal {{
            border-top: none;
        }}
        
        QHeaderView::section:vertical {{
            border-left: none;
        }}
        
        /* Status Bar */
        QStatusBar {{
            background-color: #F5F5F5;
            border-top: 1px solid {BORDER_COLOR};
            color: {TEXT_COLOR};
        }}
        
        QStatusBar::item {{
            border: none;
        }}
        
        /* Toolbar */
        QToolBar {{
            background-color: #F5F5F5;
            border-bottom: 1px solid {BORDER_COLOR};
            spacing: 3px;
        }}
        
        QToolButton {{
            border: none;
            border-radius: 4px;
            background-color: transparent;
            padding: 5px;
        }}
        
        QToolButton:hover {{
            background-color: #E3F2FD;
        }}
        
        QToolButton:pressed {{
            background-color: #BBDEFB;
        }}
        
        /* Menu */
        QMenuBar {{
            background-color: #F5F5F5;
            border-bottom: 1px solid {BORDER_COLOR};
        }}
        
        QMenuBar::item {{
            background-color: transparent;
            padding: 5px 10px;
        }}
        
        QMenuBar::item:selected {{
            background-color: #E3F2FD;
        }}
        
        QMenu {{
            background-color: white;
            border: 1px solid {BORDER_COLOR};
        }}
        
        QMenu::item {{
            padding: 5px 25px 5px 30px;
        }}
        
        QMenu::item:selected {{
            background-color: #E3F2FD;
        }}
        
        /* Scroll Bar */
        QScrollBar:vertical {{
            border: none;
            background: #F5F5F5;
            width: 10px;
            margin: 15px 0 15px 0;
            border-radius: 5px;
        }}
        
        QScrollBar::handle:vertical {{
            background: #BDBDBD;
            min-height: 30px;
            border-radius: 5px;
        }}
        
        QScrollBar::handle:vertical:hover {{
            background: #9E9E9E;
        }}
        
        QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
            height: 15px;
            background: none;
        }}
        
        QScrollBar:horizontal {{
            border: none;
            background: #F5F5F5;
            height: 10px;
            margin: 0 15px 0 15px;
            border-radius: 5px;
        }}
        
        QScrollBar::handle:horizontal {{
            background: #BDBDBD;
            min-width: 30px;
            border-radius: 5px;
        }}
        
        QScrollBar::handle:horizontal:hover {{
            background: #9E9E9E;
        }}
        
        QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{
            width: 15px;
            background: none;
        }}
        
        /* Splitter */
        QSplitter::handle {{
            background-color: {BORDER_COLOR};
        }}
        
        QSplitter::handle:horizontal {{
            width: 1px;
        }}
        
        QSplitter::handle:vertical {{
            height: 1px;
        }}
        
        QSplitter::handle:hover {{
            background-color: {PRIMARY_COLOR};
        }}
    """
    
def dark_stylesheet():
    """Return the dark theme stylesheet"""
    return f"""
        /* Global Styles */
        QWidget {{
            font-family: 'Segoe UI', Arial, sans-serif;
            font-size: 10pt;
            color: {DARK_TEXT_COLOR};
            background-color: {DARK_BG_COLOR};
        }}
        
        /* Main Window */
        QMainWindow {{
            background-color: {DARK_BG_COLOR};
        }}
        
        /* Frames */
        QFrame {{
            border: 1px solid {DARK_BORDER_COLOR};
            border-radius: 4px;
            background-color: {DARK_BG_COLOR};
        }}
        
        /* Group Box */
        QGroupBox {{
            font-weight: bold;
            border: 1px solid {DARK_BORDER_COLOR};
            border-radius: 4px;
            margin-top: 16px;
            padding-top: 16px;
        }}
        
        QGroupBox::title {{
            subcontrol-origin: margin;
            subcontrol-position: top left;
            left: 10px;
            padding: 0 5px;
            color: {INFO_COLOR};
        }}
        
        /* Labels */
        QLabel {{
            padding: 2px;
            border: none;
            background: transparent;
        }}
        
        /* Push Buttons */
        QPushButton {{
            background-color: {PRIMARY_COLOR};
            color: white;
            font-weight: bold;
            border: none;
            border-radius: 4px;
            padding: 8px 16px;
            min-width: 80px;
        }}
        
        QPushButton:hover {{
            background-color: #1565C0;
        }}
        
        QPushButton:pressed {{
            background-color: #0D47A1;
        }}
        
        QPushButton:disabled {{
            background-color: #424242;
            color: #757575;
        }}
        
        /* Secondary buttons */
        QPushButton[secondary="true"] {{
            background-color: {SECONDARY_COLOR};
        }}
        
        QPushButton[secondary="true"]:hover {{
            background-color: #2E7D32;
        }}
        
        QPushButton[secondary="true"]:pressed {{
            background-color: #1B5E20;
        }}
        
        /* Danger buttons */
        QPushButton[danger="true"] {{
            background-color: {DANGER_COLOR};
        }}
        
        QPushButton[danger="true"]:hover {{
            background-color: #D32F2F;
        }}
        
        QPushButton[danger="true"]:pressed {{
            background-color: #B71C1C;
        }}
        
        /* Line Edit */
        QLineEdit {{
            border: 1px solid {DARK_BORDER_COLOR};
            border-radius: 4px;
            padding: 6px;
            background-color: #424242;
            selection-background-color: {PRIMARY_COLOR};
            selection-color: white;
        }}
        
        QLineEdit:focus {{
            border: 2px solid {PRIMARY_COLOR};
        }}
        
        QLineEdit:disabled {{
            background-color: #383838;
            color: #9E9E9E;
        }}
        
        /* Text Edit */
        QTextEdit {{
            border: 1px solid {DARK_BORDER_COLOR};
            border-radius: 4px;
            padding: 6px;
            background-color: #424242;
            selection-background-color: {PRIMARY_COLOR};
            selection-color: white;
        }}
        
        QTextEdit:focus {{
            border: 2px solid {PRIMARY_COLOR};
        }}
        
        /* Combo Box */
        QComboBox {{
            border: 1px solid {DARK_BORDER_COLOR};
            border-radius: 4px;
            padding: 6px;
            background-color: #424242;
            selection-background-color: {PRIMARY_COLOR};
            selection-color: white;
            min-width: 6em;
        }}
        
        QComboBox:focus {{
            border: 2px solid {PRIMARY_COLOR};
        }}
        
        QComboBox::drop-down {{
            subcontrol-origin: padding;
            subcontrol-position: top right;
            width: 20px;
            border-left: 1px solid {DARK_BORDER_COLOR};
            border-top-right-radius: 3px;
            border-bottom-right-radius: 3px;
        }}
        
        QComboBox::down-arrow {{
            width: 14px;
            height: 14px;
        }}
        
        QComboBox QAbstractItemView {{
            border: 1px solid {DARK_BORDER_COLOR};
            border-radius: 0px;
            background-color: #424242;
            selection-background-color: {PRIMARY_COLOR};
            selection-color: white;
        }}
        
        /* Spin Box */
        QSpinBox, QDoubleSpinBox {{
            border: 1px solid {DARK_BORDER_COLOR};
            border-radius: 4px;
            padding: 6px;
            background-color: #424242;
            selection-background-color: {PRIMARY_COLOR};
            selection-color: white;
        }}
        
        QSpinBox:focus, QDoubleSpinBox:focus {{
            border: 2px solid {PRIMARY_COLOR};
        }}
        
        /* Check Box */
        QCheckBox {{
            spacing: 5px;
            background: transparent;
        }}
        
        QCheckBox::indicator {{
            width: 18px;
            height: 18px;
            border: 1px solid {DARK_BORDER_COLOR};
            border-radius: 3px;
            background-color: #424242;
        }}
        
        QCheckBox::indicator:checked {{
            background-color: {PRIMARY_COLOR};
            border-color: {PRIMARY_COLOR};
        }}
        
        /* Tab Widget */
        QTabWidget::pane {{ 
            border: 1px solid {DARK_BORDER_COLOR};
            border-radius: 4px;
            padding: 5px;
            margin-top: -1px;
        }}
        
        QTabBar::tab {{
            background-color: #424242;
            border: 1px solid {DARK_BORDER_COLOR};
            border-bottom: none;
            border-top-left-radius: 4px;
            border-top-right-radius: 4px;
            padding: 8px 16px;
            margin-right: 2px;
        }}
        
        QTabBar::tab:selected {{
            background-color: {DARK_BG_COLOR};
            border-bottom: 1px solid {DARK_BG_COLOR};
            color: {INFO_COLOR};
            font-weight: bold;
        }}
        
        QTabBar::tab:!selected {{
            margin-top: 2px;
        }}
        
        QTabBar::tab:hover {{
            background-color: #555555;
        }}
        
        /* Progress Bar */
        QProgressBar {{
            border: 1px solid {DARK_BORDER_COLOR};
            border-radius: 4px;
            background-color: #424242;
            text-align: center;
            color: white;
            padding: 1px;
            height: 20px;
        }}
        
        QProgressBar::chunk {{
            background-color: {PRIMARY_COLOR};
            border-radius: 3px;
        }}
        
        /* Table Widget */
        QTableWidget {{
            border: 1px solid {DARK_BORDER_COLOR};
            background-color: #424242;
            gridline-color: #555555;
            selection-background-color: #1E88E5;
            selection-color: white;
            alternate-background-color: #383838;
        }}
        
        QTableWidget::item {{
            padding: 5px;
        }}
        
        QTableWidget::item:selected {{
            background-color: #1E88E5;
            color: white;
        }}
        
        QHeaderView::section {{
            background-color: #383838;
            border: 1px solid {DARK_BORDER_COLOR};
            padding: 5px;
            font-weight: bold;
        }}
        
        QHeaderView::section:checked {{
            background-color: #1565C0;
            color: white;
        }}
        
        QHeaderView::section:horizontal {{
            border-top: none;
        }}
        
        QHeaderView::section:vertical {{
            border-left: none;
        }}
        
        /* Status Bar */
        QStatusBar {{
            background-color: #424242;
            border-top: 1px solid {DARK_BORDER_COLOR};
            color: white;
        }}
        
        QStatusBar::item {{
            border: none;
        }}
        
        /* Toolbar */
        QToolBar {{
            background-color: #424242;
            border-bottom: 1px solid {DARK_BORDER_COLOR};
            spacing: 3px;
        }}
        
        QToolButton {{
            border: none;
            border-radius: 4px;
            background-color: transparent;
            padding: 5px;
        }}
        
        QToolButton:hover {{
            background-color: #555555;
        }}
        
        QToolButton:pressed {{
            background-color: #1E88E5;
        }}
        
        /* Menu */
        QMenuBar {{
            background-color: #424242;
            border-bottom: 1px solid {DARK_BORDER_COLOR};
        }}
        
        QMenuBar::item {{
            background-color: transparent;
            padding: 5px 10px;
        }}
        
        QMenuBar::item:selected {{
            background-color: #555555;
        }}
        
        QMenu {{
            background-color: #424242;
            border: 1px solid {DARK_BORDER_COLOR};
        }}
        
        QMenu::item {{
            padding: 5px 25px 5px 30px;
        }}
        
        QMenu::item:selected {{
            background-color: #555555;
        }}
        
        /* Scroll Bar */
        QScrollBar:vertical {{
            border: none;
            background: #383838;
            width: 10px;
            margin: 15px 0 15px 0;
            border-radius: 5px;
        }}
        
        QScrollBar::handle:vertical {{
            background: #616161;
            min-height: 30px;
            border-radius: 5px;
        }}
        
        QScrollBar::handle:vertical:hover {{
            background: #757575;
        }}
        
        QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
            height: 15px;
            background: none;
        }}
        
        QScrollBar:horizontal {{
            border: none;
            background: #383838;
            height: 10px;
            margin: 0 15px 0 15px;
            border-radius: 5px;
        }}
        
        QScrollBar::handle:horizontal {{
            background: #616161;
            min-width: 30px;
            border-radius: 5px;
        }}
        
        QScrollBar::handle:horizontal:hover {{
            background: #757575;
        }}
        
        QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{
            width: 15px;
            background: none;
        }}
        
        /* Splitter */
        QSplitter::handle {{
            background-color: {DARK_BORDER_COLOR};
        }}
        
        QSplitter::handle:horizontal {{
            width: 1px;
        }}
        
        QSplitter::handle:vertical {{
            height: 1px;
        }}
        
        QSplitter::handle:hover {{
            background-color: {PRIMARY_COLOR};
        }}
    """

def apply_palette(app, theme="light"):
    """Apply color palette to application based on theme"""
    palette = QPalette()
    
    if theme.lower() == "dark":
        # Dark theme palette
        palette.setColor(QPalette.Window, QColor(DARK_BG_COLOR))
        palette.setColor(QPalette.WindowText, QColor(DARK_TEXT_COLOR))
        palette.setColor(QPalette.Base, QColor(DARK_SECONDARY_BG))
        palette.setColor(QPalette.AlternateBase, QColor(DARK_BG_COLOR))
        palette.setColor(QPalette.ToolTipBase, QColor(DARK_BG_COLOR))
        palette.setColor(QPalette.ToolTipText, QColor(DARK_TEXT_COLOR))
        palette.setColor(QPalette.Text, QColor(DARK_TEXT_COLOR))
        palette.setColor(QPalette.Button, QColor(DARK_SECONDARY_BG))
        palette.setColor(QPalette.ButtonText, QColor(DARK_TEXT_COLOR))
        palette.setColor(QPalette.BrightText, Qt.red)
        palette.setColor(QPalette.Link, QColor(INFO_COLOR))
        palette.setColor(QPalette.Highlight, QColor(PRIMARY_COLOR))
        palette.setColor(QPalette.HighlightedText, QColor(DARK_TEXT_COLOR))
    else:
        # Light theme palette
        palette.setColor(QPalette.Window, QColor(BACKGROUND_COLOR))
        palette.setColor(QPalette.WindowText, QColor(TEXT_COLOR))
        palette.setColor(QPalette.Base, QColor("white"))
        palette.setColor(QPalette.AlternateBase, QColor(LIGHT_BG_COLOR))
        palette.setColor(QPalette.ToolTipBase, QColor("white"))
        palette.setColor(QPalette.ToolTipText, QColor(TEXT_COLOR))
        palette.setColor(QPalette.Text, QColor(TEXT_COLOR))
        palette.setColor(QPalette.Button, QColor(LIGHT_BG_COLOR))
        palette.setColor(QPalette.ButtonText, QColor(TEXT_COLOR))
        palette.setColor(QPalette.BrightText, Qt.red)
        palette.setColor(QPalette.Link, QColor(PRIMARY_COLOR))
        palette.setColor(QPalette.Highlight, QColor(PRIMARY_COLOR))
        palette.setColor(QPalette.HighlightedText, QColor("white"))
    
    app.setPalette(palette)
