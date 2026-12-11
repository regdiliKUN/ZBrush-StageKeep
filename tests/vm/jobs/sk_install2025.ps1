$gs = '\\vmware-host\Shared Folders\ZBTest\stagekeep'
Get-Process zbrush -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep 2
$pl = 'C:\ZB\zb2025\ZStartup\ZPlugs64'
Get-ChildItem $pl -Filter StageKeep* | ForEach-Object { 'had ' + $_.Name }
Remove-Item "$pl\StageKeep.zsc" -ErrorAction SilentlyContinue
Copy-Item "$gs\zh25\StageKeep.txt" "$pl\StageKeep.txt" -Force
$q = 'C:\Users\Public\Documents\ZBrushData2025\QuickSave'
if (Test-Path $q) { [IO.File]::WriteAllBytes("$q\QuickExitStatus.cfg", [byte[]](0,0,0,0)) }
$p = Start-Process -FilePath C:\ZB\zb2025\ZBrush.exe -WorkingDirectory C:\ZB\zb2025 -PassThru
"launched " + $p.Id
