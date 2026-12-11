Copy-Item C:/ZB/zb2025/ZStartup/ZPlugs64/StageKeep.zsc "\\vmware-host\Shared Folders\ZBTest\stagekeep\zh25\StageKeep.zsc" -Force
Get-Item C:/ZB/zb2025/ZStartup/ZPlugs64/StageKeep.zsc | ForEach-Object { $_.Length }
