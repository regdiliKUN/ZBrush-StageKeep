# put build/zh/__VER__/StageKeep.txt into the guest ZBrush, drop old zsc + test plugin, launch
$gs = '\\vmware-host\Shared Folders\ZBTest\stagekeep'
$zb = 'C:\ZB\zb__VER__'
Get-Process zbrush -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep 2
$pl = "$zb\ZStartup\ZPlugs64"
Remove-Item "$pl\zz_SKZR.txt", "$pl\zz_SKZR.zsc", "$pl\StageKeep.zsc" -Force -ErrorAction SilentlyContinue
Copy-Item "$gs\zh__VER__\StageKeep.txt" "$pl\StageKeep.txt" -Force
New-Item -ItemType Directory -Force C:\ZBStageKeep | Out-Null
Copy-Item "$gs\StageKeepEngine.exe" C:\ZBStageKeep\StageKeepEngine.exe -Force
$q = "C:\Users\Public\Documents\ZBrushData__VER__\QuickSave"
if (Test-Path $q) { [IO.File]::WriteAllBytes("$q\QuickExitStatus.cfg", [byte[]](0,0,0,0)) }
$p = Start-Process -FilePath "$zb\ZBrush.exe" -WorkingDirectory $zb -PassThru
"launched " + $p.Id
