import os
import sys
import shutil
from subprocess import call, run
from PIL import Image, ImageDraw
from pathlib import Path

# Configuration
APP_NAME = "API Management System"
APP_VERSION = "1.0.0"
APP_PUBLISHER = "Bellsonica IT Team"
MAIN_SCRIPT = "main.py"
ICON_PATH = "assets/icon.ico"

def clean_build_directories():
    """Clean build and dist directories"""
    print("Cleaning build and dist directories...")
    for directory in ["build", "dist"]:
        if os.path.exists(directory):
            shutil.rmtree(directory)
            print(f"- Removed {directory} directory")

def create_assets_directory():
    """Create assets directory if it doesn't exist"""
    print("Creating assets directory...")
    if not os.path.exists("assets"):
        os.makedirs("assets")
        print("- Created assets directory")
    else:
        print("- Assets directory already exists")

def generate_icon():
    """Generate application icon if it doesn't exist"""
    print("Generating application icon...")
    if not os.path.exists(ICON_PATH):
        print("- Creating default icon...")
        # Create assets directory if it doesn't exist yet
        assets_dir = os.path.dirname(ICON_PATH)
        if not os.path.exists(assets_dir):
            os.makedirs(assets_dir)
        
        # Create a 256x256 transparent image
        icon_size = 256
        image = Image.new("RGBA", (icon_size, icon_size), (0, 0, 0, 0))
        draw = ImageDraw.Draw(image)
        
        # Define colors
        primary_color = (25, 118, 210)  # Blue
        secondary_color = (56, 142, 60)  # Green
        
        # Draw icon
        draw.rectangle([(0, 0), (icon_size-1, icon_size-1)], outline=primary_color, width=2)
        draw.ellipse([(icon_size//4, icon_size//4), (3*icon_size//4, 3*icon_size//4)], outline=secondary_color, width=2)
        
        # Save icon
        image.save(ICON_PATH)
        print(f"- Created default icon at {ICON_PATH}")
    else:
        print("- Icon already exists")

def build_executable():
    """Build executable using PyInstaller"""
    print("Building executable...")
    
    # Clean previous build
    print("Cleaning previous build...")
    for directory in ["build", "dist"]:
        if os.path.exists(directory):
            shutil.rmtree(directory)
            print(f"- Removed {directory} directory")
    
    # Create necessary directories
    os.makedirs("dist", exist_ok=True)
    os.makedirs("dist/API Management System", exist_ok=True)
    os.makedirs("dist/API Management System/_internal", exist_ok=True)
    
    # Copy necessary files
    print("Copying necessary files...")
    for directory in ["ui", "database", "utils", "config", "logs"]:
        if os.path.exists(directory):
            shutil.copytree(directory, os.path.join("dist/API Management System", directory))
            print(f"- Copied {directory} directory")
    
    # Copy Python dependencies
    print("Copying Python dependencies...")
    site_packages = os.path.join(sys.prefix, "Lib", "site-packages")
    
    # Copy PyQt5
    if os.path.exists(os.path.join(site_packages, "PyQt5")):
        shutil.copytree(os.path.join(site_packages, "PyQt5"), os.path.join("dist/API Management System/_internal", "PyQt5"))
        print("- Copied PyQt5")
    
    # Copy psycopg2-binary
    if os.path.exists(os.path.join(site_packages, "psycopg2_binary")):
        shutil.copytree(os.path.join(site_packages, "psycopg2_binary"), os.path.join("dist/API Management System/_internal", "psycopg2_binary"))
        print("- Copied psycopg2-binary")
    
    # Copy appdirs
    if os.path.exists(os.path.join(site_packages, "appdirs.py")):
        shutil.copy(os.path.join(site_packages, "appdirs.py"), os.path.join("dist/API Management System/_internal", "appdirs.py"))
        print("- Copied appdirs")
    
    # Build command with all necessary hidden imports
    build_cmd = [
        "pyinstaller",
        "--name=API Management System",
        "--windowed",
        "--icon=assets/icon.ico",
        "--hidden-import=appdirs",
        "--hidden-import=PyQt5",
        "--hidden-import=PyQt5.QtCore",
        "--hidden-import=PyQt5.QtGui",
        "--hidden-import=PyQt5.QtWidgets",
        "--hidden-import=psycopg2-binary",
        "--hidden-import=psycopg2-binary._psycopg",
        "--hidden-import=psycopg2-binary.extensions",
        "--hidden-import=psycopg2-binary.extras",
        "--hidden-import=psycopg2-binary.sql",
        "--hidden-import=psycopg2-binary.tz",
        "--hidden-import=psycopg2-binary._json",
        "--hidden-import=psycopg2-binary._range",
        "--hidden-import=psycopg2-binary._ipaddress",
        "--hidden-import=psycopg2-binary._lru_cache",
        "--hidden-import=psycopg2-binary._compat",
        "--distpath=dist/API Management System",
        "main.py"
    ]
    
    # Add data directories that exist
    for directory in ["ui", "utils", "config", "logs"]:
        if os.path.exists(directory):
            build_cmd.insert(-1, f"--add-data={directory};{directory}/")
    
    # Add database_manager.py as a data file
    if os.path.exists("database_manager.py"):
        build_cmd.insert(-1, "--add-data=database_manager.py;.")
    
    # Add api_manager.py as a data file  
    if os.path.exists("api_manager.py"):
        build_cmd.insert(-1, "--add-data=api_manager.py;.")
    
    # Add email_notification_service.py as a data file
    if os.path.exists("email_notification_service.py"):
        build_cmd.insert(-1, "--add-data=email_notification_service.py;.")
    
    # Run build
    print("Running PyInstaller...")
    try:
        result = run([sys.executable, "-m", "PyInstaller"] + build_cmd[1:], capture_output=True, text=True)
        if result.returncode == 0:
            print("Build completed successfully.")
        else:
            print(f"Build failed with error: {result.stderr}")
            print(f"Output: {result.stdout}")
    except Exception as e:
        print(f"Error running PyInstaller: {e}")

def create_inno_setup_script():
    """Create Inno Setup script for installer"""
    print("Creating Inno Setup script...")
    
    # Create installer directory if it doesn't exist
    if not os.path.exists("installer"):
        os.makedirs("installer")
    
    # Write setup script
    with open("installer/setup_script.iss", "w") as f:
        f.write("""; Script generated for Bellsonica API Monitor
; SEE THE DOCUMENTATION FOR DETAILS ON CREATING INNO SETUP SCRIPT FILES!

#define MyAppName "{APP_NAME}"
#define MyAppVersion "{APP_VERSION}"
#define MyAppPublisher "{APP_PUBLISHER}"
#define MyAppExeName "{APP_NAME}.exe"

[Setup]
; NOTE: The value of AppId uniquely identifies this application. Do not use the same AppId value in installers for other applications.
AppId=APIManagementSystem
AppName={{#MyAppName}}
AppVersion={{#MyAppVersion}}
AppPublisher={{#MyAppPublisher}}
DefaultDirName={{autopf}}\\{{#MyAppName}}
OutputDir=installer
OutputBaseFilename=API_Management_System_Setup
SetupIconFile=assets\\icon.ico
Compression=lzma
SolidCompression=yes
WizardStyle=modern

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Files]
Source: "dist\\{APP_NAME}\\{{#MyAppExeName}}"; DestDir: "{{app}}"; Flags: ignoreversion
Source: "dist\\{APP_NAME}\\*"; DestDir: "{{app}}"; Flags: ignoreversion recursesubdirs createallsubdirs
; NOTE: Don't use "Flags: ignoreversion" on any shared system files

[Icons]
Name: "{{autoprograms}}\\{{#MyAppName}}"; Filename: "{{app}}\\{{#MyAppExeName}}"
Name: "{{autodesktop}}\\{{#MyAppName}}"; Filename: "{{app}}\\{{#MyAppExeName}}"; Tasks: desktopicon

[Run]
Filename: "{{app}}\\{{#MyAppExeName}}"; Description: "{{cm:LaunchProgram,{{#StringChange(MyAppName, '&', '&&')}}}}"; Flags: nowait postinstall skipifsilent
""".format(
            APP_NAME=APP_NAME,
            APP_VERSION=APP_VERSION,
            APP_PUBLISHER=APP_PUBLISHER
        ))
    print("Setup script created.")

def create_installer_readme():
    """Create a readme file for the installer"""
    print("Creating installer README...")
    
    # Create installer directory if it doesn't exist
    if not os.path.exists("installer"):
        os.makedirs("installer")
    
    # Write README
    with open("installer/README.txt", "w") as f:
        f.write("""# {APP_NAME} Installation Guide

This document provides instructions for installing and using the API Management System application.

## Prerequisites

Before installing, ensure your system meets the following requirements:

1. Windows 7 or newer operating system
2. Microsoft ODBC Driver 17 for SQL Server (or compatible driver)
3. Internet connection for API access
4. 50MB of free disk space
5. 4GB RAM recommended

## Installation Instructions

1. Run the API_Management_System_Setup.exe installer
2. Follow the on-screen instructions
3. Choose the installation directory (default is Program Files)
4. Complete the installation process

The installer will create:
- Application files in the selected installation directory
- A shortcut in the Start Menu
- A desktop shortcut (optional)

## First Time Setup

1. Launch the application from the Start Menu or desktop shortcut
2. Go to the Settings tab
3. Configure your database connection settings:
   - Server name
   - Database name
   - Username and password
   - ODBC driver
4. Configure your API settings:
   - Base URL
   - API key
   - User credentials
5. Test the connections using the test buttons
6. Save your settings

## Usage

The application provides multiple tabs including:

1. **Dashboard** - Overview of system status and statistics
2. **Terminal Data** - View and search terminal data records
3. **Used Data** - Manage used data records with CRUD operations
4. **Buffer Management** - Manage buffered data files
5. **Settings** - Configure application settings

## Troubleshooting

If you encounter any issues:

1. Check your database connection settings
2. Verify your API credentials
3. Ensure your ODBC driver is correctly installed
4. Check network connectivity
5. Review log files in the logs directory

## Support

For additional support, please contact the Bellsonica IT Team.
""".format(
            APP_NAME=APP_NAME
        ))
    print("README created.")

def create_setup_bat():
    """Create a batch file for running the Inno Setup compiler"""
    print("Creating Inno Setup batch file...")
    
    # Create installer directory if it doesn't exist
    if not os.path.exists("installer"):
        os.makedirs("installer")
    
    # Write batch file
    with open("build_installer.bat", "w") as f:
        f.write("""@echo off
echo Creating installer with Inno Setup...

REM Check if Inno Setup is installed
if exist "C:\\Program Files (x86)\\Inno Setup 6\\ISCC.exe" (
    "C:\\Program Files (x86)\\Inno Setup 6\\ISCC.exe" "installer\\setup_script.iss"
    echo Installer created successfully in the installer directory.
) else if exist "C:\\Program Files\\Inno Setup 6\\ISCC.exe" (
    "C:\\Program Files\\Inno Setup 6\\ISCC.exe" "installer\\setup_script.iss"
    echo Installer created successfully in the installer directory.
) else (
    echo ERROR: Inno Setup not found. Please install Inno Setup 6 from https://jrsoftware.org/isdl.php
    echo Then run this script again to create the installer.
    pause
    exit /b 1
)

echo.
echo Installer has been created: installer\\API_Management_System_Setup.exe
echo This file can be distributed to clients for easy installation.
echo.

pause
""")
    print("Setup batch file created.")

def print_next_steps():
    """Print next steps for the user"""
    print("\n" + "=" * 80)
    print("Build script completed.")
    print("=" * 80)
    print("\nNext steps:")
    print("1. Run PyInstaller to build the executable:")
    print("   python build.py")
    print("2. Run the installer build batch file:")
    print("   build_installer.bat")
    print("3. The installer will be created in the installer directory:")
    print("   installer/API_Management_System_Setup.exe")

def main():
    """Main build process"""
    print("=" * 80)
    print(f"Building {APP_NAME} {APP_VERSION}")
    print("=" * 80)
    
    # Prepare build
    clean_build_directories()
    create_assets_directory()
    generate_icon()
    
    # Build executable
    build_executable()
    
    # Create installer files
    create_inno_setup_script()
    create_installer_readme()
    create_setup_bat()
    print_next_steps()

if __name__ == "__main__":
    main()