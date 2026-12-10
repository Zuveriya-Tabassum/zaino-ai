@echo off
cd /d "%~dp0"
title Zaino AI

where python >nul 2>&1
if errorlevel 1 (
    echo Python is not installed.
    echo Install Python 3.10 or newer from https://python.org
    echo Tick "Add Python to PATH" during the install time.
    echo.
    pause
    exit /b 1
)

set "PY=python"
set "PYW=pythonw"
if exist ".venv\Scripts\python.exe" set "PY=.venv\Scripts\python.exe"
if exist ".venv\Scripts\pythonw.exe" set "PYW=.venv\Scripts\pythonw.exe"

%PY% -c "import customtkinter, soundcard, speech_recognition, pynput, numpy" >nul 2>&1
if errorlevel 1 (
    echo First start: installing the packages. This can take a few minutes.
    %PY% -m pip install --upgrade pip
    %PY% -m pip install -r requirements.txt
    if errorlevel 1 (
        echo.
        echo The install failed. Read the text above.
        pause
        exit /b 1
    )
)

echo Starting Zaino AI...
start "" %PYW% launcher.py
timeout /t 2 >nul
exit /b 0
