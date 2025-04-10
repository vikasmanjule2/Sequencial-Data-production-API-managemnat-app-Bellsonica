"""
Buffer Management Widget for viewing and managing buffered data files
"""
from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
                            QPushButton, QTableWidget, QTableWidgetItem,
                            QHeaderView, QFrame, QMessageBox, QSplitter,
                            QTextEdit, QFileDialog, QMenu, QApplication)
from PyQt5.QtCore import Qt, pyqtSignal, QSize, QTimer
from PyQt5.QtGui import QCursor
import api_core
import threading
import json
import pickle
import os
from pathlib import Path
from datetime import datetime

class BufferManagementWidget(QWidget):
    """Widget for managing buffered data files"""
    
    refresh_requested = pyqtSignal()
    
    def __init__(self, parent=None):
        super().__init__(parent)
        
        # Main layout
        layout = QVBoxLayout(self)
        
        # Title
        title = QLabel("Buffer Data Management")
        title.setProperty("sectionHeader", "true")
        layout.addWidget(title)
        
        # Buffer status panel
        status_frame = QFrame()
        status_frame.setObjectName("dashboardCard")
        status_layout = QVBoxLayout(status_frame)
        
        # Status header
        status_header = QLabel("Buffer Status")
        status_header.setObjectName("cardTitle")
        status_layout.addWidget(status_header)
        
        # Status info
        status_info_layout = QHBoxLayout()
        
        # Primary buffer info
        self.primary_buffer_label = QLabel("Primary Buffer: 0 files")
        self.primary_buffer_label.setObjectName("statusLabel")
        self.primary_buffer_label.setProperty("statusLabel", "good")
        status_info_layout.addWidget(self.primary_buffer_label)
        
        # Backup buffer info
        self.backup_buffer_label = QLabel("Backup Buffer: 0 files")
        self.backup_buffer_label.setObjectName("statusLabel")
        self.backup_buffer_label.setProperty("statusLabel", "good")
        status_info_layout.addWidget(self.backup_buffer_label)
        
        # API status
        self.api_status_label = QLabel("API Status: Active")
        self.api_status_label.setObjectName("statusLabel")
        self.api_status_label.setProperty("statusLabel", "good")
        status_info_layout.addWidget(self.api_status_label)
        
        status_layout.addLayout(status_info_layout)
        
        # Action buttons
        button_layout = QHBoxLayout()
        
        self.refresh_button = QPushButton("Refresh")
        self.refresh_button.clicked.connect(self.refresh_buffer_data)
        button_layout.addWidget(self.refresh_button)
        
        self.process_all_button = QPushButton("Process All Files")
        self.process_all_button.setProperty("success", "true")
        self.process_all_button.clicked.connect(self.process_all_files)
        button_layout.addWidget(self.process_all_button)
        
        self.clear_all_button = QPushButton("Clear All Files")
        self.clear_all_button.setProperty("danger", "true")
        self.clear_all_button.clicked.connect(self.clear_all_files)
        button_layout.addWidget(self.clear_all_button)
        
        button_layout.addStretch()
        
        self.export_button = QPushButton("Export Files")
        self.export_button.clicked.connect(self.export_files)
        button_layout.addWidget(self.export_button)
        
        status_layout.addLayout(button_layout)
        
        layout.addWidget(status_frame)
        
        # Splitter for table and preview
        splitter = QSplitter(Qt.Vertical)
        splitter.setChildrenCollapsible(False)
        
        # Buffer files table
        table_frame = QFrame()
        table_layout = QVBoxLayout(table_frame)
        table_layout.setContentsMargins(0, 0, 0, 0)
        
        self.files_table = QTableWidget()
        self.files_table.setAlternatingRowColors(True)
        self.files_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.files_table.setSelectionMode(QTableWidget.SingleSelection)
        self.files_table.setContextMenuPolicy(Qt.CustomContextMenu)
        self.files_table.customContextMenuRequested.connect(self.show_context_menu)
        self.files_table.setColumnCount(6)
        self.files_table.setHorizontalHeaderLabels(["File Name", "PSN", "Size", "Created", "Buffer Type", "Retries"])
        self.files_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
        self.files_table.horizontalHeader().setStretchLastSection(True)
        self.files_table.verticalHeader().setVisible(False)
        self.files_table.itemSelectionChanged.connect(self.update_file_preview)
        
        table_layout.addWidget(self.files_table)
        
        # Add table to splitter
        splitter.addWidget(table_frame)
        
        # File preview
        preview_frame = QFrame()
        preview_layout = QVBoxLayout(preview_frame)
        
        preview_header = QLabel("File Content Preview")
        preview_header.setObjectName("cardTitle")
        preview_layout.addWidget(preview_header)
        
        self.preview_text = QTextEdit()
        self.preview_text.setReadOnly(True)
        self.preview_text.setLineWrapMode(QTextEdit.WidgetWidth)
        self.preview_text.setMinimumHeight(150)
        preview_layout.addWidget(self.preview_text)
        
        # Actions for selected file
        preview_buttons = QHBoxLayout()
        
        self.process_selected_button = QPushButton("Process Selected File")
        self.process_selected_button.setProperty("success", "true")
        self.process_selected_button.setEnabled(False)
        self.process_selected_button.clicked.connect(self.process_selected_file)
        preview_buttons.addWidget(self.process_selected_button)
        
        self.delete_selected_button = QPushButton("Delete Selected File")
        self.delete_selected_button.setProperty("danger", "true")
        self.delete_selected_button.setEnabled(False)
        self.delete_selected_button.clicked.connect(self.delete_selected_file)
        preview_buttons.addWidget(self.delete_selected_button)
        
        preview_buttons.addStretch()
        
        preview_layout.addLayout(preview_buttons)
        
        # Add preview to splitter
        splitter.addWidget(preview_frame)
        
        # Set initial splitter sizes
        splitter.setSizes([400, 200])
        
        layout.addWidget(splitter, 1)  # 1 = stretch factor
        
        # Status bar
        self.status_bar = QLabel("Ready")
        self.status_bar.setFrameStyle(QFrame.Panel | QFrame.Sunken)
        layout.addWidget(self.status_bar)
        
        # Initial data load
        self.refresh_buffer_data()
        
    def refresh_buffer_data(self):
        """Refresh the buffer files data"""
        self.status_bar.setText("Loading buffer data...")
        QApplication.setOverrideCursor(Qt.WaitCursor)
        
        # Run in background thread
        def load_data():
            try:
                # Get buffer statistics
                buffer_stats = api_core.get_buffer_stats()
                
                # Update UI on main thread
                from PyQt5.QtCore import QMetaObject, Qt, Q_ARG
                QMetaObject.invokeMethod(self, "update_buffer_stats", 
                                      Qt.QueuedConnection,
                                      Q_ARG(dict, buffer_stats))
                                      
                # Get file data
                file_data = []
                
                # Primary buffer files
                if Path(api_core.BUFFER_DIR).exists():
                    for file_path in Path(api_core.BUFFER_DIR).glob(f"{api_core.BUFFER_FILE_PREFIX}*"):
                        try:
                            file_info = {
                                "path": str(file_path),
                                "filename": file_path.name,
                                "size": file_path.stat().st_size,
                                "created": datetime.fromtimestamp(file_path.stat().st_ctime),
                                "buffer_type": "primary",
                                "retry_count": 0,
                                "psn": "Unknown"
                            }
                            
                            # Try to extract PSN and retry count
                            try:
                                if file_path.suffix.lower() == '.json':
                                    with open(file_path, 'r') as f:
                                        content = json.load(f)
                                        metadata = content.get('metadata', {})
                                        file_info["retry_count"] = metadata.get("retry_count", 0)
                                        file_info["psn"] = metadata.get("psn", "Unknown")
                                elif file_path.suffix.lower() == '.pkl':
                                    with open(file_path, 'rb') as f:
                                        content = pickle.load(f)
                                        metadata = content.get('metadata', {})
                                        file_info["retry_count"] = metadata.get("retry_count", 0)
                                        file_info["psn"] = metadata.get("psn", "Unknown")
                            except:
                                # If we can't read the file, just use defaults
                                pass
                                
                            file_data.append(file_info)
                        except Exception as e:
                            api_core.log_message(f"Error reading buffer file {file_path}: {e}", "ERROR")
                
                # Backup buffer files
                if Path(api_core.BACKUP_BUFFER_DIR).exists():
                    for file_path in Path(api_core.BACKUP_BUFFER_DIR).glob(f"{api_core.BUFFER_FILE_PREFIX}*"):
                        try:
                            file_info = {
                                "path": str(file_path),
                                "filename": file_path.name,
                                "size": file_path.stat().st_size,
                                "created": datetime.fromtimestamp(file_path.stat().st_ctime),
                                "buffer_type": "backup",
                                "retry_count": 0,
                                "psn": "Unknown"
                            }
                            
                            # Try to extract PSN and retry count
                            try:
                                if file_path.suffix.lower() == '.pkl':
                                    with open(file_path, 'rb') as f:
                                        content = pickle.load(f)
                                        metadata = content.get('metadata', {})
                                        file_info["retry_count"] = metadata.get("retry_count", 0)
                                        file_info["psn"] = metadata.get("psn", "Unknown")
                            except:
                                # If we can't read the file, just use defaults
                                pass
                                
                            file_data.append(file_info)
                        except Exception as e:
                            api_core.log_message(f"Error reading backup buffer file {file_path}: {e}", "ERROR")
                
                # Sort by creation date (newest first)
                file_data.sort(key=lambda x: x["created"], reverse=True)
                
                # Update UI on main thread
                QMetaObject.invokeMethod(self, "update_files_table", 
                                      Qt.QueuedConnection,
                                      Q_ARG(list, file_data))
            except Exception as e:
                api_core.log_message(f"Error loading buffer data: {e}", "ERROR")
                
                # Update UI on main thread
                from PyQt5.QtCore import QMetaObject, Qt, Q_ARG
                QMetaObject.invokeMethod(self, "show_loading_error", 
                                      Qt.QueuedConnection,
                                      Q_ARG(str, str(e)))
                
        threading.Thread(target=load_data, daemon=True).start()
        
    def update_buffer_stats(self, buffer_stats):
        """Update the buffer statistics display
        
        Args:
            buffer_stats (dict): Buffer statistics from api_core.get_buffer_stats()
        """
        # Update primary buffer label
        primary_count = buffer_stats.get("buffer_count", 0)
        if primary_count == 0:
            self.primary_buffer_label.setText("Primary Buffer: Empty")
            self.primary_buffer_label.setProperty("statusLabel", "good")
        elif primary_count >= api_core.MAX_BUFFER_SIZE:
            self.primary_buffer_label.setText(f"Primary Buffer: FULL ({primary_count} files)")
            self.primary_buffer_label.setProperty("statusLabel", "error")
        elif primary_count > api_core.MAX_BUFFER_SIZE * 0.8:
            self.primary_buffer_label.setText(f"Primary Buffer: Warning ({primary_count} files)")
            self.primary_buffer_label.setProperty("statusLabel", "warning")
        else:
            self.primary_buffer_label.setText(f"Primary Buffer: {primary_count} files")
            self.primary_buffer_label.setProperty("statusLabel", "neutral")
            
        # Update backup buffer label
        backup_count = buffer_stats.get("backup_buffer_count", 0)
        if backup_count == 0:
            self.backup_buffer_label.setText("Backup Buffer: Empty")
            self.backup_buffer_label.setProperty("statusLabel", "good")
        else:
            self.backup_buffer_label.setText(f"Backup Buffer: {backup_count} files")
            self.backup_buffer_label.setProperty("statusLabel", "warning")
            
        # Update API status label
        api_paused = buffer_stats.get("api_paused", False)
        if api_paused:
            self.api_status_label.setText("API Status: PAUSED")
            self.api_status_label.setProperty("statusLabel", "error")
        else:
            self.api_status_label.setText("API Status: Active")
            self.api_status_label.setProperty("statusLabel", "good")
            
        # Force style refresh for labels
        for label in [self.primary_buffer_label, self.backup_buffer_label, self.api_status_label]:
            label.style().unpolish(label)
            label.style().polish(label)
            
    def update_files_table(self, file_data):
        """Update the files table with buffer file data
        
        Args:
            file_data (list): List of dictionaries with buffer file info
        """
        # Clear table
        self.files_table.setRowCount(0)
        
        # Add data to table
        self.files_table.setRowCount(len(file_data))
        
        for row, file_info in enumerate(file_data):
            # File name
            filename_item = QTableWidgetItem(file_info["filename"])
            filename_item.setData(Qt.UserRole, file_info["path"])  # Store full path for later use
            self.files_table.setItem(row, 0, filename_item)
            
            # PSN
            psn_item = QTableWidgetItem(file_info["psn"])
            self.files_table.setItem(row, 1, psn_item)
            
            # Size (formatted)
            size_kb = file_info["size"] / 1024
            size_text = f"{size_kb:.1f} KB" if size_kb < 1024 else f"{size_kb/1024:.1f} MB"
            size_item = QTableWidgetItem(size_text)
            size_item.setData(Qt.UserRole, file_info["size"])  # Store raw size for sorting
            self.files_table.setItem(row, 2, size_item)
            
            # Created date
            created_text = file_info["created"].strftime("%Y-%m-%d %H:%M:%S")
            created_item = QTableWidgetItem(created_text)
            created_item.setData(Qt.UserRole, file_info["created"].timestamp())  # Store timestamp for sorting
            self.files_table.setItem(row, 3, created_item)
            
            # Buffer type
            buffer_type_item = QTableWidgetItem(file_info["buffer_type"].capitalize())
            self.files_table.setItem(row, 4, buffer_type_item)
            
            # Retry count
            retry_item = QTableWidgetItem(str(file_info["retry_count"]))
            retry_item.setData(Qt.UserRole, file_info["retry_count"])  # Store raw count for sorting
            self.files_table.setItem(row, 5, retry_item)
            
        # Reset preview
        self.preview_text.clear()
        self.process_selected_button.setEnabled(False)
        self.delete_selected_button.setEnabled(False)
        
        # Restore cursor and update status
        QApplication.restoreOverrideCursor()
        self.status_bar.setText(f"Loaded {len(file_data)} buffer files")
        
    def show_loading_error(self, error_message):
        """Show error when loading buffer data fails
        
        Args:
            error_message (str): Error message to display
        """
        QApplication.restoreOverrideCursor()
        self.status_bar.setText(f"Error loading buffer data: {error_message}")
        
        QMessageBox.critical(self, "Buffer Data Error",
                           f"Failed to load buffer data:\n\n{error_message}")
        
    def update_file_preview(self):
        """Update the file preview based on selected file"""
        selected_items = self.files_table.selectedItems()
        if not selected_items:
            self.preview_text.clear()
            self.process_selected_button.setEnabled(False)
            self.delete_selected_button.setEnabled(False)
            return
            
        # Get file path from first column of selected row
        row = selected_items[0].row()
        file_path = self.files_table.item(row, 0).data(Qt.UserRole)
        
        # Enable buttons
        self.process_selected_button.setEnabled(True)
        self.delete_selected_button.setEnabled(True)
        
        # Load and display file content
        try:
            file_path_obj = Path(file_path)
            if file_path_obj.suffix.lower() == '.json':
                with open(file_path, 'r') as f:
                    content = json.load(f)
                    self.preview_text.setText(json.dumps(content, indent=2))
            elif file_path_obj.suffix.lower() == '.pkl':
                with open(file_path, 'rb') as f:
                    content = pickle.load(f)
                    # Convert pickle content to readable JSON
                    self.preview_text.setText(json.dumps(content, indent=2, default=str))
            else:
                self.preview_text.setText(f"Unsupported file format: {file_path_obj.suffix}")
        except Exception as e:
            self.preview_text.setText(f"Error loading file: {e}")
            
    def process_selected_file(self):
        """Process the currently selected buffer file"""
        selected_items = self.files_table.selectedItems()
        if not selected_items:
            return
            
        # Get file path from first column of selected row
        row = selected_items[0].row()
        file_path = self.files_table.item(row, 0).data(Qt.UserRole)
        file_name = self.files_table.item(row, 0).text()
        
        # Confirm
        reply = QMessageBox.question(
            self,
            "Process Buffer File",
            f"Process the selected buffer file?\n\n{file_name}",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        
        if reply != QMessageBox.Yes:
            return
            
        # Process in background thread
        self.status_bar.setText(f"Processing file: {file_name}...")
        QApplication.setOverrideCursor(Qt.WaitCursor)
        
        def process_thread():
            try:
                success = api_core.retry_buffer_file(file_path)
                
                # Update UI on main thread
                from PyQt5.QtCore import QMetaObject, Qt, Q_ARG
                QMetaObject.invokeMethod(self, "file_processing_complete", 
                                      Qt.QueuedConnection,
                                      Q_ARG(bool, success),
                                      Q_ARG(str, file_name))
            except Exception as e:
                api_core.log_message(f"Error processing buffer file: {e}", "ERROR")
                
                # Update UI on main thread
                from PyQt5.QtCore import QMetaObject, Qt, Q_ARG
                QMetaObject.invokeMethod(self, "file_processing_error", 
                                      Qt.QueuedConnection,
                                      Q_ARG(str, str(e)),
                                      Q_ARG(str, file_name))
                
        threading.Thread(target=process_thread, daemon=True).start()
        
    def file_processing_complete(self, success, file_name):
        """Handle completion of file processing
        
        Args:
            success (bool): Whether processing was successful
            file_name (str): Name of the processed file
        """
        QApplication.restoreOverrideCursor()
        
        if success:
            self.status_bar.setText(f"Successfully processed file: {file_name}")
            self.refresh_buffer_data()  # Refresh list since file may be gone
            self.refresh_requested.emit()  # Signal main window to refresh stats
        else:
            self.status_bar.setText(f"Failed to process file: {file_name}")
            QMessageBox.warning(self, "Processing Failed",
                              f"Failed to process buffer file: {file_name}\n\n"
                              "The file has been kept in the buffer with increased retry count.")
            self.refresh_buffer_data()  # Refresh to show updated retry count
            
    def file_processing_error(self, error_message, file_name):
        """Handle error during file processing
        
        Args:
            error_message (str): Error message
            file_name (str): Name of the file being processed
        """
        QApplication.restoreOverrideCursor()
        self.status_bar.setText(f"Error processing file: {file_name}")
        
        QMessageBox.critical(self, "Processing Error",
                           f"Error processing buffer file: {file_name}\n\n{error_message}")
        
    def delete_selected_file(self):
        """Delete the currently selected buffer file"""
        selected_items = self.files_table.selectedItems()
        if not selected_items:
            return
            
        # Get file path from first column of selected row
        row = selected_items[0].row()
        file_path = self.files_table.item(row, 0).data(Qt.UserRole)
        file_name = self.files_table.item(row, 0).text()
        
        # Confirm
        reply = QMessageBox.question(
            self,
            "Delete Buffer File",
            f"Delete the selected buffer file?\n\n{file_name}\n\nThis action cannot be undone.",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        
        if reply != QMessageBox.Yes:
            return
            
        # Delete file
        try:
            if api_core.delete_buffer_file(file_path):
                self.status_bar.setText(f"Deleted file: {file_name}")
                self.refresh_buffer_data()  # Refresh list
                self.refresh_requested.emit()  # Signal main window to refresh stats
            else:
                self.status_bar.setText(f"Failed to delete file: {file_name}")
                QMessageBox.warning(self, "Delete Failed",
                                  f"Failed to delete buffer file: {file_name}")
        except Exception as e:
            self.status_bar.setText(f"Error deleting file: {file_name}")
            QMessageBox.critical(self, "Delete Error",
                               f"Error deleting buffer file: {file_name}\n\n{str(e)}")
            
    def process_all_files(self):
        """Process all buffer files"""
        # Confirm
        reply = QMessageBox.question(
            self,
            "Process All Buffer Files",
            "Process all buffered data files?\n\nThis may take some time depending on the number of files.",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        
        if reply != QMessageBox.Yes:
            return
            
        # Process in background thread
        self.status_bar.setText("Processing all buffer files...")
        QApplication.setOverrideCursor(Qt.WaitCursor)
        
        def process_thread():
            try:
                result = api_core.process_all_buffer_files()
                
                # Update UI on main thread
                from PyQt5.QtCore import QMetaObject, Qt, Q_ARG
                QMetaObject.invokeMethod(self, "all_files_processing_complete", 
                                      Qt.QueuedConnection,
                                      Q_ARG(dict, result))
            except Exception as e:
                api_core.log_message(f"Error processing all buffer files: {e}", "ERROR")
                
                # Update UI on main thread
                from PyQt5.QtCore import QMetaObject, Qt, Q_ARG
                QMetaObject.invokeMethod(self, "all_files_processing_error", 
                                      Qt.QueuedConnection,
                                      Q_ARG(str, str(e)))
                
        threading.Thread(target=process_thread, daemon=True).start()
        
    def all_files_processing_complete(self, result):
        """Handle completion of processing all files
        
        Args:
            result (dict): Processing result
        """
        QApplication.restoreOverrideCursor()
        
        success_count = result.get("success_count", 0)
        fail_count = result.get("fail_count", 0)
        total = result.get("total", 0)
        
        if total == 0:
            self.status_bar.setText("No buffer files to process")
            QMessageBox.information(self, "Buffer Processing",
                                  "No buffer files found to process.")
        elif fail_count == 0:
            self.status_bar.setText(f"Successfully processed all {total} buffer files")
            QMessageBox.information(self, "Buffer Processing",
                                  f"Successfully processed all {total} buffer files.")
        else:
            self.status_bar.setText(f"Processed buffer files with issues. Success: {success_count}, Failed: {fail_count}")
            QMessageBox.warning(self, "Buffer Processing",
                               f"Processed {total} buffer files with some issues.\n\n"
                               f"Successfully processed: {success_count}\n"
                               f"Failed to process: {fail_count}")
                               
        self.refresh_buffer_data()  # Refresh list
        self.refresh_requested.emit()  # Signal main window to refresh stats
        
    def all_files_processing_error(self, error_message):
        """Handle error during processing all files
        
        Args:
            error_message (str): Error message
        """
        QApplication.restoreOverrideCursor()
        self.status_bar.setText(f"Error processing buffer files: {error_message}")
        
        QMessageBox.critical(self, "Processing Error",
                           f"Error processing buffer files:\n\n{error_message}")
        
    def clear_all_files(self):
        """Clear all buffer files"""
        # Confirm with double confirmation for destructive action
        reply = QMessageBox.question(
            self,
            "Clear All Buffer Files",
            "Delete ALL buffered data files?\n\nThis action cannot be undone.",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        
        if reply != QMessageBox.Yes:
            return
            
        # Second confirmation
        reply = QMessageBox.warning(
            self,
            "Confirm Clear All Buffer Files",
            "ARE YOU SURE? All buffered data will be permanently DELETED!",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        
        if reply != QMessageBox.Yes:
            return
            
        # Run clear operation in background thread
        self.status_bar.setText("Clearing buffer files...")
        QApplication.setOverrideCursor(Qt.WaitCursor)
        
        def clear_thread():
            try:
                deleted_count = 0
                
                # Clear primary buffer
                if Path(api_core.BUFFER_DIR).exists():
                    for file_path in Path(api_core.BUFFER_DIR).glob(f"{api_core.BUFFER_FILE_PREFIX}*"):
                        try:
                            os.remove(file_path)
                            deleted_count += 1
                        except Exception as e:
                            api_core.log_message(f"Error deleting buffer file {file_path}: {e}", "ERROR")
                
                # Clear backup buffer
                if Path(api_core.BACKUP_BUFFER_DIR).exists():
                    for file_path in Path(api_core.BACKUP_BUFFER_DIR).glob(f"{api_core.BUFFER_FILE_PREFIX}*"):
                        try:
                            os.remove(file_path)
                            deleted_count += 1
                        except Exception as e:
                            api_core.log_message(f"Error deleting backup buffer file {file_path}: {e}", "ERROR")
                
                # Update UI on main thread
                from PyQt5.QtCore import QMetaObject, Qt, Q_ARG
                QMetaObject.invokeMethod(self, "clear_all_complete", 
                                      Qt.QueuedConnection,
                                      Q_ARG(int, deleted_count))
            except Exception as e:
                api_core.log_message(f"Error clearing buffer files: {e}", "ERROR")
                
                # Update UI on main thread
                from PyQt5.QtCore import QMetaObject, Qt, Q_ARG
                QMetaObject.invokeMethod(self, "clear_all_error", 
                                      Qt.QueuedConnection,
                                      Q_ARG(str, str(e)))
                
        threading.Thread(target=clear_thread, daemon=True).start()
        
    def clear_all_complete(self, deleted_count):
        """Handle completion of clearing all files
        
        Args:
            deleted_count (int): Number of deleted files
        """
        QApplication.restoreOverrideCursor()
        
        self.status_bar.setText(f"Deleted {deleted_count} buffer files")
        QMessageBox.information(self, "Buffer Cleared",
                              f"Successfully deleted {deleted_count} buffer files.")
                              
        self.refresh_buffer_data()  # Refresh list
        self.refresh_requested.emit()  # Signal main window to refresh stats
        
    def clear_all_error(self, error_message):
        """Handle error during clearing all files
        
        Args:
            error_message (str): Error message
        """
        QApplication.restoreOverrideCursor()
        self.status_bar.setText(f"Error clearing buffer files: {error_message}")
        
        QMessageBox.critical(self, "Clear Error",
                           f"Error clearing buffer files:\n\n{error_message}")
        
    def export_files(self):
        """Export buffer files to a directory"""
        # Get directory to export to
        export_dir = QFileDialog.getExistingDirectory(
            self,
            "Select Export Directory",
            "",
            QFileDialog.ShowDirsOnly | QFileDialog.DontResolveSymlinks
        )
        
        if not export_dir:
            return
            
        # Run export in background thread
        self.status_bar.setText("Exporting buffer files...")
        QApplication.setOverrideCursor(Qt.WaitCursor)
        
        def export_thread():
            try:
                export_count = 0
                failed_count = 0
                
                # Export primary buffer files
                if Path(api_core.BUFFER_DIR).exists():
                    for file_path in Path(api_core.BUFFER_DIR).glob(f"{api_core.BUFFER_FILE_PREFIX}*"):
                        try:
                            dest_path = Path(export_dir) / file_path.name
                            # Use copy2 to preserve metadata
                            import shutil
                            shutil.copy2(file_path, dest_path)
                            export_count += 1
                        except Exception as e:
                            api_core.log_message(f"Error exporting buffer file {file_path}: {e}", "ERROR")
                            failed_count += 1
                
                # Export backup buffer files
                if Path(api_core.BACKUP_BUFFER_DIR).exists():
                    for file_path in Path(api_core.BACKUP_BUFFER_DIR).glob(f"{api_core.BUFFER_FILE_PREFIX}*"):
                        try:
                            dest_path = Path(export_dir) / file_path.name
                            # Use copy2 to preserve metadata
                            import shutil
                            shutil.copy2(file_path, dest_path)
                            export_count += 1
                        except Exception as e:
                            api_core.log_message(f"Error exporting backup buffer file {file_path}: {e}", "ERROR")
                            failed_count += 1
                
                # Update UI on main thread
                from PyQt5.QtCore import QMetaObject, Qt, Q_ARG
                QMetaObject.invokeMethod(self, "export_complete", 
                                      Qt.QueuedConnection,
                                      Q_ARG(int, export_count),
                                      Q_ARG(int, failed_count),
                                      Q_ARG(str, export_dir))
            except Exception as e:
                api_core.log_message(f"Error exporting buffer files: {e}", "ERROR")
                
                # Update UI on main thread
                from PyQt5.QtCore import QMetaObject, Qt, Q_ARG
                QMetaObject.invokeMethod(self, "export_error", 
                                      Qt.QueuedConnection,
                                      Q_ARG(str, str(e)))
                
        threading.Thread(target=export_thread, daemon=True).start()
        
    def export_complete(self, export_count, failed_count, export_dir):
        """Handle completion of exporting files
        
        Args:
            export_count (int): Number of exported files
            failed_count (int): Number of files that failed to export
            export_dir (str): Export directory
        """
        QApplication.restoreOverrideCursor()
        
        if failed_count == 0:
            self.status_bar.setText(f"Exported {export_count} buffer files to {export_dir}")
            QMessageBox.information(self, "Export Complete",
                                  f"Successfully exported {export_count} buffer files to:\n\n{export_dir}")
        else:
            self.status_bar.setText(f"Exported {export_count} buffer files with {failed_count} failures")
            QMessageBox.warning(self, "Export Partial",
                               f"Exported {export_count} buffer files with {failed_count} failures to:\n\n{export_dir}")
        
    def export_error(self, error_message):
        """Handle error during exporting files
        
        Args:
            error_message (str): Error message
        """
        QApplication.restoreOverrideCursor()
        self.status_bar.setText(f"Error exporting buffer files: {error_message}")
        
        QMessageBox.critical(self, "Export Error",
                           f"Error exporting buffer files:\n\n{error_message}")
        
    def show_context_menu(self, position):
        """Show context menu for table items
        
        Args:
            position: Position where right-click occurred
        """
        selected_items = self.files_table.selectedItems()
        if not selected_items:
            return
            
        # Create menu
        context_menu = QMenu(self)
        
        process_action = context_menu.addAction("Process File")
        delete_action = context_menu.addAction("Delete File")
        context_menu.addSeparator()
        view_action = context_menu.addAction("View File Contents")
        
        # Show menu and get selected action
        action = context_menu.exec_(QCursor.pos())
        
        if action == process_action:
            self.process_selected_file()
        elif action == delete_action:
            self.delete_selected_file()
        elif action == view_action:
            # Already showing preview, but could enhance to show in separate window
            pass
