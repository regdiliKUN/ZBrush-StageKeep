# -*- coding: utf-8 -*-
"""Run ./kit in the test VM end to end (Claude Code, 2026-12-13).

  set BM_SHARE=I:\\VMShare\\ZBTest2
  python run_kit.py <2025|2022> <outdir>

copies ./kit + engine exe to the share, installs + launches ZBrush, Ctrl+Shift+L loads zz_SKZR.txt,
Ctrl+Shift+4 runs all cases, waits for DONE in the log, fetches C:/SKZR/out into <outdir>.
"""
import os, shutil, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import vmjob

ver, outdir = sys.argv[1], sys.argv[2]
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
stage = vmjob.STAGE
shutil.rmtree(os.path.join(stage, "kit"), ignore_errors=True)
shutil.copytree(os.path.join(HERE, "kit"), os.path.join(stage, "kit"))
shutil.copy(os.path.join(HERE, "..", "..", "engine", "StageKeepEngine.exe"), stage)


def jf(name):
    return open(os.path.join(HERE, "jobs", name), encoding="ascii").read()


suf = "22" if ver == "2022" else ""
print(vmjob.job("install", jf("install%s.ps1" % suf), 90)[-300:])
time.sleep(int(os.environ.get("BM_BOOTWAIT", "50")))
r = vmjob.job("load", jf("load%s.ps1" % suf), 90)
print(r[-300:])
if "zsc True" not in r:
    raise SystemExit("plugin did not compile")
time.sleep(3)
print(vmjob.ginput("key", "4")[-200:])
t0 = time.time()
while time.time() - t0 < int(os.environ.get("BM_RUNWAIT", "900")):
    time.sleep(15)
    r = vmjob.job("ready", jf("ready.ps1").replace("zb2025", "zb%s" % ver), 60)
    if "DONE" in r:
        break
    print("... %ds" % (time.time() - t0), r.splitlines()[-2:] if r else "")
print(r[-1500:])
print(vmjob.job("fetch", jf("fetch.ps1"), 120)[-200:])
src = os.path.join(stage, "out")
shutil.rmtree(os.path.join(HERE, outdir), ignore_errors=True)
shutil.copytree(src, os.path.join(HERE, outdir))
print("fetched to", outdir)
