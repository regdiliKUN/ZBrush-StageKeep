$d = '\\vmware-host\Shared Folders\ZBTest\stagekeep\out'
Remove-Item $d -Recurse -Force -ErrorAction SilentlyContinue
New-Item -ItemType Directory -Force $d | Out-Null
Copy-Item C:\SKZR\out\* $d -Force
"files " + (Get-ChildItem $d).Count
