@echo off
setlocal
set "PROJECT_DIR=%~dp0"
"%PROJECT_DIR%.venv\Scripts\python.exe" "%PROJECT_DIR%scripts\transcribe_browser.py" "%~1"
exit /b %ERRORLEVEL%
