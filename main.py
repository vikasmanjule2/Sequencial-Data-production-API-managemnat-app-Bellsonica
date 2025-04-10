import sys
import os
from pathlib import Path
import logging
from datetime import datetime
from PyQt5.QtWidgets import QApplication
from PyQt5.QtGui import QIcon
from PyQt5.QtCore import Qt

from ui.main_window import MainWindow
from utils.constants import APP_NAME, LOG_DIR, VERSION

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
    
    # Create and show main window
    main_window = MainWindow(logger)
    main_window.show()
    
    # Execute application
    sys.exit(app.exec_())
