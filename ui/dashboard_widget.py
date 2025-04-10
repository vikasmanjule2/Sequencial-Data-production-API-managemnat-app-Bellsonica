"""
Dashboard widget for Bellsonica API Manager showing system status at a glance
"""
from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
                            QPushButton, QFrame, QGridLayout, QSpacerItem,
                            QSizePolicy)
from PyQt5.QtCore import Qt, QTimer, pyqtSignal, QSize
import api_core
from utils.data_visualization import BufferGauge, ConnectionStatusIndicator, APIDataChart
from utils.db_operations import DatabaseMonitor
import threading
import time

class StatusCard(QFrame):
    """Widget for displaying a status metric card"""
    
    def __init__(self, title, value="0", footer="", parent=None):
        super().__init__(parent)
        self.setObjectName("dashboardCard")
        self.setMinimumHeight(120)
        
        # Main layout
        layout = QVBoxLayout(self)
        layout.setContentsMargins(15, 15, 15, 15)
        
        # Title
        self.title_label = QLabel(title)
        self.title_label.setObjectName("cardTitle")
        layout.addWidget(self.title_label)
        
        # Value
        self.value_label = QLabel(value)
        self.value_label.setObjectName("cardValue")
        self.value_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.value_label)
        
        # Footer
        self.footer_label = QLabel(footer)
        self.footer_label.setObjectName("cardFooter")
        layout.addWidget(self.footer_label, 0, Qt.AlignRight)
        
    def update_value(self, value, footer=None):
        """Update the card's value and optionally the footer"""
        self.value_label.setText(str(value))
        if footer is not None:
            self.footer_label.setText(footer)

class ConnectionStatusPanel(QFrame):
    """Widget for displaying connection status indicators"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("dashboardCard")
        
        # Main layout
        layout = QVBoxLayout(self)
        
        # Title
        title = QLabel("System Connection Status")
        title.setObjectName("cardTitle")
        layout.addWidget(title)
        
        # Grid for status indicators
        grid = QGridLayout()
        grid.setColumnStretch(1, 1)  # Make the label column stretch
        layout.addLayout(grid)
        
        # Database connection
        grid.addWidget(QLabel("Database:"), 0, 0)
        self.db_status_label = QLabel("Unknown")
        self.db_status_label.setObjectName("statusLabel")
        self.db_status_indicator = ConnectionStatusIndicator()
        
        status_layout = QHBoxLayout()
        status_layout.addWidget(self.db_status_indicator)
        status_layout.addWidget(self.db_status_label, 1)
        status_layout.setSpacing(5)
        grid.addLayout(status_layout, 0, 1)
        
        # API connection
        grid.addWidget(QLabel("API:"), 1, 0)
        self.api_status_label = QLabel("Unknown")
        self.api_status_label.setObjectName("statusLabel")
        self.api_status_indicator = ConnectionStatusIndicator()
        
        status_layout = QHBoxLayout()
        status_layout.addWidget(self.api_status_indicator)
        status_layout.addWidget(self.api_status_label, 1)
        status_layout.setSpacing(5)
        grid.addLayout(status_layout, 1, 1)
        
        # Buffer status
        grid.addWidget(QLabel("Buffer:"), 2, 0)
        self.buffer_status_label = QLabel("Unknown")
        self.buffer_status_label.setObjectName("statusLabel")
        self.buffer_status_indicator = ConnectionStatusIndicator()
        
        status_layout = QHBoxLayout()
        status_layout.addWidget(self.buffer_status_indicator)
        status_layout.addWidget(self.buffer_status_label, 1)
        status_layout.setSpacing(5)
        grid.addLayout(status_layout, 2, 1)
        
        # Buttons for testing connections
        button_layout = QHBoxLayout()
        
        self.test_db_button = QPushButton("Test DB")
        self.test_api_button = QPushButton("Test API")
        
        button_layout.addWidget(self.test_db_button)
        button_layout.addWidget(self.test_api_button)
        button_layout.addStretch()
        
        layout.addLayout(button_layout)
        
        # Connect signals
        self.test_db_button.clicked.connect(self.test_db_connection)
        self.test_api_button.clicked.connect(self.test_api_connection)
        
        # Initialize status
        self.update_db_status({"status": "unknown"})
        self.update_api_status({"status": "unknown"})
        self.update_buffer_status({"count": 0, "max": 100, "status": "unknown"})
        
    def update_db_status(self, status_data):
        """Update database connection status display"""
        status = status_data.get("status", "unknown")
        
        if status == "connected":
            self.db_status_indicator.set_status("connected")
            self.db_status_label.setText("Connected")
            self.db_status_label.setProperty("statusLabel", "good")
        elif status == "error":
            self.db_status_indicator.set_status("error", status_data.get("error", ""))
            self.db_status_label.setText("Error")
            self.db_status_label.setProperty("statusLabel", "error")
        else:
            self.db_status_indicator.set_status("unknown")
            self.db_status_label.setText("Unknown")
            self.db_status_label.setProperty("statusLabel", "neutral")
            
        # Force style refresh
        self.db_status_label.style().unpolish(self.db_status_label)
        self.db_status_label.style().polish(self.db_status_label)
        
    def update_api_status(self, status_data):
        """Update API connection status display"""
        status = status_data.get("status", "unknown")
        
        if status == "connected":
            self.api_status_indicator.set_status("connected")
            self.api_status_label.setText("Connected")
            self.api_status_label.setProperty("statusLabel", "good")
        elif status == "error":
            self.api_status_indicator.set_status("error", status_data.get("message", ""))
            self.api_status_label.setText("Error")
            self.api_status_label.setProperty("statusLabel", "error")
        else:
            self.api_status_indicator.set_status("unknown")
            self.api_status_label.setText("Unknown")
            self.api_status_label.setProperty("statusLabel", "neutral")
            
        # Force style refresh
        self.api_status_label.style().unpolish(self.api_status_label)
        self.api_status_label.style().polish(self.api_status_label)
        
    def update_buffer_status(self, status_data):
        """Update buffer status display"""
        count = status_data.get("count", 0)
        max_count = status_data.get("max", 100)
        status = status_data.get("status", "unknown")
        
        # Determine status based on buffer fullness
        if status == "full":
            self.buffer_status_indicator.set_status("error", "Buffer is full")
            self.buffer_status_label.setText(f"Full ({count}/{max_count})")
            self.buffer_status_label.setProperty("statusLabel", "error")
        elif count > max_count * 0.8:
            self.buffer_status_indicator.set_status("warning", "Buffer is nearly full")
            self.buffer_status_label.setText(f"Warning ({count}/{max_count})")
            self.buffer_status_label.setProperty("statusLabel", "warning")
        elif count > 0:
            self.buffer_status_indicator.set_status("connected", "Buffer has pending items")
            self.buffer_status_label.setText(f"Active ({count}/{max_count})")
            self.buffer_status_label.setProperty("statusLabel", "warning")
        else:
            self.buffer_status_indicator.set_status("connected", "Buffer is empty")
            self.buffer_status_label.setText("Empty")
            self.buffer_status_label.setProperty("statusLabel", "good")
            
        # Force style refresh
        self.buffer_status_label.style().unpolish(self.buffer_status_label)
        self.buffer_status_label.style().polish(self.buffer_status_label)
        
    def test_db_connection(self):
        """Test database connection and update status"""
        self.test_db_button.setEnabled(False)
        self.db_status_label.setText("Testing...")
        
        # Run test in a separate thread to avoid freezing UI
        def run_test():
            status = api_core.test_db_connection()
            # Use invokeMethod to safely update UI from another thread
            from PyQt5.QtCore import QMetaObject, Qt, Q_ARG
            QMetaObject.invokeMethod(self, "update_db_status", 
                                    Qt.QueuedConnection,
                                    Q_ARG(dict, status))
            QMetaObject.invokeMethod(self.test_db_button, "setEnabled", 
                                    Qt.QueuedConnection,
                                    Q_ARG(bool, True))
                                    
        threading.Thread(target=run_test, daemon=True).start()
        
    def test_api_connection(self):
        """Test API connection and update status"""
        self.test_api_button.setEnabled(False)
        self.api_status_label.setText("Testing...")
        
        # Run test in a separate thread to avoid freezing UI
        def run_test():
            status = api_core.test_api_connection()
            # Use invokeMethod to safely update UI from another thread
            from PyQt5.QtCore import QMetaObject, Qt, Q_ARG
            QMetaObject.invokeMethod(self, "update_api_status", 
                                    Qt.QueuedConnection,
                                    Q_ARG(dict, status))
            QMetaObject.invokeMethod(self.test_api_button, "setEnabled", 
                                    Qt.QueuedConnection,
                                    Q_ARG(bool, True))
                                    
        threading.Thread(target=run_test, daemon=True).start()

class BufferStatusPanel(QFrame):
    """Widget for displaying and managing buffer status"""
    
    process_buffer_clicked = pyqtSignal()
    clear_buffer_clicked = pyqtSignal()
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("dashboardCard")
        
        # Main layout
        layout = QVBoxLayout(self)
        
        # Title
        title = QLabel("Buffer Status")
        title.setObjectName("cardTitle")
        layout.addWidget(title)
        
        # Buffer gauge
        self.buffer_gauge = BufferGauge()
        layout.addWidget(self.buffer_gauge)
        
        # Buffer info panel
        info_layout = QHBoxLayout()
        
        # Buffer status
        self.buffer_status = QLabel("No data in buffer")
        self.buffer_status.setObjectName("statusLabel")
        self.buffer_status.setProperty("statusLabel", "good")
        info_layout.addWidget(self.buffer_status, 1)
        
        # API status
        self.api_status = QLabel("API Active")
        self.api_status.setObjectName("statusLabel")
        self.api_status.setProperty("statusLabel", "good")
        info_layout.addWidget(self.api_status)
        
        layout.addLayout(info_layout)
        
        # Buttons
        button_layout = QHBoxLayout()
        
        self.process_button = QPushButton("Process Buffer")
        self.process_button.setProperty("success", "true")
        self.clear_button = QPushButton("Clear Buffer")
        self.clear_button.setProperty("danger", "true")
        
        button_layout.addWidget(self.process_button)
        button_layout.addWidget(self.clear_button)
        
        layout.addLayout(button_layout)
        
        # Connect signals
        self.process_button.clicked.connect(self.process_buffer_clicked)
        self.clear_button.clicked.connect(self.clear_buffer_clicked)
        
        # Set initial state
        self.update_buffer_state({"buffer_count": 0, "buffer_full": False, "api_paused": False})
        
    def update_buffer_state(self, buffer_stats):
        """Update the buffer status display with current stats
        
        Args:
            buffer_stats (dict): Buffer statistics from api_core.get_buffer_stats()
        """
        buffer_count = buffer_stats.get("buffer_count", 0)
        buffer_full = buffer_stats.get("buffer_full", False)
        api_paused = buffer_stats.get("api_paused", False)
        
        # Update gauge
        self.buffer_gauge.set_values(buffer_count, api_core.MAX_BUFFER_SIZE)
        
        # Update buffer status text
        if buffer_count == 0:
            self.buffer_status.setText("No data in buffer")
            self.buffer_status.setProperty("statusLabel", "good")
        elif buffer_full:
            self.buffer_status.setText(f"Buffer FULL ({buffer_count} items)")
            self.buffer_status.setProperty("statusLabel", "error")
        elif buffer_count > api_core.MAX_BUFFER_SIZE * 0.8:
            self.buffer_status.setText(f"Buffer nearly full ({buffer_count} items)")
            self.buffer_status.setProperty("statusLabel", "warning")
        else:
            self.buffer_status.setText(f"Buffer contains {buffer_count} items")
            self.buffer_status.setProperty("statusLabel", "neutral")
            
        # Update API status
        if api_paused:
            self.api_status.setText("API PAUSED")
            self.api_status.setProperty("statusLabel", "error")
        else:
            self.api_status.setText("API Active")
            self.api_status.setProperty("statusLabel", "good")
            
        # Update button states
        self.process_button.setEnabled(buffer_count > 0)
        self.clear_button.setEnabled(buffer_count > 0)
        
        # Force style refresh for labels
        self.buffer_status.style().unpolish(self.buffer_status)
        self.buffer_status.style().polish(self.buffer_status)
        self.api_status.style().unpolish(self.api_status)
        self.api_status.style().polish(self.api_status)

class DashboardWidget(QWidget):
    """Main dashboard widget showing system status"""
    
    process_buffer_requested = pyqtSignal()
    clear_buffer_requested = pyqtSignal()
    
    def __init__(self, parent=None):
        super().__init__(parent)
        
        # Main layout
        layout = QVBoxLayout(self)
        
        # Dashboard title
        title = QLabel("System Dashboard")
        title.setProperty("sectionHeader", "true")
        layout.addWidget(title)
        
        # Top row with status cards
        top_row = QHBoxLayout()
        
        # Processed count card
        self.processed_card = StatusCard("Processed Records", "0", "Today: 0")
        top_row.addWidget(self.processed_card)
        
        # Rejected count card
        self.rejected_card = StatusCard("Rejected Records", "0", "Today: 0")
        top_row.addWidget(self.rejected_card)
        
        # Last update card
        self.last_update_card = StatusCard("Last Update", "Never", "")
        top_row.addWidget(self.last_update_card)
        
        layout.addLayout(top_row)
        
        # Middle row with connection status and buffer status
        middle_row = QHBoxLayout()
        
        # Connection status panel
        self.connection_panel = ConnectionStatusPanel()
        middle_row.addWidget(self.connection_panel)
        
        # Buffer status panel
        self.buffer_panel = BufferStatusPanel()
        middle_row.addWidget(self.buffer_panel)
        
        layout.addLayout(middle_row)
        
        # Bottom row with chart
        bottom_row = QVBoxLayout()
        
        chart_title = QLabel("API Data Processing History")
        chart_title.setProperty("sectionHeader", "true")
        bottom_row.addWidget(chart_title)
        
        self.api_chart = APIDataChart(self, width=8, height=3)
        bottom_row.addWidget(self.api_chart)
        
        layout.addLayout(bottom_row)
        
        # Add stretcher to fill any remaining space
        layout.addStretch()
        
        # Connect signals
        self.buffer_panel.process_buffer_clicked.connect(self.process_buffer_requested)
        self.buffer_panel.clear_buffer_clicked.connect(self.clear_buffer_requested)
        
        # Setup update timer for stats
        self.stats_timer = QTimer(self)
        self.stats_timer.timeout.connect(self.update_dashboard_stats)
        self.stats_timer.start(10000)  # Update every 10 seconds
        
        # Immediately load stats
        self.update_dashboard_stats()
        
    def update_dashboard_stats(self):
        """Update all dashboard statistics"""
        # Run in background thread to avoid freezing UI
        def update_stats():
            try:
                # Get system stats from database
                stats = api_core.get_system_stats()
                
                # Get buffer stats
                buffer_stats = api_core.get_buffer_stats()
                
                # Get API history data
                api_history = api_core.get_daily_api_stats(7)
                
                # Update UI on main thread
                from PyQt5.QtCore import QMetaObject, Qt
                
                # Update cards
                QMetaObject.invokeMethod(self, "update_stat_cards", 
                                        Qt.QueuedConnection,
                                        Q_ARG(dict, stats))
                                        
                # Update buffer panel
                QMetaObject.invokeMethod(self, "update_buffer_panel", 
                                        Qt.QueuedConnection,
                                        Q_ARG(dict, buffer_stats))
                                        
                # Update connection panel - buffer status
                QMetaObject.invokeMethod(self.connection_panel, "update_buffer_status", 
                                        Qt.QueuedConnection,
                                        Q_ARG(dict, {
                                            "count": buffer_stats.get("buffer_count", 0),
                                            "max": api_core.MAX_BUFFER_SIZE,
                                            "status": "full" if buffer_stats.get("buffer_full", False) else "ok"
                                        }))
                                        
                # Update chart
                QMetaObject.invokeMethod(self, "update_chart", 
                                        Qt.QueuedConnection,
                                        Q_ARG(list, api_history))
                                        
            except Exception as e:
                api_core.log_message(f"Error updating dashboard stats: {e}", "ERROR")
                
        threading.Thread(target=update_stats, daemon=True).start()
        
    def update_stat_cards(self, stats):
        """Update the dashboard statistic cards
        
        Args:
            stats (dict): System statistics
        """
        # Update processed records card
        self.processed_card.update_value(
            stats.get("terminal_data_count", 0),
            f"Today: {stats.get('today_terminal_count', 0)}"
        )
        
        # Update rejected records card
        self.rejected_card.update_value(
            stats.get("rejected_data_count", 0),
            f"Today: {stats.get('today_rejected_count', 0)}"
        )
        
        # Update last update card
        last_update = stats.get("last_terminal_data", "Never")
        if last_update != "Never":
            self.last_update_card.update_value(
                last_update,
                "Last record added"
            )
        else:
            self.last_update_card.update_value("Never", "")
            
    def update_buffer_panel(self, buffer_stats):
        """Update the buffer status panel
        
        Args:
            buffer_stats (dict): Buffer statistics
        """
        self.buffer_panel.update_buffer_state(buffer_stats)
        
    def update_chart(self, api_history):
        """Update the API data chart
        
        Args:
            api_history (list): API history data
        """
        self.api_chart.plot_daily_data(api_history)
        
    def handle_status_update(self, status_data):
        """Handle status update from the API core
        
        Args:
            status_data (dict): Status update data
        """
        update_type = status_data.get("type", "")
        data = status_data.get("data", {})
        
        if update_type == "db_status":
            self.connection_panel.update_db_status(data)
        elif update_type == "api_status":
            self.connection_panel.update_api_status(data)
        elif update_type == "buffer_update":
            self.connection_panel.update_buffer_status(data)
            self.buffer_panel.update_buffer_state({
                "buffer_count": data.get("count", 0),
                "buffer_full": data.get("count", 0) >= data.get("max", 100),
                "api_paused": api_core.API_PAUSED
            })
        elif update_type == "buffer_alert":
            self.connection_panel.update_buffer_status(data)
            self.buffer_panel.update_buffer_state({
                "buffer_count": data.get("count", 0),
                "buffer_full": data.get("status", "") == "full",
                "api_paused": api_core.API_PAUSED
            })
