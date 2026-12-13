# -*- coding: utf-8 -*-
"""Real-Gizmo test steps (Claude Code, 2026-12-13). set BM_SHARE first.

  python gz_run.py boot <2025|2022>     copy kit, install, launch, load zz_SKZR, Ctrl+Shift+5 (setup), shot
  python gz_run.py key <digit>          Ctrl+Shift+<digit>
  python gz_run.py nv "<steps>"         real input steps (see jobs/nv.ps1), e.g. "drag x1 y1 x2 y2|shot a"
  python gz_run.py shot <name>
  python gz_run.py log
  python gz_run.py fetch <outdir>
"""
import os, shutil, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import vmjob

sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def jf(name):
    return open(os.path.join(HERE, "jobs", name), encoding="ascii").read()


cmd = sys.argv[1]
if cmd == "boot":
    ver = sys.argv[2]
    shutil.rmtree(os.path.join(vmjob.STAGE, "kit"), ignore_errors=True)
    shutil.copytree(os.path.join(HERE, "kit"), os.path.join(vmjob.STAGE, "kit"))
    shutil.copy(os.path.join(HERE, "..", "..", "engine", "StageKeepEngine.exe"), vmjob.STAGE)
    suf = "22" if ver == "2022" else ""
    print(vmjob.job("install", jf("install%s.ps1" % suf), 90)[-200:])
    time.sleep(int(os.environ.get("BM_BOOTWAIT", "45")))
    r = vmjob.job("load", jf("load%s.ps1" % suf), 90)
    print(r[-200:])
    if "zsc True" not in r:
        raise SystemExit("plugin did not compile")
    time.sleep(3)
    print(vmjob.ginput("key", "5")[-80:])
    time.sleep(12)
    print(vmjob.shot("gz_setup"))
elif cmd == "key":
    print(vmjob.ginput("key", sys.argv[2])[-80:])
elif cmd == "nv":
    print(vmjob.nv(sys.argv[2])[-1500:])
elif cmd == "shot":
    print(vmjob.shot(sys.argv[2]))
elif cmd == "log":
    r = vmjob.job("gzlog", "Get-Content C:\\SKZR\\out\\log.txt -ErrorAction SilentlyContinue\n", 60)
    print("\n".join(l for l in r.replace("\0", "").splitlines() if l.strip()))
elif cmd == "fetch":
    print(vmjob.job("fetch", jf("fetch.ps1"), 120)[-100:])
    out = os.path.join(HERE, sys.argv[2])
    shutil.rmtree(out, ignore_errors=True)
    shutil.copytree(os.path.join(vmjob.STAGE, "out"), out)
    print("fetched to", out)
