@echo off
REM ============================================================
REM  Taiwan Building Code RAG - Windows installer (step 1 of 3)
REM  Creates the Python virtual environment, installs the Python
REM  packages, and downloads the Ollama language model.
REM ============================================================

chcp 65001 >nul
set "PYTHONUTF8=1"
set "PYTHONIOENCODING=utf-8"
cd /d "%~dp0"

echo.
echo ============================================================
echo   Taiwan Building Code RAG  -  Installer (1 of 3)
echo ============================================================
echo.

REM ---- 1. Locate Python --------------------------------------
set "PY="
py -3 --version >nul 2>&1 && set "PY=py -3"
if not defined PY (
    python --version >nul 2>&1 && set "PY=python"
)
if not defined PY (
    echo [ERROR] Python was not found on this PC.
    echo.
    echo   Install Python 3.12 from the page that is about to open,
    echo   and TICK "Add python.exe to PATH" during setup, then run
    echo   this script again.
    echo.
    start "" https://www.python.org/downloads/windows/
    goto :fail
)
echo [OK] Found Python:
%PY% --version
echo.

REM ---- 2. Create the virtual environment ---------------------
if exist ".venv\Scripts\python.exe" (
    echo [OK] Virtual environment already exists.
) else (
    echo [..] Creating virtual environment ^(.venv^) ...
    %PY% -m venv .venv
    if errorlevel 1 goto :fail
    echo [OK] Virtual environment created.
)
echo.

REM ---- 3. Install Python packages ----------------------------
echo [..] Upgrading pip ...
".venv\Scripts\python.exe" -m pip install --upgrade pip
if errorlevel 1 goto :fail
echo.
echo [..] Installing required packages.
echo      This downloads about 2-3 GB and can take 5-15 minutes.
echo      Please be patient and leave this window open...
echo.
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto :fail
echo.
echo [OK] All Python packages installed.
echo.

REM ---- 4. Check Ollama and pull the model --------------------
where ollama >nul 2>&1
if errorlevel 1 (
    echo [WARN] Ollama is not installed yet ^(or not on PATH^).
    echo.
    echo   1^) Install Ollama from the page that is about to open.
    echo   2^) Then CLOSE this window and double-click
    echo      1_install_windows.bat again to download the AI model.
    echo.
    start "" https://ollama.com/download/windows
    goto :done_no_model
)
echo [OK] Ollama is installed.
echo [..] Downloading the AI model qwen2.5:7b ^(~4.7 GB, one time^).
echo      This can take a while depending on your connection...
echo.
ollama pull qwen2.5:7b
if errorlevel 1 (
    echo.
    echo [WARN] Could not download the model. Make sure the Ollama app
    echo        is running ^(llama icon near the clock^), then run this
    echo        script again.
    goto :fail
)
echo.
echo [OK] AI model ready.

echo.
echo ============================================================
echo   STEP 1 COMPLETE.
echo   Next: double-click  2_build_database.bat
echo ============================================================
echo.
pause
exit /b 0

:done_no_model
echo.
echo ============================================================
echo   Python packages are installed, but the AI model is not yet.
echo   Install Ollama (the download page just opened), then run
echo   1_install_windows.bat again to finish.
echo ============================================================
echo.
pause
exit /b 0

:fail
echo.
echo ============================================================
echo   [ERROR] Setup did not finish. Read the message above,
echo           fix it, then run this script again.
echo ============================================================
echo.
pause
exit /b 1
