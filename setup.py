"""
Setup script for the API Management System application.
This script creates an executable using PyInstaller and packages it with NSIS installer.
"""
import os
import sys
import shutil
import subprocess
from datetime import datetime

# Application information
APP_NAME = "API Management System"
VERSION = "1.0.0"
AUTHOR = "Bellsonica IT Team"
DESCRIPTION = "A desktop application for managing API data integration."

# Directories
DIST_DIR = "dist"
BUILD_DIR = "build"
INSTALLER_DIR = "installer"
ASSETS_DIR = "assets"

# Ensure directories exist
os.makedirs(DIST_DIR, exist_ok=True)
os.makedirs(BUILD_DIR, exist_ok=True)
os.makedirs(INSTALLER_DIR, exist_ok=True)
os.makedirs(ASSETS_DIR, exist_ok=True)

def create_icon():
    """Create an icon file if it doesn't exist"""
    icon_path = os.path.join(ASSETS_DIR, "icon.ico")
    if not os.path.exists(icon_path):
        try:
            from PIL import Image, ImageDraw
            
            # Create a blue square icon
            img = Image.new('RGBA', (256, 256), color=(25, 118, 210, 255))
            draw = ImageDraw.Draw(img)
            
            # Add some simple design
            draw.rectangle([(40, 40), (216, 216)], outline=(255, 255, 255, 255), width=8)
            draw.rectangle([(80, 80), (176, 176)], fill=(255, 255, 255, 255))
            
            img.save(icon_path)
            print(f"Created icon at {icon_path}")
        except ImportError:
            print("PIL not available. Using default icon.")

def clean_directories():
    """Clean build and dist directories"""
    print("Cleaning build and dist directories...")
    
    if os.path.exists(BUILD_DIR):
        shutil.rmtree(BUILD_DIR)
    os.makedirs(BUILD_DIR, exist_ok=True)
    
    if os.path.exists(DIST_DIR):
        shutil.rmtree(DIST_DIR)
    os.makedirs(DIST_DIR, exist_ok=True)

def create_readme():
    """Create a README file"""
    print("Creating README file...")
    
    readme_content = f"""
# {APP_NAME} v{VERSION}

{DESCRIPTION}

## Installation

1. Run the installer executable to install the application.
2. The application will be installed in the default location (Program Files).
3. Shortcuts will be created on the desktop and in the start menu.

## Requirements

- Windows 7 or newer
- Microsoft ODBC Driver for SQL Server (17.x recommended)
- Internet connection for API access

## Usage

1. Launch the application from the desktop shortcut or start menu.
2. Configure your database and API settings in the Settings tab.
3. Use the Dashboard tab to monitor system status.
4. Use the Terminal Data tab to view data entries.
5. Use the Buffer Management tab to manage buffered data.

## Support

For support, please contact {AUTHOR}.

## License

Copyright © {datetime.now().year} Bellsonica. All rights reserved.
"""
    
    with open("README.md", "w") as f:
        f.write(readme_content)

def create_executable():
    """Create an executable using PyInstaller"""
    print("Creating executable...")
    
    icon_path = os.path.join(ASSETS_DIR, "icon.ico")
    
    # PyInstaller command
    cmd = [
        "pyinstaller",
        "--name", APP_NAME,
        "--onedir",
        "--windowed",
        "--clean",
        "--noconfirm",
        "--add-data", f"{ASSETS_DIR};{ASSETS_DIR}"
    ]
    
    # Add icon if it exists
    if os.path.exists(icon_path):
        cmd.extend(["--icon", icon_path])
    
    # Add the main script
    cmd.append("api_manager_app.py")
    
    # Run PyInstaller
    subprocess.run(cmd, check=True)

def create_nsis_installer():
    """Create an NSIS installer script"""
    print("Creating NSIS installer script...")
    
    nsis_script = f"""
; {APP_NAME} Installer Script
; Generated on {datetime.now().strftime('%Y-%m-%d')}

; Define constants
!define PRODUCT_NAME "{APP_NAME}"
!define PRODUCT_VERSION "{VERSION}"
!define PRODUCT_PUBLISHER "{AUTHOR}"
!define PRODUCT_DESCRIPTION "{DESCRIPTION}"
!define PRODUCT_WEB_SITE "https://www.bellsonica.com"
!define PRODUCT_UNINST_KEY "Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\${{PRODUCT_NAME}}"
!define PRODUCT_UNINST_ROOT_KEY "HKLM"

; Include Modern UI
!include "MUI2.nsh"

; MUI Settings
!define MUI_ABORTWARNING
!define MUI_ICON "{ASSETS_DIR}\\icon.ico"
!define MUI_UNICON "{ASSETS_DIR}\\icon.ico"

; Welcome page
!insertmacro MUI_PAGE_WELCOME

; License page
!insertmacro MUI_PAGE_LICENSE "README.md"

; Directory page
!insertmacro MUI_PAGE_DIRECTORY

; Instfiles page
!insertmacro MUI_PAGE_INSTFILES

; Finish page
!define MUI_FINISHPAGE_RUN "$INSTDIR\\{APP_NAME}.exe"
!insertmacro MUI_PAGE_FINISH

; Uninstaller pages
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES

; Language files
!insertmacro MUI_LANGUAGE "English"

; Installer settings
Name "${{PRODUCT_NAME}} ${{PRODUCT_VERSION}}"
OutFile "{INSTALLER_DIR}\\{APP_NAME}_Setup.exe"
InstallDir "$PROGRAMFILES\\{APP_NAME}"
ShowInstDetails show
ShowUnInstDetails show

Section "MainSection" SEC01
    SetOutPath "$INSTDIR"
    SetOverwrite ifnewer
    
    ; Copy all files from dist directory
    File /r "dist\\{APP_NAME}\\*.*"
    
    ; Create shortcuts
    CreateDirectory "$SMPROGRAMS\\{APP_NAME}"
    CreateShortcut "$SMPROGRAMS\\{APP_NAME}\\{APP_NAME}.lnk" "$INSTDIR\\{APP_NAME}.exe"
    CreateShortcut "$DESKTOP\\{APP_NAME}.lnk" "$INSTDIR\\{APP_NAME}.exe"
    
    ; Write uninstaller
    WriteUninstaller "$INSTDIR\\uninstall.exe"
    
    ; Write registry keys for uninstaller
    WriteRegStr ${{PRODUCT_UNINST_ROOT_KEY}} "${{PRODUCT_UNINST_KEY}}" "DisplayName" "${{PRODUCT_NAME}}"
    WriteRegStr ${{PRODUCT_UNINST_ROOT_KEY}} "${{PRODUCT_UNINST_KEY}}" "DisplayVersion" "${{PRODUCT_VERSION}}"
    WriteRegStr ${{PRODUCT_UNINST_ROOT_KEY}} "${{PRODUCT_UNINST_KEY}}" "Publisher" "${{PRODUCT_PUBLISHER}}"
    WriteRegStr ${{PRODUCT_UNINST_ROOT_KEY}} "${{PRODUCT_UNINST_KEY}}" "DisplayIcon" "$INSTDIR\\{APP_NAME}.exe"
    WriteRegStr ${{PRODUCT_UNINST_ROOT_KEY}} "${{PRODUCT_UNINST_KEY}}" "UninstallString" "$INSTDIR\\uninstall.exe"
    WriteRegDWORD ${{PRODUCT_UNINST_ROOT_KEY}} "${{PRODUCT_UNINST_KEY}}" "NoModify" 1
    WriteRegDWORD ${{PRODUCT_UNINST_ROOT_KEY}} "${{PRODUCT_UNINST_KEY}}" "NoRepair" 1
SectionEnd

Section "Uninstall"
    ; Remove shortcuts
    Delete "$SMPROGRAMS\\{APP_NAME}\\{APP_NAME}.lnk"
    Delete "$DESKTOP\\{APP_NAME}.lnk"
    RMDir "$SMPROGRAMS\\{APP_NAME}"
    
    ; Remove all installed files
    RMDir /r "$INSTDIR"
    
    ; Remove registry keys
    DeleteRegKey ${{PRODUCT_UNINST_ROOT_KEY}} "${{PRODUCT_UNINST_KEY}}"
SectionEnd
"""
    
    with open(os.path.join(INSTALLER_DIR, "installer.nsi"), "w") as f:
        f.write(nsis_script)
    
    print(f"NSIS installer script created at: {os.path.join(INSTALLER_DIR, 'installer.nsi')}")

def main():
    """Main function to build the application package"""
    print(f"Building {APP_NAME} v{VERSION}")
    
    # Create icon
    create_icon()
    
    # Clean directories
    clean_directories()
    
    # Create README
    create_readme()
    
    # Create executable
    create_executable()
    
    # Create NSIS installer script
    create_nsis_installer()
    
    print("\nBuild completed!")
    print(f"Executable created in: {os.path.join(DIST_DIR, APP_NAME)}")
    print(f"NSIS installer script created in: {os.path.join(INSTALLER_DIR, 'installer.nsi')}")
    print("\nTo create the installer:")
    print("1. Install NSIS (Nullsoft Scriptable Install System) if not already installed")
    print("2. Right-click on the installer.nsi file and select 'Compile NSIS Script'")
    print("   Alternatively, use the NSIS makensis.exe command line tool")
    print(f"3. The installer will be created at: {os.path.join(INSTALLER_DIR, APP_NAME + '_Setup.exe')}")

if __name__ == "__main__":
    main()