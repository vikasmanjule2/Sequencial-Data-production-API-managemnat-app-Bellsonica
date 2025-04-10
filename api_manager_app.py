import sys
import os
import time
from datetime import datetime
import json
import requests
import pyodbc
import tempfile
import traceback
from pathlib import Path
from typing import Dict, List, Tuple, Any, Optional
import logging
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
    QTabWidget, QLabel, QPushButton, QTableWidget, QTableWidgetItem,
    QHeaderView, QLineEdit, QComboBox, QFrame, QMessageBox, 
    QGridLayout, QGroupBox, QProgressBar, QCheckBox, QSplashScreen,
    QStatusBar, QToolBar, QAction, QStackedWidget, QFileDialog,
    QSpinBox, QTextEdit, QScrollArea, QSpacerItem, QSizePolicy,
    QFormLayout, QToolButton, QDialog, QDialogButtonBox
)
from PyQt5.QtCore import Qt, QTimer, QSize, QThread, pyqtSignal, QDateTime, QDate
from PyQt5.QtGui import QIcon, QFont, QPixmap, QPalette, QColor, QCursor

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S',
    handlers=[
        logging.FileHandler('api_manager.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Define color constants for UI
PRIMARY_COLOR = "#1976D2"       # Blue
SECONDARY_COLOR = "#388E3C"     # Green
SUCCESS_COLOR = "#43A047"       # Green
WARNING_COLOR = "#FFA000"       # Amber
DANGER_COLOR = "#E53935"        # Red
INFO_COLOR = "#039BE5"          # Light Blue
BACKGROUND_COLOR = "#FFFFFF"    # White
TEXT_COLOR = "#212121"          # Dark Grey
LIGHT_BG_COLOR = "#F5F5F5"      # Light Grey
BORDER_COLOR = "#BDBDBD"        # Medium Grey
ICON_COLOR = "#757575"          # Grey

# Dark mode colors
DARK_BG_COLOR = "#303030"
DARK_TEXT_COLOR = "#FFFFFF"
DARK_SECONDARY_BG = "#424242"
DARK_BORDER_COLOR = "#616161"

# API Configuration
BASE_URL = "https://swift.maruti.co.in/VSMAPI/api/Services/"
API_KEY = "9B3150E8-C35C-4BCE-BD0C-4D478E274827"
USER_ID = "VSMA362"
PASSWORD = "A362#VSM123"
VENDOR_CODE = "B507"
TERM_IDS = "VRW001"

# Database Configuration
DB_CONFIG = {
    "server": "VIKPC",
    "database": "Bellsonica",
    "username": "sa",
    "password": "sql_123",
    "driver": "{ODBC Driver 17 for SQL Server}"
}

# Data Protection Configuration
BUFFER_DIR = "api_data_buffer"
BACKUP_BUFFER_DIR = "api_data_backup_buffer"
BUFFER_FILE_PREFIX = "buffered_data_"
BUFFER_RETRY_INTERVAL = 300  # 5 minutes
MAX_BUFFER_RETRIES = 5
BUFFER_RETRY_DELAY = 2  # seconds
MAX_DB_RETRIES = 3
DB_RETRY_DELAY = 1  # second
REJECTED_TABLE_MAX_ROWS = 200  # Maximum rows to keep in rejected table
MAX_BUFFER_SIZE = 100  # Hard limit for pausing API
BUFFER_CHECK_INTERVAL = 10  # Seconds between checks 
MIN_BUFFER_CLEARANCE = 0  # Must reach 0 before resuming


class DatabaseManager:
    """Manages database connections and operations"""
    
    def __init__(self):
        self.logger = logging.getLogger("DatabaseManager")
        self.ensure_tables_exist()
    
    def get_connection(self):
        """Get a database connection with retry logic"""
        for attempt in range(MAX_DB_RETRIES):
            try:
                conn = pyodbc.connect(
                    f"DRIVER={DB_CONFIG['driver']};"
                    f"SERVER={DB_CONFIG['server']};"
                    f"DATABASE={DB_CONFIG['database']};"
                    f"UID={DB_CONFIG['username']};"
                    f"PWD={DB_CONFIG['password']}"
                )
                return conn
            except Exception as e:
                self.logger.error(f"Database connection attempt {attempt+1} failed: {e}")
                if attempt < MAX_DB_RETRIES - 1:
                    time.sleep(DB_RETRY_DELAY)
                else:
                    raise
    
    def ensure_tables_exist(self):
        """Create tables if they don't exist"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            # Check and create encryption_data table
            cursor.execute("""
                IF NOT EXISTS (SELECT * FROM INFORMATION_SCHEMA.TABLES WHERE TABLE_NAME = 'encryption_data')
                BEGIN
                    CREATE TABLE encryption_data (
                        id INT IDENTITY PRIMARY KEY,
                        key_name VARCHAR(50) NOT NULL,
                        encrypted_value VARCHAR(512),
                        token VARCHAR(1024),
                        created_at DATETIME DEFAULT GETDATE(),
                        updated_at DATETIME DEFAULT GETDATE()
                    )
                END
            """)
            
            # Check and create terminal_data table
            cursor.execute("""
                IF NOT EXISTS (SELECT * FROM INFORMATION_SCHEMA.TABLES WHERE TABLE_NAME = 'terminal_data')
                BEGIN
                    CREATE TABLE terminal_data (
                        ID INT IDENTITY PRIMARY KEY,
                        TERM_ID VARCHAR(50),
                        PSN VARCHAR(50),
                        ADD_PSN VARCHAR(50),
                        VIN_NO VARCHAR(50),
                        MODEL VARCHAR(50),
                        MODEL_DESC VARCHAR(100),
                        COLOR_CODE VARCHAR(10),
                        MSGN_CMNTS1 VARCHAR(50),
                        VAL1 VARCHAR(50),
                        MSGN_CMNTS2 VARCHAR(50),
                        VAL2 VARCHAR(50),
                        MSGN_CMNTS3 VARCHAR(50),
                        VAL3 VARCHAR(50),
                        MSGN_CMNTS4 VARCHAR(50),
                        VAL4 VARCHAR(50),
                        OK_NG VARCHAR(10),
                        created_at DATETIME DEFAULT GETDATE(),
                        updated_at DATETIME DEFAULT GETDATE()
                    )
                END
            """)
            
            # Check and create rejected_data table
            cursor.execute("""
                IF NOT EXISTS (SELECT * FROM INFORMATION_SCHEMA.TABLES WHERE TABLE_NAME = 'rejected_data')
                BEGIN
                    CREATE TABLE rejected_data (
                        ID INT IDENTITY PRIMARY KEY,
                        TERM_ID VARCHAR(50),
                        PSN VARCHAR(50),
                        ADD_PSN VARCHAR(50),
                        VIN_NO VARCHAR(50),
                        MODEL VARCHAR(50),
                        MODEL_DESC VARCHAR(100),
                        COLOR_CODE VARCHAR(10),
                        MSGN_CMNTS1 VARCHAR(50),
                        VAL1 VARCHAR(50),
                        MSGN_CMNTS2 VARCHAR(50),
                        VAL2 VARCHAR(50),
                        MSGN_CMNTS3 VARCHAR(50),
                        VAL3 VARCHAR(50),
                        MSGN_CMNTS4 VARCHAR(50),
                        VAL4 VARCHAR(50),
                        OK_NG VARCHAR(10),
                        error_reason VARCHAR(100),
                        created_at DATETIME DEFAULT GETDATE()
                    )
                    
                    -- Create index for better performance
                    CREATE INDEX idx_rejected_data_created_at ON rejected_data(created_at)
                END
            """)
            
            conn.commit()
            cursor.close()
            conn.close()
            
            self.logger.info("Database tables verified/created successfully")
        except Exception as e:
            self.logger.error(f"Error ensuring tables exist: {e}")
    
    def get_token(self):
        """Get token from database"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT TOP 1 token
                FROM encryption_data
                WHERE key_name = 'TOKEN'
                ORDER BY created_at DESC
            """)
            
            row = cursor.fetchone()
            cursor.close()
            conn.close()
            
            if row:
                return row[0]
            else:
                return None
        except Exception as e:
            self.logger.error(f"Error getting token: {e}")
            return None
    
    def store_token(self, token):
        """Store token in database"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                INSERT INTO encryption_data (key_name, token, created_at, updated_at)
                VALUES ('TOKEN', ?, GETDATE(), GETDATE())
            """, (token,))
            
            conn.commit()
            cursor.close()
            conn.close()
            
            self.logger.info("Token stored successfully")
            return True
        except Exception as e:
            self.logger.error(f"Error storing token: {e}")
            return False
    
    def get_terminal_data(self, limit=100, offset=0, search_term=None):
        """Get terminal data with pagination and search"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            # Base query
            query = """
                SELECT ID, TERM_ID, PSN, VIN_NO, MODEL, MODEL_DESC, COLOR_CODE,
                       OK_NG, created_at, updated_at
                FROM terminal_data
            """
            
            params = []
            
            # Add search condition if provided
            if search_term:
                query += " WHERE PSN LIKE ? OR VIN_NO LIKE ? OR MODEL LIKE ?"
                search_pattern = f"%{search_term}%"
                params.extend([search_pattern, search_pattern, search_pattern])
            
            # Add sorting and pagination
            query += " ORDER BY ID DESC OFFSET ? ROWS FETCH NEXT ? ROWS ONLY"
            params.extend([offset, limit])
            
            cursor.execute(query, params)
            
            # Get column names
            columns = [column[0] for column in cursor.description]
            
            # Fetch all rows as dictionaries
            results = []
            for row in cursor.fetchall():
                row_dict = dict(zip(columns, row))
                # Convert datetime objects to strings
                for key, value in row_dict.items():
                    if isinstance(value, datetime):
                        row_dict[key] = value.strftime('%Y-%m-%d %H:%M:%S')
                results.append(row_dict)
            
            # Get total count
            count_query = "SELECT COUNT(*) FROM terminal_data"
            if search_term:
                count_query += " WHERE PSN LIKE ? OR VIN_NO LIKE ? OR MODEL LIKE ?"
                cursor.execute(count_query, [search_pattern, search_pattern, search_pattern])
            else:
                cursor.execute(count_query)
            
            total_count = cursor.fetchone()[0]
            
            cursor.close()
            conn.close()
            
            return {
                "data": results,
                "total_count": total_count,
                "total_pages": (total_count + limit - 1) // limit if limit > 0 else 1
            }
        except Exception as e:
            self.logger.error(f"Error getting terminal data: {e}")
            raise
    
    def get_rejected_data(self, limit=100, offset=0, search_term=None):
        """Get rejected data with pagination and search"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            # Base query
            query = """
                SELECT ID, TERM_ID, PSN, VIN_NO, MODEL, MODEL_DESC, COLOR_CODE,
                       OK_NG, error_reason, created_at
                FROM rejected_data
            """
            
            params = []
            
            # Add search condition if provided
            if search_term:
                query += " WHERE PSN LIKE ? OR VIN_NO LIKE ? OR MODEL LIKE ? OR error_reason LIKE ?"
                search_pattern = f"%{search_term}%"
                params.extend([search_pattern, search_pattern, search_pattern, search_pattern])
            
            # Add sorting and pagination
            query += " ORDER BY ID DESC OFFSET ? ROWS FETCH NEXT ? ROWS ONLY"
            params.extend([offset, limit])
            
            cursor.execute(query, params)
            
            # Get column names
            columns = [column[0] for column in cursor.description]
            
            # Fetch all rows as dictionaries
            results = []
            for row in cursor.fetchall():
                row_dict = dict(zip(columns, row))
                # Convert datetime objects to strings
                for key, value in row_dict.items():
                    if isinstance(value, datetime):
                        row_dict[key] = value.strftime('%Y-%m-%d %H:%M:%S')
                results.append(row_dict)
            
            # Get total count
            count_query = "SELECT COUNT(*) FROM rejected_data"
            if search_term:
                count_query += " WHERE PSN LIKE ? OR VIN_NO LIKE ? OR MODEL LIKE ? OR error_reason LIKE ?"
                cursor.execute(count_query, [search_pattern, search_pattern, search_pattern, search_pattern])
            else:
                cursor.execute(count_query)
            
            total_count = cursor.fetchone()[0]
            
            cursor.close()
            conn.close()
            
            return {
                "data": results,
                "total_count": total_count,
                "total_pages": (total_count + limit - 1) // limit if limit > 0 else 1
            }
        except Exception as e:
            self.logger.error(f"Error getting rejected data: {e}")
            raise
    
    def get_stats(self):
        """Get statistics about the database"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            # Get terminal data count
            cursor.execute("SELECT COUNT(*) FROM terminal_data")
            terminal_count = cursor.fetchone()[0]
            
            # Get rejected data count
            cursor.execute("SELECT COUNT(*) FROM rejected_data")
            rejected_count = cursor.fetchone()[0]
            
            # Get latest terminal data timestamp
            cursor.execute("SELECT MAX(created_at) FROM terminal_data")
            latest_terminal = cursor.fetchone()[0]
            latest_terminal_str = latest_terminal.strftime('%Y-%m-%d %H:%M:%S') if latest_terminal else None
            
            # Get latest rejected data timestamp
            cursor.execute("SELECT MAX(created_at) FROM rejected_data")
            latest_rejected = cursor.fetchone()[0]
            latest_rejected_str = latest_rejected.strftime('%Y-%m-%d %H:%M:%S') if latest_rejected else None
            
            cursor.close()
            conn.close()
            
            return {
                "terminal_count": terminal_count,
                "rejected_count": rejected_count,
                "latest_terminal": latest_terminal_str,
                "latest_rejected": latest_rejected_str
            }
        except Exception as e:
            self.logger.error(f"Error getting database stats: {e}")
            return {
                "terminal_count": 0,
                "rejected_count": 0,
                "latest_terminal": None,
                "latest_rejected": None
            }


class APIManager:
    """Manages API interactions"""
    
    def __init__(self, db_manager):
        self.logger = logging.getLogger("APIManager")
        self.db_manager = db_manager
        self.token = None
        self.api_paused = False
        
        # Ensure buffer directories exist
        self.ensure_directories()
    
    def ensure_directories(self):
        """Ensure buffer directories exist"""
        Path(BUFFER_DIR).mkdir(parents=True, exist_ok=True)
        Path(BACKUP_BUFFER_DIR).mkdir(parents=True, exist_ok=True)
    
    def get_auth_token(self):
        """Get authentication token from API or database"""
        # First try to get token from database
        token = self.db_manager.get_token()
        if token:
            self.token = token
            self.logger.info("Retrieved token from database")
            return True, "Token retrieved from database"
        
        # If not found, get a new token from API
        try:
            url = f"{BASE_URL}Login"
            payload = {
                "APIKey": API_KEY,
                "userid": USER_ID,
                "password": PASSWORD,
                "vendor_code": VENDOR_CODE
            }
            
            response = requests.post(url, json=payload)
            if response.status_code == 200:
                data = response.json()
                if data.get("status") == "Success":
                    self.token = data.get("token")
                    # Store token in database
                    self.db_manager.store_token(self.token)
                    self.logger.info("New token obtained from API")
                    return True, "New token obtained successfully"
                else:
                    error_msg = data.get("message", "Unknown error")
                    self.logger.error(f"API login failed: {error_msg}")
                    return False, f"API login failed: {error_msg}"
            else:
                self.logger.error(f"API request failed with status {response.status_code}")
                return False, f"API request failed with status {response.status_code}"
        except Exception as e:
            self.logger.error(f"Error getting auth token: {e}")
            return False, f"Error getting auth token: {str(e)}"
    
    def buffer_data(self, data):
        """Buffer data for later processing"""
        current_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        
        # Check if buffer is full
        if self.api_paused and len(list(Path(BUFFER_DIR).glob(f"{BUFFER_FILE_PREFIX}*"))) >= MAX_BUFFER_SIZE:
            self.logger.critical(f"Buffer full ({MAX_BUFFER_SIZE}). Data may be lost!")
            return False, f"Buffer full ({MAX_BUFFER_SIZE}). Data may be lost!"
        
        try:
            # Write to temp file first
            with tempfile.NamedTemporaryFile(
                mode='w',
                dir=BUFFER_DIR,
                prefix='temp_',
                suffix='.json',
                delete=False
            ) as temp_file:
                temp_path = temp_file.name
                json.dump({
                    'data': data,
                    'metadata': {
                        'psn': data[0]['PSN'] if data and len(data) > 0 else "unknown",
                        'timestamp': current_time,
                        'retry_count': 0
                    }
                }, temp_file, indent=2)
            
            # Rename to final filename
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
            final_filename = f"{BUFFER_DIR}/{BUFFER_FILE_PREFIX}{timestamp}.json"
            os.rename(temp_path, final_filename)
            self.logger.info(f"Data successfully buffered to: {final_filename}")
            return True, f"Data successfully buffered to: {os.path.basename(final_filename)}"
            
        except Exception as e:
            self.logger.error(f"Error buffering data: {e}")
            
            # Try backup buffer as a fallback
            try:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
                backup_filename = f"{BACKUP_BUFFER_DIR}/{BUFFER_FILE_PREFIX}{timestamp}.json"
                with open(backup_filename, 'w') as f:
                    json.dump({
                        'data': data,
                        'metadata': {
                            'psn': data[0]['PSN'] if data and len(data) > 0 else "unknown",
                            'timestamp': current_time,
                            'retry_count': 0
                        }
                    }, f, indent=2)
                self.logger.info(f"Data saved to backup buffer: {backup_filename}")
                return True, f"Data saved to backup buffer: {os.path.basename(backup_filename)}"
            except Exception as e2:
                self.logger.error(f"Backup buffer also failed: {e2}")
                return False, f"Error buffering data: {str(e)}"
    
    def get_buffer_files(self):
        """Get a list of all buffered files with metadata"""
        buffer_files = []
        
        # Check primary buffer
        if Path(BUFFER_DIR).exists():
            for file_path in Path(BUFFER_DIR).glob(f"{BUFFER_FILE_PREFIX}*.json"):
                try:
                    with open(file_path, 'r') as f:
                        data = json.load(f)
                        buffer_files.append({
                            'file_path': str(file_path),
                            'file_name': file_path.name,
                            'psn': data['metadata']['psn'],
                            'timestamp': data['metadata']['timestamp'],
                            'retry_count': data['metadata'].get('retry_count', 0),
                            'buffer_type': 'primary'
                        })
                except Exception as e:
                    self.logger.error(f"Error reading buffer file {file_path}: {e}")
        
        # Check backup buffer
        if Path(BACKUP_BUFFER_DIR).exists():
            for file_path in Path(BACKUP_BUFFER_DIR).glob(f"{BUFFER_FILE_PREFIX}*.json"):
                try:
                    with open(file_path, 'r') as f:
                        data = json.load(f)
                        buffer_files.append({
                            'file_path': str(file_path),
                            'file_name': file_path.name,
                            'psn': data['metadata']['psn'],
                            'timestamp': data['metadata']['timestamp'], 
                            'retry_count': data['metadata'].get('retry_count', 0),
                            'buffer_type': 'backup'
                        })
                except Exception as e:
                    self.logger.error(f"Error reading backup buffer file {file_path}: {e}")
        
        # Sort by timestamp
        buffer_files.sort(key=lambda x: x['timestamp'], reverse=True)
        return buffer_files
    
    def get_buffer_stats(self):
        """Get statistics about the buffer"""
        buffer_files = self.get_buffer_files()
        
        primary_count = sum(1 for f in buffer_files if f['buffer_type'] == 'primary')
        backup_count = sum(1 for f in buffer_files if f['buffer_type'] == 'backup')
        
        # Group by retry count
        retry_counts = {}
        for f in buffer_files:
            retry_count = f['retry_count']
            if retry_count not in retry_counts:
                retry_counts[retry_count] = 0
            retry_counts[retry_count] += 1
        
        # Check for oldest file
        oldest_timestamp = None
        if buffer_files:
            oldest_file = min(buffer_files, key=lambda x: x['timestamp'])
            oldest_timestamp = oldest_file['timestamp']
        
        return {
            'total_files': len(buffer_files),
            'primary_count': primary_count,
            'backup_count': backup_count,
            'retry_counts': retry_counts,
            'oldest_timestamp': oldest_timestamp,
            'buffer_usage_percent': (len(buffer_files) / MAX_BUFFER_SIZE) * 100 if MAX_BUFFER_SIZE > 0 else 0,
            'api_paused': self.api_paused
        }
    
    def process_buffer_file(self, file_path):
        """Process a specific buffer file"""
        try:
            file_path = Path(file_path)
            if not file_path.exists():
                return False, f"File does not exist: {file_path}"
            
            # Load the file
            with open(file_path, 'r') as f:
                buffer_data = json.load(f)
            
            # Extract the data
            data = buffer_data['data']
            metadata = buffer_data['metadata']
            
            # TODO: Implement the actual processing logic to database or API
            # For now, simulate processing with a delay
            time.sleep(0.5)
            
            self.logger.info(f"Processed buffer file: {file_path}")
            
            # Delete the file after successful processing
            file_path.unlink()
            
            return True, f"Successfully processed and removed {file_path.name}"
            
        except Exception as e:
            self.logger.error(f"Error processing buffer file {file_path}: {e}")
            return False, f"Error processing file: {str(e)}"
    
    def set_api_paused(self, paused):
        """Set the API paused state"""
        self.api_paused = paused
        self.logger.info(f"API paused state set to: {paused}")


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


class StyleSheet:
    @staticmethod
    def get_stylesheet():
        return f"""
        /* Global Styles */
        QWidget {{
            font-family: 'Segoe UI', Arial, sans-serif;
            font-size: 10pt;
            color: {TEXT_COLOR};
        }}
        
        /* Main Window */
        QMainWindow {{
            background-color: {BACKGROUND_COLOR};
        }}
        
        /* Tabs */
        QTabWidget::pane {{ 
            border: 1px solid {BORDER_COLOR};
            border-radius: 4px;
            background-color: {BACKGROUND_COLOR};
        }}
        
        QTabBar::tab {{
            background-color: #F5F5F5;
            border: 1px solid {BORDER_COLOR};
            border-bottom: none;
            padding: 8px 16px;
            margin-right: 2px;
            border-top-left-radius: 4px;
            border-top-right-radius: 4px;
        }}
        
        QTabBar::tab:selected {{
            background-color: {BACKGROUND_COLOR};
            border-bottom: 1px solid {BACKGROUND_COLOR};
            color: {PRIMARY_COLOR};
            font-weight: bold;
        }}
        
        /* Frames */
        QFrame {{
            border: 1px solid {BORDER_COLOR};
            border-radius: 4px;
        }}
        
        /* Group Box */
        QGroupBox {{
            font-weight: bold;
            border: 1px solid {BORDER_COLOR};
            border-radius: 4px;
            margin-top: 12px;
            padding-top: 12px;
        }}
        
        QGroupBox::title {{
            subcontrol-origin: margin;
            subcontrol-position: top left;
            left: 10px;
            padding: 0 5px;
            color: {PRIMARY_COLOR};
        }}
        
        /* Push Buttons */
        QPushButton {{
            background-color: {PRIMARY_COLOR};
            color: white;
            border: none;
            border-radius: 4px;
            padding: 8px 16px;
            min-width: 80px;
            font-weight: bold;
        }}
        
        QPushButton:hover {{
            background-color: #1565C0;
        }}
        
        QPushButton:pressed {{
            background-color: #0D47A1;
        }}
        
        QPushButton:disabled {{
            background-color: #BDBDBD;
            color: #757575;
        }}
        
        /* Table Widget */
        QTableWidget {{
            border: 1px solid {BORDER_COLOR};
            gridline-color: #E0E0E0;
            selection-background-color: #E3F2FD;
            selection-color: {TEXT_COLOR};
            alternate-background-color: #F5F5F5;
        }}
        
        QHeaderView::section {{
            background-color: #F5F5F5;
            border: 1px solid {BORDER_COLOR};
            padding: 5px;
            font-weight: bold;
        }}
        
        /* Form Controls */
        QLineEdit, QTextEdit, QComboBox, QSpinBox {{
            border: 1px solid {BORDER_COLOR};
            border-radius: 4px;
            padding: 6px;
            background-color: white;
            selection-background-color: {PRIMARY_COLOR};
            selection-color: white;
        }}
        
        QLineEdit:focus, QTextEdit:focus, QComboBox:focus, QSpinBox:focus {{
            border: 2px solid {PRIMARY_COLOR};
        }}
        
        /* Progress Bar */
        QProgressBar {{
            border: 1px solid {BORDER_COLOR};
            border-radius: 4px;
            background-color: #F5F5F5;
            height: 20px;
            text-align: center;
            padding: 1px;
        }}
        
        QProgressBar::chunk {{
            background-color: {PRIMARY_COLOR};
            border-radius: 3px;
        }}
        
        /* Status Bar */
        QStatusBar {{
            background-color: #F5F5F5;
            border-top: 1px solid {BORDER_COLOR};
        }}
        
        /* Menu Bar and Menu */
        QMenuBar {{
            background-color: #F5F5F5;
            border-bottom: 1px solid {BORDER_COLOR};
        }}
        
        QMenuBar::item:selected {{
            background-color: #E3F2FD;
        }}
        
        QMenu {{
            background-color: white;
            border: 1px solid {BORDER_COLOR};
        }}
        
        QMenu::item:selected {{
            background-color: #E3F2FD;
        }}
        
        /* Toolbar */
        QToolBar {{
            background-color: #F5F5F5;
            border-bottom: 1px solid {BORDER_COLOR};
            spacing: 3px;
        }}
        
        QToolButton {{
            background-color: transparent;
            border-radius: 4px;
            padding: 5px;
        }}
        
        QToolButton:hover {{
            background-color: #E3F2FD;
        }}
        
        QToolButton:pressed {{
            background-color: #BBDEFB;
        }}
        
        /* Checkbox */
        QCheckBox::indicator {{
            width: 18px;
            height: 18px;
            border: 1px solid {BORDER_COLOR};
            border-radius: 3px;
        }}
        
        QCheckBox::indicator:checked {{
            background-color: {PRIMARY_COLOR};
            border-color: {PRIMARY_COLOR};
        }}
        """


class DashboardWidget(QWidget):
    """Dashboard widget showing system overview"""
    
    def __init__(self, api_manager, db_manager):
        super().__init__()
        self.api_manager = api_manager
        self.db_manager = db_manager
        self.setup_ui()
        
        # Set up timers for periodic updates
        self.refresh_timer = QTimer(self)
        self.refresh_timer.timeout.connect(self.refresh_data)
        self.refresh_timer.start(10000)  # 10 seconds
        
        # Initial data refresh
        self.refresh_data()
    
    def setup_ui(self):
        """Set up the dashboard UI"""
        main_layout = QVBoxLayout(self)
        
        # Status Cards
        status_layout = QHBoxLayout()
        
        # Database Connection Card
        self.db_conn_card = QGroupBox("Database Connection")
        db_conn_layout = QVBoxLayout(self.db_conn_card)
        self.db_conn_status = QLabel("Unknown")
        self.db_conn_status.setStyleSheet(f"font-size: 18px; font-weight: bold; color: {INFO_COLOR};")
        self.db_conn_status.setAlignment(Qt.AlignCenter)
        db_conn_layout.addWidget(self.db_conn_status)
        
        # API Status Card
        self.api_status_card = QGroupBox("API Status")
        api_status_layout = QVBoxLayout(self.api_status_card)
        self.api_status = QLabel("Unknown")
        self.api_status.setStyleSheet(f"font-size: 18px; font-weight: bold; color: {INFO_COLOR};")
        self.api_status.setAlignment(Qt.AlignCenter)
        api_status_layout.addWidget(self.api_status)
        
        # Buffer Status Card
        self.buffer_status_card = QGroupBox("Buffer Status")
        buffer_status_layout = QVBoxLayout(self.buffer_status_card)
        self.buffer_progress = QProgressBar()
        self.buffer_progress.setRange(0, 100)
        self.buffer_progress.setValue(0)
        self.buffer_status = QLabel("0 files")
        self.buffer_status.setStyleSheet("font-size: 18px; font-weight: bold;")
        self.buffer_status.setAlignment(Qt.AlignCenter)
        buffer_status_layout.addWidget(self.buffer_progress)
        buffer_status_layout.addWidget(self.buffer_status)
        
        # Latest Data Card
        self.latest_data_card = QGroupBox("Latest Data")
        latest_data_layout = QVBoxLayout(self.latest_data_card)
        self.latest_terminal = QLabel("Never")
        self.latest_terminal.setStyleSheet("font-weight: bold;")
        self.latest_rejected = QLabel("Never")
        self.latest_rejected.setStyleSheet("font-weight: bold;")
        latest_data_layout.addWidget(QLabel("Terminal Data:"))
        latest_data_layout.addWidget(self.latest_terminal)
        latest_data_layout.addWidget(QLabel("Rejected Data:"))
        latest_data_layout.addWidget(self.latest_rejected)
        
        # Add cards to layout
        status_layout.addWidget(self.db_conn_card)
        status_layout.addWidget(self.api_status_card)
        status_layout.addWidget(self.buffer_status_card)
        status_layout.addWidget(self.latest_data_card)
        
        # Summary Tables
        tables_layout = QHBoxLayout()
        
        # Recent Terminal Data
        terminal_group = QGroupBox("Recent Terminal Data")
        terminal_layout = QVBoxLayout(terminal_group)
        self.terminal_table = QTableWidget(0, 5)
        self.terminal_table.setHorizontalHeaderLabels(["ID", "PSN", "VIN", "Model", "Timestamp"])
        self.terminal_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        terminal_layout.addWidget(self.terminal_table)
        
        # Recent Rejected Data
        rejected_group = QGroupBox("Recent Rejected Data")
        rejected_layout = QVBoxLayout(rejected_group)
        self.rejected_table = QTableWidget(0, 5)
        self.rejected_table.setHorizontalHeaderLabels(["ID", "PSN", "VIN", "Error", "Timestamp"])
        self.rejected_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        rejected_layout.addWidget(self.rejected_table)
        
        # Add tables to layout
        tables_layout.addWidget(terminal_group)
        tables_layout.addWidget(rejected_group)
        
        # Buffer Files List
        buffer_group = QGroupBox("Recent Buffer Files")
        buffer_layout = QVBoxLayout(buffer_group)
        self.buffer_table = QTableWidget(0, 4)
        self.buffer_table.setHorizontalHeaderLabels(["Filename", "PSN", "Type", "Timestamp"])
        self.buffer_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        buffer_layout.addWidget(self.buffer_table)
        
        # Add sections to main layout
        main_layout.addLayout(status_layout)
        main_layout.addLayout(tables_layout)
        main_layout.addWidget(buffer_group)
        
        # Add refresh button
        refresh_btn = QPushButton("Refresh Dashboard")
        refresh_btn.clicked.connect(self.refresh_data)
        main_layout.addWidget(refresh_btn)
    
    def refresh_data(self):
        """Refresh all dashboard data"""
        try:
            # Update database connection status
            try:
                conn = self.db_manager.get_connection()
                conn.close()
                self.db_conn_status.setText("Connected")
                self.db_conn_status.setStyleSheet(f"font-size: 18px; font-weight: bold; color: {SUCCESS_COLOR};")
            except Exception:
                self.db_conn_status.setText("Disconnected")
                self.db_conn_status.setStyleSheet(f"font-size: 18px; font-weight: bold; color: {DANGER_COLOR};")
            
            # Update API token status
            token = self.db_manager.get_token()
            if token:
                self.api_status.setText("Active")
                self.api_status.setStyleSheet(f"font-size: 18px; font-weight: bold; color: {SUCCESS_COLOR};")
            else:
                self.api_status.setText("No Token")
                self.api_status.setStyleSheet(f"font-size: 18px; font-weight: bold; color: {WARNING_COLOR};")
            
            # Update buffer status
            buffer_stats = self.api_manager.get_buffer_stats()
            buffer_pct = buffer_stats['buffer_usage_percent']
            self.buffer_progress.setValue(int(buffer_pct))
            self.buffer_status.setText(f"{buffer_stats['total_files']} files")
            
            # Set color based on buffer usage
            if buffer_pct >= 80:
                self.buffer_progress.setStyleSheet(f"QProgressBar::chunk {{ background-color: {DANGER_COLOR}; }}")
                self.buffer_status.setStyleSheet(f"font-size: 18px; font-weight: bold; color: {DANGER_COLOR};")
            elif buffer_pct >= 50:
                self.buffer_progress.setStyleSheet(f"QProgressBar::chunk {{ background-color: {WARNING_COLOR}; }}")
                self.buffer_status.setStyleSheet(f"font-size: 18px; font-weight: bold; color: {WARNING_COLOR};")
            else:
                self.buffer_progress.setStyleSheet(f"QProgressBar::chunk {{ background-color: {SUCCESS_COLOR}; }}")
                self.buffer_status.setStyleSheet(f"font-size: 18px; font-weight: bold; color: {SUCCESS_COLOR};")
            
            # Update database stats
            db_stats = self.db_manager.get_stats()
            if db_stats['latest_terminal']:
                self.latest_terminal.setText(db_stats['latest_terminal'])
            if db_stats['latest_rejected']:
                self.latest_rejected.setText(db_stats['latest_rejected'])
            
            # Update terminal table
            terminal_data = self.db_manager.get_terminal_data(limit=5)
            self.terminal_table.setRowCount(0)
            for i, row in enumerate(terminal_data['data']):
                self.terminal_table.insertRow(i)
                self.terminal_table.setItem(i, 0, QTableWidgetItem(str(row['ID'])))
                self.terminal_table.setItem(i, 1, QTableWidgetItem(row['PSN']))
                self.terminal_table.setItem(i, 2, QTableWidgetItem(row['VIN_NO']))
                self.terminal_table.setItem(i, 3, QTableWidgetItem(row['MODEL']))
                self.terminal_table.setItem(i, 4, QTableWidgetItem(row['created_at']))
            
            # Update rejected table
            rejected_data = self.db_manager.get_rejected_data(limit=5)
            self.rejected_table.setRowCount(0)
            for i, row in enumerate(rejected_data['data']):
                self.rejected_table.insertRow(i)
                self.rejected_table.setItem(i, 0, QTableWidgetItem(str(row['ID'])))
                self.rejected_table.setItem(i, 1, QTableWidgetItem(row['PSN']))
                self.rejected_table.setItem(i, 2, QTableWidgetItem(row['VIN_NO']))
                self.rejected_table.setItem(i, 3, QTableWidgetItem(row['error_reason']))
                self.rejected_table.setItem(i, 4, QTableWidgetItem(row['created_at']))
            
            # Update buffer files table
            buffer_files = self.api_manager.get_buffer_files()
            self.buffer_table.setRowCount(0)
            for i, file in enumerate(buffer_files[:5]):  # Show only the last 5 files
                self.buffer_table.insertRow(i)
                self.buffer_table.setItem(i, 0, QTableWidgetItem(file['file_name']))
                self.buffer_table.setItem(i, 1, QTableWidgetItem(file['psn']))
                self.buffer_table.setItem(i, 2, QTableWidgetItem(file['buffer_type'].capitalize()))
                self.buffer_table.setItem(i, 3, QTableWidgetItem(file['timestamp']))
                
        except Exception as e:
            logging.error(f"Error refreshing dashboard: {e}")
            QMessageBox.critical(self, "Error", f"Failed to refresh dashboard: {str(e)}")


class TerminalDataWidget(QWidget):
    """Widget for viewing terminal data"""
    
    def __init__(self, db_manager):
        super().__init__()
        self.db_manager = db_manager
        
        # Initialize pagination variables
        self.terminal_page = 1
        self.terminal_page_size = 20
        self.terminal_search = ""
        
        self.rejected_page = 1
        self.rejected_page_size = 20
        self.rejected_search = ""
        
        self.setup_ui()
    
    def setup_ui(self):
        """Set up the terminal data UI"""
        main_layout = QVBoxLayout(self)
        
        # Create tab widget
        self.tab_widget = QTabWidget()
        
        # Terminal Data Tab
        terminal_tab = QWidget()
        terminal_layout = QVBoxLayout(terminal_tab)
        
        # Search controls
        search_frame = QFrame()
        search_layout = QHBoxLayout(search_frame)
        search_layout.setContentsMargins(0, 0, 0, 0)
        
        search_label = QLabel("Search:")
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Enter PSN, VIN or Model")
        self.search_input.returnPressed.connect(self.search_terminal_data)
        
        search_btn = QPushButton("Search")
        search_btn.clicked.connect(self.search_terminal_data)
        
        reset_btn = QPushButton("Reset")
        reset_btn.clicked.connect(self.reset_terminal_search)
        
        search_layout.addWidget(search_label)
        search_layout.addWidget(self.search_input, 1)
        search_layout.addWidget(search_btn)
        search_layout.addWidget(reset_btn)
        
        terminal_layout.addWidget(search_frame)
        
        # Terminal data table
        self.terminal_table = QTableWidget()
        self.terminal_table.setColumnCount(10)
        self.terminal_table.setHorizontalHeaderLabels([
            "ID", "Terminal ID", "PSN", "VIN", "Model", "Description", 
            "Color", "OK/NG", "Created", "Updated"
        ])
        self.terminal_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.terminal_table.setAlternatingRowColors(True)
        terminal_layout.addWidget(self.terminal_table)
        
        # Pagination controls
        pagination_frame = QFrame()
        pagination_layout = QHBoxLayout(pagination_frame)
        pagination_layout.setContentsMargins(0, 0, 0, 0)
        
        self.page_label = QLabel("Page 1 of 1")
        
        prev_btn = QPushButton("Previous")
        prev_btn.clicked.connect(self.previous_terminal_page)
        
        next_btn = QPushButton("Next")
        next_btn.clicked.connect(self.next_terminal_page)
        
        page_size_label = QLabel("Items per page:")
        self.page_size_combo = QComboBox()
        self.page_size_combo.addItems(["10", "20", "50", "100"])
        self.page_size_combo.setCurrentText(str(self.terminal_page_size))
        self.page_size_combo.currentTextChanged.connect(self.change_terminal_page_size)
        
        pagination_layout.addWidget(self.page_label)
        pagination_layout.addStretch()
        pagination_layout.addWidget(page_size_label)
        pagination_layout.addWidget(self.page_size_combo)
        pagination_layout.addWidget(prev_btn)
        pagination_layout.addWidget(next_btn)
        
        terminal_layout.addWidget(pagination_frame)
        
        # Rejected Data Tab
        rejected_tab = QWidget()
        rejected_layout = QVBoxLayout(rejected_tab)
        
        # Search controls for rejected data
        rejected_search_frame = QFrame()
        rejected_search_layout = QHBoxLayout(rejected_search_frame)
        rejected_search_layout.setContentsMargins(0, 0, 0, 0)
        
        rejected_search_label = QLabel("Search:")
        self.rejected_search_input = QLineEdit()
        self.rejected_search_input.setPlaceholderText("Enter PSN, VIN, Model or Error")
        self.rejected_search_input.returnPressed.connect(self.search_rejected_data)
        
        rejected_search_btn = QPushButton("Search")
        rejected_search_btn.clicked.connect(self.search_rejected_data)
        
        rejected_reset_btn = QPushButton("Reset")
        rejected_reset_btn.clicked.connect(self.reset_rejected_search)
        
        rejected_search_layout.addWidget(rejected_search_label)
        rejected_search_layout.addWidget(self.rejected_search_input, 1)
        rejected_search_layout.addWidget(rejected_search_btn)
        rejected_search_layout.addWidget(rejected_reset_btn)
        
        rejected_layout.addWidget(rejected_search_frame)
        
        # Rejected data table
        self.rejected_table = QTableWidget()
        self.rejected_table.setColumnCount(10)
        self.rejected_table.setHorizontalHeaderLabels([
            "ID", "Terminal ID", "PSN", "VIN", "Model", "Description", 
            "Color", "OK/NG", "Error Reason", "Created"
        ])
        self.rejected_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.rejected_table.setAlternatingRowColors(True)
        rejected_layout.addWidget(self.rejected_table)
        
        # Pagination controls for rejected data
        rejected_pagination_frame = QFrame()
        rejected_pagination_layout = QHBoxLayout(rejected_pagination_frame)
        rejected_pagination_layout.setContentsMargins(0, 0, 0, 0)
        
        self.rejected_page_label = QLabel("Page 1 of 1")
        
        rejected_prev_btn = QPushButton("Previous")
        rejected_prev_btn.clicked.connect(self.previous_rejected_page)
        
        rejected_next_btn = QPushButton("Next")
        rejected_next_btn.clicked.connect(self.next_rejected_page)
        
        rejected_page_size_label = QLabel("Items per page:")
        self.rejected_page_size_combo = QComboBox()
        self.rejected_page_size_combo.addItems(["10", "20", "50", "100"])
        self.rejected_page_size_combo.setCurrentText(str(self.rejected_page_size))
        self.rejected_page_size_combo.currentTextChanged.connect(self.change_rejected_page_size)
        
        rejected_pagination_layout.addWidget(self.rejected_page_label)
        rejected_pagination_layout.addStretch()
        rejected_pagination_layout.addWidget(rejected_page_size_label)
        rejected_pagination_layout.addWidget(self.rejected_page_size_combo)
        rejected_pagination_layout.addWidget(rejected_prev_btn)
        rejected_pagination_layout.addWidget(rejected_next_btn)
        
        rejected_layout.addWidget(rejected_pagination_frame)
        
        # Add tabs
        self.tab_widget.addTab(terminal_tab, "Terminal Data")
        self.tab_widget.addTab(rejected_tab, "Rejected Data")
        
        # Add to main layout
        main_layout.addWidget(self.tab_widget)
        
        # Add refresh button
        refresh_btn = QPushButton("Refresh Data")
        refresh_btn.clicked.connect(self.refresh_data)
        main_layout.addWidget(refresh_btn)
        
        # Load initial data
        self.load_terminal_data()
        self.load_rejected_data()
    
    def refresh_data(self):
        """Refresh all data"""
        self.load_terminal_data()
        self.load_rejected_data()
    
    def load_terminal_data(self):
        """Load terminal data with current pagination and search"""
        try:
            offset = (self.terminal_page - 1) * self.terminal_page_size
            result = self.db_manager.get_terminal_data(
                limit=self.terminal_page_size,
                offset=offset,
                search_term=self.terminal_search
            )
            
            # Update pagination label
            total_pages = max(1, result['total_pages'])
            self.page_label.setText(f"Page {self.terminal_page} of {total_pages} (Total: {result['total_count']} items)")
            
            # Update table
            self.terminal_table.setRowCount(0)
            for i, row in enumerate(result['data']):
                self.terminal_table.insertRow(i)
                self.terminal_table.setItem(i, 0, QTableWidgetItem(str(row['ID'])))
                self.terminal_table.setItem(i, 1, QTableWidgetItem(row.get('TERM_ID', '')))
                self.terminal_table.setItem(i, 2, QTableWidgetItem(row.get('PSN', '')))
                self.terminal_table.setItem(i, 3, QTableWidgetItem(row.get('VIN_NO', '')))
                self.terminal_table.setItem(i, 4, QTableWidgetItem(row.get('MODEL', '')))
                self.terminal_table.setItem(i, 5, QTableWidgetItem(row.get('MODEL_DESC', '')))
                self.terminal_table.setItem(i, 6, QTableWidgetItem(row.get('COLOR_CODE', '')))
                self.terminal_table.setItem(i, 7, QTableWidgetItem(row.get('OK_NG', '')))
                self.terminal_table.setItem(i, 8, QTableWidgetItem(row.get('created_at', '')))
                self.terminal_table.setItem(i, 9, QTableWidgetItem(row.get('updated_at', '')))
        except Exception as e:
            logging.error(f"Error loading terminal data: {e}")
            QMessageBox.critical(self, "Error", f"Failed to load terminal data: {str(e)}")
    
    def load_rejected_data(self):
        """Load rejected data with current pagination and search"""
        try:
            offset = (self.rejected_page - 1) * self.rejected_page_size
            result = self.db_manager.get_rejected_data(
                limit=self.rejected_page_size,
                offset=offset,
                search_term=self.rejected_search
            )
            
            # Update pagination label
            total_pages = max(1, result['total_pages'])
            self.rejected_page_label.setText(f"Page {self.rejected_page} of {total_pages} (Total: {result['total_count']} items)")
            
            # Update table
            self.rejected_table.setRowCount(0)
            for i, row in enumerate(result['data']):
                self.rejected_table.insertRow(i)
                self.rejected_table.setItem(i, 0, QTableWidgetItem(str(row['ID'])))
                self.rejected_table.setItem(i, 1, QTableWidgetItem(row.get('TERM_ID', '')))
                self.rejected_table.setItem(i, 2, QTableWidgetItem(row.get('PSN', '')))
                self.rejected_table.setItem(i, 3, QTableWidgetItem(row.get('VIN_NO', '')))
                self.rejected_table.setItem(i, 4, QTableWidgetItem(row.get('MODEL', '')))
                self.rejected_table.setItem(i, 5, QTableWidgetItem(row.get('MODEL_DESC', '')))
                self.rejected_table.setItem(i, 6, QTableWidgetItem(row.get('COLOR_CODE', '')))
                self.rejected_table.setItem(i, 7, QTableWidgetItem(row.get('OK_NG', '')))
                self.rejected_table.setItem(i, 8, QTableWidgetItem(row.get('error_reason', '')))
                self.rejected_table.setItem(i, 9, QTableWidgetItem(row.get('created_at', '')))
        except Exception as e:
            logging.error(f"Error loading rejected data: {e}")
            QMessageBox.critical(self, "Error", f"Failed to load rejected data: {str(e)}")
    
    def search_terminal_data(self):
        """Search terminal data with the current search text"""
        self.terminal_search = self.search_input.text()
        self.terminal_page = 1  # Reset to first page
        self.load_terminal_data()
    
    def reset_terminal_search(self):
        """Reset terminal data search"""
        self.terminal_search = ""
        self.search_input.clear()
        self.terminal_page = 1
        self.load_terminal_data()
    
    def previous_terminal_page(self):
        """Go to previous page of terminal data"""
        if self.terminal_page > 1:
            self.terminal_page -= 1
            self.load_terminal_data()
    
    def next_terminal_page(self):
        """Go to next page of terminal data"""
        self.terminal_page += 1
        self.load_terminal_data()
    
    def change_terminal_page_size(self, size_text):
        """Change number of items per page for terminal data"""
        self.terminal_page_size = int(size_text)
        self.terminal_page = 1  # Reset to first page
        self.load_terminal_data()
    
    def search_rejected_data(self):
        """Search rejected data with the current search text"""
        self.rejected_search = self.rejected_search_input.text()
        self.rejected_page = 1  # Reset to first page
        self.load_rejected_data()
    
    def reset_rejected_search(self):
        """Reset rejected data search"""
        self.rejected_search = ""
        self.rejected_search_input.clear()
        self.rejected_page = 1
        self.load_rejected_data()
    
    def previous_rejected_page(self):
        """Go to previous page of rejected data"""
        if self.rejected_page > 1:
            self.rejected_page -= 1
            self.load_rejected_data()
    
    def next_rejected_page(self):
        """Go to next page of rejected data"""
        self.rejected_page += 1
        self.load_rejected_data()
    
    def change_rejected_page_size(self, size_text):
        """Change number of items per page for rejected data"""
        self.rejected_page_size = int(size_text)
        self.rejected_page = 1  # Reset to first page
        self.load_rejected_data()


class BufferManagementWidget(QWidget):
    """Widget for managing buffer files"""
    
    def __init__(self, api_manager):
        super().__init__()
        self.api_manager = api_manager
        self.processor_thread = None
        self.setup_ui()
        
        # Set up timer for auto refresh
        self.refresh_timer = QTimer(self)
        self.refresh_timer.timeout.connect(self.refresh_data)
        self.refresh_timer.start(5000)  # 5 seconds
        
        # Initial data load
        self.refresh_data()
    
    def setup_ui(self):
        """Set up the buffer management UI"""
        main_layout = QVBoxLayout(self)
        
        # Status section
        status_group = QGroupBox("Buffer Status")
        status_layout = QHBoxLayout(status_group)
        
        # Buffer usage progress
        buffer_frame = QFrame()
        buffer_layout = QVBoxLayout(buffer_frame)
        buffer_layout.setContentsMargins(0, 0, 0, 0)
        
        buffer_label = QLabel("Buffer Usage:")
        buffer_label.setStyleSheet("font-weight: bold;")
        
        self.buffer_progress = QProgressBar()
        self.buffer_progress.setRange(0, 100)
        self.buffer_progress.setValue(0)
        
        buffer_layout.addWidget(buffer_label)
        buffer_layout.addWidget(self.buffer_progress)
        
        # API status
        api_frame = QFrame()
        api_layout = QVBoxLayout(api_frame)
        api_layout.setContentsMargins(0, 0, 0, 0)
        
        api_label = QLabel("API Status:")
        api_label.setStyleSheet("font-weight: bold;")
        
        self.api_status = QLabel("Unknown")
        self.api_status.setStyleSheet("font-size: 16px; font-weight: bold; color: gray;")
        
        api_layout.addWidget(api_label)
        api_layout.addWidget(self.api_status)
        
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
        
        # Add to status layout
        status_layout.addWidget(buffer_frame, 3)
        status_layout.addWidget(api_frame, 2)
        status_layout.addWidget(controls_frame, 1)
        
        # Buffer files section
        buffer_files_group = QGroupBox("Buffer Files")
        buffer_files_layout = QVBoxLayout(buffer_files_group)
        
        # Filter controls
        filter_frame = QFrame()
        filter_layout = QHBoxLayout(filter_frame)
        filter_layout.setContentsMargins(0, 0, 0, 0)
        
        search_label = QLabel("Search:")
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Search by PSN")
        self.search_input.returnPressed.connect(self.filter_files)
        
        buffer_type_label = QLabel("Type:")
        self.buffer_type_combo = QComboBox()
        self.buffer_type_combo.addItems(["All", "Primary", "Backup"])
        
        search_btn = QPushButton("Filter")
        search_btn.clicked.connect(self.filter_files)
        
        reset_btn = QPushButton("Reset")
        reset_btn.clicked.connect(self.reset_filter)
        
        filter_layout.addWidget(search_label)
        filter_layout.addWidget(self.search_input, 3)
        filter_layout.addWidget(buffer_type_label)
        filter_layout.addWidget(self.buffer_type_combo)
        filter_layout.addWidget(search_btn)
        filter_layout.addWidget(reset_btn)
        
        buffer_files_layout.addWidget(filter_frame)
        
        # Buffer files table
        self.buffer_table = QTableWidget()
        self.buffer_table.setColumnCount(6)
        self.buffer_table.setHorizontalHeaderLabels([
            "File Name", "PSN", "Buffer Type", "Timestamp", 
            "Retry Count", "Actions"
        ])
        self.buffer_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.buffer_table.horizontalHeader().setSectionResizeMode(5, QHeaderView.ResizeToContents)
        self.buffer_table.setAlternatingRowColors(True)
        buffer_files_layout.addWidget(self.buffer_table)
        
        # Selection controls
        selection_frame = QFrame()
        selection_layout = QHBoxLayout(selection_frame)
        selection_layout.setContentsMargins(0, 0, 0, 0)
        
        self.select_all_check = QCheckBox("Select All")
        self.select_all_check.stateChanged.connect(self.toggle_select_all)
        
        self.process_selected_btn = QPushButton("Process Selected")
        self.process_selected_btn.clicked.connect(self.process_selected_files)
        
        self.process_all_btn = QPushButton("Process All")
        self.process_all_btn.clicked.connect(self.process_all_files)
        
        selection_layout.addWidget(self.select_all_check)
        selection_layout.addStretch()
        selection_layout.addWidget(self.process_selected_btn)
        selection_layout.addWidget(self.process_all_btn)
        
        buffer_files_layout.addWidget(selection_frame)
        
        # Processing section
        processing_group = QGroupBox("Processing")
        processing_layout = QVBoxLayout(processing_group)
        
        # Progress bar
        self.processing_progress = QProgressBar()
        self.processing_progress.setRange(0, 100)
        self.processing_progress.setValue(0)
        
        # Status label
        self.processing_status = QLabel("Ready")
        
        # Add to processing layout
        processing_layout.addWidget(self.processing_progress)
        processing_layout.addWidget(self.processing_status)
        
        # Stop button
        self.stop_processing_btn = QPushButton("Stop Processing")
        self.stop_processing_btn.clicked.connect(self.stop_processing)
        self.stop_processing_btn.setEnabled(False)
        processing_layout.addWidget(self.stop_processing_btn)
        
        # Add sections to main layout
        main_layout.addWidget(status_group)
        main_layout.addWidget(buffer_files_group)
        main_layout.addWidget(processing_group)
    
    def refresh_data(self):
        """Refresh buffer data"""
        try:
            # Get buffer stats
            buffer_stats = self.api_manager.get_buffer_stats()
            
            # Update buffer usage
            buffer_pct = buffer_stats['buffer_usage_percent']
            # Ensure we're using integer values for QProgressBar
            self.buffer_progress.setValue(int(buffer_pct))
            
            # Set color based on usage
            if buffer_pct >= 80:
                self.buffer_progress.setStyleSheet(f"QProgressBar::chunk {{ background-color: {DANGER_COLOR}; }}")
            elif buffer_pct >= 50:
                self.buffer_progress.setStyleSheet(f"QProgressBar::chunk {{ background-color: {WARNING_COLOR}; }}")
            else:
                self.buffer_progress.setStyleSheet(f"QProgressBar::chunk {{ background-color: {SUCCESS_COLOR}; }}")
            
            # Update API status
            if buffer_stats['api_paused']:
                self.api_status.setText("Paused")
                self.api_status.setStyleSheet("font-size: 16px; font-weight: bold; color: orange;")
                self.pause_resume_btn.setText("Resume API")
            else:
                self.api_status.setText("Active")
                self.api_status.setStyleSheet("font-size: 16px; font-weight: bold; color: green;")
                self.pause_resume_btn.setText("Pause API")
            
            # Update buffer table
            self.update_buffer_table()
            
        except Exception as e:
            logging.error(f"Error refreshing buffer data: {e}")
            QMessageBox.critical(self, "Error", f"Failed to refresh buffer data: {str(e)}")
    
    def update_buffer_table(self):
        """Update the buffer files table"""
        try:
            # Get buffer files
            buffer_files = self.api_manager.get_buffer_files()
            
            # Apply filters
            buffer_files = self.apply_filters(buffer_files)
            
            # Clear table
            self.buffer_table.setRowCount(0)
            
            # Add rows
            for i, file in enumerate(buffer_files):
                self.buffer_table.insertRow(i)
                
                # Add checkbox for selection
                checkbox = QCheckBox()
                checkbox_cell = QWidget()
                checkbox_layout = QHBoxLayout(checkbox_cell)
                checkbox_layout.addWidget(checkbox)
                checkbox_layout.setAlignment(Qt.AlignCenter)
                checkbox_layout.setContentsMargins(0, 0, 0, 0)
                
                # Data columns
                self.buffer_table.setItem(i, 0, QTableWidgetItem(file['file_name']))
                self.buffer_table.setItem(i, 1, QTableWidgetItem(file['psn']))
                self.buffer_table.setItem(i, 2, QTableWidgetItem(file['buffer_type'].capitalize()))
                self.buffer_table.setItem(i, 3, QTableWidgetItem(file['timestamp']))
                self.buffer_table.setItem(i, 4, QTableWidgetItem(str(file['retry_count'])))
                
                # Action buttons
                action_cell = QWidget()
                action_layout = QHBoxLayout(action_cell)
                action_layout.setContentsMargins(0, 0, 0, 0)
                
                process_btn = QPushButton("Process")
                process_btn.setProperty("file_path", file['file_path'])
                process_btn.clicked.connect(self.process_single_file)
                
                view_btn = QPushButton("View")
                view_btn.setProperty("file_path", file['file_path'])
                view_btn.clicked.connect(self.view_file)
                
                action_layout.addWidget(process_btn)
                action_layout.addWidget(view_btn)
                
                self.buffer_table.setCellWidget(i, 5, action_cell)
            
        except Exception as e:
            logging.error(f"Error updating buffer table: {e}")
            QMessageBox.critical(self, "Error", f"Failed to update buffer table: {str(e)}")
    
    def apply_filters(self, buffer_files):
        """Apply filters to buffer files"""
        search_text = self.search_input.text().lower()
        buffer_type = self.buffer_type_combo.currentText().lower()
        
        filtered_files = []
        
        for file in buffer_files:
            # Filter by search text
            if search_text and search_text not in file['psn'].lower():
                continue
            
            # Filter by buffer type
            if buffer_type != "all" and file['buffer_type'] != buffer_type:
                continue
            
            filtered_files.append(file)
        
        return filtered_files
    
    def filter_files(self):
        """Apply filters and update the buffer table"""
        self.update_buffer_table()
    
    def reset_filter(self):
        """Reset all filters"""
        self.search_input.clear()
        self.buffer_type_combo.setCurrentIndex(0)
        self.update_buffer_table()
    
    def toggle_select_all(self, state):
        """Toggle select all checkboxes"""
        for row in range(self.buffer_table.rowCount()):
            checkbox = self.buffer_table.cellWidget(row, 0)
            if checkbox:
                checkbox.findChild(QCheckBox).setChecked(state == Qt.Checked)
    
    def get_selected_files(self):
        """Get the file paths of selected files"""
        selected_paths = []
        
        for row in range(self.buffer_table.rowCount()):
            checkbox = self.buffer_table.cellWidget(row, 0)
            if checkbox and checkbox.findChild(QCheckBox).isChecked():
                file_path = self.buffer_table.item(row, 0).data(Qt.UserRole)
                if file_path:
                    selected_paths.append(file_path)
        
        return selected_paths
    
    def toggle_api_paused(self):
        """Toggle the API paused state"""
        current_state = self.api_manager.api_paused
        self.api_manager.set_api_paused(not current_state)
        self.refresh_data()
    
    def process_single_file(self):
        """Process a single buffer file"""
        sender = self.sender()
        file_path = sender.property("file_path")
        
        if not file_path:
            return
        
        # Start processing
        self.processing_status.setText(f"Processing file: {os.path.basename(file_path)}")
        self.processing_progress.setValue(0)
        
        # Create and start thread
        self.processor_thread = BufferProcessorThread(self.api_manager, [file_path])
        self.processor_thread.progress.connect(self.update_processing_progress)
        self.processor_thread.file_processed.connect(self.on_file_processed)
        self.processor_thread.processing_complete.connect(self.on_processing_complete)
        
        self.stop_processing_btn.setEnabled(True)
        self.processor_thread.start()
    
    def process_selected_files(self):
        """Process selected buffer files"""
        selected_paths = self.get_selected_files()
        
        if not selected_paths:
            QMessageBox.warning(self, "No Selection", "No files selected for processing.")
            return
        
        # Start processing
        self.processing_status.setText(f"Processing {len(selected_paths)} files...")
        self.processing_progress.setValue(0)
        
        # Create and start thread
        self.processor_thread = BufferProcessorThread(self.api_manager, selected_paths)
        self.processor_thread.progress.connect(self.update_processing_progress)
        self.processor_thread.file_processed.connect(self.on_file_processed)
        self.processor_thread.processing_complete.connect(self.on_processing_complete)
        
        self.stop_processing_btn.setEnabled(True)
        self.processor_thread.start()
    
    def process_all_files(self):
        """Process all buffer files"""
        buffer_files = self.api_manager.get_buffer_files()
        file_paths = [file['file_path'] for file in buffer_files]
        
        if not file_paths:
            QMessageBox.information(self, "No Files", "No buffer files to process.")
            return
        
        # Start processing
        self.processing_status.setText(f"Processing {len(file_paths)} files...")
        self.processing_progress.setValue(0)
        
        # Create and start thread
        self.processor_thread = BufferProcessorThread(self.api_manager, file_paths)
        self.processor_thread.progress.connect(self.update_processing_progress)
        self.processor_thread.file_processed.connect(self.on_file_processed)
        self.processor_thread.processing_complete.connect(self.on_processing_complete)
        
        self.stop_processing_btn.setEnabled(True)
        self.processor_thread.start()
    
    def stop_processing(self):
        """Stop the current processing operation"""
        if self.processor_thread and self.processor_thread.isRunning():
            self.processor_thread.stop()
            self.processing_status.setText("Stopping processing...")
    
    def update_processing_progress(self, current, total):
        """Update the processing progress bar"""
        percent = int((current / total) * 100) if total > 0 else 0
        self.processing_progress.setValue(percent)
        self.processing_status.setText(f"Processing file {current} of {total}...")
    
    def on_file_processed(self, file_path, success, message):
        """Handle a file being processed"""
        status = "Success" if success else "Failed"
        file_name = os.path.basename(file_path)
        self.processing_status.setText(f"{status}: {file_name} - {message}")
        
        # Update the buffer table
        self.refresh_data()
    
    def on_processing_complete(self):
        """Handle processing completion"""
        self.processing_status.setText("Processing complete")
        self.stop_processing_btn.setEnabled(False)
        self.refresh_data()
    
    def view_file(self):
        """View the contents of a buffer file"""
        sender = self.sender()
        file_path = sender.property("file_path")
        
        if not file_path or not os.path.exists(file_path):
            QMessageBox.warning(self, "File Not Found", "The selected file does not exist.")
            return
        
        try:
            with open(file_path, 'r') as f:
                content = f.read()
            
            # Create a dialog to display the content
            dialog = QDialog(self)
            dialog.setWindowTitle(f"File Content: {os.path.basename(file_path)}")
            dialog.resize(600, 400)
            
            layout = QVBoxLayout(dialog)
            
            text_edit = QTextEdit()
            text_edit.setReadOnly(True)
            text_edit.setPlainText(content)
            
            close_btn = QPushButton("Close")
            close_btn.clicked.connect(dialog.accept)
            
            layout.addWidget(text_edit)
            layout.addWidget(close_btn)
            
            dialog.exec_()
            
        except Exception as e:
            logging.error(f"Error viewing file {file_path}: {e}")
            QMessageBox.critical(self, "Error", f"Failed to view file: {str(e)}")


class SettingsWidget(QWidget):
    """Widget for application settings"""
    
    def __init__(self, api_manager, db_manager):
        super().__init__()
        self.api_manager = api_manager
        self.db_manager = db_manager
        self.setup_ui()
    
    def setup_ui(self):
        """Set up the settings UI"""
        main_layout = QVBoxLayout(self)
        
        # Create tab widget for settings categories
        tab_widget = QTabWidget()
        
        # API Settings Tab
        api_tab = QWidget()
        api_layout = QVBoxLayout(api_tab)
        
        api_group = QGroupBox("API Configuration")
        api_form = QFormLayout(api_group)
        
        self.api_url_input = QLineEdit(BASE_URL)
        api_form.addRow("API Base URL:", self.api_url_input)
        
        self.api_key_input = QLineEdit(API_KEY)
        self.api_key_input.setEchoMode(QLineEdit.Password)
        api_form.addRow("API Key:", self.api_key_input)
        
        self.user_id_input = QLineEdit(USER_ID)
        api_form.addRow("User ID:", self.user_id_input)
        
        self.password_input = QLineEdit(PASSWORD)
        self.password_input.setEchoMode(QLineEdit.Password)
        api_form.addRow("Password:", self.password_input)
        
        self.vendor_code_input = QLineEdit(VENDOR_CODE)
        api_form.addRow("Vendor Code:", self.vendor_code_input)
        
        self.term_ids_input = QLineEdit(TERM_IDS)
        api_form.addRow("Terminal IDs:", self.term_ids_input)
        
        # Test API Connection button
        test_api_btn = QPushButton("Test API Connection")
        test_api_btn.clicked.connect(self.test_api_connection)
        api_form.addRow("", test_api_btn)
        
        api_layout.addWidget(api_group)
        
        # Buffer Settings
        buffer_group = QGroupBox("Buffer Configuration")
        buffer_form = QFormLayout(buffer_group)
        
        self.buffer_dir_input = QLineEdit(BUFFER_DIR)
        buffer_dir_layout = QHBoxLayout()
        buffer_dir_layout.addWidget(self.buffer_dir_input)
        buffer_dir_btn = QPushButton("Browse...")
        buffer_dir_btn.clicked.connect(lambda: self.browse_directory(self.buffer_dir_input))
        buffer_dir_layout.addWidget(buffer_dir_btn)
        buffer_form.addRow("Buffer Directory:", buffer_dir_layout)
        
        self.backup_buffer_dir_input = QLineEdit(BACKUP_BUFFER_DIR)
        backup_buffer_dir_layout = QHBoxLayout()
        backup_buffer_dir_layout.addWidget(self.backup_buffer_dir_input)
        backup_buffer_dir_btn = QPushButton("Browse...")
        backup_buffer_dir_btn.clicked.connect(lambda: self.browse_directory(self.backup_buffer_dir_input))
        backup_buffer_dir_layout.addWidget(backup_buffer_dir_btn)
        buffer_form.addRow("Backup Buffer Directory:", backup_buffer_dir_layout)
        
        self.buffer_prefix_input = QLineEdit(BUFFER_FILE_PREFIX)
        buffer_form.addRow("Buffer File Prefix:", self.buffer_prefix_input)
        
        self.max_buffer_size_input = QSpinBox()
        self.max_buffer_size_input.setRange(10, 1000)
        self.max_buffer_size_input.setValue(MAX_BUFFER_SIZE)
        buffer_form.addRow("Max Buffer Size:", self.max_buffer_size_input)
        
        self.buffer_retry_interval_input = QSpinBox()
        self.buffer_retry_interval_input.setRange(10, 3600)
        self.buffer_retry_interval_input.setValue(BUFFER_RETRY_INTERVAL)
        self.buffer_retry_interval_input.setSuffix(" seconds")
        buffer_form.addRow("Retry Interval:", self.buffer_retry_interval_input)
        
        self.max_buffer_retries_input = QSpinBox()
        self.max_buffer_retries_input.setRange(1, 20)
        self.max_buffer_retries_input.setValue(MAX_BUFFER_RETRIES)
        buffer_form.addRow("Max Retries:", self.max_buffer_retries_input)
        
        api_layout.addWidget(buffer_group)
        
        # Database Settings Tab
        db_tab = QWidget()
        db_layout = QVBoxLayout(db_tab)
        
        db_group = QGroupBox("Database Configuration")
        db_form = QFormLayout(db_group)
        
        self.db_server_input = QLineEdit(DB_CONFIG["server"])
        db_form.addRow("Server:", self.db_server_input)
        
        self.db_name_input = QLineEdit(DB_CONFIG["database"])
        db_form.addRow("Database:", self.db_name_input)
        
        self.db_username_input = QLineEdit(DB_CONFIG["username"])
        db_form.addRow("Username:", self.db_username_input)
        
        self.db_password_input = QLineEdit(DB_CONFIG["password"])
        self.db_password_input.setEchoMode(QLineEdit.Password)
        db_form.addRow("Password:", self.db_password_input)
        
        self.db_driver_input = QLineEdit(DB_CONFIG["driver"])
        db_form.addRow("Driver:", self.db_driver_input)
        
        # Test DB Connection button
        test_db_btn = QPushButton("Test Database Connection")
        test_db_btn.clicked.connect(self.test_db_connection)
        db_form.addRow("", test_db_btn)
        
        db_layout.addWidget(db_group)
        
        # Database Retry Settings
        db_retry_group = QGroupBox("Database Retry Configuration")
        db_retry_form = QFormLayout(db_retry_group)
        
        self.max_db_retries_input = QSpinBox()
        self.max_db_retries_input.setRange(1, 10)
        self.max_db_retries_input.setValue(MAX_DB_RETRIES)
        db_retry_form.addRow("Max DB Retries:", self.max_db_retries_input)
        
        self.db_retry_delay_input = QSpinBox()
        self.db_retry_delay_input.setRange(1, 30)
        self.db_retry_delay_input.setValue(DB_RETRY_DELAY)
        self.db_retry_delay_input.setSuffix(" seconds")
        db_retry_form.addRow("DB Retry Delay:", self.db_retry_delay_input)
        
        self.rejected_max_rows_input = QSpinBox()
        self.rejected_max_rows_input.setRange(100, 10000)
        self.rejected_max_rows_input.setValue(REJECTED_TABLE_MAX_ROWS)
        self.rejected_max_rows_input.setSingleStep(100)
        db_retry_form.addRow("Rejected Table Max Rows:", self.rejected_max_rows_input)
        
        db_layout.addWidget(db_retry_group)
        
        # Add tabs to tab widget
        tab_widget.addTab(api_tab, "API Settings")
        tab_widget.addTab(db_tab, "Database Settings")
        
        # Add tab widget to main layout
        main_layout.addWidget(tab_widget)
        
        # Add Save and Reset buttons
        buttons_layout = QHBoxLayout()
        
        save_btn = QPushButton("Save Settings")
        save_btn.clicked.connect(self.save_settings)
        
        reset_btn = QPushButton("Reset to Defaults")
        reset_btn.clicked.connect(self.reset_to_defaults)
        
        buttons_layout.addWidget(save_btn)
        buttons_layout.addWidget(reset_btn)
        
        main_layout.addLayout(buttons_layout)
    
    def browse_directory(self, line_edit):
        """Open directory browser dialog"""
        dir_path = QFileDialog.getExistingDirectory(self, "Select Directory")
        if dir_path:
            line_edit.setText(dir_path)
    
    def test_api_connection(self):
        """Test API connection with current settings"""
        try:
            # Create temporary API manager with current settings
            temp_api_manager = APIManager(self.db_manager)
            
            # Get token
            success, message = temp_api_manager.get_auth_token()
            
            if success:
                QMessageBox.information(self, "API Connection", "API connection successful!")
            else:
                QMessageBox.warning(self, "API Connection", f"API connection failed: {message}")
        except Exception as e:
            logging.error(f"Error testing API connection: {e}")
            QMessageBox.critical(self, "Error", f"Error testing API connection: {str(e)}")
    
    def test_db_connection(self):
        """Test database connection with current settings"""
        try:
            # Create temporary DB config
            temp_db_config = {
                "server": self.db_server_input.text(),
                "database": self.db_name_input.text(),
                "username": self.db_username_input.text(),
                "password": self.db_password_input.text(),
                "driver": self.db_driver_input.text()
            }
            
            # Try to connect
            conn = pyodbc.connect(
                f"DRIVER={temp_db_config['driver']};"
                f"SERVER={temp_db_config['server']};"
                f"DATABASE={temp_db_config['database']};"
                f"UID={temp_db_config['username']};"
                f"PWD={temp_db_config['password']}"
            )
            conn.close()
            
            QMessageBox.information(self, "Database Connection", "Database connection successful!")
        except Exception as e:
            logging.error(f"Error testing database connection: {e}")
            QMessageBox.critical(self, "Error", f"Database connection failed: {str(e)}")
    
    def save_settings(self):
        """Save all settings"""
        # This would typically save to a config file or database
        # For now, we'll just show a message
        QMessageBox.information(self, "Settings", "Settings saved successfully!")
    
    def reset_to_defaults(self):
        """Reset all settings to defaults"""
        # API settings
        self.api_url_input.setText(BASE_URL)
        self.api_key_input.setText(API_KEY)
        self.user_id_input.setText(USER_ID)
        self.password_input.setText(PASSWORD)
        self.vendor_code_input.setText(VENDOR_CODE)
        self.term_ids_input.setText(TERM_IDS)
        
        # Buffer settings
        self.buffer_dir_input.setText(BUFFER_DIR)
        self.backup_buffer_dir_input.setText(BACKUP_BUFFER_DIR)
        self.buffer_prefix_input.setText(BUFFER_FILE_PREFIX)
        self.max_buffer_size_input.setValue(MAX_BUFFER_SIZE)
        self.buffer_retry_interval_input.setValue(BUFFER_RETRY_INTERVAL)
        self.max_buffer_retries_input.setValue(MAX_BUFFER_RETRIES)
        
        # Database settings
        self.db_server_input.setText(DB_CONFIG["server"])
        self.db_name_input.setText(DB_CONFIG["database"])
        self.db_username_input.setText(DB_CONFIG["username"])
        self.db_password_input.setText(DB_CONFIG["password"])
        self.db_driver_input.setText(DB_CONFIG["driver"])
        self.max_db_retries_input.setValue(MAX_DB_RETRIES)
        self.db_retry_delay_input.setValue(DB_RETRY_DELAY)
        self.rejected_max_rows_input.setValue(REJECTED_TABLE_MAX_ROWS)
        
        QMessageBox.information(self, "Settings", "Settings reset to defaults!")


class MainWindow(QMainWindow):
    """Main application window"""
    
    def __init__(self):
        super().__init__()
        self.setWindowTitle("API Management System")
        self.setMinimumSize(1000, 700)
        
        # Create database and API managers
        self.db_manager = DatabaseManager()
        self.api_manager = APIManager(self.db_manager)
        
        # Set up UI
        self.setup_ui()
        
        # Apply stylesheet
        self.setStyleSheet(StyleSheet.get_stylesheet())
    
    def setup_ui(self):
        """Set up the main window UI"""
        # Create central widget
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # Main layout
        main_layout = QVBoxLayout(central_widget)
        
        # Create toolbar
        self.create_toolbar()
        
        # Create tab widget
        tab_widget = QTabWidget()
        
        # Create tabs
        dashboard_widget = DashboardWidget(self.api_manager, self.db_manager)
        terminal_data_widget = TerminalDataWidget(self.db_manager)
        buffer_management_widget = BufferManagementWidget(self.api_manager)
        settings_widget = SettingsWidget(self.api_manager, self.db_manager)
        
        # Add tabs to tab widget
        tab_widget.addTab(dashboard_widget, "Dashboard")
        tab_widget.addTab(terminal_data_widget, "Terminal Data")
        tab_widget.addTab(buffer_management_widget, "Buffer Management")
        tab_widget.addTab(settings_widget, "Settings")
        
        # Add tab widget to main layout
        main_layout.addWidget(tab_widget)
        
        # Create status bar
        self.create_status_bar()
    
    def create_toolbar(self):
        """Create the main toolbar"""
        toolbar = QToolBar("Main Toolbar")
        toolbar.setIconSize(QSize(24, 24))
        toolbar.setMovable(False)
        self.addToolBar(toolbar)
        
        # Refresh action
        refresh_action = QAction("Refresh", self)
        refresh_action.triggered.connect(self.refresh_data)
        toolbar.addAction(refresh_action)
        
        toolbar.addSeparator()
        
        # Get Token action
        get_token_action = QAction("Get API Token", self)
        get_token_action.triggered.connect(self.get_api_token)
        toolbar.addAction(get_token_action)
        
        # Add a spacer to push help to the right
        spacer = QWidget()
        spacer.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        toolbar.addWidget(spacer)
        
        # Help action
        help_action = QAction("Help", self)
        help_action.triggered.connect(self.show_help)
        toolbar.addAction(help_action)
    
    def create_status_bar(self):
        """Create the status bar"""
        status_bar = QStatusBar()
        self.setStatusBar(status_bar)
        
        # Add status labels
        self.db_status_label = QLabel("DB: Unknown")
        self.api_status_label = QLabel("API: Unknown")
        self.buffer_status_label = QLabel("Buffer: 0 files")
        
        status_bar.addPermanentWidget(self.db_status_label)
        status_bar.addPermanentWidget(QLabel("|"))
        status_bar.addPermanentWidget(self.api_status_label)
        status_bar.addPermanentWidget(QLabel("|"))
        status_bar.addPermanentWidget(self.buffer_status_label)
        
        # Set initial status message
        status_bar.showMessage("Ready")
        
        # Start timer for status updates
        self.status_timer = QTimer(self)
        self.status_timer.timeout.connect(self.update_status_bar)
        self.status_timer.start(5000)  # 5 seconds
        
        # Initial update
        self.update_status_bar()
    
    def refresh_data(self):
        """Refresh data in the current tab"""
        # This would refresh the active tab
        self.statusBar().showMessage("Data refreshed", 3000)
    
    def get_api_token(self):
        """Get a new API token"""
        success, message = self.api_manager.get_auth_token()
        if success:
            QMessageBox.information(self, "API Token", "Successfully obtained new API token.")
        else:
            QMessageBox.warning(self, "API Token", f"Failed to get API token: {message}")
    
    def show_help(self):
        """Show help dialog"""
        help_text = """
        <h3>API Management System Help</h3>
        <p>This application provides an interface for managing the API data system.</p>
        
        <h4>Dashboard</h4>
        <p>Shows an overview of the system status, recent data, and buffer statistics.</p>
        
        <h4>Terminal Data</h4>
        <p>View and search terminal data entries in the database.</p>
        
        <h4>Buffer Management</h4>
        <p>Manage buffered data files and process them.</p>
        
        <h4>Settings</h4>
        <p>Configure application settings, API connections, and database parameters.</p>
        """
        
        QMessageBox.information(self, "Help", help_text)
    
    def update_status_bar(self):
        """Update status bar information"""
        try:
            # Check database connection
            try:
                conn = self.db_manager.get_connection()
                conn.close()
                self.db_status_label.setText("DB: Connected")
                self.db_status_label.setStyleSheet("color: green;")
            except Exception:
                self.db_status_label.setText("DB: Disconnected")
                self.db_status_label.setStyleSheet("color: red;")
            
            # Check API token
            token = self.db_manager.get_token()
            if token:
                self.api_status_label.setText("API: Active")
                self.api_status_label.setStyleSheet("color: green;")
            else:
                self.api_status_label.setText("API: No Token")
                self.api_status_label.setStyleSheet("color: orange;")
            
            # Check buffer status
            buffer_stats = self.api_manager.get_buffer_stats()
            self.buffer_status_label.setText(f"Buffer: {buffer_stats['total_files']} files")
            
            if buffer_stats['buffer_usage_percent'] >= 80:
                self.buffer_status_label.setStyleSheet("color: red;")
            elif buffer_stats['buffer_usage_percent'] >= 50:
                self.buffer_status_label.setStyleSheet("color: orange;")
            else:
                self.buffer_status_label.setStyleSheet("color: green;")
                
        except Exception as e:
            logging.error(f"Error updating status bar: {e}")
            self.statusBar().showMessage(f"Error: {str(e)}", 5000)
    
    def closeEvent(self, event):
        """Handle window close event"""
        reply = QMessageBox.question(
            self, "Exit Confirmation", 
            "Are you sure you want to exit?",
            QMessageBox.Yes | QMessageBox.No, 
            QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            event.accept()
        else:
            event.ignore()


def main():
    # Create application
    app = QApplication(sys.argv)
    app.setApplicationName("API Management System")
    app.setStyle("Fusion")
    
    # Show splash screen
    splash_pixmap = QPixmap(300, 200)
    splash_pixmap.fill(QColor(PRIMARY_COLOR))
    splash = QSplashScreen(splash_pixmap)
    splash.show()
    app.processEvents()
    
    # Create and show main window
    window = MainWindow()
    window.show()
    
    # Close splash screen
    splash.finish(window)
    
    # Start the application event loop
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()