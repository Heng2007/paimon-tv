@echo off
rem First run installs a few Python packages into %USERPROFILE%\.video-overlay
set "VENV=%USERPROFILE%\.video-overlay\venv"
"%VENV%\Scripts\python.exe" -c "import webview, cv2" >nul 2>&1
if errorlevel 1 (
  echo Setting up, this happens only once...
  py -3.11 -m venv "%VENV%" || goto failed
  "%VENV%\Scripts\python.exe" -m pip install --disable-pip-version-check -q pywebview==6.2.1 numpy==2.4.6 opencv-python-headless==5.1.0.95 || goto failed
)
start "" "%VENV%\Scripts\pythonw.exe" "%~dp0main.py"
exit /b
:failed
echo Setup failed. The message above says why.
pause
