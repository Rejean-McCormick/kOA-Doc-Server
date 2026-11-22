@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>&1
if not errorlevel 1 (
  py -3 run.py %*
) else (
  where python >nul 2>&1
  if errorlevel 1 (
    echo [ERROR] Python 3 is unavailable.
    pause
    exit /b 1
  )
  python run.py %*
)
if errorlevel 1 pause
