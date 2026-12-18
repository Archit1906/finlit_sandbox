@echo off
setlocal
title FinLit Sandbox
pushd "%~dp0" || exit /b 1
if not exist "backend\.venv\Scripts\python.exe" (
    echo FinLit needs the backend Python environment. See Local setup in README.md.
    goto :failed
)
"backend\.venv\Scripts\python.exe" -u "scripts\start_local.py" %*
if errorlevel 1 goto :failed
popd
exit /b 0

:failed
echo.
echo Startup failed. Check the message above.
if /i not "%~1"=="--no-browser" pause
popd
exit /b 1
