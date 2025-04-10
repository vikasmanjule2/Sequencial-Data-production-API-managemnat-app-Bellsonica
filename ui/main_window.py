"""
Main Window for Bellsonica API Manager
"""
from PyQt5.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
                             QTabWidget, QLabel, QPushButton, QStatusBar, 
                             QMessageBox, QAction, QMenu, QToolBar, QApplication)
from PyQt5.QtCore import Qt, pyqtSignal, pyqtSlot, QSize, QTimer
from PyQt5.QtGui import QIcon, QFont

import api_core
import threading
from datetime import datetime

# Import UI widgets
from ui.dashboard_widget import DashboardWidget
from ui.terminal_data_widget import TerminalDataWidget
from ui.buffer_management_widget import BufferManagementWidget
from ui.settings_widget import SettingsWidget

class MainWindow(QMainWindow):
    """Main application window for the API Manager"""
    
    # Signal for status updates that can be safely emitted from any thread
    status_update_signal = pyqtSignal(dict)
    
    def __init__(self, app_version="1.0.0", parent=None):
        super().__init__(parent)
        
        # Store version info
        self.app_version = app_version
        
        # Configure window
        self.setWindowTitle("Bellsonica API Manager")
        self.setMinimumSize(1024, 768)
        self.resize(1200, 800)
        
        # Initialize UI
        self._setup_ui()
        
        # Connect signals
        self.status_update_signal.connect(self._process_status_update)
        
        # Start background tasks
        self._start_background_tasks()
        
    def _setup_ui(self):
        """Set up the main window UI components"""
        # Central widget
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # Main layout
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(10, 10, 10, 10)
        
        # Header section
        header_layout = QVBoxLayout()
        
        # Main title
        title_label = QLabel("Bellsonica API Manager")
        title_label.setObjectName("headerLabel")
        header_layout.addWidget(title_label)
        
        # Subtitle
        subtitle_label = QLabel("Data Management System")
        subtitle_label.setObjectName("subheaderLabel")
        header_layout.addWidget(subtitle_label)
        
        main_layout.addLayout(header_layout)
        
        # Tab widget for main content
        self.tab_widget = QTabWidget()
        self.tab_widget.setTabPosition(QTabWidget.North)
        self.tab_widget.setDocumentMode(True)
        
        # Create tab content
        self.dashboard_widget = DashboardWidget()
        self.terminal_data_widget = TerminalDataWidget()
        self.buffer_management_widget = BufferManagementWidget()
        self.settings_widget = SettingsWidget()
        
        # Add tabs
        self.tab_widget.addTab(self.dashboard_widget, "Dashboard")
        self.tab_widget.addTab(self.terminal_data_widget, "Terminal Data")
        self.tab_widget.addTab(self.buffer_management_widget, "Buffer Management")
        self.tab_widget.addTab(self.settings_widget, "Settings")
        
        main_layout.addWidget(self.tab_widget, 1)  # 1 = stretch factor
        
        # Status bar
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        
        # Status bar elements
        self.db_status_label = QLabel("DB: Unknown")
        self.db_status_label.setProperty("statusLabel", "true")
        self.status_bar.addPermanentWidget(self.db_status_label)
        
        self.api_status_label = QLabel("API: Unknown")
        self.api_status_label.setProperty("statusLabel", "true")
        self.status_bar.addPermanentWidget(self.api_status_label)
        
        self.buffer_status_label = QLabel("Buffer: Unknown")
        self.buffer_status_label.setProperty("statusLabel", "true")
        self.status_bar.addPermanentWidget(self.buffer_status_label)
        
        # Version info in status bar
        self.status_bar.addPermanentWidget(QLabel(f"v{self.app_version}"))
        
        # Setup toolbar
        self._setup_toolbar()
        
        # Setup menu
        self._setup_menu()
        
        # Connect signals from widgets
        self.dashboard_widget.process_buffer_requested.connect(self._process_buffer)
        self.dashboard_widget.clear_buffer_requested.connect(self._clear_buffer)
        self.buffer_management_widget.refresh_requested.connect(self._refresh_buffer_stats)
        
    def _setup_toolbar(self):
        """Set up the application toolbar"""
        toolbar = QToolBar("Main Toolbar")
        toolbar.setMovable(False)
        toolbar.setIconSize(QSize(24, 24))
        toolbar.setToolButtonStyle(Qt.ToolButtonTextUnderIcon)
        self.addToolBar(toolbar)
        
        # Refresh action
        refresh_action = QAction("Refresh", self)
        refresh_action.setStatusTip("Refresh current view")
        refresh_action.triggered.connect(self._refresh_current_view)
        toolbar.addAction(refresh_action)
        
        toolbar.addSeparator()
        
        # Process buffer action
        process_buffer_action = QAction("Process Buffer", self)
        process_buffer_action.setStatusTip("Process all buffered data")
        process_buffer_action.triggered.connect(self._process_buffer)
        toolbar.addAction(process_buffer_action)
        
        # Test connections action
        test_connections_action = QAction("Test Connections", self)
        test_connections_action.setStatusTip("Test database and API connections")
        test_connections_action.triggered.connect(self._test_connections)
        toolbar.addAction(test_connections_action)
        
        toolbar.addSeparator()
        
        # Settings action
        settings_action = QAction("Settings", self)
        settings_action.setStatusTip("Open settings")
        settings_action.triggered.connect(lambda: self.tab_widget.setCurrentWidget(self.settings_widget))
        toolbar.addAction(settings_action)
        
        # Help action
        help_action = QAction("Help", self)
        help_action.setStatusTip("Show help")
        help_action.triggered.connect(self._show_help)
        toolbar.addAction(help_action)
        
    def _setup_menu(self):
        """Set up the application menu"""
        menu_bar = self.menuBar()
        
        # File menu
        file_menu = menu_bar.addMenu("&File")
        
        refresh_action = QAction("&Refresh", self)
        refresh_action.setShortcut("F5")
        refresh_action.triggered.connect(self._refresh_current_view)
        file_menu.addAction(refresh_action)
        
        file_menu.addSeparator()
        
        exit_action = QAction("E&xit", self)
        exit_action.setShortcut("Alt+F4")
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)
        
        # Tools menu
        tools_menu = menu_bar.addMenu("&Tools")
        
        process_buffer_action = QAction("&Process Buffer", self)
        process_buffer_action.triggered.connect(self._process_buffer)
        tools_menu.addAction(process_buffer_action)
        
        clear_buffer_action = QAction("&Clear Buffer", self)
        clear_buffer_action.triggered.connect(self._clear_buffer)
        tools_menu.addAction(clear_buffer_action)
        
        tools_menu.addSeparator()
        
        test_connections_action = QAction("&Test Connections", self)
        test_connections_action.triggered.connect(self._test_connections)
        tools_menu.addAction(test_connections_action)
        
        # View menu
        view_menu = menu_bar.addMenu("&View")
        
        dashboard_action = QAction("&Dashboard", self)
        dashboard_action.triggered.connect(lambda: self.tab_widget.setCurrentWidget(self.dashboard_widget))
        view_menu.addAction(dashboard_action)
        
        terminal_data_action = QAction("&Terminal Data", self)
        terminal_data_action.triggered.connect(lambda: self.tab_widget.setCurrentWidget(self.terminal_data_widget))
        view_menu.addAction(terminal_data_action)
        
        buffer_management_action = QAction("&Buffer Management", self)
        buffer_management_action.triggered.connect(lambda: self.tab_widget.setCurrentWidget(self.buffer_management_widget))
        view_menu.addAction(buffer_management_action)
        
        settings_action = QAction("&Settings", self)
        settings_action.triggered.connect(lambda: self.tab_widget.setCurrentWidget(self.settings_widget))
        view_menu.addAction(settings_action)
        
        # Help menu
        help_menu = menu_bar.addMenu("&Help")
        
        help_action = QAction("&Help Contents", self)
        help_action.triggered.connect(self._show_help)
        help_menu.addAction(help_action)
        
        help_menu.addSeparator()
        
        about_action = QAction("&About", self)
        about_action.triggered.connect(self._show_about)
        help_menu.addAction(about_action)
        
    def _start_background_tasks(self):
        """Start background monitoring tasks"""
        # Schedule periodic status updates
        self.status_timer = QTimer(self)
        self.status_timer.timeout.connect(self._update_status)
        self.status_timer.start(30000)  # Update every 30 seconds
        
        # Immediately update status
        QTimer.singleShot(1000, self._update_status)
        
    def _update_status(self):
        """Update status information"""
        # Run in background thread to avoid freezing UI
        threading.Thread(target=self._update_status_thread, daemon=True).start()
        
    def _update_status_thread(self):
        """Background thread for status updates"""
        try:
            # Test database connection
            db_status = api_core.test_db_connection()
            self.status_update_signal.emit({
                "type": "db_status",
                "data": db_status
            })
            
            # Test API connection
            api_status = api_core.test_api_connection()
            self.status_update_signal.emit({
                "type": "api_status",
                "data": api_status
            })
            
            # Get buffer stats
            buffer_stats = api_core.get_buffer_stats()
            self.status_update_signal.emit({
                "type": "buffer_update",
                "data": {
                    "count": buffer_stats.get("buffer_count", 0),
                    "max": api_core.MAX_BUFFER_SIZE,
                    "status": "full" if buffer_stats.get("buffer_full", False) else "ok"
                }
            })
        except Exception as e:
            api_core.log_message(f"Error updating status: {e}", "ERROR")
            
    @pyqtSlot(dict)
    def _process_status_update(self, status_data):
        """Process status updates from background threads"""
        update_type = status_data.get("type", "")
        data = status_data.get("data", {})
        
        if update_type == "db_status":
            # Update DB status in status bar
            status = data.get("status", "unknown")
            if status == "connected":
                self.db_status_label.setText("DB: Connected")
                self.db_status_label.setProperty("statusLabel", "good")
            elif status == "error":
                self.db_status_label.setText("DB: Error")
                self.db_status_label.setProperty("statusLabel", "error")
                self.db_status_label.setToolTip(data.get("error", "Unknown error"))
            else:
                self.db_status_label.setText("DB: Unknown")
                self.db_status_label.setProperty("statusLabel", "neutral")
                
            # Force style refresh
            self.db_status_label.style().unpolish(self.db_status_label)
            self.db_status_label.style().polish(self.db_status_label)
            
        elif update_type == "api_status":
            # Update API status in status bar
            status = data.get("status", "unknown")
            if status == "connected":
                self.api_status_label.setText("API: Connected")
                self.api_status_label.setProperty("statusLabel", "good")
            elif status == "error":
                self.api_status_label.setText("API: Error")
                self.api_status_label.setProperty("statusLabel", "error")
                self.api_status_label.setToolTip(data.get("message", "Unknown error"))
            else:
                self.api_status_label.setText("API: Unknown")
                self.api_status_label.setProperty("statusLabel", "neutral")
                
            # Force style refresh
            self.api_status_label.style().unpolish(self.api_status_label)
            self.api_status_label.style().polish(self.api_status_label)
            
        elif update_type == "buffer_update" or update_type == "buffer_alert":
            # Update buffer status in status bar
            count = data.get("count", 0)
            max_count = data.get("max", 100)
            status = data.get("status", "unknown")
            
            if status == "full":
                self.buffer_status_label.setText(f"Buffer: Full ({count}/{max_count})")
                self.buffer_status_label.setProperty("statusLabel", "error")
            elif count > max_count * 0.8:
                self.buffer_status_label.setText(f"Buffer: Warning ({count}/{max_count})")
                self.buffer_status_label.setProperty("statusLabel", "warning")
            elif count > 0:
                self.buffer_status_label.setText(f"Buffer: {count} items")
                self.buffer_status_label.setProperty("statusLabel", "warning")
            else:
                self.buffer_status_label.setText("Buffer: Empty")
                self.buffer_status_label.setProperty("statusLabel", "good")
                
            # Force style refresh
            self.buffer_status_label.style().unpolish(self.buffer_status_label)
            self.buffer_status_label.style().polish(self.buffer_status_label)
            
        # Forward status updates to the dashboard
        current_widget = self.tab_widget.currentWidget()
        if current_widget == self.dashboard_widget:
            self.dashboard_widget.handle_status_update(status_data)
            
    def _refresh_current_view(self):
        """Refresh the currently active tab"""
        current_tab = self.tab_widget.currentWidget()
        
        if current_tab == self.dashboard_widget:
            self.dashboard_widget.update_dashboard_stats()
        elif current_tab == self.terminal_data_widget:
            current_data_tab = self.terminal_data_widget.tab_widget.currentWidget()
            if hasattr(current_data_tab, 'refresh_data'):
                current_data_tab.refresh_data()
        elif current_tab == self.buffer_management_widget:
            self.buffer_management_widget.refresh_buffer_data()
        elif current_tab == self.settings_widget:
            self.settings_widget.load_current_settings()
            
    def _process_buffer(self):
        """Process all buffered data"""
        # Show confirmation dialog
        reply = QMessageBox.question(
            self, 
            "Process Buffer",
            "Process all buffered data items?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        
        if reply != QMessageBox.Yes:
            return
            
        # Run processing in background thread
        self.status_bar.showMessage("Processing buffer...")
        QApplication.setOverrideCursor(Qt.WaitCursor)
        
        def process_thread():
            try:
                result = api_core.process_all_buffer_files()
                
                # Update UI on main thread
                from PyQt5.QtCore import QMetaObject, Qt, Q_ARG
                QMetaObject.invokeMethod(self, "_buffer_processing_complete", 
                                        Qt.QueuedConnection,
                                        Q_ARG(dict, result))
            except Exception as e:
                api_core.log_message(f"Error processing buffer: {e}", "ERROR")
                
                # Update UI on main thread
                from PyQt5.QtCore import QMetaObject, Qt, Q_ARG
                QMetaObject.invokeMethod(self, "_buffer_processing_error", 
                                        Qt.QueuedConnection,
                                        Q_ARG(str, str(e)))
                                        
        threading.Thread(target=process_thread, daemon=True).start()
        
    @pyqtSlot(dict)
    def _buffer_processing_complete(self, result):
        """Handle completion of buffer processing"""
        QApplication.restoreOverrideCursor()
        
        success_count = result.get("success_count", 0)
        fail_count = result.get("fail_count", 0)
        total = result.get("total", 0)
        
        # Show result message
        if total == 0:
            QMessageBox.information(self, "Buffer Processing",
                                  "No buffer files found to process.")
        elif fail_count == 0:
            QMessageBox.information(self, "Buffer Processing",
                                  f"Successfully processed all {total} buffer files.")
        else:
            QMessageBox.warning(self, "Buffer Processing",
                               f"Processing complete with issues.\n\n"
                               f"Successfully processed: {success_count}\n"
                               f"Failed to process: {fail_count}\n"
                               f"Total files: {total}")
            
        self.status_bar.showMessage(f"Buffer processing complete. Success: {success_count}, Failed: {fail_count}", 5000)
        
        # Refresh buffer stats
        self._refresh_buffer_stats()
        
    @pyqtSlot(str)
    def _buffer_processing_error(self, error_message):
        """Handle error during buffer processing"""
        QApplication.restoreOverrideCursor()
        
        QMessageBox.critical(self, "Buffer Processing Error",
                           f"An error occurred while processing buffer:\n\n{error_message}")
        
        self.status_bar.showMessage(f"Buffer processing failed: {error_message}", 5000)
        
    def _clear_buffer(self):
        """Clear all buffered data"""
        # Show confirmation dialog
        reply = QMessageBox.question(
            self, 
            "Clear Buffer",
            "This will delete all buffered data items.\nThis action cannot be undone.\n\nContinue?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        
        if reply != QMessageBox.Yes:
            return
            
        # Show second confirmation for destructive action
        reply = QMessageBox.warning(
            self, 
            "Confirm Clear Buffer",
            "ARE YOU SURE? All buffered data will be permanently DELETED!",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        
        if reply != QMessageBox.Yes:
            return
            
        # Run clear operation in background thread
        self.status_bar.showMessage("Clearing buffer...")
        QApplication.setOverrideCursor(Qt.WaitCursor)
        
        def clear_thread():
            try:
                # Get list of buffer files
                import os
                from pathlib import Path
                
                deleted_count = 0
                
                # Clear main buffer
                if Path(api_core.BUFFER_DIR).exists():
                    buffer_files = list(Path(api_core.BUFFER_DIR).glob(f"{api_core.BUFFER_FILE_PREFIX}*"))
                    for file_path in buffer_files:
                        try:
                            os.remove(file_path)
                            deleted_count += 1
                        except Exception as e:
                            api_core.log_message(f"Error deleting buffer file {file_path}: {e}", "ERROR")
                
                # Clear backup buffer
                if Path(api_core.BACKUP_BUFFER_DIR).exists():
                    backup_files = list(Path(api_core.BACKUP_BUFFER_DIR).glob(f"{api_core.BUFFER_FILE_PREFIX}*"))
                    for file_path in backup_files:
                        try:
                            os.remove(file_path)
                            deleted_count += 1
                        except Exception as e:
                            api_core.log_message(f"Error deleting backup buffer file {file_path}: {e}", "ERROR")
                
                # Update UI on main thread
                from PyQt5.QtCore import QMetaObject, Qt, Q_ARG
                QMetaObject.invokeMethod(self, "_buffer_clearing_complete", 
                                        Qt.QueuedConnection,
                                        Q_ARG(int, deleted_count))
            except Exception as e:
                api_core.log_message(f"Error clearing buffer: {e}", "ERROR")
                
                # Update UI on main thread
                from PyQt5.QtCore import QMetaObject, Qt, Q_ARG
                QMetaObject.invokeMethod(self, "_buffer_clearing_error", 
                                        Qt.QueuedConnection,
                                        Q_ARG(str, str(e)))
                                        
        threading.Thread(target=clear_thread, daemon=True).start()
        
    @pyqtSlot(int)
    def _buffer_clearing_complete(self, deleted_count):
        """Handle completion of buffer clearing"""
        QApplication.restoreOverrideCursor()
        
        QMessageBox.information(self, "Buffer Cleared",
                              f"Successfully deleted {deleted_count} buffer files.")
        
        self.status_bar.showMessage(f"Buffer cleared: {deleted_count} files deleted", 5000)
        
        # Refresh buffer stats
        self._refresh_buffer_stats()
        
    @pyqtSlot(str)
    def _buffer_clearing_error(self, error_message):
        """Handle error during buffer clearing"""
        QApplication.restoreOverrideCursor()
        
        QMessageBox.critical(self, "Buffer Clearing Error",
                           f"An error occurred while clearing buffer:\n\n{error_message}")
        
        self.status_bar.showMessage(f"Buffer clearing failed: {error_message}", 5000)
        
    def _refresh_buffer_stats(self):
        """Refresh buffer statistics"""
        # Update dashboard
        if self.tab_widget.currentWidget() == self.dashboard_widget:
            self.dashboard_widget.update_dashboard_stats()
            
        # Update buffer management widget
        if self.tab_widget.currentWidget() == self.buffer_management_widget:
            self.buffer_management_widget.refresh_buffer_data()
            
        # Update status
        self._update_status()
        
    def _test_connections(self):
        """Test database and API connections"""
        self.status_bar.showMessage("Testing connections...")
        QApplication.setOverrideCursor(Qt.WaitCursor)
        
        def test_thread():
            try:
                # Test database
                db_status = api_core.test_db_connection()
                
                # Test API
                api_status = api_core.test_api_connection()
                
                # Update UI on main thread
                from PyQt5.QtCore import QMetaObject, Qt, Q_ARG
                QMetaObject.invokeMethod(self, "_connection_test_complete", 
                                        Qt.QueuedConnection,
                                        Q_ARG(dict, db_status),
                                        Q_ARG(dict, api_status))
            except Exception as e:
                api_core.log_message(f"Error testing connections: {e}", "ERROR")
                
                # Update UI on main thread
                from PyQt5.QtCore import QMetaObject, Qt, Q_ARG
                QMetaObject.invokeMethod(self, "_connection_test_error", 
                                        Qt.QueuedConnection,
                                        Q_ARG(str, str(e)))
                                        
        threading.Thread(target=test_thread, daemon=True).start()
        
    @pyqtSlot(dict, dict)
    def _connection_test_complete(self, db_status, api_status):
        """Handle completion of connection tests"""
        QApplication.restoreOverrideCursor()
        self.status_bar.showMessage("Connection tests complete", 5000)
        
        # Update status display
        self.status_update_signal.emit({
            "type": "db_status",
            "data": db_status
        })
        
        self.status_update_signal.emit({
            "type": "api_status",
            "data": api_status
        })
        
        # Show results
        message = "Connection Test Results:\n\n"
        
        # DB status
        message += "Database: "
        if db_status.get("status") == "connected":
            message += "Connected\n"
            message += f"Server: {db_status.get('server')}\n"
            message += f"Database: {db_status.get('database')}\n"
            message += f"Version: {db_status.get('version')}\n"
        else:
            message += "Failed\n"
            message += f"Error: {db_status.get('error')}\n"
            
        message += "\n"
            
        # API status
        message += "API: "
        if api_status.get("status") == "connected":
            message += "Connected\n"
            message += f"Base URL: {api_status.get('base_url')}\n"
            message += f"Response Code: {api_status.get('response_code')}\n"
            message += f"Message: {api_status.get('message')}\n"
        else:
            message += "Failed\n"
            message += f"Error: {api_status.get('message')}\n"
            
        QMessageBox.information(self, "Connection Test Results", message)
        
    @pyqtSlot(str)
    def _connection_test_error(self, error_message):
        """Handle error during connection tests"""
        QApplication.restoreOverrideCursor()
        
        QMessageBox.critical(self, "Connection Test Error",
                           f"An error occurred while testing connections:\n\n{error_message}")
        
        self.status_bar.showMessage(f"Connection tests failed: {error_message}", 5000)
        
    def _show_help(self):
        """Show help dialog"""
        help_text = """
        <h2>Bellsonica API Manager Help</h2>
        
        <h3>Dashboard</h3>
        <p>The Dashboard provides an overview of system status, including:</p>
        <ul>
            <li>Record counts and statistics</li>
            <li>Connection status indicators</li>
            <li>Buffer status and controls</li>
            <li>Historical data processing chart</li>
        </ul>
        
        <h3>Terminal Data</h3>
        <p>View and search terminal data stored in the database:</p>
        <ul>
            <li>Browse processed records</li>
            <li>View rejected records with error details</li>
            <li>Search by PSN, VIN, or Model</li>
            <li>Page through large datasets</li>
        </ul>
        
        <h3>Buffer Management</h3>
        <p>Manage buffered data that is waiting to be processed:</p>
        <ul>
            <li>View the list of buffered files</li>
            <li>Process individual files or all files</li>
            <li>Delete individual files or clear the buffer</li>
            <li>View buffer file contents</li>
        </ul>
        
        <h3>Settings</h3>
        <p>Configure the application settings:</p>
        <ul>
            <li>API connection parameters</li>
            <li>Database connection settings</li>
            <li>Buffer management configuration</li>
        </ul>
        """
        
        QMessageBox.information(self, "Help", help_text)
        
    def _show_about(self):
        """Show about dialog"""
        about_text = f"""
        <h2>About Bellsonica API Manager</h2>
        <p>Version: {self.app_version}</p>
        <p>A modern application for managing the Bellsonica API data system.</p>
        <p>&copy; 2023 Bellsonica Corporation</p>
        """
        
        QMessageBox.about(self, "About", about_text)
        
    def handle_status_update(self, status_data):
        """Handle status updates from API core
        This method is called from background threads via callback
        """
        # Safely emit signal to be processed on main thread
        self.status_update_signal.emit(status_data)
        
    def closeEvent(self, event):
        """Handle window close event"""
        # Confirm exit
        reply = QMessageBox.question(
            self, 
            "Exit Confirmation",
            "Are you sure you want to exit the application?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            event.accept()
        else:
            event.ignore()
