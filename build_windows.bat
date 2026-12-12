@echo off
setlocal
cd /d "%~dp0"
echo ==============================================
echo   Relic Runner: building the Windows .exe
echo ==============================================
echo.

where py >nul 2>nul
if errorlevel 1 (
    echo Python was not found.
    echo Install Python 3.11 or 3.12 from https://www.python.org/downloads/
    echo and tick "Add python.exe to PATH" in the installer. Then run this file again.
    echo.
    pause
    exit /b 1
)

echo [1/4] Installing the tools the build needs...
py -m pip install --upgrade pip
py -m pip install -r requirements.txt pyinstaller
if errorlevel 1 goto :fail

echo.
echo [2/4] Building the game (this takes a minute or two)...
py -m PyInstaller relic_runner.spec --noconfirm --clean
if errorlevel 1 goto :fail

echo.
echo [3/4] Adding the player instructions and making a zip...
copy /y PLAYER_README.txt dist\RelicRunner\README.txt >nul
powershell -NoProfile -Command "Compress-Archive -Path 'dist\RelicRunner' -DestinationPath 'dist\RelicRunner_Windows.zip' -Force"

echo.
echo [4/4] Testing the finished build...
start /wait "" "dist\RelicRunner\RelicRunner.exe" --selftest
if errorlevel 1 (
    echo TEST FAILED: the build could not find its levels or sounds.
    goto :fail
)

echo.
echo ==============================================
echo   SUCCESS
echo   Game folder : dist\RelicRunner   (run RelicRunner.exe inside it)
echo   Zip to share: dist\RelicRunner_Windows.zip
echo ==============================================
pause
exit /b 0

:fail
echo.
echo Something went wrong. Scroll up to read the first error message.
pause
exit /b 1
