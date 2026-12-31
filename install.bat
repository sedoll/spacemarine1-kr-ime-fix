@echo off
chcp 65001 >nul
setlocal
echo ====================================================================
echo  Warhammer 40,000: Space Marine - IME Fix ^& Korean Patch Installer
echo ====================================================================
if exist "%~dp0SpaceMarine_KR_IME_Patcher.exe" (
    "%~dp0SpaceMarine_KR_IME_Patcher.exe"
    goto :eof
)
where python >nul 2>nul
if errorlevel 1 (
    echo [Error] Python 3.8+ is required, or use SpaceMarine_KR_IME_Patcher.exe from Releases.
    pause
    exit /b 1
)
python -c "import fontTools" >nul 2>nul
if errorlevel 1 (
    echo Installing fonttools...
    python -m pip install -r "%~dp0ko_patch\requirements.txt"
)
python "%~dp0ko_patch\patch.py"
