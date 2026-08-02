@echo off
REM ============================================================
REM  PDF Studio Pro - Windows build script (PyInstaller)
REM  Produces: dist\PDF Studio Pro.exe (standalone, no Python)
REM ============================================================
setlocal enabledelayedexpansion
cd /d "%~dp0"

where python >nul 2>nul
if errorlevel 1 (
    echo [ERROR] Python not found on PATH.
    exit /b 1
)

REM Optional icon: drop "icon.ico" into the assets folder to use it.
set ICON_ARGS=
if exist "assets\icon.ico" set ICON_ARGS=--icon "assets\icon.ico"

echo [1/2] Installing build dependencies...
python -m pip install -r requirements-dev.txt
if errorlevel 1 exit /b 1

echo [2/2] Building executable...
python -m PyInstaller --noconfirm --clean --onefile --windowed ^
    --name "PDF Studio Pro" ^
    %ICON_ARGS% ^
    --collect-all customtkinter ^
    main.py
if errorlevel 1 exit /b 1

echo.
echo ============================================================
echo  Build complete: dist\PDF Studio Pro.exe
echo ============================================================
endlocal
