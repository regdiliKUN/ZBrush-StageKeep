# -*- coding: utf-8 -*-
"""Compile build/zh/<ver>/StageKeep.txt inside the test VM and copy the .zsc back to
tests/vm/zsc_zh/<ver>/ (set BM_SHARE first).   python zh_compile.py 2025 [2022 ...]"""
import os, shutil, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import vmjob

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ROOT = os.path.join(HERE, "..", "..")
for ver in sys.argv[1:]:
    d = os.path.join(vmjob.STAGE, "zh" + ver)
    os.makedirs(d, exist_ok=True)
    shutil.copy(os.path.join(ROOT, "build", "zh", ver, "StageKeep.txt"), d)
    shutil.copy(os.path.join(ROOT, "engine", "StageKeepEngine.exe"), vmjob.STAGE)
    jf = lambda n: open(os.path.join(HERE, "jobs", n), encoding="ascii").read().replace("__VER__", ver)
    print(vmjob.job("zhinst", jf("zh_install.ps1"), 90)[-80:])
    time.sleep(int(os.environ.get("BM_BOOTWAIT", "45")))
    r = vmjob.job("zhload", jf("zh_load.ps1"), 90)
    print(r[-40:])
    if "zsc True" not in r:
        raise SystemExit("compile failed " + ver)
    r = vmjob.job("zhfetch", ("$pl = 'C:\\ZB\\zb%s\\ZStartup\\ZPlugs64'\n"
                              "Copy-Item \"$pl\\StageKeep.zsc\" '\\\\vmware-host\\Shared Folders\\ZBTest\\stagekeep\\zh%s\\StageKeep.zsc' -Force\n"
                              "Get-Item \"$pl\\StageKeep.*\" | ForEach-Object { $_.Name + ' ' + $_.Length }\n") % (ver, ver), 60)
    print(r)
    out = os.path.join(HERE, "zsc_zh", ver)
    os.makedirs(out, exist_ok=True)
    shutil.copy(os.path.join(d, "StageKeep.zsc"), out)
    shutil.copy(os.path.join(d, "StageKeep.txt"), out)
    print("zsc ->", out, os.path.getsize(os.path.join(out, "StageKeep.zsc")))
