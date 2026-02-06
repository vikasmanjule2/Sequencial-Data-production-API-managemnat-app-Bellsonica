import sys
import logging
from datetime import datetime
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, 
    QLabel, QFrame, QPushButton, QProgressBar, 
    QTableWidget, QTableWidgetItem, QHeaderView
)
from PyQt5.QtCore import Qt, QTimer, pyqtSlot
from PyQt5.QtGui import QColor, QFont, QIcon, QPalette

try:
    import matplotlib
    matplotlib.use('Qt5Agg')
    from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
    from matplotlib.figure import Figure
    import matplotlib.pyplot as plt
    import matplotlib.dates as mdates
    from matplotlib.patches import Rectangle
    MATPLOTLIB_AVAILABLE = True
except Exception:  # matplotlib not installed or backend not available
    MATPLOTLIB_AVAILABLE = False

from ui.styles import (
    PRIMARY_COLOR, SECONDARY_COLOR, SUCCESS_COLOR, 
    WARNING_COLOR, DANGER_COLOR, INFO_COLOR
)

class DashboardWidget(QWidget):
    def __init__(self, api_manager, db_manager, logger=None):
        super().__init__()
        
        self.api_manager = api_manager
        self.db_manager = db_manager
        self.logger = logger or logging.getLogger(__name__)
        
        # Initialize data
        self.buffer_history = []
        self.buffer_timestamps = []
        self.db_history = []
        self.db_timestamps = []
        
        # Set up the UI
        self.setup_ui()
        
        # Start timers
        self.setup_timers()
        
        # Initial refresh
        self.refresh_data()
        
    def setup_ui(self):
        """Set up the dashboard UI"""
        main_layout = QVBoxLayout(self)
        
        # Top section - Status Cards
        status_layout = QHBoxLayout()
        
        # Create status cards
        self.connection_card = self.create_status_card("Database Connection", "Unknown", INFO_COLOR)
        self.buffer_card = self.create_status_card("Buffer Status", "0 files", INFO_COLOR)
        self.api_card = self.create_status_card("API Status", "Unknown", INFO_COLOR)
        self.token_card = self.create_status_card("API Token", "Unknown", INFO_COLOR)
        
        status_layout.addWidget(self.connection_card)
        status_layout.addWidget(self.buffer_card)
        status_layout.addWidget(self.api_card)
        status_layout.addWidget(self.token_card)
        
        main_layout.addLayout(status_layout)
        
        # Middle section - Charts and Graphs
        charts_layout = QHBoxLayout()

        if MATPLOTLIB_AVAILABLE:
            # Buffer usage chart
            buffer_chart_container = QFrame()
            buffer_chart_container.setFrameShape(QFrame.StyledPanel)
            buffer_chart_layout = QVBoxLayout(buffer_chart_container)
            buffer_chart_layout.setContentsMargins(10, 10, 10, 10)
            
            buffer_title = QLabel("Buffer Usage History")
            buffer_title.setAlignment(Qt.AlignCenter)
            buffer_title.setStyleSheet("font-weight: bold; font-size: 14px;")
            buffer_chart_layout.addWidget(buffer_title)
            
            self.buffer_figure = Figure(figsize=(5, 3), dpi=100)
            self.buffer_canvas = FigureCanvas(self.buffer_figure)
            buffer_chart_layout.addWidget(self.buffer_canvas)
            
            # Database activity chart
            db_chart_container = QFrame()
            db_chart_container.setFrameShape(QFrame.StyledPanel)
            db_chart_layout = QVBoxLayout(db_chart_container)
            db_chart_layout.setContentsMargins(10, 10, 10, 10)
            
            db_title = QLabel("Database Records")
            db_title.setAlignment(Qt.AlignCenter)
            db_title.setStyleSheet("font-weight: bold; font-size: 14px;")
            db_chart_layout.addWidget(db_title)
            
            self.db_figure = Figure(figsize=(5, 3), dpi=100)
            self.db_canvas = FigureCanvas(self.db_figure)
            db_chart_layout.addWidget(self.db_canvas)
            
            charts_layout.addWidget(buffer_chart_container)
            charts_layout.addWidget(db_chart_container)
        else:
            # Fallback label when matplotlib is not available
            no_chart_label = QLabel("Charts disabled (matplotlib not installed)")
            no_chart_label.setAlignment(Qt.AlignCenter)
            no_chart_label.setStyleSheet("font-style: italic; color: gray;")
            charts_layout.addWidget(no_chart_label)

        main_layout.addLayout(charts_layout)
        
        # Bottom section - Recent Data Tables
        tables_layout = QHBoxLayout()
        
        # Recent Terminal Data
        terminal_container = QFrame()
        terminal_container.setFrameShape(QFrame.StyledPanel)
        terminal_layout = QVBoxLayout(terminal_container)
        terminal_layout.setContentsMargins(10, 10, 10, 10)
        
        terminal_title = QLabel("Recent Terminal Data")
        terminal_title.setAlignment(Qt.AlignCenter)
        terminal_title.setStyleSheet("font-weight: bold; font-size: 14px;")
        terminal_layout.addWidget(terminal_title)
        
        self.terminal_table = QTableWidget(0, 5)
        self.terminal_table.setHorizontalHeaderLabels(["ID", "PSN", "VIN", "Model", "Timestamp"])
        self.terminal_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        terminal_layout.addWidget(self.terminal_table)
        
        # Recent Rejected Data
        rejected_container = QFrame()
        rejected_container.setFrameShape(QFrame.StyledPanel)
        rejected_layout = QVBoxLayout(rejected_container)
        rejected_layout.setContentsMargins(10, 10, 10, 10)
        
        rejected_title = QLabel("Recent Rejected Data")
        rejected_title.setAlignment(Qt.AlignCenter)
        rejected_title.setStyleSheet("font-weight: bold; font-size: 14px;")
        rejected_layout.addWidget(rejected_title)
        
        self.rejected_table = QTableWidget(0, 5)
        self.rejected_table.setHorizontalHeaderLabels(["ID", "PSN", "VIN", "Error Reason", "Timestamp"])
        self.rejected_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        rejected_layout.addWidget(self.rejected_table)
        
        tables_layout.addWidget(terminal_container)
        tables_layout.addWidget(rejected_container)
        
        main_layout.addLayout(tables_layout)
        
        # Add refresh button at the bottom
        refresh_button = QPushButton("Refresh Dashboard")
        refresh_button.clicked.connect(self.refresh_data)
        main_layout.addWidget(refresh_button)
        
    def create_status_card(self, title, value, color):
        """Create a status card widget"""
        card = QFrame()
        card.setFrameShape(QFrame.StyledPanel)
        card.setAutoFillBackground(True)
        
        # Set card style
        palette = card.palette()
        palette.setColor(QPalette.Window, QColor(255, 255, 255))
        card.setPalette(palette)
        
        layout = QVBoxLayout(card)
        layout.setContentsMargins(15, 15, 15, 15)
        
        # Title
        title_label = QLabel(title)
        title_label.setAlignment(Qt.AlignCenter)
        title_label.setStyleSheet("font-weight: bold; font-size: 14px;")
        
        # Value
        value_label = QLabel(value)
        value_label.setAlignment(Qt.AlignCenter)
        value_label.setStyleSheet(f"color: {color}; font-weight: bold; font-size: 24px;")
        
        # Store the value label to update it later
        card.value_label = value_label
        
        layout.addWidget(title_label)
        layout.addWidget(value_label)
        
        return card
    
    def setup_timers(self):
        """Set up timers for periodic updates"""
        # Timer for refreshing data every 30 seconds
        self.refresh_timer = QTimer(self)
        self.refresh_timer.timeout.connect(self.refresh_data)
        self.refresh_timer.start(30000)  # 30 seconds
    
    @pyqtSlot()
    def refresh_data(self):
        """Refresh all data in the dashboard"""
        self.logger.info("Refreshing dashboard data")
        try:
            # Update status cards
            self.update_status_cards()
            
            # Update buffer history
            self.update_buffer_history()
            
            # Update database tables
            self.update_data_tables()
            
            # Update charts
            self.update_charts()
            
        except Exception as e:
            self.logger.error(f"Error refreshing dashboard: {e}")
    
    def update_status_cards(self):
        """Update the status cards with current information"""
        try:
            # Check database connection
            try:
                conn = self.db_manager.get_connection()
                conn.close()
                self.connection_card.value_label.setText("Connected")
                self.connection_card.value_label.setStyleSheet(f"color: {SUCCESS_COLOR}; font-weight: bold; font-size: 24px;")
            except Exception as e:
                self.connection_card.value_label.setText("Disconnected")
                self.connection_card.value_label.setStyleSheet(f"color: {DANGER_COLOR}; font-weight: bold; font-size: 24px;")
            
            # Get buffer stats
            buffer_stats = self.api_manager.get_buffer_stats()
            self.buffer_card.value_label.setText(f"{buffer_stats['total_files']} files")
            
            # Set color based on buffer usage
            buffer_pct = buffer_stats['buffer_usage_percent']
            if buffer_pct >= 80:
                self.buffer_card.value_label.setStyleSheet(f"color: {DANGER_COLOR}; font-weight: bold; font-size: 24px;")
            elif buffer_pct >= 50:
                self.buffer_card.value_label.setStyleSheet(f"color: {WARNING_COLOR}; font-weight: bold; font-size: 24px;")
            else:
                self.buffer_card.value_label.setStyleSheet(f"color: {SUCCESS_COLOR}; font-weight: bold; font-size: 24px;")
                
            # API status
            if buffer_stats['api_paused']:
                self.api_card.value_label.setText("Paused")
                self.api_card.value_label.setStyleSheet(f"color: {WARNING_COLOR}; font-weight: bold; font-size: 24px;")
            else:
                self.api_card.value_label.setText("Active")
                self.api_card.value_label.setStyleSheet(f"color: {SUCCESS_COLOR}; font-weight: bold; font-size: 24px;")
            
            # Token status
            token = self.db_manager.get_from_db("TOKEN")
            if token:
                self.token_card.value_label.setText("Valid")
                self.token_card.value_label.setStyleSheet(f"color: {SUCCESS_COLOR}; font-weight: bold; font-size: 24px;")
            else:
                self.token_card.value_label.setText("Missing")
                self.token_card.value_label.setStyleSheet(f"color: {DANGER_COLOR}; font-weight: bold; font-size: 24px;")
                
        except Exception as e:
            self.logger.error(f"Error updating status cards: {e}")
    
    def update_buffer_stats(self, buffer_stats):
        """Update buffer stats from external update"""
        current_time = datetime.now()
        
        # Update buffer history
        self.buffer_history.append(buffer_stats['total_files'])
        self.buffer_timestamps.append(current_time)
        
        # Keep only the last 20 entries
        if len(self.buffer_history) > 20:
            self.buffer_history = self.buffer_history[-20:]
            self.buffer_timestamps = self.buffer_timestamps[-20:]
        
        # Update the buffer chart
        self.update_buffer_chart()
        
        # Update buffer card
        self.buffer_card.value_label.setText(f"{buffer_stats['total_files']} files")
        
        # Set color based on buffer usage
        buffer_pct = buffer_stats['buffer_usage_percent']
        if buffer_pct >= 80:
            self.buffer_card.value_label.setStyleSheet(f"color: {DANGER_COLOR}; font-weight: bold; font-size: 24px;")
        elif buffer_pct >= 50:
            self.buffer_card.value_label.setStyleSheet(f"color: {WARNING_COLOR}; font-weight: bold; font-size: 24px;")
        else:
            self.buffer_card.value_label.setStyleSheet(f"color: {SUCCESS_COLOR}; font-weight: bold; font-size: 24px;")
            
        # API status
        if buffer_stats['api_paused']:
            self.api_card.value_label.setText("Paused")
            self.api_card.value_label.setStyleSheet(f"color: {WARNING_COLOR}; font-weight: bold; font-size: 24px;")
        else:
            self.api_card.value_label.setText("Active")
            self.api_card.value_label.setStyleSheet(f"color: {SUCCESS_COLOR}; font-weight: bold; font-size: 24px;")
    
    def update_buffer_history(self):
        """Update buffer history data"""
        try:
            buffer_stats = self.api_manager.get_buffer_stats()
            current_time = datetime.now()
            
            # Update buffer history
            self.buffer_history.append(buffer_stats['total_files'])
            self.buffer_timestamps.append(current_time)
            
            # Keep only the last 20 entries
            if len(self.buffer_history) > 20:
                self.buffer_history = self.buffer_history[-20:]
                self.buffer_timestamps = self.buffer_timestamps[-20:]
            
            # Update DB stats history
            db_stats = self.db_manager.get_db_stats()
            self.db_history.append(db_stats['terminal_data_count'])
            self.db_timestamps.append(current_time)
            
            # Keep only the last 20 entries
            if len(self.db_history) > 20:
                self.db_history = self.db_history[-20:]
                self.db_timestamps = self.db_timestamps[-20:]
                
        except Exception as e:
            self.logger.error(f"Error updating buffer history: {e}")
    
    def update_data_tables(self):
        """Update the data tables with recent entries"""
        try:
            # Get recent terminal data
            terminal_data = self.db_manager.get_terminal_data(limit=5, sort_by="created_at", sort_order="DESC")
            
            # Update terminal table
            self.terminal_table.setRowCount(0)  # Clear table
            for i, entry in enumerate(terminal_data['data']):
                self.terminal_table.insertRow(i)
                self.terminal_table.setItem(i, 0, QTableWidgetItem(str(entry['ID'])))
                self.terminal_table.setItem(i, 1, QTableWidgetItem(entry['PSN']))
                self.terminal_table.setItem(i, 2, QTableWidgetItem(entry['VIN_NO']))
                self.terminal_table.setItem(i, 3, QTableWidgetItem(entry['MODEL']))
                self.terminal_table.setItem(i, 4, QTableWidgetItem(
                    entry['created_at'].strftime('%Y-%m-%d %H:%M:%S') if hasattr(entry['created_at'], 'strftime') else str(entry['created_at'])
                ))
            
            # Get recent rejected data
            rejected_data = self.db_manager.get_rejected_data(limit=5, sort_by="created_at", sort_order="DESC")
            
            # Update rejected table
            self.rejected_table.setRowCount(0)  # Clear table
            for i, entry in enumerate(rejected_data['data']):
                self.rejected_table.insertRow(i)
                self.rejected_table.setItem(i, 0, QTableWidgetItem(str(entry['ID'])))
                self.rejected_table.setItem(i, 1, QTableWidgetItem(entry['PSN']))
                self.rejected_table.setItem(i, 2, QTableWidgetItem(entry['VIN_NO']))
                self.rejected_table.setItem(i, 3, QTableWidgetItem(entry['error_reason']))
                self.rejected_table.setItem(i, 4, QTableWidgetItem(
                    entry['created_at'].strftime('%Y-%m-%d %H:%M:%S') if hasattr(entry['created_at'], 'strftime') else str(entry['created_at'])
                ))
                
        except Exception as e:
            self.logger.error(f"Error updating data tables: {e}")
    
    def update_charts(self):
        """Update both charts"""
        if not MATPLOTLIB_AVAILABLE:
            return
        self.update_buffer_chart()
        self.update_db_chart()
    
    def update_buffer_chart(self):
        """Update the buffer usage chart"""
        try:
            if not MATPLOTLIB_AVAILABLE:
                return
            # Clear the figure
            self.buffer_figure.clear()
            
            # If we have no data, skip
            if not self.buffer_history:
                return
            
            # Create plot
            ax = self.buffer_figure.add_subplot(111)
            
            # Plot the data
            ax.plot(self.buffer_timestamps, self.buffer_history, 'o-', color=PRIMARY_COLOR)
            
            # Add a horizontal line at the MAX_BUFFER_SIZE
            ax.axhline(y=self.api_manager.MAX_BUFFER_SIZE, color='red', linestyle='--', alpha=0.7)
            
            # Format the x-axis
            ax.xaxis.set_major_formatter(mdates.DateFormatter('%H:%M'))
            self.buffer_figure.autofmt_xdate()
            
            # Add labels and title
            ax.set_ylabel('Number of Files')
            ax.grid(True, linestyle='--', alpha=0.6)
            
            # Fill the area under the curve
            ax.fill_between(self.buffer_timestamps, self.buffer_history, alpha=0.2, color=PRIMARY_COLOR)
            
            # Add warning zones
            # Yellow zone (50-80%)
            warning_y = self.api_manager.MAX_BUFFER_SIZE * 0.5
            danger_y = self.api_manager.MAX_BUFFER_SIZE * 0.8
            
            # Add colored background for danger zones
            ax.axhspan(danger_y, self.api_manager.MAX_BUFFER_SIZE, 
                      alpha=0.1, color=DANGER_COLOR)
            ax.axhspan(warning_y, danger_y, 
                      alpha=0.1, color=WARNING_COLOR)
            
            # Update the canvas
            self.buffer_canvas.draw()
            
        except Exception as e:
            self.logger.error(f"Error updating buffer chart: {e}")
    
    def update_db_chart(self):
        """Update the database records chart"""
        try:
            if not MATPLOTLIB_AVAILABLE:
                return
            # Clear the figure
            self.db_figure.clear()
            
            # If we have no data, skip
            if not self.db_history:
                return
            
            # Create plot
            ax = self.db_figure.add_subplot(111)
            
            # Plot the data
            ax.plot(self.db_timestamps, self.db_history, 'o-', color=SECONDARY_COLOR)
            
            # Format the x-axis
            ax.xaxis.set_major_formatter(mdates.DateFormatter('%H:%M'))
            self.db_figure.autofmt_xdate()
            
            # Add labels and title
            ax.set_ylabel('Number of Records')
            ax.grid(True, linestyle='--', alpha=0.6)
            
            # Fill the area under the curve
            ax.fill_between(self.db_timestamps, self.db_history, alpha=0.2, color=SECONDARY_COLOR)
            
            # Update the canvas
            self.db_canvas.draw()
            
        except Exception as e:
            self.logger.error(f"Error updating DB chart: {e}")
