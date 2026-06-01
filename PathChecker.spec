# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller spec file for PathChecker (Directory Freshness Monitor).

Builds a single-file Windows executable from src/main.py.
Console mode is enabled for CLI output (--version, --help, --verbose).
"""

import os

block_cipher = None

a = Analysis(
    ['src/main.py'],
    pathex=[],
    binaries=[],
    datas=[],
    hiddenimports=[
        'src.cli',
        'src.config',
        'src.logger',
        'src.timeout',
        'src.unc',
        'src.walker',
        'src.inventory',
        'src.check',
        'src.report',
        'src.version',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='PathChecker',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
