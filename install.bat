@echo off
chcp 65001 >nul
rem Re-run in a fresh cmd that reads this file as UTF-8 from the start; switching the code page
rem mid-file makes cmd lose its place after printing non-ASCII text (stray "is not recognized" errors).
if not "%ZB_UTF8_RUN%"=="1" (
  set "ZB_UTF8_RUN=1"
  cmd /d /c call "%~f0" %*
  exit /b
)
setlocal
rem StageKeep installer.
rem  - helper program -> C:\ZBStageKeep\StageKeepEngine.exe (+ work folders)
rem  - plugin source  -> <ZBrush>\ZStartup\ZPlugs64\StageKeep.txt
rem Then in ZBrush, once: ZScript > Load (Ctrl+Shift+L) > ZStartup\ZPlugs64\StageKeep.txt
rem Usage: install.bat                                    (asks for language)
rem        install.bat zh^|en^|ja                           (default ZBrush folders)
rem        install.bat zh^|en^|ja "X:\path\ZBrush" 2025^|2022  (custom folder)
rem Close ZBrush before installing: overwriting a loaded plugin breaks its buttons.

set "HERE=%~dp0"
set "LANG=%~1"
if "%LANG%"=="" (
  echo 请选择插件语言 / Choose the plugin language / 言語を選択:
  echo   1 = 中文 ^(Z插件 -^> 阶段保留^)
  echo   2 = English ^(ZPlugin -^> StageKeep^)
  echo   3 = 日本語 ^(Zプラグイン -^> ステージ保持^)
  choice /c 123 /n /t 15 /d 1 /m "1 / 2 / 3 : "
  if errorlevel 3 (set "LANG=ja") else if errorlevel 2 (set "LANG=en") else (set "LANG=zh")
)
if /i not "%LANG%"=="zh" if /i not "%LANG%"=="en" if /i not "%LANG%"=="ja" (
  echo Unknown language "%LANG%". Use zh, en or ja.
  goto done
)

if not exist "%HERE%engine\StageKeepEngine.exe" (
  echo [!] engine\StageKeepEngine.exe 不存在，请先运行 build.bat / helper missing, run build.bat
  goto done
)
for %%D in (C:\ZBStageKeep C:\ZBStageKeep\cur C:\ZBStageKeep\home C:\ZBStageKeep\target C:\ZBStageKeep\weld C:\ZBStageKeep\outH C:\ZBStageKeep\outT C:\ZBStageKeep\other C:\ZBStageKeep\probe C:\ZBStageKeep\rp C:\ZBStageKeep\rp\cur C:\ZBStageKeep\rp\home C:\ZBStageKeep\rp\target C:\ZBStageKeep\rp\new C:\ZBStageKeep\rp\vn C:\ZBStageKeep\rp\vh C:\ZBStageKeep\rp\t0 C:\ZBStageKeep\rp\t1 C:\ZBStageKeep\rp\t2 C:\ZBStageKeep\rp\done) do if not exist "%%D" mkdir "%%D"
copy /y "%HERE%engine\StageKeepEngine.exe" "C:\ZBStageKeep\StageKeepEngine.exe" >nul
if errorlevel 1 (echo [!] 复制计算程序失败 / helper copy failed & goto done)
echo [OK] 计算程序 / helper -^> C:\ZBStageKeep

if not "%~2"=="" (
  call :inst "%~2" "%~3"
  goto done
)
set "FOUND=0"
call :inst "D:\media work\Zbrush2025.0.1" 2025
call :inst "D:\media work\ZBrush 2022.0.5" 2022
call :inst "C:\Program Files\Maxon ZBrush 2025" 2025
call :inst "C:\Program Files\Maxon ZBrush 2024" 2025
call :inst "C:\Program Files\Maxon ZBrush 2023" 2025
call :inst "C:\Program Files\Pixologic\ZBrush 2022" 2022
if "%FOUND%"=="0" echo [!] 没找到 ZBrush，请用: install.bat zh "ZBrush文件夹" 2025
goto done

:inst
if not exist "%~1\ZStartup\ZPlugs64" goto :eof
set "VER=%~2"
if "%VER%"=="" set "VER=2025"
copy /y "%HERE%build\%LANG%\%VER%\StageKeep.txt" "%~1\ZStartup\ZPlugs64\StageKeep.txt" >nul
if errorlevel 1 (
  echo [!] 复制失败，请右键 install.bat 选「以管理员身份运行」。 / Copy failed, run as administrator.
  goto :eof
)
if exist "%~1\ZStartup\ZPlugs64\StageKeep.zsc" del /q "%~1\ZStartup\ZPlugs64\StageKeep.zsc"
echo [OK] %~1  ^(%VER%, %LANG%^)
set "FOUND=1"
goto :eof

:done
rem One block: cmd reads it whole before printing (avoids the chcp 65001 re-read bug after UTF-8 output)
(
  echo.
  echo 下一步：打开 ZBrush，按 Ctrl+Shift+L（ZScript ^> Load），选 ZStartup\ZPlugs64\StageKeep.txt 加载一次。
  echo 之后每次启动都会出现在 Z插件 -^> 阶段保留。
  echo 次に ZBrush で Ctrl+Shift+L（ZScript ^> Load）を押し、ZStartup\ZPlugs64\StageKeep.txt を一度読み込んでください（Zプラグイン -^> ステージ保持）。
)
if "%~1"=="" pause
