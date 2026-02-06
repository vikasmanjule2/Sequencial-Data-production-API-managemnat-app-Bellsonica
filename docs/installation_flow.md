# Installation Flow Diagram

```mermaid
graph TD
    A[Start Installation] --> B[Download Installer]
    B --> C[Run Installer]
    C --> D[Check System Requirements]
    D -->|Windows 10+| E[Create User Directories]
    E --> F[Install Application Files]
    F --> G[Create Shortcuts]
    G --> H[Setup Environment]
    H --> I[Complete Installation]
    I --> J[Launch Application]

    subgraph System Requirements
    D -->|Minimum| D1[64-bit OS]
    D -->|Minimum| D2[4GB RAM]
    D -->|Minimum| D3[2GB Free Space]
    end

    subgraph User Directories
    E --> E1[AppData\Roaming\Bellsonica\API Monitor\config]
    E --> E2[AppData\Roaming\Bellsonica\API Monitor\data]
    E --> E3[AppData\Local\Bellsonica\API Monitor\logs]
    end

    subgraph Installation Files
    F --> F1[Executable]
    F --> F2[Python Runtime]
    F --> F3[Dependencies]
    F --> F4[Resources]
    end

    subgraph Shortcuts
    G --> G1[Desktop Shortcut]
    G --> G2[Start Menu Shortcut]
    end

    subgraph Environment Setup
    H --> H1[Configure Environment Variables]
    H --> H2[Register Application]
    end
```

## Installation Steps

1. **System Requirements Check**
   - Windows 10 or later (64-bit)
   - Minimum 4GB RAM
   - At least 2GB free disk space

2. **User Directory Setup**
   - Configuration files: `%APPDATA%\Bellsonica\API Monitor\config`
   - Data storage: `%APPDATA%\Bellsonica\API Monitor\data`
   - Application logs: `%LOCALAPPDATA%\Bellsonica\API Monitor\logs`

3. **Application Files Installation**
   - Main executable
   - Python runtime environment
   - Required Python packages
   - Application resources (UI, icons, etc.)

4. **Shortcut Creation**
   - Desktop shortcut for quick access
   - Start Menu shortcut for easy launching

5. **Environment Configuration**
   - Set up necessary environment variables
   - Register application with Windows

6. **Final Steps**
   - Complete installation process
   - Launch application automatically (optional)

## Notes
- The installer runs with elevated privileges only when necessary
- User-specific directories are created without requiring admin rights
- All dependencies are bundled with the application
- The application can be uninstalled through Windows Control Panel
