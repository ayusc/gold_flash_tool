@echo off
echo ========================================================
echo        Building GOLD FLASH TOOL for Windows (.exe)
echo               Created by Ayus Chatterjee
echo ========================================================
echo.

cd /d "%~dp0.."

echo Checking Python installation...
python --version
if errorlevel 1 (
    echo [ERROR] Python is not installed or not in PATH! Please install Python 3.10+
    pause
    exit /b 1
)

echo.
echo Installing required build dependencies...
pip install -r requirements.txt
pip install pyinstaller

echo.
echo Building Standalone Executable with PyInstaller...
pyinstaller packaging\gold_flash_tool_windows.spec --distpath dist --workpath build -y

if errorlevel 1 (
    echo.
    echo [ERROR] PyInstaller build failed!
    pause
    exit /b 1
)

echo.
echo ========================================================
echo [SUCCESS] Windows Standalone Executable created!
echo File location: dist\GoldFlashTool.exe
echo ========================================================
pause
