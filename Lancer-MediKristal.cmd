@echo off
setlocal
set "launcher=C:\mycode\Kristal\MediKristal\MediKristal-2.3\Start-MediKristal.ps1"
if not exist "%launcher%" (
    echo Lanceur MediKristal introuvable :
    echo "%launcher%"
    pause
    exit /b 1
)

set "powershell=pwsh.exe"
where.exe pwsh.exe >nul 2>&1
if errorlevel 1 (
    if exist "%ProgramFiles%\PowerShell\7\pwsh.exe" (
        set "powershell=%ProgramFiles%\PowerShell\7\pwsh.exe"
    ) else (
        echo PowerShell 7 est introuvable.
        pause
        exit /b 1
    )
)

"%powershell%" -NoProfile -ExecutionPolicy Bypass -File "%launcher%" -Port 8004 -ProjectName medikristal-23
set "result=%ERRORLEVEL%"
if not "%result%"=="0" (
    echo.
    echo Le demarrage a echoue. Code %result%.
    echo Si Docker Desktop est ferme, ouvre-le et relance ce fichier.
    pause
)
exit /b %result%
