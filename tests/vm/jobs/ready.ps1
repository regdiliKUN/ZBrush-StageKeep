$z = Get-Item C:\ZB\zb2025\ZStartup\ZPlugs64\zz_SKZR.zsc -ErrorAction SilentlyContinue
"zsc " + [bool]$z
Get-Process zbrush -ErrorAction SilentlyContinue | ForEach-Object { "zb pid=" + $_.Id + " cpu=" + [int]$_.CPU + " resp=" + $_.Responding + " title=[" + $_.MainWindowTitle + "]" }
if (Test-Path C:\SKZR\out\log.txt) { "---log"; Get-Content C:\SKZR\out\log.txt -Tail 40 }
(Get-ChildItem C:\SKZR\out -Filter *.obj -ErrorAction SilentlyContinue).Count
