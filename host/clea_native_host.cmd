@echo off
setlocal
set "PYTHONPATH=%~dp0..;%PYTHONPATH%"
py -3 "%~dp0clea_native_host.py"
exit /b %ERRORLEVEL%
