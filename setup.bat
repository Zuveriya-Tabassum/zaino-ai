@echo off
cd /d "%~dp0"
title Zaino AI setup
echo Installing Zaino AI packages...

where python >nul 2>&1
if errorlevel 1 (
    echo.
    echo [STOP] Python is not installed.
    echo Install Python 3.10 or newer from https://python.org
    echo Tick "Add Python to PATH" during the install time.
    echo.
    pause
    exit /b 1
)

python --version
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
if errorlevel 1 (
    echo.
    echo [STOP] The package install failed. Read the text above.
    echo If PyAudio fails, run: pip install pipwin
    echo then: pipwin install pyaudio
    echo.
    pause
    exit /b 1
)

echo.
echo Checking the packages...
python -c "import customtkinter, soundcard, speech_recognition, pynput, numpy, requests, PIL; print('[OK] all packages are installed')"
if errorlevel 1 (
    echo [STOP] A package is missing. Run this file again.
    pause
    exit /b 1
)

echo.
echo Checking Ollama...
ollama --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [WARNING] Ollama is not installed.
    echo Install it from https://ollama.com, then run: ollama pull llama3.2
) else (
    echo [OK] Ollama is installed.
)

echo.
echo Setup complete. Double-click run.bat to start Zaino AI.
echo.
pause
