@echo off
rem Launcher for reverse_ip.py - works from any drive or folder.
rem Keep this file in the same folder as reverse_ip.py.
setlocal
set "PY="
where py >nul 2>nul && set "PY=py"
if not defined PY where python >nul 2>nul && set "PY=python"
if not defined PY where python3 >nul 2>nul && set "PY=python3"
if not defined PY (
    echo Python was not found on this computer.
    echo Install it from https://www.python.org/downloads/ ^(tick "Add python.exe to PATH"^).
    pause
    exit /b 1
)
%PY% "%~dp0reverse_ip.py" %*
rem If double-clicked with no arguments, keep the window open to read the result.
if "%~1"=="" pause
