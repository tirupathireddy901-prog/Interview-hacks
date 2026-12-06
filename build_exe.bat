@echo off
setlocal
cd /d "%~dp0"
echo ============================================
echo  GhostMirror - build GhostMirror.exe
echo ============================================
where py >nul 2>nul
if errorlevel 1 (
  echo Python launcher "py" not found. Install Python 3.10+ from python.org ^(tick "Add to PATH"^).
  pause
  exit /b 1
)
echo.
echo [1/3] Installing build tools ^(PySide6, PyInstaller^)...
py -m pip install --upgrade pip
py -m pip install -r requirements.txt pyinstaller
if errorlevel 1 (
  echo Install failed. Check your internet connection.
  pause
  exit /b 1
)
echo.
echo [2/3] Building the exe ^(takes a few minutes^)...
py -m PyInstaller --noconfirm --clean --onefile --windowed --name GhostMirror ^
  --icon ghostmirror.ico --add-data "ghostmirror.ico;." ghostmirror.py
if errorlevel 1 (
  echo Build failed - see the messages above.
  pause
  exit /b 1
)
echo.
echo [3/3] Bundling scrcpy ^(if you put the scrcpy folder next to this file^)...
if exist "scrcpy\scrcpy.exe" (
  xcopy /E /I /Y "scrcpy" "dist\scrcpy" >nul
  echo scrcpy copied into dist\scrcpy
) else (
  echo No "scrcpy" folder found here. Either copy the scrcpy folder ^(with scrcpy.exe and adb.exe^)
  echo into dist\scrcpy later, or keep scrcpy/adb in your PATH.
)
echo.
echo DONE:  dist\GhostMirror.exe
echo Keep the "scrcpy" folder next to GhostMirror.exe. Double-click GhostMirror.exe to run.
pause
