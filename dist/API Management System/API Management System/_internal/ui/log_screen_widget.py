import sys
import logging
from datetime import datetime
from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QTextEdit,
                            QPushButton, QLabel, QComboBox, QSpinBox)
from PyQt5.QtCore import Qt, QTimer, pyqtSlot
from PyQt5.QtGui import QFont, QColor, QTextCursor
import queue

class LogScreenWidget(QWidget):
    def __init__(self, logger=None, parent=None):
        super().__init__(parent)
        self.logger = logger
        # Thread-safe queue for cross-thread log records
        self._queue = queue.Queue()
        # Default filter level and max lines
        self._level = logging.DEBUG
        self._max_lines = 1000
        self.setup_ui()
        self.setup_logging()
        
    def setup_ui(self):
        # Main layout
        layout = QVBoxLayout(self)
        
        # Controls layout
        controls_layout = QHBoxLayout()
        
        # Log level filter
        self.log_level_combo = QComboBox()
        self.log_level_combo.addItems(["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"])
        self.log_level_combo.currentTextChanged.connect(self.filter_logs)
        controls_layout.addWidget(QLabel("Log Level:"))
        controls_layout.addWidget(self.log_level_combo)
        
        # Max lines
        self.max_lines_spin = QSpinBox()
        self.max_lines_spin.setRange(100, 10000)
        self.max_lines_spin.setValue(1000)
        self.max_lines_spin.valueChanged.connect(self.update_max_lines)
        controls_layout.addWidget(QLabel("Max Lines:"))
        controls_layout.addWidget(self.max_lines_spin)
        
        # Clear button
        self.clear_button = QPushButton("Clear Logs")
        self.clear_button.clicked.connect(self.clear_logs)
        controls_layout.addWidget(self.clear_button)
        
        # Auto-scroll checkbox
        self.auto_scroll = True
        self.auto_scroll_button = QPushButton("Auto-scroll: ON")
        self.auto_scroll_button.clicked.connect(self.toggle_auto_scroll)
        controls_layout.addWidget(self.auto_scroll_button)
        
        controls_layout.addStretch()
        layout.addLayout(controls_layout)
        
        # Log display
        self.log_display = QTextEdit()
        self.log_display.setReadOnly(True)
        self.log_display.setFont(QFont("Courier New", 10))
        layout.addWidget(self.log_display)
        
        # Setup timer for log updates
        self.log_timer = QTimer()
        self.log_timer.timeout.connect(self.update_logs)
        self.log_timer.start(1000)  # Update every second
        
    def setup_logging(self):
        # Create a custom handler to capture logs
        self.log_handler = LogHandler(self)
        self.log_handler.setFormatter(logging.Formatter(
            '%(asctime)s - %(levelname)s - %(message)s'
        ))
        if self.logger:
            self.logger.addHandler(self.log_handler)
        
    def update_logs(self):
        # Drain the queue and append logs in the GUI thread
        try:
            while not self._queue.empty():
                record = self._queue.get_nowait()
                if record.levelno >= self._level:
                    self.append_log(record)
            # Enforce max lines
            self._trim_to_max_lines()
        except Exception:
            # Do not raise in UI; keep silent to avoid crashing the log view
            pass
        
    def filter_logs(self, level):
        # Filter logs based on selected level
        level_map = {
            "DEBUG": logging.DEBUG,
            "INFO": logging.INFO,
            "WARNING": logging.WARNING,
            "ERROR": logging.ERROR,
            "CRITICAL": logging.CRITICAL,
        }
        self._level = level_map.get(level, logging.DEBUG)
        
    def update_max_lines(self, value):
        # Update maximum number of lines to display
        self._max_lines = int(value)
        self._trim_to_max_lines()
        
    def clear_logs(self):
        self.log_display.clear()
        
    def toggle_auto_scroll(self):
        self.auto_scroll = not self.auto_scroll
        self.auto_scroll_button.setText(f"Auto-scroll: {'ON' if self.auto_scroll else 'OFF'}")
        
    def append_log(self, record):
        # Format the log message
        message = self.log_handler.format(record)
        
        # Set color based on log level
        color = {
            'DEBUG': QColor(100, 100, 100),
            'INFO': QColor(0, 0, 0),
            'WARNING': QColor(255, 165, 0),
            'ERROR': QColor(255, 0, 0),
            'CRITICAL': QColor(255, 0, 0)
        }.get(record.levelname, QColor(0, 0, 0))
        
        # Append the message
        self.log_display.setTextColor(color)
        self.log_display.append(message)
        
        # Auto-scroll if enabled
        if self.auto_scroll:
            self.log_display.moveCursor(QTextCursor.End)

    def _trim_to_max_lines(self):
        # Keep only the last _max_lines lines in the text widget
        text = self.log_display.toPlainText()
        if not text:
            return
        lines = text.splitlines()
        if len(lines) > self._max_lines:
            trimmed = "\n".join(lines[-self._max_lines:])
            self.log_display.blockSignals(True)
            self.log_display.setPlainText(trimmed)
            self.log_display.blockSignals(False)
            if self.auto_scroll:
                self.log_display.moveCursor(QTextCursor.End)

class LogHandler(logging.Handler):
    def __init__(self, widget):
        super().__init__()
        self.widget = widget
        
    def emit(self, record):
        # Enqueue records to be processed by the GUI thread timer
        try:
            self.widget._queue.put(record)
        except Exception:
            # Avoid crashing logging on enqueue errors
            pass