@echo off
setlocal
cd /d "%~dp0"
call setup_resq.bat
if errorlevel 1 exit /b 1
cd resq_final
python -m agent_phase2.dataset %*
exit /b %errorlevel%
