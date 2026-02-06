import sys
import logging
from datetime import datetime
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
    QPushButton, QTableWidget, QTableWidgetItem,
    QComboBox, QLineEdit, QFrame, QHeaderView,
    QSplitter, QMessageBox, QTabWidget, QDateEdit,
    QTabBar
)
from PyQt5.QtCore import Qt, QTimer, pyqtSlot, QDate
from PyQt5.QtGui import QIcon, QFont, QColor

from ui.styles import PRIMARY_COLOR, SECONDARY_COLOR, DANGER_COLOR

class CustomTabBar(QTabBar):
    def tabSizeHint(self, index):
        size = super().tabSizeHint(index)
        size.setWidth(200)  # Set a fixed width
        return size

class TerminalDataWidget(QWidget):
    def __init__(self, db_manager, logger=None):
        super().__init__()
        
        self.db_manager = db_manager
        self.logger = logger or logging.getLogger(__name__)
        
        # Initialize data
        self.terminal_page = 1
        self.terminal_page_size = 20
        self.terminal_sort_column = "ID"
        self.terminal_sort_order = "DESC"
        self.terminal_search_text = ""
        
        self.rejected_page = 1
        self.rejected_page_size = 20
        self.rejected_sort_column = "ID"
        self.rejected_sort_order = "DESC"
        self.rejected_search_text = ""
        
        # Set up the UI
        self.setup_ui()
        
        # Initial data load
        self.load_terminal_data()
        self.load_rejected_data()
        
    def setup_ui(self):
        """Set up the terminal data UI"""
        main_layout = QVBoxLayout(self)
        
        # Create tab widget
        tab_widget = QTabWidget()
        tab_widget.setObjectName("terminalDataTab")  # Add object name
        tab_widget.setDocumentMode(False)
        tab_widget.setTabPosition(QTabWidget.North)
        tab_widget.setMovable(True)
        tab_widget.setUsesScrollButtons(True)
        tab_widget.setTabBar(CustomTabBar())
        
        # Terminal Data Tab
        terminal_tab = QWidget()
        terminal_layout = QVBoxLayout(terminal_tab)
        
        # Search and filter controls for terminal data
        terminal_controls = QFrame()
        terminal_controls.setFrameShape(QFrame.StyledPanel)
        terminal_controls_layout = QHBoxLayout(terminal_controls)
        
        # Search field
        terminal_search_label = QLabel("Search:")
        self.terminal_search_input = QLineEdit()
        self.terminal_search_input.setPlaceholderText("Search by PSN, VIN, Model...")
        self.terminal_search_input.returnPressed.connect(self.on_terminal_search)
        
        # Sort controls
        terminal_sort_label = QLabel("Sort by:")
        self.terminal_sort_combo = QComboBox()
        self.terminal_sort_combo.addItems(["ID", "PSN", "VIN_NO", "MODEL", "created_at"])
        self.terminal_sort_combo.currentTextChanged.connect(self.on_terminal_sort_changed)
        
        # Sort order
        self.terminal_order_combo = QComboBox()
        self.terminal_order_combo.addItems(["Descending", "Ascending"])
        self.terminal_order_combo.currentTextChanged.connect(self.on_terminal_order_changed)
        
        # Search button
        terminal_search_btn = QPushButton("Search")
        terminal_search_btn.clicked.connect(self.on_terminal_search)
        
        # Reset button
        terminal_reset_btn = QPushButton("Reset")
        terminal_reset_btn.clicked.connect(self.on_terminal_reset)
        
        # Add controls to layout
        terminal_controls_layout.addWidget(terminal_search_label)
        terminal_controls_layout.addWidget(self.terminal_search_input, 3)
        terminal_controls_layout.addWidget(terminal_sort_label)
        terminal_controls_layout.addWidget(self.terminal_sort_combo, 1)
        terminal_controls_layout.addWidget(self.terminal_order_combo, 1)
        terminal_controls_layout.addWidget(terminal_search_btn)
        terminal_controls_layout.addWidget(terminal_reset_btn)
        
        # Terminal data table
        self.terminal_table = QTableWidget(0, 11)
        self.terminal_table.setHorizontalHeaderLabels([
            "ID", "Terminal ID", "PSN", "VIN", "Model", "Description", 
            "Color", "OK/NG", "Created", "Updated", "Actions"
        ])
        self.terminal_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.terminal_table.horizontalHeader().setSectionResizeMode(10, QHeaderView.ResizeToContents)
        self.terminal_table.setAlternatingRowColors(True)
        self.terminal_table.setSortingEnabled(True)
        
        # Pagination controls for terminal data
        terminal_pagination = QFrame()
        terminal_pagination_layout = QHBoxLayout(terminal_pagination)
        
        self.terminal_page_label = QLabel("Page 1 of 1")
        
        terminal_prev_btn = QPushButton("Previous")
        terminal_prev_btn.clicked.connect(self.on_terminal_prev_page)
        
        terminal_next_btn = QPushButton("Next")
        terminal_next_btn.clicked.connect(self.on_terminal_next_page)
        
        # Page size control
        terminal_page_size_label = QLabel("Items per page:")
        self.terminal_page_size_combo = QComboBox()
        self.terminal_page_size_combo.addItems(["10", "20", "50", "100"])
        self.terminal_page_size_combo.setCurrentText(str(self.terminal_page_size))
        self.terminal_page_size_combo.currentTextChanged.connect(self.on_terminal_page_size_changed)
        
        terminal_pagination_layout.addWidget(self.terminal_page_label)
        terminal_pagination_layout.addStretch()
        terminal_pagination_layout.addWidget(terminal_page_size_label)
        terminal_pagination_layout.addWidget(self.terminal_page_size_combo)
        terminal_pagination_layout.addWidget(terminal_prev_btn)
        terminal_pagination_layout.addWidget(terminal_next_btn)
        
        # Add to terminal layout
        terminal_layout.addWidget(terminal_controls)
        terminal_layout.addWidget(self.terminal_table)
        terminal_layout.addWidget(terminal_pagination)
        
        # Rejected Data Tab
        rejected_tab = QWidget()
        rejected_layout = QVBoxLayout(rejected_tab)
        
        # Search and filter controls for rejected data
        rejected_controls = QFrame()
        rejected_controls.setFrameShape(QFrame.StyledPanel)
        rejected_controls_layout = QHBoxLayout(rejected_controls)
        
        # Search field
        rejected_search_label = QLabel("Search:")
        self.rejected_search_input = QLineEdit()
        self.rejected_search_input.setPlaceholderText("Search by PSN, VIN, Error...")
        self.rejected_search_input.returnPressed.connect(self.on_rejected_search)
        
        # Sort controls
        rejected_sort_label = QLabel("Sort by:")
        self.rejected_sort_combo = QComboBox()
        self.rejected_sort_combo.addItems(["ID", "PSN", "VIN_NO", "error_reason", "created_at"])
        self.rejected_sort_combo.currentTextChanged.connect(self.on_rejected_sort_changed)
        
        # Sort order
        self.rejected_order_combo = QComboBox()
        self.rejected_order_combo.addItems(["Descending", "Ascending"])
        self.rejected_order_combo.currentTextChanged.connect(self.on_rejected_order_changed)
        
        # Search button
        rejected_search_btn = QPushButton("Search")
        rejected_search_btn.clicked.connect(self.on_rejected_search)
        
        # Reset button
        rejected_reset_btn = QPushButton("Reset")
        rejected_reset_btn.clicked.connect(self.on_rejected_reset)
        
        # Add controls to layout
        rejected_controls_layout.addWidget(rejected_search_label)
        rejected_controls_layout.addWidget(self.rejected_search_input, 3)
        rejected_controls_layout.addWidget(rejected_sort_label)
        rejected_controls_layout.addWidget(self.rejected_sort_combo, 1)
        rejected_controls_layout.addWidget(self.rejected_order_combo, 1)
        rejected_controls_layout.addWidget(rejected_search_btn)
        rejected_controls_layout.addWidget(rejected_reset_btn)
        
        # Rejected data table
        self.rejected_table = QTableWidget(0, 10)
        self.rejected_table.setHorizontalHeaderLabels([
            "ID", "Terminal ID", "PSN", "VIN", "Model", "Description", 
            "Color", "OK/NG", "Error Reason", "Created"
        ])
        self.rejected_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.rejected_table.setAlternatingRowColors(True)
        self.rejected_table.setSortingEnabled(True)
        
        # Pagination controls for rejected data
        rejected_pagination = QFrame()
        rejected_pagination_layout = QHBoxLayout(rejected_pagination)
        
        self.rejected_page_label = QLabel("Page 1 of 1")
        
        rejected_prev_btn = QPushButton("Previous")
        rejected_prev_btn.clicked.connect(self.on_rejected_prev_page)
        
        rejected_next_btn = QPushButton("Next")
        rejected_next_btn.clicked.connect(self.on_rejected_next_page)
        
        # Page size control
        rejected_page_size_label = QLabel("Items per page:")
        self.rejected_page_size_combo = QComboBox()
        self.rejected_page_size_combo.addItems(["10", "20", "50", "100"])
        self.rejected_page_size_combo.setCurrentText(str(self.rejected_page_size))
        self.rejected_page_size_combo.currentTextChanged.connect(self.on_rejected_page_size_changed)
        
        rejected_pagination_layout.addWidget(self.rejected_page_label)
        rejected_pagination_layout.addStretch()
        rejected_pagination_layout.addWidget(rejected_page_size_label)
        rejected_pagination_layout.addWidget(self.rejected_page_size_combo)
        rejected_pagination_layout.addWidget(rejected_prev_btn)
        rejected_pagination_layout.addWidget(rejected_next_btn)
        
        # Add to rejected layout
        rejected_layout.addWidget(rejected_controls)
        rejected_layout.addWidget(self.rejected_table)
        rejected_layout.addWidget(rejected_pagination)
        
        # Add tabs to tab widget
        tab_widget.addTab(terminal_tab, "Terminal Data")
        tab_widget.addTab(rejected_tab, "Rejected Data")
        
        # Add tab widget to main layout
        main_layout.addWidget(tab_widget)
        
        # Add refresh button
        refresh_button = QPushButton("Refresh Data")
        refresh_button.clicked.connect(self.refresh_data)
        main_layout.addWidget(refresh_button)
    
    @pyqtSlot()
    def refresh_data(self):
        """Refresh all data in the terminal data widget"""
        self.load_terminal_data()
        self.load_rejected_data()
    
    def load_terminal_data(self):
        """Load terminal data from database"""
        try:
            # Calculate offset
            offset = (self.terminal_page - 1) * self.terminal_page_size
            
            # Get data from database
            result = self.db_manager.get_terminal_data(
                limit=self.terminal_page_size,
                offset=offset,
                search_term=self.terminal_search_text,
                sort_by=self.terminal_sort_column,
                sort_order=self.terminal_sort_order
            )
            
            # Update page label
            self.terminal_page_label.setText(f"Page {result['page']} of {result['total_pages']} (Total: {result['total_count']} records)")
            
            # Update table
            self.update_terminal_table(result['data'])
            
        except Exception as e:
            self.logger.error(f"Error loading terminal data: {e}")
            QMessageBox.critical(self, "Error", f"Failed to load terminal data: {str(e)}")
    
    def load_rejected_data(self):
        """Load rejected data from database"""
        try:
            # Calculate offset
            offset = (self.rejected_page - 1) * self.rejected_page_size
            
            # Get data from database
            result = self.db_manager.get_rejected_data(
                limit=self.rejected_page_size,
                offset=offset,
                search_term=self.rejected_search_text,
                sort_by=self.rejected_sort_column,
                sort_order=self.rejected_sort_order
            )
            
            # Update page label
            self.rejected_page_label.setText(f"Page {result['page']} of {result['total_pages']} (Total: {result['total_count']} records)")
            
            # Update table
            self.update_rejected_table(result['data'])
            
        except Exception as e:
            self.logger.error(f"Error loading rejected data: {e}")
            QMessageBox.critical(self, "Error", f"Failed to load rejected data: {str(e)}")
    
    def update_terminal_table(self, data):
        """Update the terminal data table with new data"""
        # Clear table
        self.terminal_table.setRowCount(0)
        
        # Add rows
        for i, entry in enumerate(data):
            self.terminal_table.insertRow(i)
            
            # Set data
            self.terminal_table.setItem(i, 0, QTableWidgetItem(str(entry['ID'])))
            self.terminal_table.setItem(i, 1, QTableWidgetItem(entry['TERM_ID'] or ''))
            self.terminal_table.setItem(i, 2, QTableWidgetItem(entry['PSN'] or ''))
            self.terminal_table.setItem(i, 3, QTableWidgetItem(entry['VIN_NO'] or ''))
            self.terminal_table.setItem(i, 4, QTableWidgetItem(entry['MODEL'] or ''))
            self.terminal_table.setItem(i, 5, QTableWidgetItem(entry['MODEL_DESC'] or ''))
            self.terminal_table.setItem(i, 6, QTableWidgetItem(entry['COLOR_CODE'] or ''))
            
            # Set OK_NG status with color coding
            ok_ng_item = QTableWidgetItem(entry['OK_NG'] or '')
            if entry['OK_NG'] and entry['OK_NG'].startswith('NG:'):
                ok_ng_item.setBackground(QColor(255, 200, 200))  # Light red for NG
            elif entry['OK_NG'] == 'OK':
                ok_ng_item.setBackground(QColor(200, 255, 200))  # Light green for OK
            self.terminal_table.setItem(i, 7, ok_ng_item)
            
            # Format dates
            created_at = entry['created_at']
            created_str = created_at.strftime('%Y-%m-%d %H:%M:%S') if hasattr(created_at, 'strftime') else str(created_at)
            self.terminal_table.setItem(i, 8, QTableWidgetItem(created_str))
            
            updated_at = entry['updated_at']
            updated_str = updated_at.strftime('%Y-%m-%d %H:%M:%S') if hasattr(updated_at, 'strftime') else str(updated_at)
            self.terminal_table.setItem(i, 9, QTableWidgetItem(updated_str))
            
            # Add view details button
            details_btn = QPushButton("Details")
            details_btn.setProperty("row", i)
            details_btn.setProperty("id", entry['ID'])
            details_btn.clicked.connect(self.show_terminal_details)
            
            self.terminal_table.setCellWidget(i, 10, details_btn)
    
    def update_rejected_table(self, data):
        """Update the rejected data table with new data"""
        # Clear table
        self.rejected_table.setRowCount(0)
        
        # Add rows
        for i, entry in enumerate(data):
            self.rejected_table.insertRow(i)
            
            # Set data
            self.rejected_table.setItem(i, 0, QTableWidgetItem(str(entry['ID'])))
            self.rejected_table.setItem(i, 1, QTableWidgetItem(entry['TERM_ID'] or ''))
            self.rejected_table.setItem(i, 2, QTableWidgetItem(entry['PSN'] or ''))
            self.rejected_table.setItem(i, 3, QTableWidgetItem(entry['VIN_NO'] or ''))
            self.rejected_table.setItem(i, 4, QTableWidgetItem(entry['MODEL'] or ''))
            self.rejected_table.setItem(i, 5, QTableWidgetItem(entry['MODEL_DESC'] or ''))
            self.rejected_table.setItem(i, 6, QTableWidgetItem(entry['COLOR_CODE'] or ''))
            self.rejected_table.setItem(i, 7, QTableWidgetItem(entry['OK_NG'] or ''))
            self.rejected_table.setItem(i, 8, QTableWidgetItem(entry['error_reason'] or ''))
            
            # Format date
            created_at = entry['created_at']
            created_str = created_at.strftime('%Y-%m-%d %H:%M:%S') if hasattr(created_at, 'strftime') else str(created_at)
            self.rejected_table.setItem(i, 9, QTableWidgetItem(created_str))
    
    def show_terminal_details(self):
        """Show detailed view of a terminal data entry"""
        sender = self.sender()
        row = sender.property("row")
        entry_id = sender.property("id")
        
        # Get data from the row
        details = {}
        for col in range(self.terminal_table.columnCount() - 1):  # Exclude actions column
            header = self.terminal_table.horizontalHeaderItem(col).text()
            item = self.terminal_table.item(row, col)
            if item:
                details[header] = item.text()
            else:
                details[header] = ""
        
        # Create message box with details
        detail_text = "<table style='width:100%'>"
        for key, value in details.items():
            detail_text += f"<tr><td><b>{key}:</b></td><td>{value}</td></tr>"
        detail_text += "</table>"
        
        msg_box = QMessageBox(self)
        msg_box.setWindowTitle(f"Terminal Data Details - ID: {entry_id}")
        msg_box.setText(detail_text)
        msg_box.setStandardButtons(QMessageBox.Ok)
        msg_box.exec_()
    
    # Event handlers for terminal data
    def on_terminal_search(self):
        """Handle terminal data search"""
        self.terminal_search_text = self.terminal_search_input.text()
        self.terminal_page = 1  # Reset to first page
        self.load_terminal_data()
    
    def on_terminal_reset(self):
        """Reset terminal data filters"""
        self.terminal_search_input.clear()
        self.terminal_search_text = ""
        self.terminal_page = 1
        self.terminal_sort_column = "ID"
        self.terminal_sort_order = "DESC"
        self.terminal_sort_combo.setCurrentText("ID")
        self.terminal_order_combo.setCurrentText("Descending")
        self.load_terminal_data()
    
    def on_terminal_sort_changed(self, text):
        """Handle terminal data sort column change"""
        self.terminal_sort_column = text
        self.load_terminal_data()
    
    def on_terminal_order_changed(self, text):
        """Handle terminal data sort order change"""
        self.terminal_sort_order = "ASC" if text == "Ascending" else "DESC"
        self.load_terminal_data()
    
    def on_terminal_page_size_changed(self, text):
        """Handle terminal data page size change"""
        self.terminal_page_size = int(text)
        self.terminal_page = 1  # Reset to first page
        self.load_terminal_data()
    
    def on_terminal_prev_page(self):
        """Go to previous page of terminal data"""
        if self.terminal_page > 1:
            self.terminal_page -= 1
            self.load_terminal_data()
    
    def on_terminal_next_page(self):
        """Go to next page of terminal data"""
        total_pages = int(self.terminal_page_label.text().split(" of ")[1].split(" ")[0])
        if self.terminal_page < total_pages:
            self.terminal_page += 1
            self.load_terminal_data()
    
    # Event handlers for rejected data
    def on_rejected_search(self):
        """Handle rejected data search"""
        self.rejected_search_text = self.rejected_search_input.text()
        self.rejected_page = 1  # Reset to first page
        self.load_rejected_data()
    
    def on_rejected_reset(self):
        """Reset rejected data filters"""
        self.rejected_search_input.clear()
        self.rejected_search_text = ""
        self.rejected_page = 1
        self.rejected_sort_column = "ID"
        self.rejected_sort_order = "DESC"
        self.rejected_sort_combo.setCurrentText("ID")
        self.rejected_order_combo.setCurrentText("Descending")
        self.load_rejected_data()
    
    def on_rejected_sort_changed(self, text):
        """Handle rejected data sort column change"""
        self.rejected_sort_column = text
        self.load_rejected_data()
    
    def on_rejected_order_changed(self, text):
        """Handle rejected data sort order change"""
        self.rejected_sort_order = "ASC" if text == "Ascending" else "DESC"
        self.load_rejected_data()
    
    def on_rejected_page_size_changed(self, text):
        """Handle rejected data page size change"""
        self.rejected_page_size = int(text)
        self.rejected_page = 1  # Reset to first page
        self.load_rejected_data()
    
    def on_rejected_prev_page(self):
        """Go to previous page of rejected data"""
        if self.rejected_page > 1:
            self.rejected_page -= 1
            self.load_rejected_data()
    
    def on_rejected_next_page(self):
        """Go to next page of rejected data"""
        total_pages = int(self.rejected_page_label.text().split(" of ")[1].split(" ")[0])
        if self.rejected_page < total_pages:
            self.rejected_page += 1
            self.load_rejected_data()
