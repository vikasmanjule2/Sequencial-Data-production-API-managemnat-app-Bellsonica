import sys
import logging
from PyQt5.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
    QTabWidget, QLabel, QPushButton, QStatusBar,
    QMessageBox, QToolBar, QAction, QMenu, QSplashScreen,
    QTabBar
)
from PyQt5.QtGui import QIcon, QPixmap, QFont, QColor
from PyQt5.QtCore import Qt, QSize, QTimer, pyqtSignal

from ui.dashboard_widget import DashboardWidget
from ui.terminal_data_widget import TerminalDataWidget
from ui.buffer_management_widget import BufferManagementWidget
from ui.settings_widget import SettingsWidget
from ui.log_screen_widget import LogScreenWidget
from ui.api_monitoring_widget import APIMonitoringWidget
from ui.styles import load_stylesheet, ICON_COLOR, PRIMARY_COLOR

from api_manager import APIManager
from database_manager import DatabaseManager
from email_notification_service import EmailNotificationService
from utils.constants import APP_NAME, VERSION



class CustomTabBar(QTabBar):
    def tabSizeHint(self, index):
        size = super().tabSizeHint(index)
        size.setWidth(200)  # Set a fixed width
        return size


class MainWindow(QMainWindow):
    
    # Signals
    connection_status_changed = pyqtSignal(bool)
    
    def __init__(self, logger=None):
        super().__init__()
        self.logger = logger or logging.getLogger(__name__)
        
        # Initialize managers
        self.db_manager = DatabaseManager(self.logger)
        self.api_manager = APIManager(self.db_manager, self.logger)
        self.email_service = EmailNotificationService(self.db_manager, self.api_manager, self.logger)

        self.email_service.start()
        
        # Set up UI
        self.setup_ui()
        
        # Connect signals
        self.connection_status_changed.connect(self.update_connection_status)
        
        # Start timers
        self.start_timers()
        
        # Initial check
        self.check_connection()
        
    def setup_ui(self):
        """Set up the main window UI"""
        # Set window properties
        self.setWindowTitle(f"{APP_NAME} v{VERSION}")
        self.setMinimumSize(1200, 800)
        
        # Apply stylesheet
        self.setStyleSheet(load_stylesheet())
        
        # Central widget
        central_widget = QWidget()
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        self.setCentralWidget(central_widget)
        
        # Create toolbar
        self.create_toolbar()
        
        # Create tab widget
        self.tab_widget = QTabWidget()
        self.tab_widget.setDocumentMode(False)
        self.tab_widget.setTabPosition(QTabWidget.North)
        self.tab_widget.setMovable(True)
        self.tab_widget.setUsesScrollButtons(True)
        self.tab_widget.setTabBar(CustomTabBar())
        
        # Add tabs
        self.dashboard_widget = DashboardWidget(self.api_manager, self.db_manager, self.logger)
        self.terminal_data_widget = TerminalDataWidget(self.db_manager, self.logger)
        self.buffer_management_widget = BufferManagementWidget(self.api_manager, self.logger)
        self.settings_widget = SettingsWidget(self.api_manager, self.db_manager, self.logger)
        self.log_screen_widget = LogScreenWidget(self.logger)
        self.api_monitoring_widget = APIMonitoringWidget(self.api_manager, self.logger)
        
        self.tab_widget.addTab(self.dashboard_widget, "Dashboard")
        self.tab_widget.addTab(self.terminal_data_widget, "Terminal Data")
        self.tab_widget.addTab(self.buffer_management_widget, "Buffer Management")
        self.tab_widget.addTab(self.api_monitoring_widget, "API Monitoring")
        self.tab_widget.addTab(self.log_screen_widget, "Logs")
        self.tab_widget.addTab(self.settings_widget, "Settings")
        
        main_layout.addWidget(self.tab_widget)
        
        # Create status bar
        self.create_status_bar()
        
    def create_toolbar(self):
        """Create the main toolbar"""
        toolbar = QToolBar("Main Toolbar")
        toolbar.setIconSize(QSize(24, 24))
        toolbar.setMovable(False)
        toolbar.setToolButtonStyle(Qt.ToolButtonTextUnderIcon)
        self.addToolBar(toolbar)
        
        # Refresh action
        refresh_action = QAction(QIcon(), "Refresh", self)
        refresh_action.triggered.connect(self.refresh_current_tab)
        toolbar.addAction(refresh_action)
        
        toolbar.addSeparator()
        
        # Connection status
        self.connection_action = QAction(QIcon(), "Connection", self)
        self.connection_action.setEnabled(False)
        toolbar.addAction(self.connection_action)
        
        # Add a spacer to push the help action to the right
        spacer = QWidget()
        spacer.setSizePolicy(1, 0)
        toolbar.addWidget(spacer)
        
        # Help action
        help_action = QAction(QIcon(), "Help", self)
        help_action.triggered.connect(self.show_help)
        toolbar.addAction(help_action)
        
    def create_status_bar(self):
        """Create the status bar"""
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        
        # Connection status label
        self.conn_status_label = QLabel("Connection: ")
        self.conn_status_value = QLabel("Checking...")
        self.conn_status_value.setStyleSheet("font-weight: bold;")
        
        # Buffer status label
        self.buffer_status_label = QLabel("Buffer: ")
        self.buffer_status_value = QLabel("0 files")
        
        # API status label
        self.api_status_label = QLabel("API: ")
        self.api_status_value = QLabel("Unknown")
        
        # Add permanent widgets to status bar
        self.status_bar.addPermanentWidget(self.conn_status_label)
        self.status_bar.addPermanentWidget(self.conn_status_value)
        self.status_bar.addPermanentWidget(QLabel(" | "))
        self.status_bar.addPermanentWidget(self.buffer_status_label)
        self.status_bar.addPermanentWidget(self.buffer_status_value)
        self.status_bar.addPermanentWidget(QLabel(" | "))
        self.status_bar.addPermanentWidget(self.api_status_label)
        self.status_bar.addPermanentWidget(self.api_status_value)
        
        # Set initial status message
        self.status_bar.showMessage("Ready")
        
    def start_timers(self):
        """Start all the timers for periodic updates"""
        # Timer for checking connection status
        self.conn_timer = QTimer(self)
        self.conn_timer.timeout.connect(self.check_connection)
        self.conn_timer.start(30000)  # Check every 30 seconds
        
        # Timer for updating buffer status
        self.buffer_timer = QTimer(self)
        self.buffer_timer.timeout.connect(self.update_buffer_status)
        self.buffer_timer.start(5000)  # Update every 5 seconds
        
    def check_connection(self):
        """Check database connection and update status"""
        try:
            # Try to get a connection
            conn = self.db_manager.get_connection()
            conn.close()
            
            # If we got here, connection is successful
            self.connection_status_changed.emit(True)
        except Exception as e:
            self.logger.error(f"Connection check failed: {e}")
            self.connection_status_changed.emit(False)
    
    def update_connection_status(self, connected):
        """Update the connection status indicators"""
        if connected:
            self.conn_status_value.setText("Connected")
            self.conn_status_value.setStyleSheet("color: green; font-weight: bold;")
            self.connection_action.setText("Connected")
            self.connection_action.setIcon(QIcon())
        else:
            self.conn_status_value.setText("Disconnected")
            self.conn_status_value.setStyleSheet("color: red; font-weight: bold;")
            self.connection_action.setText("Disconnected")
            self.connection_action.setIcon(QIcon())
    
    def update_buffer_status(self):
        """Update the buffer status in the status bar"""
        try:
            buffer_stats = self.api_manager.get_buffer_stats()
            self.buffer_status_value.setText(f"{buffer_stats['total_files']} files")
            
            # Update API status
            if buffer_stats['api_paused']:
                self.api_status_value.setText("Paused")
                self.api_status_value.setStyleSheet("color: orange; font-weight: bold;")
            else:
                self.api_status_value.setText("Active")
                self.api_status_value.setStyleSheet("color: green; font-weight: bold;")
                
            # Update dashboard with new buffer stats
            self.dashboard_widget.update_buffer_stats(buffer_stats)
            
        except Exception as e:
            self.logger.error(f"Error updating buffer status: {e}")
            self.buffer_status_value.setText("Error")
            self.buffer_status_value.setStyleSheet("color: red; font-weight: bold;")
    
    def refresh_current_tab(self):
        """Refresh the current tab's data"""
        current_widget = self.tab_widget.currentWidget()
        
        if hasattr(current_widget, 'refresh_data'):
            current_widget.refresh_data()
            self.status_bar.showMessage("Data refreshed", 3000)
        else:
            self.status_bar.showMessage("Cannot refresh this tab", 3000)
    
    def show_help(self):
        """Show the help dialog"""
        help_text = f"""
        <h3>{APP_NAME} v{VERSION}</h3>
        <p>This application provides an interface for the API data management system.</p>
        
        <h4>Dashboard</h4>
        <p>Provides an overview of system status, buffer usage, and database statistics.</p>
        
        <h4>Terminal Data</h4>
        <p>View and search terminal data entries in the database.</p>
        
        <h4>Buffer Management</h4>
        <p>Manage buffered data files and retry processing failed entries.</p>
        
        <h4>API Monitoring</h4>
        <p>Monitor API status, performance metrics, and recent API calls.</p>
        
        <h4>Logs</h4>
        <p>View application logs in real-time with filtering capabilities.</p>
        
        <h4>Settings</h4>
        <p>Configure application settings and connection parameters.</p>
        """
        
        QMessageBox.information(self, "Help", help_text)
    
    def cleanup(self):
        """Clean up resources before closing"""
        if self.api_monitoring_widget:
            self.api_monitoring_widget.cleanup()
        if self.api_manager:
            self.api_manager.stop_api_calling()
        if hasattr(self, "email_service") and self.email_service:
            try:
                self.email_service.stop()
            except Exception as e:
                self.logger.error(f"Error stopping EmailNotificationService: {e}")
                       
    def closeEvent(self, event):
        """Handle window close event"""
        self.cleanup()
        super().closeEvent(event)

    def update_status_cards(self):
        """Update status cards with current metrics"""
        try:
            if not self.api_manager:
                return
                
            # Get buffer stats
            buffer_stats = self.api_manager.get_buffer_stats()
            
            # Update buffer card
            self.buffer_size_label.setText(f"Buffer Size: {buffer_stats['total_files']}")
            if buffer_stats['api_paused']:
                self.buffer_status_label.setText("Status: Paused")
                self.buffer_status_label.setStyleSheet("color: orange")
            else:
                self.buffer_status_label.setText("Status: Active")
                self.buffer_status_label.setStyleSheet("color: green")
                
            # Update API status
            if self.api_manager.is_authenticated:
                self.api_status_label.setText("API Status: Connected")
                self.api_status_label.setStyleSheet("color: green")
            else:
                self.api_status_label.setText("API Status: Disconnected")
                self.api_status_label.setStyleSheet("color: red")
                
            # Update uptime
            uptime = self.api_manager.get_uptime()
            self.uptime_label.setText(f"Uptime: {uptime}")
            
            # Update last check time
            last_check = self.api_manager.get_last_check_time()
            self.last_check_label.setText(f"Last Check: {last_check}")
            
        except Exception as e:
            self.logger.error(f"Error updating status cards: {str(e)}")
