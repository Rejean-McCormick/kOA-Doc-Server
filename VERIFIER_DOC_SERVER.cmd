@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>nul
if not errorlevel 1 (
  py -3 verify_release.py
  if errorlevel 1 goto :failed
  py -3 -m unittest discover -s tests -v
  if errorlevel 1 goto :failed
) else (
  python verify_release.py
  if errorlevel 1 goto :failed
  python -m unittest discover -s tests -v
  if errorlevel 1 goto :failed
)
echo [OK] Doc Server integrity and tests passed.
pause
exit /b 0
:failed
echo [FAILED] Doc Server verification failed.
pause
exit /b 1
