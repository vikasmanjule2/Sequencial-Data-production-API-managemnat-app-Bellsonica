"""
Terminal Data Widget for viewing and managing terminal data
"""
from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
                            QPushButton, QTableWidget, QTableWidgetItem,
                            QHeaderView, QComboBox, QLineEdit, QFrame,
                            QTabWidget, QSpinBox, QMessageBox)
from PyQt5.QtCore import Qt, pyqtSignal, QTimer
import api_core
import threading
from datetime import datetime

class TerminalDataWidget(QWidget):
    """Widget for viewing and managing terminal data"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        
        # Main layout
        layout = QVBoxLayout(self)
        
        # Create tab widget
        self.tab_widget = QTabWidget()
        self.tab_widget.setDocumentMode(True)
        
        # Create tabs
        self.processed_tab = ProcessedDataTab()
        self.rejected_tab = RejectedDataTab()
        
        # Add tabs to widget
        self.tab_widget.addTab(self.processed_tab, "Processed Data")
        self.tab_widget.addTab(self.rejected_tab, "Rejected Data")
        
        layout.addWidget(self.tab_widget)

class DataTableBase(QWidget):
    """Base class for data table widgets"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        
        # Main layout
        layout = QVBoxLayout(self)
        
        # Controls section
        controls_layout = QHBoxLayout()
        
        # Refresh button
        self.refresh_button = QPushButton("Refresh Data")
        self.refresh_button.clicked.connect(self.refresh_data)
        controls_layout.addWidget(self.refresh_button)
        
        # Page size control
        controls_layout.addWidget(QLabel("Items per page:"))
        self.page_size_combo = QComboBox()
        self.page_size_combo.addItems(["25", "50", "100", "200"])
        self.page_size_combo.setCurrentText("50")
        self.page_size_combo.currentTextChanged.connect(self.refresh_data)
        controls_layout.addWidget(self.page_size_combo)
        
        # Add stretcher
        controls_layout.addStretch()
        
        # Search field (for processed data)
        self.search_label = QLabel("Search:")
        controls_layout.addWidget(self.search_label)
        
        self.search_field = QLineEdit()
        self.search_field.setPlaceholderText("Enter PSN, VIN or Model")
        self.search_field.returnPressed.connect(self.refresh_data)
        controls_layout.addWidget(self.search_field)
        
        layout.addLayout(controls_layout)
        
        # Table for displaying data
        self.data_table = QTableWidget()
        self.data_table.setAlternatingRowColors(True)
        self.data_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
        self.data_table.horizontalHeader().setStretchLastSection(True)
        self.data_table.verticalHeader().setVisible(False)
        layout.addWidget(self.data_table)
        
        # Pagination controls
        pagination_layout = QHBoxLayout()
        
        # Page info
        self.page_info = QLabel("Page 1 of 1")
        pagination_layout.addWidget(self.page_info)
        
        # Add stretcher
        pagination_layout.addStretch()
        
        # Page navigation
        self.first_page_button = QPushButton("« First")
        self.first_page_button.setFixedWidth(80)
        self.first_page_button.clicked.connect(lambda: self.go_to_page(1))
        
        self.prev_page_button = QPushButton("‹ Prev")
        self.prev_page_button.setFixedWidth(80)
        self.prev_page_button.clicked.connect(self.go_to_prev_page)
        
        self.page_indicator = QLabel("Page")
        
        self.page_spin = QSpinBox()
        self.page_spin.setMinimum(1)
        self.page_spin.setMaximum(1)
        self.page_spin.setValue(1)
        self.page_spin.valueChanged.connect(lambda: self.go_to_page(self.page_spin.value()))
        
        self.total_pages_label = QLabel("of 1")
        
        self.next_page_button = QPushButton("Next ›")
        self.next_page_button.setFixedWidth(80)
        self.next_page_button.clicked.connect(self.go_to_next_page)
        
        self.last_page_button = QPushButton("Last »")
        self.last_page_button.setFixedWidth(80)
        self.last_page_button.clicked.connect(self.go_to_last_page)
        
        # Add pagination controls to layout
        pagination_layout.addWidget(self.first_page_button)
        pagination_layout.addWidget(self.prev_page_button)
        pagination_layout.addWidget(self.page_indicator)
        pagination_layout.addWidget(self.page_spin)
        pagination_layout.addWidget(self.total_pages_label)
        pagination_layout.addWidget(self.next_page_button)
        pagination_layout.addWidget(self.last_page_button)
        
        layout.addLayout(pagination_layout)
        
        # Status bar
        self.status_bar = QLabel("Ready")
        self.status_bar.setFrameStyle(QFrame.Panel | QFrame.Sunken)
        self.status_bar.setLineWidth(1)
        layout.addWidget(self.status_bar)
        
        # Data and pagination state
        self.current_page = 1
        self.total_pages = 1
        self.page_size = 50
        self.total_items = 0
        self.is_loading = False
        
        # Initialize table
        self.refresh_data()
        
    def setup_table(self, columns):
        """Set up table columns
        
        Args:
            columns (list): List of column names
        """
        self.data_table.setColumnCount(len(columns))
        self.data_table.setHorizontalHeaderLabels(columns)
        
    def refresh_data(self):
        """Refresh data in the table"""
        # Implement in subclasses
        pass
        
    def update_pagination_controls(self):
        """Update pagination controls based on current state"""
        # Update page info
        self.page_info.setText(f"Page {self.current_page} of {self.total_pages} ({self.total_items} items)")
        
        # Update page spinner
        self.page_spin.blockSignals(True)
        self.page_spin.setMaximum(max(1, self.total_pages))
        self.page_spin.setValue(self.current_page)
        self.page_spin.blockSignals(False)
        
        # Update total pages label
        self.total_pages_label.setText(f"of {self.total_pages}")
        
        # Enable/disable navigation buttons
        self.first_page_button.setEnabled(self.current_page > 1)
        self.prev_page_button.setEnabled(self.current_page > 1)
        self.next_page_button.setEnabled(self.current_page < self.total_pages)
        self.last_page_button.setEnabled(self.current_page < self.total_pages)
        
    def go_to_page(self, page):
        """Go to the specified page
        
        Args:
            page (int): Page number to go to
        """
        if page < 1 or page > self.total_pages or page == self.current_page:
            return
            
        self.current_page = page
        self.refresh_data()
        
    def go_to_prev_page(self):
        """Go to the previous page"""
        if self.current_page > 1:
            self.go_to_page(self.current_page - 1)
            
    def go_to_next_page(self):
        """Go to the next page"""
        if self.current_page < self.total_pages:
            self.go_to_page(self.current_page + 1)
            
    def go_to_last_page(self):
        """Go to the last page"""
        self.go_to_page(self.total_pages)
        
    def set_loading_state(self, is_loading):
        """Set the loading state and update UI accordingly
        
        Args:
            is_loading (bool): Whether data is currently loading
        """
        self.is_loading = is_loading
        
        # Update UI components
        self.refresh_button.setEnabled(not is_loading)
        self.page_size_combo.setEnabled(not is_loading)
        self.search_field.setEnabled(not is_loading)
        self.first_page_button.setEnabled(not is_loading and self.current_page > 1)
        self.prev_page_button.setEnabled(not is_loading and self.current_page > 1)
        self.page_spin.setEnabled(not is_loading)
        self.next_page_button.setEnabled(not is_loading and self.current_page < self.total_pages)
        self.last_page_button.setEnabled(not is_loading and self.current_page < self.total_pages)
        
        # Update status bar
        if is_loading:
            self.status_bar.setText("Loading data...")
        else:
            self.status_bar.setText(f"Showing {self.data_table.rowCount()} items")

class ProcessedDataTab(DataTableBase):
    """Tab for viewing processed terminal data"""
    
    def __init__(self, parent=None):
        # Set up columns before calling parent init
        self.columns = [
            "ID", "Term ID", "PSN", "VIN", "Model", "Model Description", "Color", 
            "OK/NG", "Created", "Updated"
        ]
        
        super().__init__(parent)
        
        # Set up table
        self.setup_table(self.columns)
        
    def refresh_data(self):
        """Refresh processed data in the table"""
        # Update page size from combo
        self.page_size = int(self.page_size_combo.currentText())
        
        # Set loading state
        self.set_loading_state(True)
        
        # Get search term
        search_term = self.search_field.text().strip()
        
        # Calculate offset
        offset = (self.current_page - 1) * self.page_size
        
        # Fetch data in a separate thread to avoid freezing UI
        def fetch_data():
            try:
                # Get data from API
                result = api_core.get_db_terminal_data(
                    limit=self.page_size,
                    offset=offset,
                    search_term=search_term if search_term else None
                )
                
                # Update UI on the main thread
                from PyQt5.QtCore import QMetaObject, Qt
                QMetaObject.invokeMethod(self, "update_table_data", 
                                        Qt.QueuedConnection,
                                        Q_ARG(dict, result))
            except Exception as e:
                api_core.log_message(f"Error fetching terminal data: {e}", "ERROR")
                # Update UI on the main thread
                from PyQt5.QtCore import QMetaObject, Qt
                QMetaObject.invokeMethod(self, "show_error", 
                                        Qt.QueuedConnection,
                                        Q_ARG(str, str(e)))
                
        threading.Thread(target=fetch_data, daemon=True).start()
        
    def update_table_data(self, result):
        """Update the table with fetched data
        
        Args:
            result (dict): Data result from API
        """
        # Update pagination info
        self.total_items = result.get("total", 0)
        self.total_pages = result.get("total_pages", 1)
        self.current_page = result.get("page", 1)
        
        # Clear table
        self.data_table.setRowCount(0)
        
        # Add data to table
        data = result.get("data", [])
        self.data_table.setRowCount(len(data))
        
        for row_idx, item in enumerate(data):
            # Add data to each column
            self.data_table.setItem(row_idx, 0, QTableWidgetItem(item.get("PSN", "")))
            self.data_table.setItem(row_idx, 1, QTableWidgetItem(item.get("TERM_ID", "")))
            self.data_table.setItem(row_idx, 2, QTableWidgetItem(item.get("PSN", "")))
            self.data_table.setItem(row_idx, 3, QTableWidgetItem(item.get("VIN_NO", "")))
            self.data_table.setItem(row_idx, 4, QTableWidgetItem(item.get("MODEL", "")))
            self.data_table.setItem(row_idx, 5, QTableWidgetItem(item.get("MODEL_DESC", "")))
            self.data_table.setItem(row_idx, 6, QTableWidgetItem(item.get("COLOR_CODE", "")))
            self.data_table.setItem(row_idx, 7, QTableWidgetItem(item.get("OK_NG", "")))
            self.data_table.setItem(row_idx, 8, QTableWidgetItem(item.get("created_at", "")))
            self.data_table.setItem(row_idx, 9, QTableWidgetItem(item.get("updated_at", "")))
            
        # Update pagination controls
        self.update_pagination_controls()
        
        # Clear loading state
        self.set_loading_state(False)
        
    def show_error(self, message):
        """Show error message and reset loading state
        
        Args:
            message (str): Error message to display
        """
        self.set_loading_state(False)
        self.status_bar.setText(f"Error: {message}")
        QMessageBox.critical(self, "Data Loading Error", 
                            f"Failed to load terminal data: {message}")

class RejectedDataTab(DataTableBase):
    """Tab for viewing rejected terminal data"""
    
    def __init__(self, parent=None):
        # Set up columns before calling parent init
        self.columns = [
            "ID", "PSN", "VIN", "Model", "Error Reason", "Timestamp"
        ]
        
        super().__init__(parent)
        
        # Set up table
        self.setup_table(self.columns)
        
        # Hide search field (not needed for rejected data)
        self.search_label.setVisible(False)
        self.search_field.setVisible(False)
        
    def refresh_data(self):
        """Refresh rejected data in the table"""
        # Update page size from combo
        self.page_size = int(self.page_size_combo.currentText())
        
        # Set loading state
        self.set_loading_state(True)
        
        # Calculate offset
        offset = (self.current_page - 1) * self.page_size
        
        # Fetch data in a separate thread to avoid freezing UI
        def fetch_data():
            try:
                # Get data from API
                result = api_core.get_db_rejected_data(
                    limit=self.page_size,
                    offset=offset
                )
                
                # Update UI on the main thread
                from PyQt5.QtCore import QMetaObject, Qt
                QMetaObject.invokeMethod(self, "update_table_data", 
                                        Qt.QueuedConnection,
                                        Q_ARG(dict, result))
            except Exception as e:
                api_core.log_message(f"Error fetching rejected data: {e}", "ERROR")
                # Update UI on the main thread
                from PyQt5.QtCore import QMetaObject, Qt
                QMetaObject.invokeMethod(self, "show_error", 
                                        Qt.QueuedConnection,
                                        Q_ARG(str, str(e)))
                
        threading.Thread(target=fetch_data, daemon=True).start()
        
    def update_table_data(self, result):
        """Update the table with fetched data
        
        Args:
            result (dict): Data result from API
        """
        # Update pagination info
        self.total_items = result.get("total", 0)
        self.total_pages = result.get("total_pages", 1)
        self.current_page = result.get("page", 1)
        
        # Clear table
        self.data_table.setRowCount(0)
        
        # Add data to table
        data = result.get("data", [])
        self.data_table.setRowCount(len(data))
        
        for row_idx, item in enumerate(data):
            # Add data to each column
            self.data_table.setItem(row_idx, 0, QTableWidgetItem(item.get("ID", "")))
            self.data_table.setItem(row_idx, 1, QTableWidgetItem(item.get("PSN", "")))
            self.data_table.setItem(row_idx, 2, QTableWidgetItem(item.get("VIN_NO", "")))
            self.data_table.setItem(row_idx, 3, QTableWidgetItem(item.get("MODEL", "")))
            self.data_table.setItem(row_idx, 4, QTableWidgetItem(item.get("error_reason", "")))
            self.data_table.setItem(row_idx, 5, QTableWidgetItem(item.get("created_at", "")))
            
        # Update pagination controls
        self.update_pagination_controls()
        
        # Clear loading state
        self.set_loading_state(False)
        
    def show_error(self, message):
        """Show error message and reset loading state
        
        Args:
            message (str): Error message to display
        """
        self.set_loading_state(False)
        self.status_bar.setText(f"Error: {message}")
        QMessageBox.critical(self, "Data Loading Error", 
                            f"Failed to load rejected data: {message}")
