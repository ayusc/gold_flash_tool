import os
import sys

block_cipher = None

BASE_DIR = os.path.abspath(os.path.join(SPECPATH, ".."))

datas = [
    (os.path.join(BASE_DIR, 'assets'), 'assets'),
    (os.path.join(BASE_DIR, 'mtkclient', 'Windows'), os.path.join('mtkclient', 'Windows')),
]

hiddenimports = [
    'PySide6',
    'PySide6.QtCore',
    'PySide6.QtGui',
    'PySide6.QtWidgets',
    'serial',
    'serial.tools',
    'serial.tools.list_ports',
    'serial.tools.list_ports_windows',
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
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=['tkinter', 'matplotlib', 'numpy', 'scipy', 'pandas'],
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
    a.zipfiles,
    a.datas,
    [],
    name='GoldFlashTool',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=os.path.join(BASE_DIR, 'assets', 'icon.ico')
)
