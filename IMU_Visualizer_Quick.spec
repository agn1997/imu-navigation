# -*- mode: python ; coding: utf-8 -*-


a = Analysis(
    ['wrapper_main.py'],
    pathex=[],
    binaries=[],
    datas=[('UI', 'UI'), ('device_listener', 'device_listener'), ('utils', 'utils')],
    hiddenimports=['dash', 'plotly', 'pandas', 'numpy', 'ximu3', 'imufusion'],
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
    a.binaries,
    a.datas,
    [],
    name='IMU_Visualizer_Quick',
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
