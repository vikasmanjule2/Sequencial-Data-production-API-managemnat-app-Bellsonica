import sys
import os
from pathlib import Path
import logging
from datetime import datetime
import ctypes
from ctypes import wintypes
from PyQt5.QtWidgets import QApplication, QMessageBox
from PyQt5.QtGui import QIcon
from PyQt5.QtCore import Qt

from ui.main_window import MainWindow
from utils.constants import APP_NAME, LOG_DIR, VERSION


_instance_mutex = None


def init_single_instance() -> bool:
    """Ensure only one instance of the application runs on Windows.

    Returns True if this is the first instance, False if another is already running.
    """
    global _instance_mutex

    mutex_name = f"Global\\{APP_NAME}_single_instance_lock"

    CreateMutex = ctypes.windll.kernel32.CreateMutexW
    GetLastError = ctypes.windll.kernel32.GetLastError

    CreateMutex.argtypes = [wintypes.LPVOID, wintypes.BOOL, wintypes.LPCWSTR]
    CreateMutex.restype = wintypes.HANDLE

    handle = CreateMutex(None, False, mutex_name)
    if not handle:
        # If we cannot create the mutex, allow the app to run to avoid blocking use
        return True

    ERROR_ALREADY_EXISTS = 183
    last_error = GetLastError()

    _instance_mutex = handle

    # If mutex already existed, another instance is running
    return last_error != ERROR_ALREADY_EXISTS

# Set up logging
def setup_logging():
    log_dir = Path(LOG_DIR)
    log_dir.mkdir(parents=True, exist_ok=True)
    
    log_file = log_dir / f"{datetime.now().strftime('%Y%m%d')}.log"
    
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(log_file),
            logging.StreamHandler()
        ]
    )
    
    # Log unhandled exceptions
    def exception_hook(exc_type, exc_value, exc_traceback):
        logging.error("Uncaught exception", exc_info=(exc_type, exc_value, exc_traceback))
        sys.__excepthook__(exc_type, exc_value, exc_traceback)
    
    sys.excepthook = exception_hook
    
    return logging.getLogger(APP_NAME)

if __name__ == "__main__":
    # Enable High DPI scaling
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps, True)
    
    # Create application
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setApplicationVersion(VERSION)

    # Set application style
    app.setStyle("Fusion")

    # Set up logging
    logger = setup_logging()
    logger.info(f"Starting {APP_NAME} v{VERSION}")

    # Enforce single instance
    if not init_single_instance():
        QMessageBox.information(
            None,
            APP_NAME,
            f"{APP_NAME} is already running. Please close the existing instance before starting a new one.",
        )
        sys.exit(0)

    # Create and show main window
    main_window = MainWindow(logger)
    main_window.show()

    # Execute application and forcefully exit the process when the event loop ends
    # This guarantees that any background threads do not keep the Python process alive,
    # so the single-instance mutex is always released.
    exit_code = app.exec_()
    os._exit(exit_code)
