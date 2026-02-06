import sys
import logging
from datetime import datetime
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
    QPushButton, QTableWidget, QTableWidgetItem,
    QComboBox, QLineEdit, QFrame, QHeaderView,
    QMessageBox, QProgressBar, QGroupBox, QCheckBox,
    QSpinBox, QSplitter
)
from PyQt5.QtCore import Qt, QTimer, pyqtSlot, QThread, pyqtSignal
from PyQt5.QtGui import QIcon, QFont, QColor

from ui.styles import PRIMARY_COLOR, SECONDARY_COLOR, SUCCESS_COLOR, WARNING_COLOR, DANGER_COLOR


class BufferProcessorThread(QThread):
    """Thread for processing buffer files in the background"""
    progress = pyqtSignal(int, int)  # current, total
    file_processed = pyqtSignal(str, bool, str)  # file_path, success, message
    processing_complete = pyqtSignal()
    
    def __init__(self, api_manager, file_paths):
        super().__init__()
        self.api_manager = api_manager
        self.file_paths = file_paths
        self.running = True
        
    def run(self):
        """Process files in the background"""
        total_files = len(self.file_paths)
        
        for i, file_path in enumerate(self.file_paths):
            if not self.running:
                break
                
            # Process the file
            success, message = self.api_manager.process_buffer_file(file_path)
            
            # Emit signals
            self.progress.emit(i + 1, total_files)
            self.file_processed.emit(file_path, success, message)
            
            # Small delay to prevent overloading
            self.msleep(100)
        
        self.processing_complete.emit()
        
    def stop(self):
        """Stop the processing thread"""
        self.running = False


class BufferManagementWidget(QWidget):
    def __init__(self, api_manager, logger=None):
        super().__init__()
        
        self.api_manager = api_manager
        self.logger = logger or logging.getLogger(__name__)
        
        # Initialize variables
        self.buffer_files = []
        self.processor_thread = None
        
        # Set up the UI
        self.setup_ui()
        
        # Initial data load
        self.refresh_data()
        
        # Start timer for periodic updates
        self.update_timer = QTimer(self)
        self.update_timer.timeout.connect(self.refresh_data)
        self.update_timer.start(10000)  # Update every 10 seconds
        
    def setup_ui(self):
        """Set up the buffer management UI"""
        main_layout = QVBoxLayout(self)
        
        # Status section
        status_group = QGroupBox("Buffer Status")
        status_layout = QHBoxLayout(status_group)
        
        # Buffer usage
        buffer_frame = QFrame()
        buffer_frame_layout = QVBoxLayout(buffer_frame)
        buffer_frame_layout.setContentsMargins(0, 0, 0, 0)
        
        buffer_label = QLabel("Buffer Usage:")
        buffer_label.setStyleSheet("font-weight: bold;")
        
        self.buffer_progress = QProgressBar()
        self.buffer_progress.setRange(0, 100)
        self.buffer_progress.setValue(0)
        self.buffer_progress.setFormat("%v%% (%p file(s))")
        self.buffer_progress.setTextVisible(True)
        
        buffer_frame_layout.addWidget(buffer_label)
        buffer_frame_layout.addWidget(self.buffer_progress)
        
        # API status
        api_frame = QFrame()
        api_frame_layout = QVBoxLayout(api_frame)
        api_frame_layout.setContentsMargins(0, 0, 0, 0)
        
        api_label = QLabel("API Status:")
        api_label.setStyleSheet("font-weight: bold;")
        
        self.api_status_label = QLabel("Unknown")
        self.api_status_label.setStyleSheet("font-size: 14px; font-weight: bold; color: gray;")
        
        # API call interval input
        interval_label = QLabel("API Call Interval (s):")
        self.api_call_interval_input = QSpinBox()
        self.api_call_interval_input.setRange(1, 60)
        self.api_call_interval_input.setValue(self.api_manager.API_CALL_INTERVAL)  # Use class constant
        self.api_call_interval_input.valueChanged.connect(self.update_api_call_interval)
        
        # Buffer process delay input
        buffer_delay_label = QLabel("Buffer Process Delay (s):")
        self.buffer_process_delay_input = QSpinBox()
        self.buffer_process_delay_input.setRange(1, 60)
        self.buffer_process_delay_input.setValue(self.api_manager.BUFFER_PROCESS_DELAY)
        self.buffer_process_delay_input.valueChanged.connect(self.update_buffer_process_delay)
        
        api_frame_layout.addWidget(api_label)
        api_frame_layout.addWidget(self.api_status_label)
        api_frame_layout.addWidget(interval_label)
        api_frame_layout.addWidget(self.api_call_interval_input)
        api_frame_layout.addWidget(buffer_delay_label)
        api_frame_layout.addWidget(self.buffer_process_delay_input)
        
        # Controls
        controls_frame = QFrame()
        controls_layout = QVBoxLayout(controls_frame)
        controls_layout.setContentsMargins(0, 0, 0, 0)
        
        self.pause_resume_btn = QPushButton("Pause API")
        self.pause_resume_btn.clicked.connect(self.toggle_api_paused)
        
        refresh_btn = QPushButton("Refresh")
        refresh_btn.clicked.connect(self.refresh_data)
        
        controls_layout.addWidget(self.pause_resume_btn)
        controls_layout.addWidget(refresh_btn)
        
        # Add widgets to status layout
        status_layout.addWidget(buffer_frame, 3)
        status_layout.addWidget(api_frame, 2)
        status_layout.addWidget(controls_frame, 1)
        
        main_layout.addWidget(status_group)
        
        # Splitter for buffer files and processing section
        splitter = QSplitter(Qt.Vertical)
        
        # Buffer files section
        buffer_files_group = QGroupBox("Buffer Files")
        buffer_files_layout = QVBoxLayout(buffer_files_group)
        
        # Filter controls
        filter_frame = QFrame()
        filter_layout = QHBoxLayout(filter_frame)
        filter_layout.setContentsMargins(0, 0, 0, 0)
        
        search_label = QLabel("Search:")
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Search by PSN...")
        self.search_input.returnPressed.connect(self.filter_buffer_files)
        
        buffer_type_label = QLabel("Buffer Type:")
        self.buffer_type_combo = QComboBox()
        self.buffer_type_combo.addItems(["All", "Primary", "Backup"])
        self.buffer_type_combo.currentTextChanged.connect(self.filter_buffer_files)
        
        retry_label = QLabel("Retry Count:")
        self.retry_combo = QComboBox()
        self.retry_combo.addItems(["All", "0", "1", "2", "3+"])
        self.retry_combo.currentTextChanged.connect(self.filter_buffer_files)
        
        search_btn = QPushButton("Search")
        search_btn.clicked.connect(self.filter_buffer_files)
        
        filter_layout.addWidget(search_label)
        filter_layout.addWidget(self.search_input, 3)
        filter_layout.addWidget(buffer_type_label)
        filter_layout.addWidget(self.buffer_type_combo, 1)
        filter_layout.addWidget(retry_label)
        filter_layout.addWidget(self.retry_combo, 1)
        filter_layout.addWidget(search_btn)
        
        buffer_files_layout.addWidget(filter_frame)
        
        # Buffer files table
        self.buffer_table = QTableWidget(0, 7)
        self.buffer_table.setHorizontalHeaderLabels([
            "File Name", "PSN", "Buffer Type", "Timestamp", 
            "Retry Count", "Selected", "Actions"
        ])
        self.buffer_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.buffer_table.horizontalHeader().setSectionResizeMode(5, QHeaderView.ResizeToContents)
        self.buffer_table.horizontalHeader().setSectionResizeMode(6, QHeaderView.ResizeToContents)
        self.buffer_table.setAlternatingRowColors(True)
        
        buffer_files_layout.addWidget(self.buffer_table)
        
        # Selection controls
        selection_frame = QFrame()
        selection_layout = QHBoxLayout(selection_frame)
        selection_layout.setContentsMargins(0, 0, 0, 0)
        
        self.select_all_checkbox = QCheckBox("Select All")
        self.select_all_checkbox.stateChanged.connect(self.toggle_select_all)
        
        selection_count_label = QLabel("Selected:")
        self.selection_count = QLabel("0")
        
        process_selected_btn = QPushButton("Process Selected")
        process_selected_btn.clicked.connect(self.process_selected_files)
        
        selection_layout.addWidget(self.select_all_checkbox)
        selection_layout.addStretch()
        selection_layout.addWidget(selection_count_label)
        selection_layout.addWidget(self.selection_count)
        selection_layout.addWidget(process_selected_btn)
        
        buffer_files_layout.addWidget(selection_frame)
        
        # Processing section
        processing_group = QGroupBox("Processing")
        processing_layout = QVBoxLayout(processing_group)
        
        # Progress bar
        self.processing_progress = QProgressBar()
        self.processing_progress.setRange(0, 100)
        self.processing_progress.setValue(0)
        self.processing_progress.setTextVisible(True)
        
        # Status label
        self.processing_status = QLabel("Ready")
        
        # Controls
        processing_controls = QHBoxLayout()
        
        self.start_processing_btn = QPushButton("Start Processing All")
        self.start_processing_btn.clicked.connect(self.process_all_files)
        
        self.stop_processing_btn = QPushButton("Stop Processing")
        self.stop_processing_btn.clicked.connect(self.stop_processing)
        self.stop_processing_btn.setEnabled(False)
        
        processing_controls.addWidget(self.start_processing_btn)
        processing_controls.addWidget(self.stop_processing_btn)
        
        # Add widgets to processing layout
        processing_layout.addWidget(self.processing_progress)
        processing_layout.addWidget(self.processing_status)
        processing_layout.addLayout(processing_controls)
        
        # Add widgets to splitter
        splitter.addWidget(buffer_files_group)
        splitter.addWidget(processing_group)
        
        # Set splitter sizes
        splitter.setSizes([300, 100])
        
        main_layout.addWidget(splitter)
    
    @pyqtSlot()
    def refresh_data(self):
        """Refresh the buffer data and update UI"""
        try:
            # Get buffer stats
            buffer_stats = self.api_manager.get_buffer_stats()
            
            # Update buffer progress
            self.buffer_progress.setValue(int(buffer_stats['buffer_usage_percent']))
            self.buffer_progress.setFormat("%v%% (%p file(s))")
            
            # Update API status
            if buffer_stats['total_files'] > 0:
                self.api_status_label.setText(f"Paused (Buffer: {buffer_stats['total_files']} files)")
                self.api_status_label.setStyleSheet("font-size: 14px; font-weight: bold; color: #dc3545;")
            elif self.api_manager.api_paused:
                self.api_status_label.setText("Paused (Manual)")
                self.api_status_label.setStyleSheet("font-size: 14px; font-weight: bold; color: #dc3545;")
            else:
                self.api_status_label.setText("Running")
                self.api_status_label.setStyleSheet("font-size: 14px; font-weight: bold; color: #28a745;")
            
            # Update API call interval input
            self.api_call_interval_input.setValue(self.api_manager.api_call_interval)
            
            # Get buffer files
            self.buffer_files = self.api_manager.get_buffer_files()
            
            # Update table
            self.update_buffer_table()
            
        except Exception as e:
            self.logger.error(f"Error refreshing data: {e}")
            QMessageBox.critical(self, "Error", f"Failed to refresh data: {str(e)}")
    
    def update_buffer_table(self):
        """Update the buffer files table"""
        # Clear table
        self.buffer_table.setRowCount(0)
        
        # Filter files
        filtered_files = self.filter_files()
        
        # Add rows
        for i, file in enumerate(filtered_files):
            self.buffer_table.insertRow(i)
            
            # Set data
            self.buffer_table.setItem(i, 0, QTableWidgetItem(file['file_name']))
            self.buffer_table.setItem(i, 1, QTableWidgetItem(file['psn']))
            self.buffer_table.setItem(i, 2, QTableWidgetItem(file['buffer_type'].capitalize()))
            self.buffer_table.setItem(i, 3, QTableWidgetItem(file['timestamp']))
            self.buffer_table.setItem(i, 4, QTableWidgetItem(str(file['retry_count'])))
            
            # Add checkbox for selection
            checkbox = QCheckBox()
            checkbox.setChecked(False)
            checkbox.stateChanged.connect(self.update_selection_count)
            
            checkbox_cell = QWidget()
            checkbox_layout = QHBoxLayout(checkbox_cell)
            checkbox_layout.addWidget(checkbox)
            checkbox_layout.setAlignment(Qt.AlignCenter)
            checkbox_layout.setContentsMargins(0, 0, 0, 0)
            
            self.buffer_table.setCellWidget(i, 5, checkbox_cell)
            
            # Add action buttons
            actions_widget = QWidget()
            actions_layout = QHBoxLayout(actions_widget)
            actions_layout.setContentsMargins(0, 0, 0, 0)
            
            process_btn = QPushButton("Process")
            process_btn.setProperty("file_path", file['file_path'])
            process_btn.clicked.connect(self.process_single_file)
            
            view_btn = QPushButton("View")
            view_btn.setProperty("file_path", file['file_path'])
            view_btn.setProperty("psn", file['psn'])
            view_btn.clicked.connect(self.view_file_contents)
            
            actions_layout.addWidget(process_btn)
            actions_layout.addWidget(view_btn)
            
            self.buffer_table.setCellWidget(i, 6, actions_widget)
        
        # Reset selection count
        self.update_selection_count()
    
    def filter_files(self):
        """Filter buffer files based on current filters"""
        search_text = self.search_input.text().lower()
        buffer_type = self.buffer_type_combo.currentText().lower()
        retry_count = self.retry_combo.currentText()
        
        filtered_files = []
        
        for file in self.buffer_files:
            # Filter by search text
            if search_text and search_text not in file['psn'].lower():
                continue
            
            # Filter by buffer type
            if buffer_type != "all" and file['buffer_type'] != buffer_type:
                continue
                
            # Filter by retry count
            if retry_count != "All":
                if retry_count == "3+" and file['retry_count'] < 3:
                    continue
                elif retry_count != "3+" and str(file['retry_count']) != retry_count:
                    continue
            
            filtered_files.append(file)
        
        return filtered_files
    
    def filter_buffer_files(self):
        """Apply filters and update the buffer table"""
        self.update_buffer_table()
    
    def toggle_select_all(self, state):
        """Toggle select all checkboxes"""
        for row in range(self.buffer_table.rowCount()):
            checkbox_widget = self.buffer_table.cellWidget(row, 5)
            if checkbox_widget:
                checkbox = checkbox_widget.findChild(QCheckBox)
                if checkbox:
                    checkbox.setChecked(state == Qt.Checked)
        
        self.update_selection_count()
    
    def update_selection_count(self):
        """Update the selection count"""
        count = 0
        for row in range(self.buffer_table.rowCount()):
            checkbox_widget = self.buffer_table.cellWidget(row, 5)
            if checkbox_widget:
                checkbox = checkbox_widget.findChild(QCheckBox)
                if checkbox and checkbox.isChecked():
                    count += 1
        
        self.selection_count.setText(str(count))
    
    def get_selected_files(self):
        """Get the file paths of selected files"""
        selected_paths = []
        
        for row in range(self.buffer_table.rowCount()):
            checkbox_widget = self.buffer_table.cellWidget(row, 5)
            if checkbox_widget:
                checkbox = checkbox_widget.findChild(QCheckBox)
                if checkbox and checkbox.isChecked():
                    file_name = self.buffer_table.item(row, 0).text()
                    
                    # Find the corresponding file path
                    for file in self.buffer_files:
                        if file['file_name'] == file_name:
                            selected_paths.append(file['file_path'])
                            break
        
        return selected_paths
    
    def process_selected_files(self):
        """Process selected buffer files"""
        selected_paths = self.get_selected_files()
        
        if not selected_paths:
            QMessageBox.warning(self, "No Files Selected", "Please select at least one file to process.")
            return
        
        reply = QMessageBox.question(
            self, "Process Files",
            f"Are you sure you want to process {len(selected_paths)} selected file(s)?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            self.start_processing(selected_paths)
    
    def process_all_files(self):
        """Process all buffer files"""
        if not self.buffer_files:
            QMessageBox.information(self, "No Files", "There are no buffer files to process.")
            return
        
        reply = QMessageBox.question(
            self, "Process All Files",
            f"Are you sure you want to process all {len(self.buffer_files)} buffer file(s)?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            file_paths = [file['file_path'] for file in self.buffer_files]
            self.start_processing(file_paths)
    
    def process_single_file(self):
        """Process a single buffer file"""
        sender = self.sender()
        file_path = sender.property("file_path")
        
        reply = QMessageBox.question(
            self, "Process File",
            f"Are you sure you want to process this file?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            self.start_processing([file_path])
    
    def start_processing(self, file_paths):
        """Start processing files in a background thread"""
        if self.processor_thread and self.processor_thread.isRunning():
            QMessageBox.warning(self, "Processing in Progress", "Files are already being processed.")
            return
        
        # Create and start the processing thread
        self.processor_thread = BufferProcessorThread(self.api_manager, file_paths)
        
        # Connect signals
        self.processor_thread.progress.connect(self.update_processing_progress)
        self.processor_thread.file_processed.connect(self.on_file_processed)
        self.processor_thread.processing_complete.connect(self.on_processing_complete)
        
        # Update UI
        self.processing_status.setText("Processing files...")
        self.processing_progress.setValue(0)
        self.processing_progress.setMaximum(len(file_paths))
        
        self.start_processing_btn.setEnabled(False)
        self.stop_processing_btn.setEnabled(True)
        
        # Start the thread
        self.processor_thread.start()
    
    def stop_processing(self):
        """Stop the processing thread"""
        if self.processor_thread and self.processor_thread.isRunning():
            reply = QMessageBox.question(
                self, "Stop Processing",
                "Are you sure you want to stop processing?",
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No
            )
            
            if reply == QMessageBox.Yes:
                self.processor_thread.stop()
                self.processing_status.setText("Stopping...")
    
    def update_processing_progress(self, current, total):
        """Update the processing progress bar"""
        self.processing_progress.setValue(current)
        self.processing_progress.setMaximum(total)
        self.processing_status.setText(f"Processed {current} of {total} files...")
    
    def on_file_processed(self, file_path, success, message):
        """Handle a file being processed"""
        status = "Success" if success else "Failed"
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        log_message = f"{timestamp} - {status}: {message} - File: {file_path}"
        
        if success:
            self.logger.info(log_message)
        else:
            self.logger.error(log_message)
    
    def on_processing_complete(self):
        """Handle processing completion"""
        self.processing_status.setText("Processing complete!")
        
        self.start_processing_btn.setEnabled(True)
        self.stop_processing_btn.setEnabled(False)
        
        # Refresh data
        self.refresh_data()
        
        QMessageBox.information(self, "Processing Complete", "File processing has been completed.")
    
    def toggle_api_paused(self):
        """Toggle the API paused state"""
        current_state = self.api_manager.api_paused
        new_state = not current_state
        
        message = "pause" if new_state else "resume"
        reply = QMessageBox.question(
            self, f"{message.capitalize()} API",
            f"Are you sure you want to {message} the API?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            self.api_manager.set_api_paused(new_state)
            self.refresh_data()
    
    def view_file_contents(self):
        """View the contents of a buffer file"""
        sender = self.sender()
        file_path = sender.property("file_path")
        psn = sender.property("psn")
        
        try:
            # Display a message box with file info
            QMessageBox.information(
                self, 
                f"File Details - PSN: {psn}",
                f"File Path: {file_path}\n\nThis feature does not display the full file contents to prevent UI lag."
            )
            
        except Exception as e:
            self.logger.error(f"Error viewing file contents: {e}")
            QMessageBox.critical(self, "Error", f"Failed to view file contents: {str(e)}")
    
    def update_api_call_interval(self, value):
        """Update the API call interval when the input changes"""
        self.api_manager.set_api_call_interval(value)
    
    def update_buffer_process_delay(self, value):
        """Update the buffer process delay when the input changes"""
        self.api_manager.set_buffer_process_delay(value)
