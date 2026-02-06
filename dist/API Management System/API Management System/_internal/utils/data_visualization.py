"""
Data visualization utilities for Bellsonica API Manager
"""
from PyQt5.QtWidgets import QWidget, QVBoxLayout, QSizePolicy
from PyQt5.QtCore import Qt, QSize
from PyQt5.QtGui import QColor, QPainter, QPen, QBrush
import matplotlib
matplotlib.use('Qt5Agg')
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg
from matplotlib.figure import Figure
import matplotlib.dates as mdates
import numpy as np
from datetime import datetime, timedelta

class BufferGauge(QWidget):
    """Custom widget to display buffer capacity as a gauge"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.current_value = 0
        self.maximum_value = 100
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.setMinimumHeight(120)
        
    def sizeHint(self):
        """Suggested size for the widget"""
        return QSize(200, 120)
        
    def set_values(self, current, maximum):
        """Set the current and maximum values"""
        self.current_value = current
        self.maximum_value = maximum if maximum > 0 else 100
        self.update()
        
    def paintEvent(self, event):
        """Paint the gauge"""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        
        # Calculate dimensions
        width = self.width()
        height = self.height()
        margin = 10
        gauge_height = height - 2 * margin
        gauge_width = width - 2 * margin
        
        # Draw background
        background_color = QColor(240, 240, 240)
        painter.setPen(Qt.NoPen)
        painter.setBrush(QBrush(background_color))
        painter.drawRoundedRect(margin, margin, gauge_width, gauge_height, 5, 5)
        
        # Calculate fill width
        fill_ratio = min(1.0, self.current_value / self.maximum_value)
        fill_width = int(gauge_width * fill_ratio)
        
        # Determine fill color based on usage
        if fill_ratio < 0.6:
            fill_color = QColor(92, 184, 92)  # Green
        elif fill_ratio < 0.85:
            fill_color = QColor(240, 173, 78)  # Yellow/Orange
        else:
            fill_color = QColor(217, 83, 79)  # Red
            
        # Draw fill
        painter.setBrush(QBrush(fill_color))
        painter.drawRoundedRect(margin, margin, fill_width, gauge_height, 5, 5)
        
        # Draw text
        painter.setPen(QPen(Qt.black))
        painter.setFont(self.font())
        text = f"{self.current_value} / {self.maximum_value}"
        
        # Use contrasting text color based on fill area
        if fill_width > width / 2:
            painter.setPen(QPen(Qt.white))
        painter.drawText(margin + 10, margin, fill_width - 20, gauge_height, 
                         Qt.AlignLeft | Qt.AlignVCenter, text)
        
        # Always draw total with black text on right side
        painter.setPen(QPen(Qt.black))
        painter.drawText(margin, margin, gauge_width - 10, gauge_height, 
                         Qt.AlignRight | Qt.AlignVCenter, f"Max: {self.maximum_value}")

class ConnectionStatusIndicator(QWidget):
    """Widget to display connection status with a colored indicator"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.status = "unknown"  # "connected", "error", "warning", "unknown"
        self.message = ""
        self.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
        self.setMinimumSize(24, 24)
        self.setMaximumSize(24, 24)
        
    def sizeHint(self):
        """Suggested size for the widget"""
        return QSize(24, 24)
        
    def set_status(self, status, message=""):
        """Set the connection status"""
        self.status = status
        self.message = message
        self.update()
        self.setToolTip(message)
        
    def paintEvent(self, event):
        """Paint the status indicator"""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        
        # Determine color based on status
        color = QColor(200, 200, 200)  # Default/unknown: gray
        
        if self.status == "connected":
            color = QColor(92, 184, 92)  # Green
        elif self.status == "warning":
            color = QColor(240, 173, 78)  # Yellow/Orange
        elif self.status == "error":
            color = QColor(217, 83, 79)  # Red
            
        # Draw filled circle with border
        painter.setPen(QPen(Qt.darkGray, 1))
        painter.setBrush(QBrush(color))
        painter.drawEllipse(2, 2, 20, 20)

class APIDataChart(FigureCanvasQTAgg):
    """Matplotlib-based chart for API data visualization"""
    
    def __init__(self, parent=None, width=5, height=4, dpi=100):
        self.fig = Figure(figsize=(width, height), dpi=dpi)
        self.axes = self.fig.add_subplot(111)
        super().__init__(self.fig)
        self.setParent(parent)
        
        # Configure the canvas
        FigureCanvasQTAgg.setSizePolicy(self,
                                      QSizePolicy.Expanding,
                                      QSizePolicy.Expanding)
        FigureCanvasQTAgg.updateGeometry(self)
        
        # Set background to transparent
        self.fig.patch.set_alpha(0.0)
        self.axes.patch.set_alpha(0.0)
        
        # Customize plot appearance
        self.fig.tight_layout(pad=1.0)
        
    def plot_daily_data(self, data):
        """Plot daily API data processing statistics
        
        Args:
            data (list): List of dictionaries with date, processed, and rejected counts
        """
        # Clear previous plot
        self.axes.clear()
        
        if not data:
            self.axes.set_title("No data available")
            self.draw()
            return
            
        # Extract data points
        dates = [datetime.strptime(item["date"], "%Y-%m-%d") for item in data]
        processed = [item["processed"] for item in data]
        rejected = [item["rejected"] for item in data]
        
        # Create bar chart
        bar_width = 0.35
        index = np.arange(len(dates))
        
        self.axes.bar(index - bar_width/2, processed, bar_width, 
                     color='#5cb85c', label='Processed')
        self.axes.bar(index + bar_width/2, rejected, bar_width, 
                     color='#d9534f', label='Rejected')
        
        # Format x-axis with dates
        self.axes.set_xticks(index)
        self.axes.set_xticklabels([d.strftime('%m-%d') for d in dates], rotation=45)
        
        # Add labels and legend
        self.axes.set_xlabel('Date')
        self.axes.set_ylabel('Count')
        self.axes.set_title('Daily API Data Processing')
        self.axes.legend()
        
        # Format y-axis to show integers only
        self.axes.yaxis.set_major_locator(matplotlib.ticker.MaxNLocator(integer=True))
        
        # Adjust layout and draw
        self.fig.tight_layout()
        self.draw()

class DatabaseStatsPieChart(FigureCanvasQTAgg):
    """Matplotlib-based pie chart for database statistics"""
    
    def __init__(self, parent=None, width=4, height=4, dpi=100):
        self.fig = Figure(figsize=(width, height), dpi=dpi)
        self.axes = self.fig.add_subplot(111)
        super().__init__(self.fig)
        self.setParent(parent)
        
        # Configure the canvas
        FigureCanvasQTAgg.setSizePolicy(self,
                                      QSizePolicy.Expanding,
                                      QSizePolicy.Expanding)
        FigureCanvasQTAgg.updateGeometry(self)
        
        # Set background to transparent
        self.fig.patch.set_alpha(0.0)
        self.axes.patch.set_alpha(0.0)
        
    def plot_data_distribution(self, processed_count, rejected_count):
        """Plot distribution of processed vs. rejected data
        
        Args:
            processed_count (int): Count of processed records
            rejected_count (int): Count of rejected records
        """
        # Clear previous plot
        self.axes.clear()
        
        if processed_count == 0 and rejected_count == 0:
            self.axes.set_title("No data available")
            self.draw()
            return
            
        # Data
        labels = ['Processed', 'Rejected']
        sizes = [processed_count, rejected_count]
        colors = ['#5cb85c', '#d9534f']
        explode = (0, 0.1)  # explode the rejected slice
        
        # Plot
        self.axes.pie(sizes, explode=explode, labels=labels, colors=colors,
                      autopct='%1.1f%%', shadow=True, startangle=90)
        self.axes.axis('equal')  # Equal aspect ratio ensures that pie is drawn as a circle
        
        # Add title
        self.axes.set_title('Data Processing Distribution')
        
        # Update the canvas
        self.fig.tight_layout()
        self.draw()
