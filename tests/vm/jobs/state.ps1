"session " + (Get-Process -Id $PID).SessionId
Get-Process zbrush -ErrorAction SilentlyContinue | Select-Object Id, Path, MainWindowTitle | Format-List | Out-String
Test-Path C:\ZBStageKeep\StageKeepEngine.exe
Get-ChildItem C:\ZBStageKeep -ErrorAction SilentlyContinue | Select-Object Name | Out-String
Get-ChildItem C:\ZB\zb2025\ZStartup\ZPlugs64 | Select-Object Name, LastWriteTime | Out-String
Get-ChildItem C:\ZB\zb2025 -Recurse -Filter PolySphere.ZTL -ErrorAction SilentlyContinue | Select-Object -First 2 FullName | Out-String
Get-CimInstance Win32_OperatingSystem | ForEach-Object { "freeMB " + [int]($_.FreePhysicalMemory/1024) }
