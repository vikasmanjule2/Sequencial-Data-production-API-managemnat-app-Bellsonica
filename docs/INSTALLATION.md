# Bellsonica API Monitor Installation Guide

## System Requirements

- Windows 10 or later (64-bit)
- Minimum 4GB RAM
- At least 2GB free disk space
- Python 3.12 (included in installer)

## Installation Steps

1. **Download Installer**
   - Download the installer from the official distribution channel
   - Verify the installer's integrity using the provided checksum

2. **Run Installer**
   - Double-click the installer executable
   - Follow the on-screen instructions
   - The installer will:
     - Check system requirements
     - Create necessary user directories
     - Install all required files
     - Create desktop and start menu shortcuts

3. **First Launch**
   - Launch the application from the desktop shortcut or Start menu
   - The application will:
     - Create initial configuration files
     - Set up logging directories
     - Initialize the database connection

## User Directories

The application uses the following user-specific directories:

- **Configuration**
  - `%APPDATA%\Bellsonica\API Monitor\config`
  - Contains user settings and preferences

- **Data Storage**
  - `%APPDATA%\Bellsonica\API Monitor\data`
  - Stores application data and cache

- **Logs**
  - `%LOCALAPPDATA%\Bellsonica\API Monitor\logs`
  - Contains application logs for troubleshooting

## Uninstallation

The application can be uninstalled through Windows Control Panel:

1. Open Windows Control Panel
2. Go to Programs and Features
3. Find "Bellsonica API Monitor"
4. Click Uninstall

## Troubleshooting

If you encounter any issues during installation:

1. Ensure you have administrator privileges
2. Verify sufficient disk space
3. Check Windows system requirements
4. Contact support@bellsonica.com for assistance
