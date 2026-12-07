import os
import sys

block_cipher = None

BASE_DIR = os.path.abspath(os.path.join(SPECPATH, ".."))

binaries = []
_xcb_cursor = os.path.join(BASE_DIR, 'packaging', 'linux_libs', 'libxcb-cursor.so.0')
if os.path.exists(_xcb_cursor):
    binaries.append((_xcb_cursor, '.'))

datas = [
    (os.path.join(BASE_DIR, 'assets'), 'assets'),
]

hiddenimports = [
    'PySide6',
    'PySide6.QtCore',
    'PySide6.QtGui',
    'PySide6.QtWidgets',
    'serial',
    'serial.tools',
    'serial.tools.list_ports',
    'usb',
    'usb.core',
    'usb.backend',
    'usb.backend.libusb1',
    'Crypto',
    'Crypto.Cipher',
    'Crypto.Hash',
    'Crypto.PublicKey',
    'Crypto.Signature',
    'mtkclient',
    'mtkclient.config',
    'mtkclient.config.mtk_config',
    'mtkclient.config.payloads',
    'mtkclient.Library',
    'mtkclient.Library.gui_utils',
    'mtkclient.Library.mtk_class',
    'mtkclient.Library.mtk_preloader',
    'mtkclient.Library.error',
    'mtkclient.Library.Port',
    'mtkclient.Library.DA',
    'mtkclient.Library.DA.daconfig',
    'mtkclient.Library.DA.mtk_da_handler',
    'mtkclient.Library.DA.mtk_daloader',
    'mtkclient.Library.DA.xflash.xflash_lib',
    'mtkclient.Library.Partitions',
    'mtkclient.Library.Partitions.gpt',
    'core',
    'core.device_info',
    'core.gold_resolver',
    'core.scatter_parser',
    'core.engine',
    'core.paths',
    'ui',
    'ui.main_window',
    'ui.material3_theme',
    'ui.partition_table',
    'ui.widgets',
]

a = Analysis(
    [os.path.join(BASE_DIR, 'app.py')],
    pathex=[BASE_DIR],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=['tkinter', 'matplotlib', 'numpy', 'scipy', 'pandas', 'IPython'],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='gold_flash_tool',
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
    icon=os.path.join(BASE_DIR, 'assets', 'icon.png')
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='gold_flash_tool',
)
