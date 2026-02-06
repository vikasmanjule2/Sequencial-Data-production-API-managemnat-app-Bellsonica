@echo off
echo Creating installer with Inno Setup...

REM Check if Inno Setup is installed
if exist "C:\Program Files (x86)\Inno Setup 6\ISCC.exe" (
    "C:\Program Files (x86)\Inno Setup 6\ISCC.exe" "installer\setup_script.iss"
    echo Installer created successfully in the installer directory.
) else if exist "C:\Program Files\Inno Setup 6\ISCC.exe" (
    "C:\Program Files\Inno Setup 6\ISCC.exe" "installer\setup_script.iss"
    echo Installer created successfully in the installer directory.
) else (
    echo ERROR: Inno Setup not found. Please install Inno Setup 6 from https://jrsoftware.org/isdl.php
    echo Then run this script again to create the installer.
    pause
    exit /b 1
)

echo.
echo Installer has been created: installer\API_Management_System_Setup.exe
echo This file can be distributed to clients for easy installation.
echo.

pause
