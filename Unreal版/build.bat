@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"
title 南藝賽車大賽 建置中 請不要關
set "UE=D:\UE5Projects\UE_5.8"
set "ED=%UE%\Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
set "PRJ=%~dp0NanyiRace.uproject"
set "OUT=%~dp0Saved\NA"
if not exist "%OUT%" mkdir "%OUT%"
del /q "%OUT%\alldone.txt" "%OUT%\report.json" "%OUT%\exit_*.txt" "%OUT%\perf*.json" 2>nul
echo.
echo   南藝賽車大賽 正在建置，這個視窗不要關，也不要開 Unreal 或 play.bat
echo.
echo UNPACK>"%OUT%\status.txt"
echo   [1/5] 解壓縮
if exist "%~dp0pkg\ok.txt" (
  copy /b "%~dp0pkg\part*" "%~dp0assets.zip" >nul
  del /q "%~dp0pkg\ok.txt" "%~dp0pkg\part*"
)
if exist "%~dp0assets.zip" (
  tar -xf "%~dp0assets.zip" -C "%~dp0."
  if errorlevel 1 (echo UNPACK_FAILED>"%OUT%\status.txt" & echo   解壓縮失敗，跟 Claude 說一聲 & pause & exit /b 1)
  del /q "%~dp0assets.zip"
)
if exist "%~dp0update.zip" (
  tar -xf "%~dp0update.zip" -C "%~dp0."
  if errorlevel 1 (echo UNPACK_FAILED>"%OUT%\status.txt" & echo   解壓縮失敗，跟 Claude 說一聲 & pause & exit /b 1)
  del /q "%~dp0update.zip"
)
echo COMPILE>"%OUT%\status.txt"
echo   [2/5] 編譯遊戲程式
call "%UE%\Engine\Build\BatchFiles\Build.bat" NanyiRaceEditor Win64 Development -Project="%PRJ%" -WaitMutex >"%OUT%\compile.log" 2>&1
if errorlevel 1 (echo COMPILE_FAILED>"%OUT%\status.txt" & echo   編譯失敗，跟 Claude 說一聲 & pause & exit /b 1)
echo EDITOR>"%OUT%\status.txt"
echo   [3/5] 匯入校園和車
del /q "%OUT%\more.txt" "%OUT%\tries.json" 2>nul
set "NRSTAGE=mats"
"%ED%" "%PRJ%" -ExecutePythonScript="%~dp0Tools\race_level.py" -RenderOffscreen -unattended -nopause -nosplash -log -abslog="%OUT%\level.log" >nul 2>&1
set "NRSTAGE=trees"
set /a NT=0
:trees
set /a NT+=1
echo         做樹 第 %NT% 輪
"%ED%" "%PRJ%" -ExecutePythonScript="%~dp0Tools\race_level.py" -RenderOffscreen -unattended -nopause -nosplash -log -abslog="%OUT%\trees.log" >nul 2>&1
if exist "%OUT%\more.txt" if %NT% LSS 45 goto trees
echo         把東西擺進校園
set "NRSTAGE=level"
"%ED%" "%PRJ%" -ExecutePythonScript="%~dp0Tools\race_level.py" -RenderOffscreen -unattended -nopause -nosplash -log -abslog="%OUT%\place.log" >nul 2>&1
echo %ERRORLEVEL%>"%OUT%\exit_level.txt"
if not exist "%~dp0Content\Race\Maps\Race.umap" (echo LEVEL_FAILED>"%OUT%\status.txt" & echo   校園沒有做成，跟 Claude 說一聲 & pause & exit /b 1)
echo SHOTS>"%OUT%\status.txt"
echo   [4/5] 拍截圖
if not exist "%OUT%\shots" mkdir "%OUT%\shots"
del /q "%OUT%\shots\*" 2>nul
"%ED%" "%PRJ%" /Game/Race/Maps/Race -game -NRShots -RenderOffscreen -windowed -ResX=1920 -ResY=1080 -unattended -nopause -nosplash -log -abslog="%OUT%\shots.log" >nul 2>&1
echo %ERRORLEVEL%>"%OUT%\exit_shots.txt"
echo         晚上下雨再拍一輪
"%ED%" "%PRJ%" /Game/Race/Maps/Race -game -NRShots -NRTod=2 -NRRain -RenderOffscreen -windowed -ResX=1920 -ResY=1080 -unattended -nopause -nosplash -log -abslog="%OUT%\shots2.log" >nul 2>&1
echo PERF>"%OUT%\status.txt"
echo   [5/5] 測流暢度
"%ED%" "%PRJ%" /Game/Race/Maps/Race -game -NRBot -NRPerf -RenderOffscreen -windowed -ResX=1920 -ResY=1080 -unattended -nopause -nosplash -log -abslog="%OUT%\perf.log" >nul 2>&1
echo %ERRORLEVEL%>"%OUT%\exit_perf.txt"
echo ALLDONE>"%OUT%\alldone.txt"
echo ALLDONE>"%OUT%\status.txt"
echo.
echo   全部完成，回去跟 Claude 說「好了」
pause
exit /b 0
