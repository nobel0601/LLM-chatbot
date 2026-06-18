@echo off
REM ============================================================
REM  Taiwan Building Code RAG - Start the app (step 3 of 3)
REM  Launches the web app in your browser. Run this every time
REM  you want to use the chatbot.
REM ============================================================

chcp 65001 >nul
set "PYTHONUTF8=1"
set "PYTHONIOENCODING=utf-8"
cd /d "%~dp0"

echo.
echo ============================================================
echo   Taiwan Building Code RAG  -  Start app (3 of 3)
echo ============================================================
echo.

if not exist ".venv\Scripts\python.exe" (
    echo [ERROR] The app is not installed yet.
    echo         Please run 1_install_windows.bat first.
    echo.
    pause
    exit /b 1
)

where ollama >nul 2>&1
if errorlevel 1 (
    echo [WARN] Ollama was not found on PATH. If the app cannot answer,
    echo        install/start Ollama from https://ollama.com/download/windows
    echo.
)

echo [..] Starting the web app...
echo.
echo   Your browser will open at  http://localhost:8501
echo   To STOP the app: click this window and press Ctrl+C,
echo   or simply close the window.
echo.
".venv\Scripts\python.exe" -m streamlit run app.py

echo.
pause
