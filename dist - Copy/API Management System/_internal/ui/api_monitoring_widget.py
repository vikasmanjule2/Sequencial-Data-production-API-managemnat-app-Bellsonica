import sys
import logging
import json
import os
from datetime import datetime
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QTableWidget,
    QTableWidgetItem, QHeaderView, QGroupBox, QTextEdit, QMessageBox,
    QCheckBox, QLineEdit, QSplitter, QFrame, QSizePolicy
)
from PyQt5.QtCore import Qt, QTimer, pyqtSlot
from PyQt5.QtGui import QColor, QTextCursor, QIntValidator, QFont
from PyQt5.QtWidgets import QApplication


class APIMonitoringWidget(QWidget):
    def __init__(self, api_manager=None, logger=None, parent=None):
        super().__init__(parent)
        self.api_manager = api_manager
        self.logger = logger or logging.getLogger(__name__)
        
        # Initialize monitoring data
        self.start_time = datetime.now()
        self.api_calls = []
        self.api_responses = {}
        self.metrics = {
            "Response Time": {"value": 0, "unit": "ms"},
            "Success Rate": {"value": 0, "unit": "%"},
            "Requests/Min": {"value": 0, "unit": "req/min"},
            "Error Rate": {"value": 0, "unit": "%"}
        }
        
        self.setup_ui()
        self.setup_timers()

    # --------------------------
    # UI Setup Methods
    # --------------------------
    
    def setup_ui(self):
        """Initialize all UI components with clean layout"""
        self.setWindowTitle("API Monitoring Dashboard")
        self.setMinimumSize(1000, 800)
        
        # Main layout with splitter for resizable sections
        main_layout = QVBoxLayout()
        splitter = QSplitter(Qt.Vertical)
        
        # Top section (status and metrics)
        top_widget = QWidget()
        top_layout = QHBoxLayout()
        
        # Left panel - Status and SP controls
        left_panel = self.create_left_panel()
        top_layout.addWidget(left_panel, stretch=1)
        
        # Right panel - Metrics
        right_panel = self.create_metrics_panel()
        top_layout.addWidget(right_panel, stretch=1)
        
        top_widget.setLayout(top_layout)
        splitter.addWidget(top_widget)
        
        # Bottom section (API calls and details)
        bottom_widget = QWidget()
        bottom_layout = QHBoxLayout()
        
        # API calls table
        calls_panel = self.create_api_calls_panel()
        bottom_layout.addWidget(calls_panel, stretch=2)
        
        # Response details
        details_panel = self.create_details_panel()
        bottom_layout.addWidget(details_panel, stretch=1)
        
        bottom_widget.setLayout(bottom_layout)
        splitter.addWidget(bottom_widget)
        
        # Set splitter sizes
        splitter.setSizes([300, 500])
        
        main_layout.addWidget(splitter)
        self.setLayout(main_layout)
        
        # Apply styling
        self.apply_styles()
    
    def create_left_panel(self):
        """Create the left panel with status and SP controls"""
        panel = QWidget()
        layout = QVBoxLayout()
        
        # Status section
        status_group = QGroupBox("Connection Status")
        status_layout = QVBoxLayout()
        
        # Connection status
        self.status_indicator = QLabel("● Not Connected")
        self.status_indicator.setFont(QFont("Arial", 10, QFont.Bold))
        self.refresh_button = QPushButton("Refresh Status")
        self.refresh_button.clicked.connect(self.update_status)
        
        status_row = QHBoxLayout()
        status_row.addWidget(self.status_indicator)
        status_row.addStretch()
        status_row.addWidget(self.refresh_button)
        status_layout.addLayout(status_row)
        
        # Add divider
        status_layout.addWidget(self.create_divider())
        
        # Uptime and last check
        self.uptime_label = QLabel("Uptime: 00:00:00")
        self.last_check_label = QLabel("Last checked: Never")
        status_layout.addWidget(self.uptime_label)
        status_layout.addWidget(self.last_check_label)
        
        # Add divider
        status_layout.addWidget(self.create_divider())
        
        # Buffer status
        self.buffer_label = QLabel("Buffer: 0 files")
        self.buffer_status_label = QLabel("Status: Inactive")
        buffer_layout = QHBoxLayout()
        buffer_layout.addWidget(self.buffer_label)
        buffer_layout.addWidget(self.buffer_status_label)
        status_layout.addLayout(buffer_layout)
        
        status_group.setLayout(status_layout)
        layout.addWidget(status_group)
        
        # SP Controls section
        sp_group = QGroupBox("Stored Procedure Controls")
        sp_layout = QVBoxLayout()
        
        # SP Name
        sp_name_layout = QHBoxLayout()
        sp_name_layout.addWidget(QLabel("SP Name:"))
        self.sp_name_edit = QLineEdit()
        self.sp_name_edit.setText(self.api_manager.sp_name if self.api_manager else "")
        self.sp_name_edit.textChanged.connect(self.update_sp_name)
        sp_name_layout.addWidget(self.sp_name_edit)
        sp_layout.addLayout(sp_name_layout)
        
        # Threshold
        threshold_layout = QHBoxLayout()
        threshold_layout.addWidget(QLabel("Threshold:"))
        self.threshold_input = QLineEdit("10")
        self.threshold_input.setValidator(QIntValidator(1, 1000))
        threshold_layout.addWidget(self.threshold_input)
        sp_layout.addLayout(threshold_layout)
        
        # Auto-call toggle
        self.auto_call_checkbox = QCheckBox("Enable auto SP calls")
        self.auto_call_checkbox.setChecked(True)
        self.auto_call_checkbox.stateChanged.connect(self.toggle_auto_sp_call)
        sp_layout.addWidget(self.auto_call_checkbox)
        
        # Manual call button
        self.manual_call_btn = QPushButton("Execute SP Now")
        self.manual_call_btn.clicked.connect(self.call_sp_manually)
        sp_layout.addWidget(self.manual_call_btn)
        
        sp_group.setLayout(sp_layout)
        layout.addWidget(sp_group)
        
        # Add stretch to push everything up
        layout.addStretch()
        
        panel.setLayout(layout)
        return panel
    
    def create_metrics_panel(self):
        """Create the metrics panel"""
        panel = QWidget()
        layout = QVBoxLayout()
        
        metrics_group = QGroupBox("Performance Metrics")
        metrics_layout = QVBoxLayout()
        
        self.metrics_table = QTableWidget()
        self.metrics_table.setColumnCount(3)
        self.metrics_table.setHorizontalHeaderLabels(["Metric", "Value", "Unit"])
        self.metrics_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.metrics_table.setEditTriggers(QTableWidget.NoEditTriggers)
        
        # Set table properties
        self.metrics_table.verticalHeader().setVisible(False)
        self.metrics_table.setShowGrid(False)
        self.metrics_table.setAlternatingRowColors(True)
        
        metrics_layout.addWidget(self.metrics_table)
        metrics_group.setLayout(metrics_layout)
        
        layout.addWidget(metrics_group)
        panel.setLayout(layout)
        return panel
    
    def create_api_calls_panel(self):
        """Create the API calls panel"""
        panel = QWidget()
        layout = QVBoxLayout()
        
        calls_group = QGroupBox("Recent API Calls")
        calls_layout = QVBoxLayout()
        
        self.calls_table = QTableWidget()
        self.calls_table.setColumnCount(5)
        self.calls_table.setHorizontalHeaderLabels(["Time", "Endpoint", "Status", "Code", "Duration"])
        self.calls_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.calls_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.calls_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.calls_table.itemSelectionChanged.connect(self.show_response_details)
        
        # Table styling
        self.calls_table.verticalHeader().setVisible(False)
        self.calls_table.setAlternatingRowColors(True)
        
        calls_layout.addWidget(self.calls_table)
        
        # Add action buttons
        button_layout = QHBoxLayout()
        self.save_button = QPushButton("Save to JSON")
        self.save_button.clicked.connect(self.save_to_json)
        self.force_refresh_button = QPushButton("Force Refresh")
        self.force_refresh_button.clicked.connect(self.force_refresh)
        
        button_layout.addWidget(self.save_button)
        button_layout.addWidget(self.force_refresh_button)
        button_layout.addStretch()
        
        calls_layout.addLayout(button_layout)
        calls_group.setLayout(calls_layout)
        
        layout.addWidget(calls_group)
        panel.setLayout(layout)
        return panel
    
    def create_details_panel(self):
        """Create the response details panel"""
        panel = QWidget()
        layout = QVBoxLayout()
        
        details_group = QGroupBox("Response Details")
        details_layout = QVBoxLayout()
        
        self.response_text = QTextEdit()
        self.response_text.setReadOnly(True)
        
        # Action buttons
        button_layout = QHBoxLayout()
        self.clear_button = QPushButton("Clear")
        self.clear_button.clicked.connect(self.clear_response)
        self.copy_button = QPushButton("Copy")
        self.copy_button.clicked.connect(self.copy_response)
        
        button_layout.addWidget(self.clear_button)
        button_layout.addWidget(self.copy_button)
        button_layout.addStretch()
        
        details_layout.addWidget(self.response_text)
        details_layout.addLayout(button_layout)
        details_group.setLayout(details_layout)
        
        layout.addWidget(details_group)
        panel.setLayout(layout)
        return panel
    
    def create_divider(self):
        """Create a horizontal divider line"""
        line = QFrame()
        line.setFrameShape(QFrame.HLine)
        line.setFrameShadow(QFrame.Sunken)
        return line
    
    def apply_styles(self):
        """Apply consistent styling to the UI"""
        self.setStyleSheet("""
            QGroupBox {
                font-size: 12px;
                font-weight: bold;
                border: 1px solid #ccc;
                border-radius: 5px;
                margin-top: 10px;
                padding-top: 15px;
            }
            
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 3px;
            }
            
            QTableWidget {
                border: 1px solid #ddd;
                font-size: 11px;
                selection-background-color: #e6f2ff;
            }
            
            QTextEdit {
                border: 1px solid #ddd;
                font-family: Consolas, monospace;
                font-size: 11px;
            }
            
            QPushButton {
                padding: 5px 10px;
                min-width: 80px;
            }
            
            QLineEdit {
                padding: 3px;
            }
        """)
        
        # Status indicator colors
        self.status_indicator.setStyleSheet("""
            QLabel {
                color: #888;
                padding: 5px;
            }
        """)

    # --------------------------
    # Timer Setup
    # --------------------------
    
    def setup_timers(self):
        """Initialize and start update timers"""
        self.update_timer = QTimer()
        self.update_timer.timeout.connect(self.update_status)
        self.update_timer.start(5000)  # Update every 5 seconds
    
    # --------------------------
    # Core Functionality Methods
    # --------------------------
    
    def update_status(self):
        """Update all status displays"""
        if not self.api_manager:
            return
            
        try:
            self.update_connection_status()
            self.update_uptime_display()
            self.update_last_check_time()
            self.update_buffer_stats()
            self.update_api_calls()
            self.update_metrics()
        except Exception as e:
            self.logger.error(f"Error updating status: {str(e)}")
    
    def update_connection_status(self):
        """Update the API connection status display"""
        if self.api_manager.is_authenticated:
            self.status_indicator.setText("● Connected")
            self.status_indicator.setStyleSheet("color: #4CAF50;")  # Green
        else:
            self.status_indicator.setText("● Disconnected")
            self.status_indicator.setStyleSheet("color: #F44336;")  # Red
    
    def update_uptime_display(self):
        """Update the uptime display"""
        uptime = self.api_manager.get_uptime()
        self.uptime_label.setText(f"Uptime: {uptime}")
    
    def update_last_check_time(self):
        """Update the last check time display"""
        last_check = self.api_manager.get_last_check_time()
        self.last_check_label.setText(f"Last checked: {last_check}")
    
    def update_buffer_stats(self):
        """Update the buffer statistics display"""
        buffer_stats = self.api_manager.get_buffer_stats()
        self.buffer_label.setText(f"Buffer: {buffer_stats['total_files']} files")
        
        if buffer_stats['api_paused']:
            self.buffer_status_label.setText("Status: Paused")
            self.buffer_status_label.setStyleSheet("color: #FF9800;")  # Orange
        else:
            self.buffer_status_label.setText("Status: Active")
            self.buffer_status_label.setStyleSheet("color: #4CAF50;")  # Green
    
    def update_metrics(self):
        """Update the metrics table with current data"""
        response_history = self.api_manager.get_response_history() if self.api_manager else []
        
        if response_history:
            # Calculate metrics
            total_calls = len(response_history)
            success_calls = sum(1 for r in response_history if r["status"] == "Success")
            success_rate = (success_calls / total_calls) * 100 if total_calls > 0 else 0
            avg_response_time = sum(r["duration"] for r in response_history) / total_calls if total_calls > 0 else 0
            time_diff = (datetime.now() - self.start_time).total_seconds() / 60
            requests_per_min = total_calls / time_diff if time_diff > 0 else 0
            error_rate = 100 - success_rate
            
            # Update metrics dictionary
            self.metrics = {
                "Response Time": {"value": f"{avg_response_time:.2f}", "unit": "ms"},
                "Success Rate": {"value": f"{success_rate:.2f}", "unit": "%"},
                "Requests/Min": {"value": f"{requests_per_min:.2f}", "unit": "req/min"},
                "Error Rate": {"value": f"{error_rate:.2f}", "unit": "%"}
            }
        
        # Populate metrics table
        self.metrics_table.setRowCount(0)
        for metric, data in self.metrics.items():
            row = self.metrics_table.rowCount()
            self.metrics_table.insertRow(row)
            
            metric_item = QTableWidgetItem(metric)
            value_item = QTableWidgetItem(str(data["value"]))
            unit_item = QTableWidgetItem(data["unit"])
            
            # Set items non-editable
            for item in [metric_item, value_item, unit_item]:
                item.setFlags(item.flags() & ~Qt.ItemIsEditable)
            
            self.metrics_table.setItem(row, 0, metric_item)
            self.metrics_table.setItem(row, 1, value_item)
            self.metrics_table.setItem(row, 2, unit_item)
    
    def update_api_calls(self):
        """Update the API calls table with response history"""
        response_history = self.api_manager.get_response_history() if self.api_manager else []
        response_history = response_history[-10:]  # Keep only the last 10 calls
        
        self.calls_table.setRowCount(0)
        for response in response_history:
            self.add_api_call_to_table(response)
    
    def add_api_call_to_table(self, response):
        """Add a single API call to the calls table"""
        row = self.calls_table.rowCount()
        self.calls_table.insertRow(row)
        
        # Time
        timestamp = datetime.now().strftime("%H:%M:%S")
        time_item = QTableWidgetItem(timestamp)
        
        # Endpoint
        endpoint = response.get("endpoint", "Unknown")
        endpoint_item = QTableWidgetItem(endpoint)
        
        # Status
        status = response.get("status", "Unknown")
        status_item = QTableWidgetItem(status)
        #status_item.setForeground(QColor("#4CAF50") if status == "Success" else status_item.setForeground(QColor("#F44336"))
        if status == "Success":
           status_item.setForeground(QColor("#4CAF50"))  # Green
        else:
           status_item.setForeground(QColor("#F44336"))  # Red
        
        # Status Code
        status_code = str(response.get("status_code", ""))
        status_code_item = QTableWidgetItem(status_code)
        if status_code.startswith("2"):
            status_code_item.setForeground(QColor("#4CAF50"))
        elif status_code.startswith("4") or status_code.startswith("5"):
            status_code_item.setForeground(QColor("#F44336"))
        else:
            status_code_item.setForeground(QColor("#FF9800"))
        
        # Duration
        duration = response.get("duration", 0)
        duration_item = QTableWidgetItem(f"{duration}ms")
        
        # Set all items non-editable
        for item in [time_item, endpoint_item, status_item, status_code_item, duration_item]:
            item.setFlags(item.flags() & ~Qt.ItemIsEditable)
        
        # Add items to table
        self.calls_table.setItem(row, 0, time_item)
        self.calls_table.setItem(row, 1, endpoint_item)
        self.calls_table.setItem(row, 2, status_item)
        self.calls_table.setItem(row, 3, status_code_item)
        self.calls_table.setItem(row, 4, duration_item)
        
        # Store response for details view
        self.api_responses[timestamp] = response.get("response", {})
    
    # --------------------------
    # Response Details Methods
    # --------------------------
    
    def show_response_details(self):
        """Display details for the selected API call"""
        selected_items = self.calls_table.selectedItems()
        if not selected_items:
            return
            
        row = selected_items[0].row()
        timestamp = self.calls_table.item(row, 0).text()
        
        if timestamp in self.api_responses:
            response = self.api_responses[timestamp]
            self.display_response_details(timestamp, row, response)
    
    def display_response_details(self, timestamp, row, response):
        """Format and display response details"""
        self.response_text.clear()
        self.response_text.append(f"=== API Call Details ===")
        self.response_text.append(f"Time: {timestamp}")
        self.response_text.append(f"Endpoint: {self.calls_table.item(row, 1).text()}")
        self.response_text.append(f"Status: {self.calls_table.item(row, 2).text()}")
        self.response_text.append(f"Status Code: {self.calls_table.item(row, 3).text()}")
        self.response_text.append(f"Duration: {self.calls_table.item(row, 4).text()}")
        self.response_text.append("\n=== Response Data ===")
        
        if isinstance(response, dict):
            formatted_response = json.dumps(response, indent=2)
            self.response_text.append(formatted_response)
        else:
            self.response_text.append(str(response))
        
        self.logger.info(f"API Response Details:\n{self.response_text.toPlainText()}")
    
    def clear_response(self):
        """Clear the response text area"""
        self.response_text.clear()
    
    def copy_response(self):
        """Copy response text to clipboard"""
        clipboard = QApplication.clipboard()
        clipboard.setText(self.response_text.toPlainText())
    
    # --------------------------
    # Stored Procedure Methods
    # --------------------------
    
    def toggle_auto_sp_call(self, state):
        """Toggle automatic stored procedure calling"""
        if self.api_manager:
            self.api_manager.auto_sp_call = bool(state)
            self.logger.info(f"Auto SP calling {'enabled' if state else 'disabled'}")
    
    def call_sp_manually(self):
        """Execute the stored procedure manually"""
        if not self.api_manager:
            return
            
        try:
            sp_name = self.sp_name_edit.text().strip()
            if not sp_name:
                QMessageBox.warning(self, "Error", "Please enter a stored procedure name")
                return
                
            # Update API manager settings
            self.api_manager.sp_name = sp_name
            self.api_manager.sp_threshold = int(self.threshold_input.text())
            
            # Execute the SP
            self.api_manager.check_and_run_sp()
            QMessageBox.information(self, "Success", f"Stored procedure {sp_name} executed successfully")
            
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to execute stored procedure: {str(e)}")
            self.logger.error(f"Error executing stored procedure: {str(e)}")
    
    def update_sp_name(self, text):
        """Update the stored procedure name"""
        if self.api_manager:
            self.api_manager.sp_name = text
            self.logger.info(f"SP name updated to: {text}")
    
    # --------------------------
    # Utility Methods
    # --------------------------
    
    def process_buffer(self):
        """Process the buffer manually"""
        if self.api_manager:
            self.api_manager.process_buffer()
            self.update_status()
    
    def save_to_json(self):
        """Save the current response to a JSON file"""
        selected_items = self.calls_table.selectedItems()
        if not selected_items:
            return
            
        row = selected_items[0].row()
        timestamp = self.calls_table.item(row, 0).text()
        
        if timestamp in self.api_responses:
            response = self.api_responses[timestamp]
            self.save_response_to_file(timestamp, response)
    
    def save_response_to_file(self, timestamp, response):
        """Save response data to a JSON file"""
        try:
            os.makedirs("buffer", exist_ok=True)
            filename = f"buffer/response_{timestamp.replace(':', '-')}.json"
            
            with open(filename, "w") as f:
                json.dump(response, f, indent=2)
                
            QMessageBox.information(self, "Success", f"Response saved to {filename}")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to save response: {str(e)}")
    
    def force_refresh(self):
        """Force a refresh of the API data"""
        if self.api_manager:
            self.api_manager.fetch_terminal_data()
            self.update_status()
    
    # --------------------------
    # Cleanup Methods
    # --------------------------
    
    def cleanup(self):
        """Clean up resources before closing"""
        if hasattr(self, 'update_timer'):
            self.update_timer.stop()
    
    def closeEvent(self, event):
        """Handle widget close event"""
        self.cleanup()
        super().closeEvent(event)