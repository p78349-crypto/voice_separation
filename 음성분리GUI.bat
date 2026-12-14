@echo off
chcp 65001 >nul
setlocal

cd /d "%~dp0"

if not exist "..\runtime\python\pythonw.exe" (
    echo [오류] ..\runtime\python\pythonw.exe 없음
    pause
    exit /b 1
)

start "" wscript.exe "%~dp0실행.vbs"
endlocal
