@echo off
REM ============================================================
REM  Taiwan Building Code RAG - Build database (step 2 of 3)
REM  Reads the PDFs in data_source\ and builds the searchable
REM  vector database. Re-run this whenever the PDFs change.
REM ============================================================

chcp 65001 >nul
set "PYTHONUTF8=1"
set "PYTHONIOENCODING=utf-8"
cd /d "%~dp0"

echo.
echo ============================================================
echo   Taiwan Building Code RAG  -  Build database (2 of 3)
echo ============================================================
echo.

if not exist ".venv\Scripts\python.exe" (
    echo [ERROR] The app is not installed yet.
    echo         Please run 1_install_windows.bat first.
    echo.
    pause
    exit /b 1
)

echo [..] Building the vector database from the PDFs.
echo      The first run also downloads the embedding model
echo      ^(~1.3 GB^) and can take several minutes. Please wait...
echo.
".venv\Scripts\python.exe" build_db.py
if errorlevel 1 (
    echo.
    echo [ERROR] Database build failed. Read the message above.
    echo.
    pause
    exit /b 1
)

echo.
echo ============================================================
echo   STEP 2 COMPLETE.
echo   Next: double-click  3_start_app.bat
echo ============================================================
echo.
pause
exit /b 0
