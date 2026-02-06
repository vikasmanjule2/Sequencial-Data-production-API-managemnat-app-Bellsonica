import sys
import logging
from datetime import datetime, timedelta
from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel,
                            QPushButton, QTableWidget, QTableWidgetItem,
                            QHeaderView, QGroupBox, QTextEdit, QSplitter, QMessageBox,
                            QCheckBox, QLineEdit)
from PyQt5.QtCore import Qt, QTimer, pyqtSlot
from PyQt5.QtGui import QColor, QFont, QTextCursor, QIntValidator
import json
from PyQt5.QtWidgets import QApplication
import os

class APIMonitoringWidget(QWidget):
    def __init__(self, api_manager=None, logger=None, parent=None):
        super().__init__(parent)
        self.api_manager = api_manager
        self.logger = logger
        self.setup_ui()
        self.setup_monitoring()
        
    def setup_ui(self):
        """Set up the UI components"""
        layout = QVBoxLayout()
        
        # Status Section
        status_group = QGroupBox("API Status")
        status_layout = QVBoxLayout()
        
        # Status row with refresh button
        status_row = QHBoxLayout()
        self.status_label = QLabel("Status: Not Connected")
        self.status_label.setStyleSheet("font-weight: bold;")
        self.refresh_button = QPushButton("Refresh")
        self.refresh_button.clicked.connect(self.update_status)
        status_row.addWidget(self.status_label)
        status_row.addStretch()
        status_row.addWidget(self.refresh_button)
        status_layout.addLayout(status_row)
        
        # Uptime and Last Check
        uptime_row = QHBoxLayout()
        self.uptime_label = QLabel("Uptime: 00:00:00")
        self.last_check_label = QLabel("Last Check: Never")
        uptime_row.addWidget(self.uptime_label)
        uptime_row.addStretch()
        uptime_row.addWidget(self.last_check_label)
        status_layout.addLayout(uptime_row)
        
        # Buffer Status
        buffer_row = QHBoxLayout()
        self.buffer_label = QLabel("Buffer: 0 files")
        self.buffer_status_label = QLabel("Status: Active")
        self.buffer_status_label.setStyleSheet("color: green;")
        buffer_row.addWidget(self.buffer_label)
        buffer_row.addStretch()
        buffer_row.addWidget(self.buffer_status_label)
        status_layout.addLayout(buffer_row)
        
        # SP Configuration
        sp_row = QHBoxLayout()
        sp_label = QLabel("SP Name:")
        self.sp_name_edit = QLineEdit()
        self.sp_name_edit.setText(self.api_manager.sp_name)
        self.sp_name_edit.textChanged.connect(self.update_sp_name)
        sp_row.addWidget(sp_label)
        sp_row.addWidget(self.sp_name_edit)
        status_layout.addLayout(sp_row)
        
        status_group.setLayout(status_layout)
        layout.addWidget(status_group)
        
        # Metrics Section
        metrics_group = QGroupBox("API Metrics")
        metrics_layout = QVBoxLayout()
        
        self.metrics_table = QTableWidget()
        self.metrics_table.setColumnCount(3)
        self.metrics_table.setHorizontalHeaderLabels(["Metric", "Value", "Unit"])
        self.metrics_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.metrics_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        metrics_layout.addWidget(self.metrics_table)
        
        metrics_group.setLayout(metrics_layout)
        layout.addWidget(metrics_group)
        
        # Stored Procedure Controls
        sp_group = QGroupBox("Stored Procedure Settings")
        sp_layout = QVBoxLayout()
        
        # Auto-call toggle
        auto_call_layout = QHBoxLayout()
        self.auto_call_checkbox = QCheckBox("Auto-call SP")
        self.auto_call_checkbox.setChecked(True)
        self.auto_call_checkbox.stateChanged.connect(self.toggle_auto_sp_call)
        auto_call_layout.addWidget(self.auto_call_checkbox)
        sp_layout.addLayout(auto_call_layout)
        
        # SP Configuration
        config_layout = QHBoxLayout()
        
        # Threshold Value
        threshold_layout = QVBoxLayout()
        threshold_layout.addWidget(QLabel("Threshold:"))
        self.threshold_input = QLineEdit("10")
        self.threshold_input.setValidator(QIntValidator(1, 1000))
        threshold_layout.addWidget(self.threshold_input)
        config_layout.addLayout(threshold_layout)
        
        sp_layout.addLayout(config_layout)
        
        # Manual SP Call Button
        manual_call_btn = QPushButton("Call SP Manually")
        manual_call_btn.clicked.connect(self.call_sp_manually)
        sp_layout.addWidget(manual_call_btn)
        
        sp_group.setLayout(sp_layout)
        layout.addWidget(sp_group)
        
        # API Calls Table
        calls_group = QGroupBox("Recent API Calls")
        calls_layout = QVBoxLayout()
        
        self.calls_table = QTableWidget()
        self.calls_table.setColumnCount(5)
        self.calls_table.setHorizontalHeaderLabels(["Time", "Status", "Status Code", "Message", "Data Count"])
        self.calls_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.calls_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.calls_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.calls_table.itemSelectionChanged.connect(self.show_response_details)
        calls_layout.addWidget(self.calls_table)
        
        calls_group.setLayout(calls_layout)
        layout.addWidget(calls_group)
        
        # Response Details
        details_group = QGroupBox("Response Details")
        details_layout = QVBoxLayout()
        
        self.response_text = QTextEdit()
        self.response_text.setReadOnly(True)
        details_layout.addWidget(self.response_text)
        
        # Add buttons for response text
        button_layout = QHBoxLayout()
        clear_btn = QPushButton("Clear")
        clear_btn.clicked.connect(self.clear_response)
        copy_btn = QPushButton("Copy")
        copy_btn.clicked.connect(self.copy_response)
        button_layout.addWidget(clear_btn)
        button_layout.addWidget(copy_btn)
        details_layout.addLayout(button_layout)
        
        details_group.setLayout(details_layout)
        layout.addWidget(details_group)
        
        self.setLayout(layout)
        
        # Start the update timer
        self.update_timer = QTimer()
        self.update_timer.timeout.connect(self.update_status)
        self.update_timer.start(5000)  # Update every 5 seconds
        
    def setup_monitoring(self):
        # Initialize monitoring data
        self.start_time = datetime.now()
        self.api_calls = []
        self.api_responses = {}  # Store responses by timestamp
        self.metrics = {
            "Response Time": {"value": 0, "unit": "ms"},
            "Success Rate": {"value": 0, "unit": "%"},
            "Requests/Min": {"value": 0, "unit": "req/min"},
            "Error Rate": {"value": 0, "unit": "%"}
        }
        
    def update_status(self):
        """Update the API status display"""
        try:
            if not self.api_manager:
                return
                
            # Update status label
            if self.api_manager.is_authenticated:
                self.status_label.setText("API Status: Connected")
                self.status_label.setStyleSheet("color: green")
            else:
                self.status_label.setText("API Status: Disconnected")
                self.status_label.setStyleSheet("color: red")
            
            # Update uptime
            uptime = self.api_manager.get_uptime()
            self.uptime_label.setText(f"Uptime: {uptime}")
            
            # Update last check time
            last_check = self.api_manager.get_last_check_time()
            self.last_check_label.setText(f"Last Check: {last_check}")
            
            # Update buffer stats
            buffer_stats = self.api_manager.get_buffer_stats()
            self.buffer_label.setText(f"Buffer: {buffer_stats['total_files']} files")
            
            if buffer_stats['api_paused']:
                self.buffer_status_label.setText("Status: Paused")
                self.buffer_status_label.setStyleSheet("color: orange")
            else:
                self.buffer_status_label.setText("Status: Active")
                self.buffer_status_label.setStyleSheet("color: green")
            
            # Update API calls from response history
            self.update_api_calls()
            
            # Update metrics
            self.update_metrics()
            
        except Exception as e:
            self.logger.error(f"Error updating status: {str(e)}")
        
    def update_metrics(self):
        # Clear existing metrics
        self.metrics_table.setRowCount(0)
        
        # Calculate metrics from response history
        response_history = self.api_manager.get_response_history()
        if response_history:
            # Calculate success rate
            total_calls = len(response_history)
            success_calls = sum(1 for r in response_history if r["status"] == "Success")
            success_rate = (success_calls / total_calls) * 100 if total_calls > 0 else 0
            
            # Calculate average response time
            avg_response_time = sum(r["duration"] for r in response_history) / total_calls if total_calls > 0 else 0
            
            # Calculate requests per minute
            if len(response_history) >= 2:
                time_diff = (datetime.now() - self.start_time).total_seconds() / 60
                requests_per_min = total_calls / time_diff if time_diff > 0 else 0
            else:
                requests_per_min = 0
            
            # Calculate error rate
            error_rate = 100 - success_rate
            
            # Update metrics
            self.metrics = {
                "Response Time": {"value": f"{avg_response_time:.2f}", "unit": "ms"},
                "Success Rate": {"value": f"{success_rate:.2f}", "unit": "%"},
                "Requests/Min": {"value": f"{requests_per_min:.2f}", "unit": "req/min"},
                "Error Rate": {"value": f"{error_rate:.2f}", "unit": "%"}
            }
        
        # Add metrics to table
        for metric, data in self.metrics.items():
            row = self.metrics_table.rowCount()
            self.metrics_table.insertRow(row)
            
            self.metrics_table.setItem(row, 0, QTableWidgetItem(metric))
            self.metrics_table.setItem(row, 1, QTableWidgetItem(str(data["value"])))
            self.metrics_table.setItem(row, 2, QTableWidgetItem(data["unit"]))
            
    def update_api_calls(self):
        """Update the API calls table with response history from APIManager"""
        if not self.api_manager:
            return
            
        # Get response history from APIManager
        response_history = self.api_manager.get_response_history()
        
        # Keep only the last 10 calls
        response_history = response_history[-10:] if response_history else []
        
        # Update calls table
        self.calls_table.setRowCount(0)
        for response in response_history:
            row = self.calls_table.rowCount()
            self.calls_table.insertRow(row)
            
            # Time
            timestamp = datetime.now().strftime("%H:%M:%S")
            self.calls_table.setItem(row, 0, QTableWidgetItem(timestamp))
            
            # Endpoint
            self.calls_table.setItem(row, 1, QTableWidgetItem(response.get("endpoint", "Unknown")))
            
            # Status
            status = response.get("status", "Unknown")
            status_item = QTableWidgetItem(status)
            if status == "Success":
                status_item.setForeground(QColor(0, 128, 0))  # Green
            else:
                status_item.setForeground(QColor(255, 0, 0))  # Red
            self.calls_table.setItem(row, 2, status_item)
            
            # Status Code
            status_code = str(response.get("status_code", ""))
            status_code_item = QTableWidgetItem(status_code)
            if status_code.startswith("2"):
                status_code_item.setForeground(QColor(0, 128, 0))  # Green
            elif status_code.startswith("4") or status_code.startswith("5"):
                status_code_item.setForeground(QColor(255, 0, 0))  # Red
            else:
                status_code_item.setForeground(QColor(255, 165, 0))  # Orange
            self.calls_table.setItem(row, 3, status_code_item)
            
            # Duration
            duration = response.get("duration", 0)
            self.calls_table.setItem(row, 4, QTableWidgetItem(f"{duration}ms"))
            
            # Store response for details view
            self.api_responses[timestamp] = response.get("response", {})
            
    def add_api_call(self, endpoint, status, duration, response=None):
        timestamp = datetime.now().strftime("%H:%M:%S")
        call = {
            "time": timestamp,
            "endpoint": endpoint,
            "status": status,
            "duration": duration
        }
        
        # Add status code if available
        if response and isinstance(response, dict):
            if "status_code" in response:
                call["status_code"] = response["status_code"]
            elif "Status" in response:
                call["status_code"] = response["Status"]
                
        self.api_calls.append(call)
        
        # Store response if provided
        if response:
            self.api_responses[timestamp] = response
            
        self.update_api_calls()
        
    def show_response_details(self):
        """Show response details for selected API call"""
        selected_items = self.calls_table.selectedItems()
        if not selected_items:
            return
            
        row = selected_items[0].row()
        timestamp = self.calls_table.item(row, 0).text()
        
        if timestamp in self.api_responses:
            response = self.api_responses[timestamp]
            self.response_text.clear()
            
            # Format the response nicely
            self.response_text.append(f"=== API Call Details ===")
            self.response_text.append(f"Time: {timestamp}")
            self.response_text.append(f"Endpoint: {self.calls_table.item(row, 1).text()}")
            self.response_text.append(f"Status: {self.calls_table.item(row, 2).text()}")
            self.response_text.append(f"Status Code: {self.calls_table.item(row, 3).text()}")
            self.response_text.append(f"Duration: {self.calls_table.item(row, 4).text()}")
            self.response_text.append("\n=== Response Data ===")
            
            # Format JSON response if available
            if isinstance(response, dict):
                formatted_response = json.dumps(response, indent=2)
                self.response_text.append(formatted_response)
            else:
                self.response_text.append(str(response))
                
            # Log the response
            self.logger.info(f"API Response Details:\n{self.response_text.toPlainText()}")
                
    def clear_response(self):
        """Clear the response text area"""
        self.response_text.clear()
        
    def copy_response(self):
        """Copy the response text to clipboard"""
        clipboard = QApplication.clipboard()
        clipboard.setText(self.response_text.toPlainText())
        
    def update_metric(self, name, value, unit=None):
        if name in self.metrics:
            self.metrics[name]["value"] = value
            if unit:
                self.metrics[name]["unit"] = unit
            self.update_metrics()
        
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
            
            # Create directory if it doesn't exist
            os.makedirs("buffer", exist_ok=True)
            
            # Generate filename with timestamp
            filename = f"buffer/response_{timestamp.replace(':', '-')}.json"
            
            try:
                # Save data to JSON file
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
        
    def toggle_auto_sp_call(self, state):
        """Toggle automatic SP calling"""
        if self.api_manager:
            self.api_manager.auto_sp_call = bool(state)
            self.logger.info(f"Auto SP calling {'enabled' if state else 'disabled'}")
            
    def call_sp_manually(self):
        """Call the stored procedure manually"""
        try:
            if not self.api_manager:
                return
                
            sp_name = self.sp_name_edit.text().strip()
            if not sp_name:
                QMessageBox.warning(self, "Error", "Please enter a stored procedure name")
                return
                
            # Update API manager's SP settings
            self.api_manager.sp_name = sp_name
            self.api_manager.sp_threshold = int(self.threshold_input.text())
            
            # Execute the SP
            self.api_manager.check_and_run_sp()
            QMessageBox.information(self, "Success", f"Stored procedure {sp_name} executed successfully")
            
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to execute stored procedure: {str(e)}")
            self.logger.error(f"Error executing stored procedure: {str(e)}")
        
    def update_sp_name(self, text):
        """Update the SP name in the API manager"""
        self.api_manager.sp_name = text
        self.logger.info(f"SP name updated to: {text}")
        
    def cleanup(self):
        """Clean up resources before closing"""
        if self.update_timer:
            self.update_timer.stop()
            
    def closeEvent(self, event):
        """Handle widget close event"""
        self.cleanup()
        super().closeEvent(event) 