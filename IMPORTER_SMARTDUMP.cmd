@echo off
setlocal
cd /d "%~dp0"
echo === kOA Doc Server - SmartDump path import ===
echo Only index files are read. Repositories are not modified.
if "%~1"=="" (
  set /p "KOA_DUMP=Full path to SmartDump ZIP: "
) else (
  set "KOA_DUMP=%~1"
)
if not defined KOA_DUMP exit /b 1
set "KOA_DATA=%USERPROFILE%\Downloads\kOA_DocServer"
where py >nul 2>nul
if not errorlevel 1 (
  py -3 -m koa_docserver.smartdump_import "%KOA_DUMP%" --data "%KOA_DATA%"
) else (
  python -m koa_docserver.smartdump_import "%KOA_DUMP%" --data "%KOA_DATA%"
)
if errorlevel 1 (
  echo [ERROR] Import or validation failed.
  pause
  exit /b 1
)
echo.
choice /C YN /M "Register these paths in Doc Server (Y=yes, N=no)"
if errorlevel 2 exit /b 0
where py >nul 2>nul
if not errorlevel 1 (
  py -3 -m koa_docserver.smartdump_import "%KOA_DUMP%" --data "%KOA_DATA%" --apply
) else (
  python -m koa_docserver.smartdump_import "%KOA_DUMP%" --data "%KOA_DATA%" --apply
)
pause
