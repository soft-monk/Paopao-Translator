@echo off
setlocal
cd /d "%~dp0"
set PYTHONUTF8=1
set PIP_DISABLE_PIP_VERSION_CHECK=1
if not exist .venv\Scripts\python.exe (
  py -3.12 -m venv .venv
  if errorlevel 1 goto fail
)
.venv\Scripts\python.exe -m pip --version >nul 2>&1
if errorlevel 1 .venv\Scripts\python.exe -m ensurepip
if errorlevel 1 goto fail
.venv\Scripts\python.exe -m pip show onnxruntime >nul 2>&1
if not errorlevel 1 (
  .venv\Scripts\python.exe -m pip uninstall -y onnxruntime
  if errorlevel 1 goto fail
  .venv\Scripts\python.exe -m pip install --only-binary=:all: --no-deps --force-reinstall onnxruntime-directml==1.24.4
  if errorlevel 1 goto fail
)
.venv\Scripts\python.exe -m pip install --only-binary=:all: -r requirements.txt
if errorlevel 1 goto fail
.venv\Scripts\python.exe -m tools.assets --download
if errorlevel 1 goto fail
echo Ready. Run start.cmd.
if /i not "%~1"=="--no-pause" pause
exit /b 0
:fail
echo Install failed. Check Python 3.12 x64, network and free space.
if /i not "%~1"=="--no-pause" pause
exit /b 1
