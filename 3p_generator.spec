# -*- mode: python ; coding: utf-8 -*-
"""Cross-platform PyInstaller spec for macOS (.app) & Windows (.exe)."""
import sys
from pathlib import Path

block_cipher = None
ROOT = Path(SPECPATH)

a = Analysis(
    [str(ROOT / "gui_app.py")],
    pathex=[str(ROOT)],
    binaries=[],
    datas=[
        (str(ROOT / "assets" / "fonts"), "assets/fonts"),
    ],
    hiddenimports=[
        "korean_lunar_calendar",
        "fitz",
        "reportlab.graphics.barcode",
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
)
pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

if sys.platform == "darwin":
    exe = EXE(
        pyz,
        a.scripts,
        [],
        exclude_binaries=True,
        name="3P바인더_PDF생성기",
        debug=False,
        bootloader_ignore_signals=False,
        strip=False,
        upx=False,
        console=False,
    )
    coll = COLLECT(
        exe,
        a.binaries,
        a.zipfiles,
        a.datas,
        strip=False,
        upx=False,
        name="3P바인더_PDF생성기",
    )
    app = BUNDLE(
        coll,
        name="3P바인더_PDF생성기.app",
        icon=None,
        bundle_identifier="com.3pbinder.pdfgenerator",
        info_plist={
            "CFBundleShortVersionString": "1.0.0",
            "NSHighResolutionCapable": True,
        },
    )
else:
    # Windows single-file standalone .exe
    exe = EXE(
        pyz,
        a.scripts,
        a.binaries,
        a.zipfiles,
        a.datas,
        [],
        name="3P바인더_PDF생성기",
        debug=False,
        bootloader_ignore_signals=False,
        strip=False,
        upx=True,
        console=False,
    )
