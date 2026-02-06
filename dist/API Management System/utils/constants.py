"""
Constants for the API Management System application.
"""
import os
from pathlib import Path
from appdirs import user_data_dir, user_log_dir

# Application information
APP_NAME = "API Management System"
VERSION = "1.0.0"
ORGANIZATION = "Bellsonica"
DESCRIPTION = "A desktop application for managing API data integration."
AUTHOR = "Bellsonica IT Team"

# Directories
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG_DIR = user_log_dir(APP_NAME, ORGANIZATION)
CONFIG_DIR = os.path.join(user_data_dir(APP_NAME, ORGANIZATION), "config")
DATA_DIR = os.path.join(user_data_dir(APP_NAME, ORGANIZATION), "data")

# Ensure directories exist
Path(LOG_DIR).mkdir(parents=True, exist_ok=True)
Path(CONFIG_DIR).mkdir(parents=True, exist_ok=True)
Path(DATA_DIR).mkdir(parents=True, exist_ok=True)

# Settings file
SETTINGS_FILE = os.path.join(CONFIG_DIR, "settings.ini")

# Default refresh intervals (in seconds)
DEFAULT_TABLE_REFRESH = 30
DEFAULT_DASHBOARD_REFRESH = 10
DEFAULT_BUFFER_REFRESH = 5
DEFAULT_CONNECTION_CHECK = 30

# Status messages
STATUS_CONNECTED = "Connected"
STATUS_DISCONNECTED = "Disconnected"
STATUS_UNKNOWN = "Unknown"
STATUS_ERROR = "Error"
STATUS_READY = "Ready"
STATUS_PROCESSING = "Processing"
STATUS_COMPLETE = "Complete"

# UI related
MAX_TABLE_ROWS = 10000  # Maximum number of rows to load in tables
MAX_LOG_LINES = 500     # Maximum number of log lines to display

# File extensions
LOG_FILE_EXT = ".log"
CONFIG_FILE_EXT = ".ini"
DATA_FILE_EXT = ".json"
BACKUP_FILE_EXT = ".json"

# Date formats
DATE_FORMAT = "%Y-%m-%d"
TIME_FORMAT = "%H:%M:%S"
DATETIME_FORMAT = f"{DATE_FORMAT} {TIME_FORMAT}"
FILENAME_DATETIME_FORMAT = "%Y%m%d_%H%M%S"

# Error messages
ERROR_DB_CONNECTION = "Failed to connect to database. Please check your connection settings."
ERROR_API_CONNECTION = "Failed to connect to API. Please check your API settings and network connection."
ERROR_FILE_ACCESS = "Failed to access file. Please check file permissions."
ERROR_CONFIG_LOAD = "Failed to load configuration. Using default settings."
ERROR_BUFFER_FULL = "Buffer is full. Please process pending files."
