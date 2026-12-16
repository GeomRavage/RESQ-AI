@echo off
setlocal
cd /d "%~dp0..\.."
set "PYTHONPATH="
set "PYTHONHOME="
set "AMENT_PREFIX_PATH="
set "CMAKE_PREFIX_PATH="
if /i "%~1"=="gazebo" (
  rem Gazebo Windows serializes absolute mesh names. Keep the runtime path ASCII.
  robocopy "boxed_irbid" "%LOCALAPPDATA%\RESQ_Irbid\final_world" *.sdf *.obj *.png *.mtl *.jpg /S /R:1 /W:1 /NFL /NDL /NJH /NJS
  if errorlevel 8 exit /b 1
  pushd "%LOCALAPPDATA%\RESQ_Irbid\final_world" || exit /b 1
  pixi run --manifest-path "%USERPROFILE%\gz-ws\pixi.toml" gz sim -s -r "%LOCALAPPDATA%\RESQ_Irbid\final_world\irbid_multi.sdf"
  if errorlevel 1 exit /b 1
  popd
) else if /i "%~1"=="traffic" (
  pixi run python -u irbid_traffic.py
) else exit /b 1
