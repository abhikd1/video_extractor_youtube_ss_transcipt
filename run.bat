@echo off
REM ============================================================================
REM WINDOWS BATCH FILE - Quick Start for Video Extraction
REM ============================================================================

echo.
echo ╔═══════════════════════════════════════════════════════════╗
echo ║         ZERO-LOSS VIDEO EXTRACTOR - WINDOWS               ║
echo ╚═══════════════════════════════════════════════════════════╝
echo.

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo ❌ Python not found!
    echo    Download from: https://www.python.org/downloads/
    pause
    exit /b 1
)

echo ✅ Python found
echo.

REM Check if dependencies are installed
python -c "import youtube_transcript_api" >nul 2>&1
if errorlevel 1 (
    echo 📦 Installing dependencies...
    pip install -r requirements.txt
    echo.
)

echo ✅ Dependencies ready
echo.

REM Run the interactive mode
python quick_start.py

pause
