@echo off
rem Rebuild the ZScript files and the helper program (needs Python 3; the C# compiler ships with Windows).
cd /d "%~dp0"
python generate_plugin.py || goto :err
"%WINDIR%\Microsoft.NET\Framework64\v4.0.30319\csc.exe" /nologo /optimize /out:engine\StageKeepEngine.exe engine\StageKeepEngine.cs || goto :err
python tests\test_engine.py || goto :err
echo BUILD OK
goto :eof
:err
echo BUILD FAILED
exit /b 1
