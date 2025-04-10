#!/usr/bin/env python3
"""
Bellsonica API Manager - Main application script
A modern PyQt5 desktop application for monitoring and managing the API data system
"""

import sys
import os
import threading
import time
from PyQt5.QtWidgets import QApplication, QMainWindow, QSplashScreen, QMessageBox
from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QPixmap, QFont, QIcon

# Import modules from the project
import api_core
from ui.main_window import MainWindow

# Set up application metadata
APP_NAME = "Bellsonica API Manager"
APP_VERSION = "1.0.0"
ORGANIZATION_NAME = "Bellsonica"

def check_requirements():
    """Check if all required dependencies are installed"""
    try:
        import pyodbc
        import requests
        import matplotlib
        return True
    except ImportError as e:
        print(f"Missing dependency: {e}")
        return False

def initialize_system():
    """Initialize the system components"""
    # Ensure buffer directories exist
    api_core.ensure_directory(api_core.BUFFER_DIR)
    api_core.ensure_directory(api_core.BACKUP_BUFFER_DIR)
    
    # Check and update database tables
    return api_core.check_and_update_tables()

def create_splash_screen():
    """Create and configure the splash screen"""
    # Create a basic splash screen with text since we're not using images
    splash_pixmap = QPixmap(400, 250)
    splash_pixmap.fill(Qt.white)
    
    splash = QSplashScreen(splash_pixmap, Qt.WindowStaysOnTopHint)
    
    # Add text to the splash screen
    splash.showMessage(f"{APP_NAME} v{APP_VERSION}\nInitializing...", 
                      Qt.AlignCenter | Qt.AlignBottom, Qt.black)
    
    # Configure font
    font = splash.font()
    font.setPointSize(12)
    font.setBold(True)
    splash.setFont(font)
    
    return splash

def show_startup_error(title, message):
    """Show error message box for startup errors"""
    app = QApplication.instance()
    if not app:
        app = QApplication(sys.argv)
        
    error_box = QMessageBox()
    error_box.setIcon(QMessageBox.Critical)
    error_box.setWindowTitle(title)
    error_box.setText(message)
    error_box.setStandardButtons(QMessageBox.Ok)
    error_box.exec_()
    sys.exit(1)

def main():
    """Main application entry point"""
    # Check requirements
    if not check_requirements():
        show_startup_error("Missing Dependencies", 
                          "Some required dependencies are missing.\n"
                          "Please ensure all required packages are installed.")
        return
    
    # Create application
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setApplicationVersion(APP_VERSION)
    app.setOrganizationName(ORGANIZATION_NAME)
    
    # Apply stylesheet
    try:
        with open("ui/styles.qss", "r") as f:
            app.setStyleSheet(f.read())
    except Exception as e:
        print(f"Error loading stylesheet: {e}")
    
    # Show splash screen
    splash = create_splash_screen()
    splash.show()
    app.processEvents()
    
    # Initialize system in a background thread to avoid freezing the splash screen
    init_success = [False]
    init_error = [None]
    
    def init_thread():
        try:
            init_success[0] = initialize_system()
        except Exception as e:
            init_error[0] = str(e)
            init_success[0] = False
    
    # Start initialization thread
    splash.showMessage("Initializing system...", Qt.AlignCenter | Qt.AlignBottom, Qt.black)
    app.processEvents()
    
    init_thread = threading.Thread(target=init_thread)
    init_thread.start()
    init_thread.join(timeout=10)  # Wait for initialization with timeout
    
    if not init_success[0]:
        splash.close()
        error_msg = init_error[0] if init_error[0] else "Unknown error during system initialization"
        show_startup_error("Initialization Error", 
                          f"Failed to initialize the system:\n{error_msg}")
        return
    
    # Create and show main window
    splash.showMessage("Loading main window...", Qt.AlignCenter | Qt.AlignBottom, Qt.black)
    app.processEvents()
    
    # Register status callback
    main_window = MainWindow(app_version=APP_VERSION)
    api_core.register_status_callback(main_window.handle_status_update)
    
    # Show main window and close splash
    main_window.show()
    splash.finish(main_window)
    
    # Run the application event loop
    sys.exit(app.exec_())

if __name__ == "__main__":
    main()
