@echo off
if not defined NAMIN (
  set "NAMIN=1"
  start "" /min cmd /c "%~f0"
  exit /b 0
)
setlocal
cd /d "%~dp0"
title NanyiRace build
set "UE=D:\UE5Projects\UE_5.8"
set "ED=%UE%\Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
set "PRJ=%~dp0NanyiRace.uproject"
set "OUT=%~dp0Saved\NA"
if not exist "%OUT%" mkdir "%OUT%"
del /q "%OUT%\alldone.txt" "%OUT%\report.json" "%OUT%\exit_*.txt" "%OUT%\perf*.json" 2>nul
echo UNPACK>"%OUT%\status.txt"
if exist "%~dp0pkg\ok.txt" (
  copy /b "%~dp0pkg\part*" "%~dp0assets.zip" >nul
  del /q "%~dp0pkg\ok.txt" "%~dp0pkg\part*"
)
if exist "%~dp0assets.zip" (
  tar -xf "%~dp0assets.zip" -C "%~dp0."
  if errorlevel 1 (echo UNPACK_FAILED>"%OUT%\status.txt" & exit /b 1)
  del /q "%~dp0assets.zip"
)
if exist "%~dp0update.zip" (
  tar -xf "%~dp0update.zip" -C "%~dp0."
  if errorlevel 1 (echo UNPACK_FAILED>"%OUT%\status.txt" & exit /b 1)
  del /q "%~dp0update.zip"
)
echo COMPILE>"%OUT%\status.txt"
call "%UE%\Engine\Build\BatchFiles\Build.bat" NanyiRaceEditor Win64 Development -Project="%PRJ%" -WaitMutex >"%OUT%\compile.log" 2>&1
if errorlevel 1 (echo COMPILE_FAILED>"%OUT%\status.txt" & exit /b 1)
echo EDITOR>"%OUT%\status.txt"
"%ED%" "%PRJ%" -ExecutePythonScript="%~dp0Tools\race_level.py" -RenderOffscreen -unattended -nopause -nosplash -log -abslog="%OUT%\level.log" >nul 2>&1
echo %ERRORLEVEL%>"%OUT%\exit_level.txt"
echo SHOTS>"%OUT%\status.txt"
if not exist "%OUT%\shots" mkdir "%OUT%\shots"
del /q "%OUT%\shots\*" 2>nul
"%ED%" "%PRJ%" /Game/Race/Maps/Race -game -NRShots -RenderOffscreen -windowed -ResX=1920 -ResY=1080 -unattended -nopause -nosplash -log -abslog="%OUT%\shots.log" >nul 2>&1
echo %ERRORLEVEL%>"%OUT%\exit_shots.txt"
echo PERF>"%OUT%\status.txt"
"%ED%" "%PRJ%" /Game/Race/Maps/Race -game -NRBot -NRPerf -RenderOffscreen -windowed -ResX=1920 -ResY=1080 -unattended -nopause -nosplash -log -abslog="%OUT%\perf.log" >nul 2>&1
echo %ERRORLEVEL%>"%OUT%\exit_perf.txt"
echo ALLDONE>"%OUT%\alldone.txt"
echo ALLDONE>"%OUT%\status.txt"
exit /b 0
