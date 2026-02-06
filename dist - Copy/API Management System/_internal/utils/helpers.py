"""
Helper functions for the API Management System application.
"""
import os
import sys
import json
import pickle
import logging
import traceback
import platform
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any, Optional, Tuple, Union

from PyQt5.QtWidgets import QMessageBox, QApplication
from PyQt5.QtGui import QIcon, QPixmap, QFont, QFontDatabase
from PyQt5.QtCore import QSettings, QStandardPaths, QSize

from utils.constants import (
    APP_NAME, VERSION, ORGANIZATION, 
    DATE_FORMAT, TIME_FORMAT, DATETIME_FORMAT
)

def get_application_path() -> str:
    """Get the path of the application (works in development and when packaged)"""
    if getattr(sys, 'frozen', False):
        # If the application is run as a bundle (PyInstaller)
        application_path = os.path.dirname(sys.executable)
    else:
        # If run from a Python script
        application_path = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    
    return application_path

def get_app_data_path() -> str:
    """Get the application data path based on platform"""
    app_data = QStandardPaths.writableLocation(QStandardPaths.AppDataLocation)
    return os.path.join(app_data, ORGANIZATION, APP_NAME)

def ensure_dir_exists(path: str) -> bool:
    """Ensure a directory exists, create it if it doesn't"""
    try:
        Path(path).mkdir(parents=True, exist_ok=True)
        return True
    except Exception as e:
        logging.error(f"Error creating directory {path}: {e}")
        return False

def load_json_file(file_path: str) -> Union[Dict, List, None]:
    """Load data from a JSON file"""
    try:
        with open(file_path, 'r') as f:
            return json.load(f)
    except Exception as e:
        logging.error(f"Error loading JSON file {file_path}: {e}")
        return None

def save_json_file(file_path: str, data: Union[Dict, List]) -> bool:
    """Save data to a JSON file"""
    try:
        with open(file_path, 'w') as f:
            json.dump(data, f, indent=2)
        return True
    except Exception as e:
        logging.error(f"Error saving JSON file {file_path}: {e}")
        return False

def load_pickle_file(file_path: str) -> Any:
    """Load data from a pickle file"""
    try:
        with open(file_path, 'rb') as f:
            return pickle.load(f)
    except Exception as e:
        logging.error(f"Error loading pickle file {file_path}: {e}")
        return None

def save_pickle_file(file_path: str, data: Any) -> bool:
    """Save data to a pickle file"""
    try:
        with open(file_path, 'wb') as f:
            pickle.dump(data, f)
        return True
    except Exception as e:
        logging.error(f"Error saving pickle file {file_path}: {e}")
        return False

def get_system_info() -> Dict[str, str]:
    """Get system information"""
    system_info = {
        "platform": platform.system(),
        "platform_release": platform.release(),
        "platform_version": platform.version(),
        "architecture": platform.machine(),
        "processor": platform.processor(),
        "python_version": platform.python_version(),
        "hostname": platform.node(),
        "date_time": datetime.now().strftime(DATETIME_FORMAT),
        "app_version": VERSION,
        "app_name": APP_NAME
    }
    return system_info

def format_datetime(dt: datetime) -> str:
    """Format a datetime object to a readable string"""
    if not dt:
        return ""
    return dt.strftime(DATETIME_FORMAT)

def format_date(dt: datetime) -> str:
    """Format a datetime object to a date string"""
    if not dt:
        return ""
    return dt.strftime(DATE_FORMAT)

def format_time(dt: datetime) -> str:
    """Format a datetime object to a time string"""
    if not dt:
        return ""
    return dt.strftime(TIME_FORMAT)

def format_filename(prefix: str = "", suffix: str = "") -> str:
    """Generate a filename with timestamp"""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"{prefix}{timestamp}{suffix}" if prefix or suffix else timestamp
    return filename

def format_file_size(size_bytes: int) -> str:
    """Format file size in human-readable format"""
    if size_bytes < 1024:
        return f"{size_bytes} B"
    elif size_bytes < 1024 * 1024:
        return f"{size_bytes / 1024:.2f} KB"
    elif size_bytes < 1024 * 1024 * 1024:
        return f"{size_bytes / (1024 * 1024):.2f} MB"
    else:
        return f"{size_bytes / (1024 * 1024 * 1024):.2f} GB"

def format_elapsed_time(seconds: int) -> str:
    """Format elapsed time in human-readable format"""
    if seconds < 60:
        return f"{seconds} seconds"
    elif seconds < 3600:
        minutes = seconds // 60
        seconds %= 60
        return f"{minutes} min {seconds} sec"
    else:
        hours = seconds // 3600
        seconds %= 3600
        minutes = seconds // 60
        seconds %= 60
        return f"{hours} hr {minutes} min {seconds} sec"

def show_error_dialog(parent, title: str, message: str) -> None:
    """Show an error dialog"""
    QMessageBox.critical(parent, title, message)

def show_info_dialog(parent, title: str, message: str) -> None:
    """Show an information dialog"""
    QMessageBox.information(parent, title, message)

def show_warning_dialog(parent, title: str, message: str) -> None:
    """Show a warning dialog"""
    QMessageBox.warning(parent, title, message)

def show_question_dialog(parent, title: str, message: str) -> bool:
    """Show a question dialog and return True if the user clicked Yes"""
    return QMessageBox.question(
        parent, title, message,
        QMessageBox.Yes | QMessageBox.No, QMessageBox.No
    ) == QMessageBox.Yes

def setup_logging(log_dir: str, log_level: int = logging.INFO) -> logging.Logger:
    """Set up logging with file and console handlers"""
    ensure_dir_exists(log_dir)
    
    # Create a log file name with date
    log_file = os.path.join(log_dir, f"{datetime.now().strftime('%Y%m%d')}.log")
    
    # Create a logger
    logger = logging.getLogger(APP_NAME)
    logger.setLevel(log_level)
    
    # Check if handlers already exist
    if not logger.handlers:
        # Create handlers
        file_handler = logging.FileHandler(log_file)
        console_handler = logging.StreamHandler()
        
        # Create formatters and add them to the handlers
        formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
        file_handler.setFormatter(formatter)
        console_handler.setFormatter(formatter)
        
        # Add handlers to the logger
        logger.addHandler(file_handler)
        logger.addHandler(console_handler)
    
    return logger

def get_temp_directory() -> str:
    """Get a temporary directory for the application"""
    import tempfile
    temp_dir = os.path.join(tempfile.gettempdir(), ORGANIZATION, APP_NAME)
    ensure_dir_exists(temp_dir)
    return temp_dir

def clean_temp_files(temp_dir: Optional[str] = None, max_age_days: int = 7) -> None:
    """Clean temporary files older than max_age_days"""
    if not temp_dir:
        temp_dir = get_temp_directory()
    
    if not os.path.exists(temp_dir):
        return
    
    current_time = datetime.now()
    files = Path(temp_dir).glob("*")
    
    for file_path in files:
        if file_path.is_file():
            file_modified_time = datetime.fromtimestamp(file_path.stat().st_mtime)
            if (current_time - file_modified_time).days > max_age_days:
                try:
                    file_path.unlink()
                except Exception as e:
                    logging.error(f"Error deleting temporary file {file_path}: {e}")

def get_settings() -> QSettings:
    """Get application settings"""
    return QSettings(ORGANIZATION, APP_NAME)

def get_setting_value(key: str, default_value: Any = None) -> Any:
    """Get a value from settings"""
    settings = get_settings()
    return settings.value(key, default_value)

def set_setting_value(key: str, value: Any) -> None:
    """Set a value in settings"""
    settings = get_settings()
    settings.setValue(key, value)

def reset_settings() -> None:
    """Reset all settings to default"""
    settings = get_settings()
    settings.clear()

def export_settings(file_path: str) -> bool:
    """Export settings to a file"""
    settings = get_settings()
    all_keys = settings.allKeys()
    
    settings_dict = {}
    for key in all_keys:
        settings_dict[key] = settings.value(key)
    
    return save_json_file(file_path, settings_dict)

def import_settings(file_path: str) -> bool:
    """Import settings from a file"""
    settings_dict = load_json_file(file_path)
    if not settings_dict:
        return False
    
    settings = get_settings()
    for key, value in settings_dict.items():
        settings.setValue(key, value)
    
    return True

def get_exception_info() -> str:
    """Get formatted exception information"""
    exc_type, exc_value, exc_tb = sys.exc_info()
    exc_info = traceback.format_exception(exc_type, exc_value, exc_tb)
    return ''.join(exc_info)
