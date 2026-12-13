Get-Process zbrush -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep 2
foreach ($v in '2022','2025') { $q = "C:\Users\Public\Documents\ZBrushData$v\QuickSave"; if (Test-Path $q) { [IO.File]::WriteAllBytes("$q\QuickExitStatus.cfg", [byte[]](0,0,0,0)) } }
"zb running: " + [bool](Get-Process zbrush -ErrorAction SilentlyContinue)
