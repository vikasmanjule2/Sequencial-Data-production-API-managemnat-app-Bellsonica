"""
Settings Widget for configuring application settings
"""
from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
                            QPushButton, QLineEdit, QFormLayout, QGroupBox,
                            QSpinBox, QTextEdit, QTabWidget, QMessageBox,
                            QCheckBox, QComboBox, QFrame, QScrollArea,
                            QApplication)
from PyQt5.QtCore import Qt, pyqtSignal
import api_core
import threading
import os
import json

class SettingsWidget(QWidget):
    """Widget for configuring application settings"""
    
    settings_saved = pyqtSignal()
    
    def __init__(self, parent=None):
        super().__init__(parent)
        
        # Main layout
        layout = QVBoxLayout(self)
        
        # Title
        title = QLabel("Settings")
        title.setProperty("sectionHeader", "true")
        layout.addWidget(title)
        
        # Create tab widget for settings categories
        self.tab_widget = QTabWidget()
        self.tab_widget.setDocumentMode(True)
        
        # Create settings tabs
        self.api_settings_tab = APISettingsTab()
        self.db_settings_tab = DatabaseSettingsTab()
        self.buffer_settings_tab = BufferSettingsTab()
        
        # Add tabs to widget
        self.tab_widget.addTab(self.api_settings_tab, "API Settings")
        self.tab_widget.addTab(self.db_settings_tab, "Database Settings")
        self.tab_widget.addTab(self.buffer_settings_tab, "Buffer Settings")
        
        layout.addWidget(self.tab_widget)
        
        # Buttons section
        buttons_layout = QHBoxLayout()
        
        self.save_button = QPushButton("Save All Settings")
        self.save_button.setProperty("success", "true")
        self.save_button.clicked.connect(self.save_settings)
        buttons_layout.addWidget(self.save_button)
        
        self.reset_button = QPushButton("Reset to Defaults")
        self.reset_button.setProperty("danger", "true")
        self.reset_button.clicked.connect(self.reset_to_defaults)
        buttons_layout.addWidget(self.reset_button)
        
        buttons_layout.addStretch()
        
        self.refresh_button = QPushButton("Refresh")
        self.refresh_button.clicked.connect(self.load_current_settings)
        buttons_layout.addWidget(self.refresh_button)
        
        layout.addLayout(buttons_layout)
        
        # Status label
        self.status_label = QLabel("Ready")
        self.status_label.setFrameStyle(QFrame.Panel | QFrame.Sunken)
        layout.addWidget(self.status_label)
        
        # Load current settings
        self.load_current_settings()
        
    def load_current_settings(self):
        """Load current settings from API core"""
        self.status_label.setText("Loading settings...")
        QApplication.setOverrideCursor(Qt.WaitCursor)
        
        try:
            # Get current configuration
            config = api_core.get_current_config()
            
            # Load settings into each tab
            self.api_settings_tab.load_settings(config["api"])
            self.db_settings_tab.load_settings(config["database"])
            self.buffer_settings_tab.load_settings(config["api"])
            
            self.status_label.setText("Settings loaded successfully")
        except Exception as e:
            self.status_label.setText(f"Error loading settings: {e}")
            QMessageBox.critical(self, "Settings Error",
                               f"Failed to load current settings:\n\n{e}")
        finally:
            QApplication.restoreOverrideCursor()
        
    def save_settings(self):
        """Save settings from all tabs"""
        # Confirm
        reply = QMessageBox.question(
            self,
            "Save Settings",
            "Save all settings? This will update the application configuration.",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        
        if reply != QMessageBox.Yes:
            return
            
        # Show progress
        self.status_label.setText("Saving settings...")
        QApplication.setOverrideCursor(Qt.WaitCursor)
        
        try:
            # Collect settings from each tab
            api_settings = self.api_settings_tab.get_settings()
            db_settings = self.db_settings_tab.get_settings()
            buffer_settings = self.buffer_settings_tab.get_settings()
            
            # Combine buffer settings with API settings (they're stored together)
            api_settings.update(buffer_settings)
            
            # Update settings
            api_result = api_core.update_api_config(api_settings)
            db_result = api_core.update_db_config(db_settings)
            
            # Check results and show message
            if api_result and db_result:
                self.status_label.setText("Settings saved successfully")
                QMessageBox.information(self, "Settings Saved",
                                      "All settings have been saved successfully.\n\n"
                                      "Some settings may require restarting the application to take full effect.")
                                      
                # Emit signal that settings were saved
                self.settings_saved.emit()
            else:
                self.status_label.setText("Some settings could not be saved")
                QMessageBox.warning(self, "Settings Partially Saved",
                                   "Some settings could not be saved. Please check the logs for details.")
        except Exception as e:
            self.status_label.setText(f"Error saving settings: {e}")
            QMessageBox.critical(self, "Settings Error",
                               f"Failed to save settings:\n\n{e}")
        finally:
            QApplication.restoreOverrideCursor()
        
    def reset_to_defaults(self):
        """Reset all settings to default values"""
        # Confirm with double confirmation for potentially disruptive action
        reply = QMessageBox.question(
            self,
            "Reset Settings",
            "Reset all settings to default values?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        
        if reply != QMessageBox.Yes:
            return
            
        # Second confirmation
        reply = QMessageBox.warning(
            self,
            "Confirm Reset",
            "This will reset ALL settings to their default values.\nThis action cannot be undone.",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        
        if reply != QMessageBox.Yes:
            return
            
        # Set default values
        self.api_settings_tab.reset_to_defaults()
        self.db_settings_tab.reset_to_defaults()
        self.buffer_settings_tab.reset_to_defaults()
        
        self.status_label.setText("Settings reset to defaults (not saved yet)")

class APISettingsTab(QWidget):
    """Tab for API connection settings"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        
        # Create scrollable area for settings
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setFrameShape(QFrame.NoFrame)
        
        # Container widget for scroll area
        container = QWidget()
        
        # Main layout
        layout = QVBoxLayout(container)
        layout.setContentsMargins(0, 0, 0, 0)
        
        # API connection settings group
        api_group = QGroupBox("API Connection Settings")
        api_form = QFormLayout(api_group)
        
        # Base URL
        self.base_url_input = QLineEdit()
        self.base_url_input.setPlaceholderText("https://api.example.com/")
        api_form.addRow("Base URL:", self.base_url_input)
        
        # API Key
        self.api_key_input = QLineEdit()
        self.api_key_input.setPlaceholderText("Your API key")
        self.api_key_input.setEchoMode(QLineEdit.Password)
        api_form.addRow("API Key:", self.api_key_input)
        
        # User ID
        self.user_id_input = QLineEdit()
        self.user_id_input.setPlaceholderText("API user ID")
        api_form.addRow("User ID:", self.user_id_input)
        
        # Password
        self.password_input = QLineEdit()
        self.password_input.setPlaceholderText("API password")
        self.password_input.setEchoMode(QLineEdit.Password)
        api_form.addRow("Password:", self.password_input)
        
        # Vendor Code
        self.vendor_code_input = QLineEdit()
        self.vendor_code_input.setPlaceholderText("Vendor code")
        api_form.addRow("Vendor Code:", self.vendor_code_input)
        
        # Terminal IDs
        self.term_ids_input = QLineEdit()
        self.term_ids_input.setPlaceholderText("Terminal IDs")
        api_form.addRow("Terminal IDs:", self.term_ids_input)
        
        layout.addWidget(api_group)
        
        # Add info text
        info = QLabel(
            "Note: API credentials are sensitive information.\n"
            "Changes to these settings will take effect immediately for new requests."
        )
        info.setStyleSheet("color: #6c757d; font-style: italic;")
        layout.addWidget(info)
        
        # Test connection button
        test_layout = QHBoxLayout()
        test_layout.addStretch()
        
        self.test_button = QPushButton("Test API Connection")
        self.test_button.clicked.connect(self.test_connection)
        test_layout.addWidget(self.test_button)
        
        layout.addLayout(test_layout)
        
        # Add stretch to push everything up
        layout.addStretch()
        
        # Set container as scroll area widget
        scroll_area.setWidget(container)
        
        # Set scroll area as the main widget
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.addWidget(scroll_area)
        
    def load_settings(self, settings):
        """Load API settings into the form
        
        Args:
            settings (dict): API settings dictionary
        """
        self.base_url_input.setText(settings.get("base_url", ""))
        
        # Handle masked API key
        api_key = settings.get("api_key", "")
        if api_key and api_key.startswith("****"):
            self.api_key_input.setPlaceholderText("(API Key saved)")
            self.api_key_input.setText("")
        else:
            self.api_key_input.setText(api_key)
            
        self.user_id_input.setText(settings.get("user_id", ""))
        
        # Handle masked password
        password = settings.get("password", "")
        if password and password.startswith("****"):
            self.password_input.setPlaceholderText("(Password saved)")
            self.password_input.setText("")
        else:
            self.password_input.setText(password)
            
        self.vendor_code_input.setText(settings.get("vendor_code", ""))
        self.term_ids_input.setText(settings.get("term_ids", ""))
        
    def get_settings(self):
        """Get API settings from the form
        
        Returns:
            dict: API settings dictionary
        """
        settings = {
            "base_url": self.base_url_input.text().strip()
        }
        
        # Only include credentials if they're filled in (to avoid overwriting with blanks)
        api_key = self.api_key_input.text().strip()
        if api_key:
            settings["api_key"] = api_key
            
        user_id = self.user_id_input.text().strip()
        if user_id:
            settings["user_id"] = user_id
            
        password = self.password_input.text().strip()
        if password:
            settings["password"] = password
            
        vendor_code = self.vendor_code_input.text().strip()
        if vendor_code:
            settings["vendor_code"] = vendor_code
            
        term_ids = self.term_ids_input.text().strip()
        if term_ids:
            settings["term_ids"] = term_ids
            
        return settings
        
    def reset_to_defaults(self):
        """Reset API settings to default values"""
        self.base_url_input.setText("https://swift.maruti.co.in/VSMAPI/api/Services/")
        self.api_key_input.setText("9B3150E8-C35C-4BCE-BD0C-4D478E274827")
        self.user_id_input.setText("VSMA362")
        self.password_input.setText("A362#VSM123")
        self.vendor_code_input.setText("B507")
        self.term_ids_input.setText("VRW001")
        
    def test_connection(self):
        """Test the API connection with current settings"""
        # Show progress
        QApplication.setOverrideCursor(Qt.WaitCursor)
        self.test_button.setEnabled(False)
        self.test_button.setText("Testing...")
        
        # Create temporary settings
        temp_settings = self.get_settings()
        
        # Run test in background thread
        def test_thread():
            try:
                # Temporarily update settings for test
                api_core.update_api_config(temp_settings)
                
                # Test connection
                result = api_core.test_api_connection()
                
                # Update UI on main thread
                from PyQt5.QtCore import QMetaObject, Qt, Q_ARG
                QMetaObject.invokeMethod(self, "show_test_result", 
                                       Qt.QueuedConnection,
                                       Q_ARG(dict, result))
            except Exception as e:
                api_core.log_message(f"Error testing API connection: {e}", "ERROR")
                
                # Update UI on main thread
                from PyQt5.QtCore import QMetaObject, Qt, Q_ARG
                QMetaObject.invokeMethod(self, "show_test_error", 
                                       Qt.QueuedConnection,
                                       Q_ARG(str, str(e)))
                
        threading.Thread(target=test_thread, daemon=True).start()
        
    def show_test_result(self, result):
        """Show API connection test result
        
        Args:
            result (dict): Test result dictionary
        """
        QApplication.restoreOverrideCursor()
        self.test_button.setEnabled(True)
        self.test_button.setText("Test API Connection")
        
        status = result.get("status", "unknown")
        
        if status == "connected":
            QMessageBox.information(self, "API Connection Test",
                                   "API connection successful!\n\n"
                                   f"Base URL: {result.get('base_url')}\n"
                                   f"Response Code: {result.get('response_code')}\n"
                                   f"Message: {result.get('message')}")
        else:
            QMessageBox.critical(self, "API Connection Test",
                                "API connection failed!\n\n"
                                f"Error: {result.get('message')}\n"
                                f"HTTP Status: {result.get('http_status', 'N/A')}")
        
    def show_test_error(self, error_message):
        """Show error during API connection test
        
        Args:
            error_message (str): Error message
        """
        QApplication.restoreOverrideCursor()
        self.test_button.setEnabled(True)
        self.test_button.setText("Test API Connection")
        
        QMessageBox.critical(self, "API Connection Test Error",
                            f"Error testing API connection:\n\n{error_message}")

class DatabaseSettingsTab(QWidget):
    """Tab for database connection settings"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        
        # Create scrollable area for settings
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setFrameShape(QFrame.NoFrame)
        
        # Container widget for scroll area
        container = QWidget()
        
        # Main layout
        layout = QVBoxLayout(container)
        layout.setContentsMargins(0, 0, 0, 0)
        
        # Database connection settings group
        db_group = QGroupBox("Database Connection Settings")
        db_form = QFormLayout(db_group)
        
        # Server
        self.server_input = QLineEdit()
        self.server_input.setPlaceholderText("Database server name or IP")
        db_form.addRow("Server:", self.server_input)
        
        # Database name
        self.database_input = QLineEdit()
        self.database_input.setPlaceholderText("Database name")
        db_form.addRow("Database:", self.database_input)
        
        # Username
        self.username_input = QLineEdit()
        self.username_input.setPlaceholderText("Database username")
        db_form.addRow("Username:", self.username_input)
        
        # Password
        self.password_input = QLineEdit()
        self.password_input.setPlaceholderText("Database password")
        self.password_input.setEchoMode(QLineEdit.Password)
        db_form.addRow("Password:", self.password_input)
        
        # Driver
        self.driver_input = QLineEdit()
        self.driver_input.setPlaceholderText("ODBC Driver name")
        db_form.addRow("Driver:", self.driver_input)
        
        layout.addWidget(db_group)
        
        # Add info text
        info = QLabel(
            "Note: Database settings changes require an application restart to take full effect.\n"
            "Sensitive information like the database password is stored securely."
        )
        info.setStyleSheet("color: #6c757d; font-style: italic;")
        layout.addWidget(info)
        
        # Test connection button
        test_layout = QHBoxLayout()
        test_layout.addStretch()
        
        self.test_button = QPushButton("Test Database Connection")
        self.test_button.clicked.connect(self.test_connection)
        test_layout.addWidget(self.test_button)
        
        layout.addLayout(test_layout)
        
        # Add stretch to push everything up
        layout.addStretch()
        
        # Set container as scroll area widget
        scroll_area.setWidget(container)
        
        # Set scroll area as the main widget
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.addWidget(scroll_area)
        
    def load_settings(self, settings):
        """Load database settings into the form
        
        Args:
            settings (dict): Database settings dictionary
        """
        self.server_input.setText(settings.get("server", ""))
        self.database_input.setText(settings.get("database", ""))
        self.username_input.setText(settings.get("username", ""))
        
        # Handle masked password
        password = settings.get("password", "")
        if password and password.startswith("****"):
            self.password_input.setPlaceholderText("(Password saved)")
            self.password_input.setText("")
        else:
            self.password_input.setText(password)
            
        self.driver_input.setText(settings.get("driver", ""))
        
    def get_settings(self):
        """Get database settings from the form
        
        Returns:
            dict: Database settings dictionary
        """
        settings = {
            "server": self.server_input.text().strip(),
            "database": self.database_input.text().strip(),
            "username": self.username_input.text().strip(),
            "driver": self.driver_input.text().strip()
        }
        
        # Only include password if it's filled in
        password = self.password_input.text().strip()
        if password:
            settings["password"] = password
            
        return settings
        
    def reset_to_defaults(self):
        """Reset database settings to default values"""
        self.server_input.setText("VIKPC")
        self.database_input.setText("Bellsonica")
        self.username_input.setText("sa")
        self.password_input.setText("sql_123")
        self.driver_input.setText("{ODBC Driver 17 for SQL Server}")
        
    def test_connection(self):
        """Test the database connection with current settings"""
        # Show progress
        QApplication.setOverrideCursor(Qt.WaitCursor)
        self.test_button.setEnabled(False)
        self.test_button.setText("Testing...")
        
        # Create temporary settings
        temp_settings = self.get_settings()
        
        # Run test in background thread
        def test_thread():
            try:
                # Temporarily update settings for test
                api_core.update_db_config(temp_settings)
                
                # Test connection
                result = api_core.test_db_connection()
                
                # Update UI on main thread
                from PyQt5.QtCore import QMetaObject, Qt, Q_ARG
                QMetaObject.invokeMethod(self, "show_test_result", 
                                       Qt.QueuedConnection,
                                       Q_ARG(dict, result))
            except Exception as e:
                api_core.log_message(f"Error testing database connection: {e}", "ERROR")
                
                # Update UI on main thread
                from PyQt5.QtCore import QMetaObject, Qt, Q_ARG
                QMetaObject.invokeMethod(self, "show_test_error", 
                                       Qt.QueuedConnection,
                                       Q_ARG(str, str(e)))
                
        threading.Thread(target=test_thread, daemon=True).start()
        
    def show_test_result(self, result):
        """Show database connection test result
        
        Args:
            result (dict): Test result dictionary
        """
        QApplication.restoreOverrideCursor()
        self.test_button.setEnabled(True)
        self.test_button.setText("Test Database Connection")
        
        status = result.get("status", "unknown")
        
        if status == "connected":
            QMessageBox.information(self, "Database Connection Test",
                                   "Database connection successful!\n\n"
                                   f"Server: {result.get('server')}\n"
                                   f"Database: {result.get('database')}\n"
                                   f"Version: {result.get('version', 'Unknown')}")
        else:
            QMessageBox.critical(self, "Database Connection Test",
                                "Database connection failed!\n\n"
                                f"Error: {result.get('error')}")
        
    def show_test_error(self, error_message):
        """Show error during database connection test
        
        Args:
            error_message (str): Error message
        """
        QApplication.restoreOverrideCursor()
        self.test_button.setEnabled(True)
        self.test_button.setText("Test Database Connection")
        
        QMessageBox.critical(self, "Database Connection Test Error",
                            f"Error testing database connection:\n\n{error_message}")

class BufferSettingsTab(QWidget):
    """Tab for buffer management settings"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        
        # Create scrollable area for settings
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setFrameShape(QFrame.NoFrame)
        
        # Container widget for scroll area
        container = QWidget()
        
        # Main layout
        layout = QVBoxLayout(container)
        layout.setContentsMargins(0, 0, 0, 0)
        
        # Buffer settings group
        buffer_group = QGroupBox("Buffer Management Settings")
        buffer_form = QFormLayout(buffer_group)
        
        # Max buffer size
        self.max_buffer_size = QSpinBox()
        self.max_buffer_size.setMinimum(10)
        self.max_buffer_size.setMaximum(1000)
        self.max_buffer_size.setSingleStep(10)
        buffer_form.addRow("Maximum Buffer Size:", self.max_buffer_size)
        
        # Buffer check interval
        self.buffer_check_interval = QSpinBox()
        self.buffer_check_interval.setMinimum(1)
        self.buffer_check_interval.setMaximum(300)
        self.buffer_check_interval.setSuffix(" seconds")
        buffer_form.addRow("Buffer Check Interval:", self.buffer_check_interval)
        
        # Rejected table max rows
        self.rejected_table_max_rows = QSpinBox()
        self.rejected_table_max_rows.setMinimum(50)
        self.rejected_table_max_rows.setMaximum(10000)
        self.rejected_table_max_rows.setSingleStep(50)
        buffer_form.addRow("Maximum Rejected Table Rows:", self.rejected_table_max_rows)
        
        layout.addWidget(buffer_group)
        
        # Buffer directories group
        directories_group = QGroupBox("Buffer Directories")
        directories_form = QFormLayout(directories_group)
        
        # Primary buffer directory
        self.primary_buffer_dir = QLineEdit()
        self.primary_buffer_dir.setReadOnly(True)
        directories_form.addRow("Primary Buffer Directory:", self.primary_buffer_dir)
        
        # Backup buffer directory
        self.backup_buffer_dir = QLineEdit()
        self.backup_buffer_dir.setReadOnly(True)
        directories_form.addRow("Backup Buffer Directory:", self.backup_buffer_dir)
        
        layout.addWidget(directories_group)
        
        # Add info text
        info = QLabel(
            "Note: Buffer directory paths are shown for reference only and cannot be changed.\n"
            "Changes to buffer settings will take effect immediately."
        )
        info.setStyleSheet("color: #6c757d; font-style: italic;")
        layout.addWidget(info)
        
        # Add stretch to push everything up
        layout.addStretch()
        
        # Set container as scroll area widget
        scroll_area.setWidget(container)
        
        # Set scroll area as the main widget
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.addWidget(scroll_area)
        
        # Set buffer directory paths
        self.primary_buffer_dir.setText(os.path.abspath(api_core.BUFFER_DIR))
        self.backup_buffer_dir.setText(os.path.abspath(api_core.BACKUP_BUFFER_DIR))
        
    def load_settings(self, settings):
        """Load buffer settings into the form
        
        Args:
            settings (dict): Settings dictionary containing buffer settings
        """
        self.max_buffer_size.setValue(settings.get("max_buffer_size", 100))
        self.buffer_check_interval.setValue(settings.get("buffer_check_interval", 10))
        self.rejected_table_max_rows.setValue(settings.get("rejected_table_max_rows", 200))
        
    def get_settings(self):
        """Get buffer settings from the form
        
        Returns:
            dict: Buffer settings dictionary
        """
        return {
            "max_buffer_size": self.max_buffer_size.value(),
            "buffer_check_interval": self.buffer_check_interval.value(),
            "rejected_table_max_rows": self.rejected_table_max_rows.value()
        }
        
    def reset_to_defaults(self):
        """Reset buffer settings to default values"""
        self.max_buffer_size.setValue(100)
        self.buffer_check_interval.setValue(10)
        self.rejected_table_max_rows.setValue(200)
