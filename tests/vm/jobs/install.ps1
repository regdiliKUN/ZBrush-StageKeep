$gs = '\\vmware-host\Shared Folders\ZBTest\stagekeep'
Get-Process zbrush -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep 2
Remove-Item C:\SKZR -Recurse -Force -ErrorAction SilentlyContinue
New-Item -ItemType Directory -Force C:\SKZR\out, C:\SKZR\in, C:\ZBStageKeep | Out-Null
foreach ($d in 'cur','home','target','weld','outH','outT','other','probe') { New-Item -ItemType Directory -Force (Join-Path 'C:\ZBStageKeep' $d) | Out-Null }
Copy-Item "$gs\kit\in\*" C:\SKZR\in -Recurse -Force
Copy-Item C:\ZB\zb2025\ZTools\PolySphere.ZTL C:\SKZR\PolySphere.ZTL
$hadEngine = Test-Path C:\ZBStageKeep\StageKeepEngine.exe
Copy-Item "$gs\StageKeepEngine.exe" C:\ZBStageKeep\StageKeepEngine.exe -Force
"engine existed before: " + $hadEngine
$pl = 'C:\ZB\zb2025\ZStartup\ZPlugs64'
Remove-Item "$pl\zz_SKZR.zsc" -ErrorAction SilentlyContinue
Copy-Item "$gs\kit\zz_SKZR.txt" "$pl\zz_SKZR.txt" -Force
$q = 'C:\Users\Public\Documents\ZBrushData2025\QuickSave'
if (Test-Path $q) { [IO.File]::WriteAllBytes("$q\QuickExitStatus.cfg", [byte[]](0,0,0,0)) }
$p = Start-Process -FilePath C:\ZB\zb2025\ZBrush.exe -WorkingDirectory C:\ZB\zb2025 -PassThru
"launched " + $p.Id
