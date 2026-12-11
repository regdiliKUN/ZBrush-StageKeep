Copy-Item C:/ZB/zb2022/ZStartup/ZPlugs64/StageKeep.zsc "\\vmware-host\Shared Folders\ZBTest\stagekeep\zh22\StageKeep.zsc" -Force
Get-Item C:/ZB/zb2022/ZStartup/ZPlugs64/StageKeep.zsc | ForEach-Object { $_.Length; $_.LastWriteTime }
