@echo off
chcp 65001 >nul
setlocal
echo ====================================================================
echo  Warhammer 40,000: Space Marine - Restore Original English ^& Cleanup
echo ====================================================================
if exist "%~dp0SpaceMarine_KR_IME_Patcher.exe" (
    "%~dp0SpaceMarine_KR_IME_Patcher.exe" --restore
    pause
    goto :eof
)
python "%~dp0ko_patch\patch.py" --restore
pause
