@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo Creating Python virtual environment...
    py -3.12 -m venv .venv
    if errorlevel 1 (
        echo Python 3.12 was not found. Trying default Python 3...
        py -3 -m venv .venv
        if errorlevel 1 (
            echo Could not create virtual environment. Install Python first.
            pause
            exit /b 1
        )
    )
)
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 (
    echo Could not install Arcade. Check internet connection and Python version.
    pause
    exit /b 1
)
".venv\Scripts\python.exe" main.py
if errorlevel 1 (
    echo The game exited with an error. See details above.
    pause
)
