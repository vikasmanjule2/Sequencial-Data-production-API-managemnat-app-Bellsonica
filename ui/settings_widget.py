import sys
import logging
import os
from datetime import datetime
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
    QPushButton, QLineEdit, QFrame, QGridLayout,
    QMessageBox, QGroupBox, QFormLayout, QSpinBox,
    QCheckBox, QComboBox, QTabWidget, QFileDialog,
    QTextEdit, QSpacerItem, QSizePolicy, QTabBar,
    QTableWidget, QTableWidgetItem, QHeaderView,
    QAbstractItemView, QInputDialog
)
from PyQt5.QtCore import Qt, QTimer, pyqtSlot, QSettings
from PyQt5.QtGui import QIcon, QFont, QColor, QIntValidator

from ui.styles import PRIMARY_COLOR, SECONDARY_COLOR, WARNING_COLOR, DANGER_COLOR

class CustomTabBar(QTabBar):
    def tabSizeHint(self, index):
        size = super().tabSizeHint(index)
        size.setWidth(200)  # Set a fixed width
        return size

class SettingsWidget(QWidget):
    def __init__(self, api_manager, db_manager, logger=None):
        super().__init__()
        
        self.api_manager = api_manager
        self.db_manager = db_manager
        self.logger = logger or logging.getLogger(__name__)
        
        # Initialize settings
        self.settings = QSettings("Bellsonica", "API Management System")
        
        # Set up the UI
        self.setup_ui()
        
        # Load current settings
        self.load_settings()
        
    def setup_ui(self):
        """Set up the settings UI"""
        main_layout = QVBoxLayout(self)
        
        # Create tabs for different settings categories
        tabs = QTabWidget()
        tabs.setObjectName("settingsTab")  # Add object name
        tabs.setDocumentMode(False)
        tabs.setTabPosition(QTabWidget.North)
        tabs.setMovable(True)
        tabs.setUsesScrollButtons(True)
        tabs.setTabBar(CustomTabBar())
        
        # API Settings Tab
        api_tab = QWidget()
        api_layout = QVBoxLayout(api_tab)
        
        # API Configuration Group
        api_config_group = QGroupBox("API Configuration")
        api_config_layout = QFormLayout(api_config_group)
        
        # API URL
        self.api_url_input = QLineEdit()
        self.api_url_input.setPlaceholderText("Enter API URL")
        api_config_layout.addRow("API Base URL:", self.api_url_input)
        
        # API Key
        self.api_key_input = QLineEdit()
        self.api_key_input.setPlaceholderText("Enter API Key")
        self.api_key_input.setEchoMode(QLineEdit.Password)
        api_config_layout.addRow("API Key:", self.api_key_input)
        
        # User ID
        self.user_id_input = QLineEdit()
        self.user_id_input.setPlaceholderText("Enter User ID")
        api_config_layout.addRow("User ID:", self.user_id_input)
        
        # Password
        self.password_input = QLineEdit()
        self.password_input.setPlaceholderText("Enter Password")
        self.password_input.setEchoMode(QLineEdit.Password)
        api_config_layout.addRow("Password:", self.password_input)
        
        # Vendor Code
        self.vendor_code_input = QLineEdit()
        self.vendor_code_input.setPlaceholderText("Enter Vendor Code")
        api_config_layout.addRow("Vendor Code:", self.vendor_code_input)
        
        # Terminal IDs
        self.term_ids_input = QLineEdit()
        self.term_ids_input.setPlaceholderText("Enter Terminal IDs")
        api_config_layout.addRow("Terminal IDs:", self.term_ids_input)
        
        # Add to layout
        api_layout.addWidget(api_config_group)
        
        # Buffer Configuration Group
        buffer_config_group = QGroupBox("Buffer Configuration")
        buffer_config_layout = QFormLayout(buffer_config_group)
        
        # Buffer directory
        self.buffer_dir_input = QLineEdit()
        self.buffer_dir_input.setPlaceholderText("Enter buffer directory path")
        buffer_dir_browse = QPushButton("Browse...")
        buffer_dir_browse.clicked.connect(lambda: self.browse_directory(self.buffer_dir_input))
        
        buffer_dir_layout = QHBoxLayout()
        buffer_dir_layout.addWidget(self.buffer_dir_input)
        buffer_dir_layout.addWidget(buffer_dir_browse)
        buffer_config_layout.addRow("Buffer Directory:", buffer_dir_layout)
        
        # Backup buffer directory
        self.backup_buffer_dir_input = QLineEdit()
        self.backup_buffer_dir_input.setPlaceholderText("Enter backup buffer directory path")
        backup_buffer_dir_browse = QPushButton("Browse...")
        backup_buffer_dir_browse.clicked.connect(lambda: self.browse_directory(self.backup_buffer_dir_input))
        
        backup_buffer_dir_layout = QHBoxLayout()
        backup_buffer_dir_layout.addWidget(self.backup_buffer_dir_input)
        backup_buffer_dir_layout.addWidget(backup_buffer_dir_browse)
        buffer_config_layout.addRow("Backup Buffer Directory:", backup_buffer_dir_layout)
        
        # Buffer file prefix
        self.buffer_prefix_input = QLineEdit()
        self.buffer_prefix_input.setPlaceholderText("Enter buffer file prefix")
        buffer_config_layout.addRow("Buffer File Prefix:", self.buffer_prefix_input)
        
        # Max buffer size
        self.max_buffer_size_input = QSpinBox()
        self.max_buffer_size_input.setRange(1, 1000)
        self.max_buffer_size_input.setSingleStep(10)
        buffer_config_layout.addRow("Max Buffer Size:", self.max_buffer_size_input)
        
        # Buffer retry interval
        self.buffer_retry_interval_input = QSpinBox()
        self.buffer_retry_interval_input.setRange(1, 3600)
        self.buffer_retry_interval_input.setSingleStep(10)
        self.buffer_retry_interval_input.setSuffix(" seconds")
        buffer_config_layout.addRow("Buffer Retry Interval:", self.buffer_retry_interval_input)
        
        # Max buffer retries
        self.max_buffer_retries_input = QSpinBox()
        self.max_buffer_retries_input.setRange(1, 20)
        buffer_config_layout.addRow("Max Buffer Retries:", self.max_buffer_retries_input)
        
        # Add to layout
        api_layout.addWidget(buffer_config_group)
        
        # Database Settings Tab
        db_tab = QWidget()
        db_layout = QVBoxLayout(db_tab)
        
        # Database Configuration Group
        db_config_group = QGroupBox("Database Configuration")
        db_config_layout = QFormLayout(db_config_group)
        
        # Server
        self.db_server_input = QLineEdit()
        self.db_server_input.setPlaceholderText("Enter server name/IP")
        db_config_layout.addRow("Server:", self.db_server_input)
        
        # Database name
        self.db_name_input = QLineEdit()
        self.db_name_input.setPlaceholderText("Enter database name")
        db_config_layout.addRow("Database:", self.db_name_input)
        
        # Username
        self.db_username_input = QLineEdit()
        self.db_username_input.setPlaceholderText("Enter database username")
        db_config_layout.addRow("Username:", self.db_username_input)
        
        # Password
        self.db_password_input = QLineEdit()
        self.db_password_input.setPlaceholderText("Enter database password")
        self.db_password_input.setEchoMode(QLineEdit.Password)
        db_config_layout.addRow("Password:", self.db_password_input)
        
        # Driver
        self.db_driver_input = QComboBox()
        self.db_driver_input.addItems([
            "{ODBC Driver 17 for SQL Server}",
            "{ODBC Driver 13 for SQL Server}",
            "{SQL Server}",
            "{SQL Server Native Client 11.0}"
        ])
        db_config_layout.addRow("Driver:", self.db_driver_input)
        
        # Test connection button
        self.test_db_conn_btn = QPushButton("Test Connection")
        self.test_db_conn_btn.clicked.connect(self.test_db_connection)
        db_config_layout.addRow("", self.test_db_conn_btn)
        
        # Add to layout
        db_layout.addWidget(db_config_group)
        
        # Database Retry Configuration Group
        db_retry_group = QGroupBox("Database Retry Configuration")
        db_retry_layout = QFormLayout(db_retry_group)
        
        # Max DB retries
        self.max_db_retries_input = QSpinBox()
        self.max_db_retries_input.setRange(1, 10)
        db_retry_layout.addRow("Max DB Retries:", self.max_db_retries_input)
        
        # DB retry delay
        self.db_retry_delay_input = QSpinBox()
        self.db_retry_delay_input.setRange(1, 60)
        self.db_retry_delay_input.setSuffix(" seconds")
        db_retry_layout.addRow("DB Retry Delay:", self.db_retry_delay_input)
        
        # Rejected table max rows
        self.rejected_table_max_rows_input = QSpinBox()
        self.rejected_table_max_rows_input.setRange(1, 10000)
        self.rejected_table_max_rows_input.setSingleStep(100)
        db_retry_layout.addRow("Rejected Table Max Rows:", self.rejected_table_max_rows_input)
        
        # Add to layout
        db_layout.addWidget(db_retry_group)
        
        # UI Settings Tab
        ui_tab = QWidget()
        ui_layout = QVBoxLayout(ui_tab)

        # UI Configuration Group
        ui_config_group = QGroupBox("UI Configuration")
        ui_config_layout = QFormLayout(ui_config_group)

        # Auto-refresh interval
        self.auto_refresh_interval_input = QSpinBox()
        self.auto_refresh_interval_input.setRange(1, 300)
        self.auto_refresh_interval_input.setSuffix(" seconds")
        ui_config_layout.addRow("Auto-refresh Interval:", self.auto_refresh_interval_input)
        
        # Theme
        self.theme_combo = QComboBox()
        self.theme_combo.addItems(["Light", "Dark", "System"])
        ui_config_layout.addRow("Theme:", self.theme_combo)
        
        # Auto-start
        self.auto_start_checkbox = QCheckBox("Start application on system startup")
        ui_config_layout.addRow("", self.auto_start_checkbox)
        
        # Minimize to tray
        self.minimize_to_tray_checkbox = QCheckBox("Minimize to system tray")
        ui_config_layout.addRow("", self.minimize_to_tray_checkbox)
        
        # Enable notifications
        self.enable_notifications_checkbox = QCheckBox("Enable system notifications")
        ui_config_layout.addRow("", self.enable_notifications_checkbox)
        
        # Add to layout
        ui_layout.addWidget(ui_config_group)

        # Email Notifications Tab
        email_tab = QWidget()
        email_layout = QVBoxLayout(email_tab)

        # Email Settings Group
        email_settings_group = QGroupBox("Email Notification Settings")
        email_settings_layout = QFormLayout(email_settings_group)

        self.smtp_server_input = QLineEdit()
        self.smtp_server_input.setPlaceholderText("smtp.server.com")
        email_settings_layout.addRow("SMTP Server:", self.smtp_server_input)

        self.smtp_port_input = QLineEdit()
        self.smtp_port_input.setPlaceholderText("587")
        self.smtp_port_input.setValidator(QIntValidator(1, 65535, self))
        email_settings_layout.addRow("SMTP Port:", self.smtp_port_input)

        self.smtp_username_input = QLineEdit()
        self.smtp_username_input.setPlaceholderText("username or email")
        email_settings_layout.addRow("SMTP Username:", self.smtp_username_input)

        self.smtp_password_input = QLineEdit()
        self.smtp_password_input.setEchoMode(QLineEdit.Password)
        email_settings_layout.addRow("SMTP Password:", self.smtp_password_input)

        self.from_email_input = QLineEdit()
        self.from_email_input.setPlaceholderText("from@example.com")
        email_settings_layout.addRow("From Email:", self.from_email_input)

        self.smtp_use_tls_checkbox = QCheckBox("Use TLS")
        self.smtp_use_tls_checkbox.setChecked(True)
        email_settings_layout.addRow("Security:", self.smtp_use_tls_checkbox)

        self.email_check_interval_input = QSpinBox()
        self.email_check_interval_input.setRange(1, 1440)
        self.email_check_interval_input.setSuffix(" minutes")
        email_settings_layout.addRow("Check Interval:", self.email_check_interval_input)

        self.send_test_email_btn = QPushButton("Send Test Email")
        self.send_test_email_btn.clicked.connect(self.send_test_email)
        email_settings_layout.addRow("", self.send_test_email_btn)

        # Email Recipients Group
        recipients_group = QGroupBox("Email Recipients")
        recipients_layout = QVBoxLayout(recipients_group)

        self.recipients_table = QTableWidget()
        self.recipients_table.setColumnCount(3)
        self.recipients_table.setHorizontalHeaderLabels(["ID", "Name", "Email"])
        header = self.recipients_table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.Stretch)
        header.setSectionResizeMode(2, QHeaderView.Stretch)
        self.recipients_table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.recipients_table.setSelectionMode(QAbstractItemView.SingleSelection)

        btn_layout = QHBoxLayout()
        self.add_recipient_btn = QPushButton("Add")
        self.edit_recipient_btn = QPushButton("Edit")
        self.delete_recipient_btn = QPushButton("Delete")

        self.add_recipient_btn.clicked.connect(self.add_recipient_dialog)
        self.edit_recipient_btn.clicked.connect(self.edit_selected_recipient)
        self.delete_recipient_btn.clicked.connect(self.delete_selected_recipient)

        self.edit_recipient_btn.setEnabled(False)
        self.delete_recipient_btn.setEnabled(False)

        btn_layout.addWidget(self.add_recipient_btn)
        btn_layout.addWidget(self.edit_recipient_btn)
        btn_layout.addWidget(self.delete_recipient_btn)
        btn_layout.addStretch()

        self.recipients_table.itemSelectionChanged.connect(self._update_recipient_buttons)

        recipients_layout.addWidget(self.recipients_table)
        recipients_layout.addLayout(btn_layout)

        email_layout.addWidget(email_settings_group)
        email_layout.addWidget(recipients_group)
        email_layout.addStretch()

        # Add tabs to tab widget
        tabs.addTab(api_tab, "API Settings")
        tabs.addTab(db_tab, "Database Settings")
        tabs.addTab(ui_tab, "UI Settings")
        tabs.addTab(email_tab, "Email Notifications")
        
        # Add tab widget to main layout
        main_layout.addWidget(tabs)
        
        # Add log viewer
        log_group = QGroupBox("Application Log")
        log_layout = QVBoxLayout(log_group)
        
        self.log_viewer = QTextEdit()
        self.log_viewer.setReadOnly(True)
        self.log_viewer.setPlaceholderText("Log output will appear here")
        self.log_viewer.setMaximumHeight(150)
        
        refresh_log_btn = QPushButton("Refresh Log")
        refresh_log_btn.clicked.connect(self.refresh_log)
        
        log_layout.addWidget(self.log_viewer)
        log_layout.addWidget(refresh_log_btn)
        
        main_layout.addWidget(log_group)
        
        # Save and reset buttons
        buttons_layout = QHBoxLayout()
        
        save_btn = QPushButton("Save Settings")
        save_btn.clicked.connect(self.save_settings)
        
        reset_btn = QPushButton("Reset to Defaults")
        reset_btn.clicked.connect(self.reset_to_defaults)
        
        buttons_layout.addWidget(save_btn)
        buttons_layout.addWidget(reset_btn)
        
        main_layout.addLayout(buttons_layout)
        
        # Initialize log viewer
        self.refresh_log()
        
    def load_settings(self):
        """Load current settings into the UI"""
        try:
            # API Settings
            self.api_url_input.setText(self.settings.value("api/base_url", self.api_manager.BASE_URL))
            self.api_key_input.setText(self.settings.value("api/api_key", self.api_manager.API_KEY))
            self.user_id_input.setText(self.settings.value("api/user_id", self.api_manager.USER_ID))
            self.password_input.setText(self.settings.value("api/password", self.api_manager.PASSWORD))
            self.vendor_code_input.setText(self.settings.value("api/vendor_code", self.api_manager.VENDOR_CODE))
            self.term_ids_input.setText(self.settings.value("api/term_ids", self.api_manager.TERM_IDS))
            
            # Buffer Settings
            self.buffer_dir_input.setText(self.settings.value("buffer/dir", self.api_manager.BUFFER_DIR))
            self.backup_buffer_dir_input.setText(self.settings.value("buffer/backup_dir", self.api_manager.BACKUP_BUFFER_DIR))
            self.buffer_prefix_input.setText(self.settings.value("buffer/prefix", self.api_manager.BUFFER_FILE_PREFIX))
            self.max_buffer_size_input.setValue(int(self.settings.value("buffer/max_size", self.api_manager.MAX_BUFFER_SIZE)))
            self.buffer_retry_interval_input.setValue(int(self.settings.value("buffer/retry_interval", self.api_manager.BUFFER_RETRY_INTERVAL)))
            self.max_buffer_retries_input.setValue(int(self.settings.value("buffer/max_retries", self.api_manager.MAX_BUFFER_RETRIES)))
            
            # Database Settings
            self.db_server_input.setText(self.settings.value("db/server", self.db_manager.DB_CONFIG["server"]))
            self.db_name_input.setText(self.settings.value("db/database", self.db_manager.DB_CONFIG["database"]))
            self.db_username_input.setText(self.settings.value("db/username", self.db_manager.DB_CONFIG["username"]))
            self.db_password_input.setText(self.settings.value("db/password", self.db_manager.DB_CONFIG["password"]))
            
            # Set the driver in combobox
            driver_value = self.settings.value("db/driver", self.db_manager.DB_CONFIG["driver"])
            driver_index = self.db_driver_input.findText(driver_value)
            if driver_index >= 0:
                self.db_driver_input.setCurrentIndex(driver_index)
                
            self.max_db_retries_input.setValue(int(self.settings.value("db/max_retries", self.db_manager.MAX_DB_RETRIES)))
            self.db_retry_delay_input.setValue(int(self.settings.value("db/retry_delay", self.db_manager.DB_RETRY_DELAY)))
            self.rejected_table_max_rows_input.setValue(int(self.settings.value("db/rejected_max_rows", self.db_manager.REJECTED_TABLE_MAX_ROWS)))
            
            # UI Settings
            self.auto_refresh_interval_input.setValue(int(self.settings.value("ui/refresh_interval", 30)))
            
            theme_value = self.settings.value("ui/theme", "Light")
            theme_index = self.theme_combo.findText(theme_value)
            if theme_index >= 0:
                self.theme_combo.setCurrentIndex(theme_index)
                
            self.auto_start_checkbox.setChecked(self.settings.value("ui/auto_start", False, type=bool))
            self.minimize_to_tray_checkbox.setChecked(self.settings.value("ui/minimize_to_tray", False, type=bool))
            self.enable_notifications_checkbox.setChecked(self.settings.value("ui/enable_notifications", True, type=bool))

            # Email notification settings from database
            notification_settings = self.db_manager.get_notification_settings()
            if notification_settings:
                self.smtp_server_input.setText(str(notification_settings.get("smtp_server") or ""))
                port_val = notification_settings.get("smtp_port") or 587
                self.smtp_port_input.setText(str(port_val))
                self.smtp_username_input.setText(str(notification_settings.get("smtp_username") or ""))
                self.smtp_password_input.setText(str(notification_settings.get("smtp_password") or ""))
                self.from_email_input.setText(str(notification_settings.get("from_email") or ""))
                self.smtp_use_tls_checkbox.setChecked(bool(notification_settings.get("smtp_use_tls", 1)))
                self.email_check_interval_input.setValue(int(notification_settings.get("check_interval", 15)))

            self.load_email_recipients()
            
        except Exception as e:
            self.logger.error(f"Error loading settings: {e}")
            QMessageBox.warning(self, "Settings Error", f"Failed to load settings: {str(e)}")
    
    def save_settings(self):
        """Save settings from the UI to QSettings and apply them"""
        try:
            # API Settings
            self.settings.setValue("api/base_url", self.api_url_input.text())
            self.settings.setValue("api/api_key", self.api_key_input.text())
            self.settings.setValue("api/user_id", self.user_id_input.text())
            self.settings.setValue("api/password", self.password_input.text())
            self.settings.setValue("api/vendor_code", self.vendor_code_input.text())
            self.settings.setValue("api/term_ids", self.term_ids_input.text())
            
            # Buffer Settings
            self.settings.setValue("buffer/dir", self.buffer_dir_input.text())
            self.settings.setValue("buffer/backup_dir", self.backup_buffer_dir_input.text())
            self.settings.setValue("buffer/prefix", self.buffer_prefix_input.text())
            self.settings.setValue("buffer/max_size", self.max_buffer_size_input.value())
            self.settings.setValue("buffer/retry_interval", self.buffer_retry_interval_input.value())
            self.settings.setValue("buffer/max_retries", self.max_buffer_retries_input.value())
            
            # Database Settings
            self.settings.setValue("db/server", self.db_server_input.text())
            self.settings.setValue("db/database", self.db_name_input.text())
            self.settings.setValue("db/username", self.db_username_input.text())
            self.settings.setValue("db/password", self.db_password_input.text())
            self.settings.setValue("db/driver", self.db_driver_input.currentText())
            self.settings.setValue("db/max_retries", self.max_db_retries_input.value())
            self.settings.setValue("db/retry_delay", self.db_retry_delay_input.value())
            self.settings.setValue("db/rejected_max_rows", self.rejected_table_max_rows_input.value())
            
            # UI Settings
            self.settings.setValue("ui/refresh_interval", self.auto_refresh_interval_input.value())
            self.settings.setValue("ui/theme", self.theme_combo.currentText())
            self.settings.setValue("ui/auto_start", self.auto_start_checkbox.isChecked())
            self.settings.setValue("ui/minimize_to_tray", self.minimize_to_tray_checkbox.isChecked())
            self.settings.setValue("ui/enable_notifications", self.enable_notifications_checkbox.isChecked())

            # Email notification settings to database
            self.save_email_notification_settings()
            
            # Apply settings that can be changed at runtime
            self.apply_runtime_settings()
            
            QMessageBox.information(self, "Settings Saved", "Settings have been saved successfully. Some changes may require restarting the application.")
            self.logger.info("Settings saved successfully")
            
        except Exception as e:
            self.logger.error(f"Error saving settings: {e}")
            QMessageBox.critical(self, "Settings Error", f"Failed to save settings: {str(e)}")
    
    def apply_runtime_settings(self):
        """Apply settings that can be changed at runtime"""
        try:
            # Apply buffer settings
            self.api_manager.BUFFER_DIR = self.buffer_dir_input.text()
            self.api_manager.BACKUP_BUFFER_DIR = self.backup_buffer_dir_input.text()
            self.api_manager.BUFFER_FILE_PREFIX = self.buffer_prefix_input.text()
            self.api_manager.MAX_BUFFER_SIZE = self.max_buffer_size_input.value()
            self.api_manager.BUFFER_RETRY_INTERVAL = self.buffer_retry_interval_input.value()
            self.api_manager.MAX_BUFFER_RETRIES = self.max_buffer_retries_input.value()
            
            # Ensure directories exist
            self.api_manager.ensure_directory(self.api_manager.BUFFER_DIR)
            self.api_manager.ensure_directory(self.api_manager.BACKUP_BUFFER_DIR)
            
            # Apply database retry settings
            self.db_manager.MAX_DB_RETRIES = self.max_db_retries_input.value()
            self.db_manager.DB_RETRY_DELAY = self.db_retry_delay_input.value()
            self.db_manager.REJECTED_TABLE_MAX_ROWS = self.rejected_table_max_rows_input.value()
            
            # Note: Database connection settings can't be changed at runtime
            # They will apply on application restart
            
            # Theme change requires application restart
            
        except Exception as e:
            self.logger.error(f"Error applying runtime settings: {e}")
            raise

    def save_email_notification_settings(self):
        """Save email SMTP + interval settings into notification_settings table."""
        try:
            settings = {
                "smtp_server": self.smtp_server_input.text().strip(),
                "smtp_port": int(self.smtp_port_input.text() or "587"),
                "smtp_username": self.smtp_username_input.text().strip(),
                "smtp_password": self.smtp_password_input.text(),
                "from_email": self.from_email_input.text().strip(),
                "smtp_use_tls": self.smtp_use_tls_checkbox.isChecked(),
                "check_interval": self.email_check_interval_input.value(),
            }

            if not settings["smtp_server"] or not settings["from_email"]:
                # Allow partial config; just log a warning instead of blocking save
                self.logger.warning("SMTP server or from_email is empty; email alerts will be disabled until configured.")

            self.db_manager.update_notification_settings(settings)
        except Exception as e:
            self.logger.error(f"Error saving email notification settings: {e}")

    def load_email_recipients(self):
        """Load recipients from database into the table."""
        try:
            recipients = self.db_manager.get_email_recipients()
            self.recipients_table.setRowCount(len(recipients))
            for row, rec in enumerate(recipients):
                id_item = QTableWidgetItem(str(rec.get("id")))
                id_item.setFlags(Qt.ItemIsSelectable | Qt.ItemIsEnabled)
                name_item = QTableWidgetItem(str(rec.get("name") or ""))
                email_item = QTableWidgetItem(str(rec.get("email") or ""))
                self.recipients_table.setItem(row, 0, id_item)
                self.recipients_table.setItem(row, 1, name_item)
                self.recipients_table.setItem(row, 2, email_item)
        except Exception as e:
            self.logger.error(f"Error loading email recipients: {e}")

    def _get_selected_recipient_id(self):
        row = self.recipients_table.currentRow()
        if row < 0:
            return None
        item = self.recipients_table.item(row, 0)
        if not item:
            return None
        try:
            return int(item.text())
        except ValueError:
            return None

    def _update_recipient_buttons(self):
        has_selection = self._get_selected_recipient_id() is not None
        self.edit_recipient_btn.setEnabled(has_selection)
        self.delete_recipient_btn.setEnabled(has_selection)

    def add_recipient_dialog(self):
        name, ok = QInputDialog.getText(self, "Add Recipient", "Name:")
        if not ok or not name.strip():
            return

        email, ok2 = QInputDialog.getText(self, "Add Recipient", "Email:")
        if not ok2 or not email.strip():
            return

        if "@" not in email or "." not in email:
            QMessageBox.warning(self, "Invalid Email", "Please enter a valid email address.")
            return

        try:
            # Even if the DB layer cannot return the new ID (e.g. SCOPE_IDENTITY issues),
            # treat a non-exception path as success and simply reload from DB.
            self.db_manager.add_recipient(name.strip(), email.strip())
            self.load_email_recipients()
        except Exception as e:
            self.logger.error(f"Error adding recipient: {e}")
            QMessageBox.critical(self, "Error", f"Failed to add recipient: {e}")

    def edit_selected_recipient(self):
        recipient_id = self._get_selected_recipient_id()
        if recipient_id is None:
            return

        row = self.recipients_table.currentRow()
        current_name = self.recipients_table.item(row, 1).text()
        current_email = self.recipients_table.item(row, 2).text()

        name, ok = QInputDialog.getText(self, "Edit Recipient", "Name:", text=current_name)
        if not ok or not name.strip():
            return

        email, ok2 = QInputDialog.getText(self, "Edit Recipient", "Email:", text=current_email)
        if not ok2 or not email.strip():
            return

        if "@" not in email or "." not in email:
            QMessageBox.warning(self, "Invalid Email", "Please enter a valid email address.")
            return

        try:
            updated = self.db_manager.update_recipient(recipient_id, name.strip(), email.strip(), True)
            if not updated:
                QMessageBox.critical(self, "Error", "Failed to update recipient.")
                return
            self.load_email_recipients()
        except Exception as e:
            self.logger.error(f"Error updating recipient: {e}")
            QMessageBox.critical(self, "Error", f"Failed to update recipient: {e}")

    def delete_selected_recipient(self):
        recipient_id = self._get_selected_recipient_id()
        if recipient_id is None:
            return

        reply = QMessageBox.question(
            self,
            "Delete Recipient",
            "Are you sure you want to delete the selected recipient?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        if reply != QMessageBox.Yes:
            return

        try:
            deleted = self.db_manager.delete_recipient(recipient_id)
            if not deleted:
                QMessageBox.critical(self, "Error", "Failed to delete recipient.")
                return
            self.load_email_recipients()
        except Exception as e:
            self.logger.error(f"Error deleting recipient: {e}")
            QMessageBox.critical(self, "Error", f"Failed to delete recipient: {e}")

    def send_test_email(self):
        """Send a simple test email using current SMTP settings to the from_email address."""
        from email.mime.multipart import MIMEMultipart
        from email.mime.text import MIMEText
        import smtplib
        import ssl

        self.save_email_notification_settings()

        to_addr = self.from_email_input.text().strip() or self.smtp_username_input.text().strip()
        if not to_addr:
            QMessageBox.warning(self, "Test Email", "Please configure From Email or SMTP Username first.")
            return

        smtp_server = self.smtp_server_input.text().strip()
        smtp_port = int(self.smtp_port_input.text() or "587")
        smtp_user = self.smtp_username_input.text().strip()
        smtp_pass = self.smtp_password_input.text()
        use_tls = self.smtp_use_tls_checkbox.isChecked()

        if not smtp_server:
            QMessageBox.warning(self, "Test Email", "Please configure SMTP Server first.")
            return

        msg = MIMEMultipart()
        msg["From"] = self.from_email_input.text().strip() or smtp_user
        msg["To"] = to_addr
        msg["Subject"] = "Test Email - API Monitor Notifications"

        body = (
            f"<p>This is a test email sent at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} "
            "to verify email notification configuration.</p>"
        )
        msg.attach(MIMEText(body, "html"))

        try:
            context = ssl.create_default_context()
            with smtplib.SMTP(smtp_server, smtp_port) as server:
                if use_tls:
                    server.starttls(context=context)
                if smtp_user and smtp_pass:
                    server.login(smtp_user, smtp_pass)
                server.send_message(msg)
            QMessageBox.information(self, "Test Email", "Test email sent successfully.")
        except Exception as e:
            self.logger.error(f"Error sending test email: {e}")
            QMessageBox.critical(self, "Test Email", f"Failed to send test email: {e}")
    
    def reset_to_defaults(self):
        """Reset settings to default values"""
        reply = QMessageBox.question(
            self, "Reset Settings",
            "Are you sure you want to reset all settings to default values?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            try:
                # Set API settings to defaults
                self.api_url_input.setText(self.api_manager.BASE_URL)
                self.api_key_input.setText(self.api_manager.API_KEY)
                self.user_id_input.setText(self.api_manager.USER_ID)
                self.password_input.setText(self.api_manager.PASSWORD)
                self.vendor_code_input.setText(self.api_manager.VENDOR_CODE)
                self.term_ids_input.setText(self.api_manager.TERM_IDS)
                
                # Set Buffer settings to defaults
                self.buffer_dir_input.setText(self.api_manager.BUFFER_DIR)
                self.backup_buffer_dir_input.setText(self.api_manager.BACKUP_BUFFER_DIR)
                self.buffer_prefix_input.setText(self.api_manager.BUFFER_FILE_PREFIX)
                self.max_buffer_size_input.setValue(self.api_manager.MAX_BUFFER_SIZE)
                self.buffer_retry_interval_input.setValue(self.api_manager.BUFFER_RETRY_INTERVAL)
                self.max_buffer_retries_input.setValue(self.api_manager.MAX_BUFFER_RETRIES)
                
                # Set Database settings to defaults
                self.db_server_input.setText(self.db_manager.DB_CONFIG["server"])
                self.db_name_input.setText(self.db_manager.DB_CONFIG["database"])
                self.db_username_input.setText(self.db_manager.DB_CONFIG["username"])
                self.db_password_input.setText(self.db_manager.DB_CONFIG["password"])
                
                # Set the driver in combobox
                driver_index = self.db_driver_input.findText(self.db_manager.DB_CONFIG["driver"])
                if driver_index >= 0:
                    self.db_driver_input.setCurrentIndex(driver_index)
                    
                self.max_db_retries_input.setValue(self.db_manager.MAX_DB_RETRIES)
                self.db_retry_delay_input.setValue(self.db_manager.DB_RETRY_DELAY)
                self.rejected_table_max_rows_input.setValue(self.db_manager.REJECTED_TABLE_MAX_ROWS)
                
                # Set UI settings to defaults
                self.auto_refresh_interval_input.setValue(30)
                self.theme_combo.setCurrentIndex(0)  # Light theme
                self.auto_start_checkbox.setChecked(False)
                self.minimize_to_tray_checkbox.setChecked(False)
                self.enable_notifications_checkbox.setChecked(True)
                
                QMessageBox.information(self, "Settings Reset", "Settings have been reset to default values. Click Save to apply changes.")
                
            except Exception as e:
                self.logger.error(f"Error resetting settings: {e}")
                QMessageBox.critical(self, "Settings Error", f"Failed to reset settings: {str(e)}")
    
    def test_db_connection(self):
        """Test the database connection with the entered settings"""
        # Create a temporary DB config with the entered settings
        temp_db_config = {
            "server": self.db_server_input.text(),
            "database": self.db_name_input.text(),
            "username": self.db_username_input.text(),
            "password": self.db_password_input.text(),
            "driver": self.db_driver_input.currentText()
        }
        
        try:
            # Attempt to connect using the temporary config
            import pyodbc
            conn = pyodbc.connect(
                f"DRIVER={temp_db_config['driver']};"
                f"SERVER={temp_db_config['server']};"
                f"DATABASE={temp_db_config['database']};"
                f"UID={temp_db_config['username']};"
                f"PWD={temp_db_config['password']}"
            )
            
            # If we get here, connection was successful
            conn.close()
            QMessageBox.information(self, "Connection Test", "Database connection successful!")
            
        except Exception as e:
            self.logger.error(f"Database connection test failed: {e}")
            QMessageBox.critical(self, "Connection Test", f"Database connection failed: {str(e)}")
    
    def browse_directory(self, line_edit):
        """Open a directory browser dialog and set the selected path"""
        current_dir = line_edit.text() or "."
        directory = QFileDialog.getExistingDirectory(
            self, "Select Directory", current_dir,
            QFileDialog.ShowDirsOnly | QFileDialog.DontResolveSymlinks
        )
        
        if directory:
            line_edit.setText(directory)
    
    def refresh_log(self):
        """Refresh the log viewer with the latest log entries"""
        try:
            # Get log file path from logger
            log_handlers = self.logger.handlers
            log_file_path = None
            
            for handler in log_handlers:
                if hasattr(handler, 'baseFilename'):
                    log_file_path = handler.baseFilename
                    break
            
            if log_file_path and os.path.exists(log_file_path):
                with open(log_file_path, 'r') as f:
                    # Read last 50 lines
                    lines = f.readlines()
                    last_lines = lines[-50:] if len(lines) > 50 else lines
                    self.log_viewer.setText("".join(last_lines))
                    
                    # Scroll to the end
                    cursor = self.log_viewer.textCursor()
                    cursor.movePosition(cursor.End)
                    self.log_viewer.setTextCursor(cursor)
            else:
                self.log_viewer.setText("No log file found or accessible.")
                
        except Exception as e:
            self.logger.error(f"Error refreshing log viewer: {e}")
            self.log_viewer.setText(f"Error loading log: {str(e)}")
    
    def refresh_data(self):
        """Refresh widget data (required for interface consistency)"""
        self.refresh_log()
