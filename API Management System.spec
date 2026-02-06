# -*- mode: python ; coding: utf-8 -*-


a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=[],
    datas=[('ui', 'ui/'), ('utils', 'utils/'), ('config', 'config/'), ('logs', 'logs/'), ('database_manager.py', '.'), ('api_manager.py', '.'), ('email_notification_service.py', '.')],
    hiddenimports=['appdirs', 'PyQt5', 'PyQt5.QtCore', 'PyQt5.QtGui', 'PyQt5.QtWidgets', 'psycopg2-binary', 'psycopg2-binary._psycopg', 'psycopg2-binary.extensions', 'psycopg2-binary.extras', 'psycopg2-binary.sql', 'psycopg2-binary.tz', 'psycopg2-binary._json', 'psycopg2-binary._range', 'psycopg2-binary._ipaddress', 'psycopg2-binary._lru_cache', 'psycopg2-binary._compat'],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='API Management System',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=['assets\\icon.ico'],
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='API Management System',
)
