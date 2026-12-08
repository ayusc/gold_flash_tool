@echo off
setlocal

cd /d "%~dp0.."

echo === Packaging Gold Flash Tool into Windows EXE ===

python --version >nul 2>&1 || (
    echo Error: Python 3.10+ is required in PATH.
    exit /b 1
)

pip install -r requirements.txt pyinstaller || exit /b 1
pyinstaller packaging\gold_flash_tool_windows.spec --distpath dist --workpath build -y || exit /b 1

echo Windows EXE created at dist\GoldFlashTool.exe
