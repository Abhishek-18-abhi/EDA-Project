@echo off
cd /d "%~dp0"
echo Setting up EDA Project...
py -m venv .venv
if errorlevel 1 goto fail
.venv\Scripts\python.exe -m pip install --upgrade pip
if errorlevel 1 goto fail
.venv\Scripts\python.exe -m pip install -r requirements.txt
if errorlevel 1 goto fail
echo Setup complete. Double-click run.bat to start.
pause
exit /b 0
:fail
echo Setup failed. Check Python installation, internet and errors above.
pause
exit /b 1
