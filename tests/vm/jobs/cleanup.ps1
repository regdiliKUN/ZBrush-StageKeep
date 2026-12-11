Get-Process zbrush -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep 2
foreach ($v in '2022','2025') {
  Remove-Item "C:\ZB\zb$v\ZStartup\ZPlugs64\zz_SKZR.txt", "C:\ZB\zb$v\ZStartup\ZPlugs64\zz_SKZR.zsc" -Force -ErrorAction SilentlyContinue
  $q = "C:\Users\Public\Documents\ZBrushData$v\QuickSave"
  if (Test-Path $q) { [IO.File]::WriteAllBytes("$q\QuickExitStatus.cfg", [byte[]](0,0,0,0)) }
}
Remove-Item C:\SKZR, C:\ZBStageKeep -Recurse -Force -ErrorAction SilentlyContinue
"left: " + (Test-Path C:\SKZR) + " " + (Test-Path C:\ZBStageKeep) + " " + (Test-Path C:\ZB\zb2022\ZStartup\ZPlugs64\zz_SKZR.zsc) + " " + (Test-Path C:\ZB\zb2025\ZStartup\ZPlugs64\zz_SKZR.zsc)
"zb running: " + [bool](Get-Process zbrush -ErrorAction SilentlyContinue)
