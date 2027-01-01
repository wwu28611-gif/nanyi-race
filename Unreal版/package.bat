@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"
title 南藝賽車大賽 打包中 請不要關
set "UE=D:\UE5Projects\UE_5.8"
set "OUT=%~dp0Saved\NA"
if not exist "%~dp0Content\Race\Maps\Race.umap" (echo   請先跑完 build.bat & pause & exit /b 1)
if not exist "%OUT%" mkdir "%OUT%"
echo.
echo   正在做成可以直接執行的遊戲，第一次會很久，這個視窗不要關
echo.
call "%UE%\Engine\Build\BatchFiles\RunUAT.bat" BuildCookRun -project="%~dp0NanyiRace.uproject" -noP4 -platform=Win64 -clientconfig=Shipping -map=/Game/Race/Maps/Race -build -cook -stage -pak -iostore -archive -archivedirectory="%~dp0Play" -utf8output >"%OUT%\package.log" 2>&1
if errorlevel 1 (echo PACKAGE_FAILED>"%OUT%\status.txt" & echo   打包失敗，跟 Claude 說一聲 & pause & exit /b 1)
echo PACKAGED>"%OUT%\status.txt"
echo.
echo   完成，遊戲在「Play\Windows」資料夾，點 NanyiRace.exe 就能玩
pause
exit /b 0
