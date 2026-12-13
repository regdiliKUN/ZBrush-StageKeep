# -*- coding: utf-8 -*-
"""While a VM test runs: when the ZBrush log stops moving, find the
"not undoable / Cancel - OK - Always OK" note and click Cancel (or OK with --ok).
Template = Cancel button cut from a reference screenshot (dialog x is fixed, y varies).

  python autodlg.py [--ok] [max_seconds]
"""
import os, sys, time
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import vmjob

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
OK = "--ok" in sys.argv
args = [a for a in sys.argv[1:] if not a.startswith("--")]
LIMIT = int(args[0]) if args else 900
REF = os.path.join(vmjob.STAGE, "shot_s3b.png")
# Cancel at (2791, 999), OK at (2882, 999) in the reference shot
ref = np.asarray(Image.open(REF).convert("L"), dtype=np.float32)
TX0, TX1 = 2740, 2930
tmpl = ref[975:1025, TX0:TX1]


def find_dialog():
    p = vmjob.shot("auto", 400)
    big = np.asarray(Image.open(p.replace("_s.png", ".png")).convert("L"), dtype=np.float32)
    best, by = 1e18, -1
    for y in range(500, big.shape[0] - 60):
        d = np.abs(big[y:y + 50, TX0:TX1] - tmpl).mean()
        if d < best:
            best, by = d, y
    return best, by + 25


def log_len():
    r = vmjob.job("rdl", "(Get-Item C:\\SKZR\\out\\log.txt -ErrorAction SilentlyContinue).Length\n"
                  "if (Select-String -Path C:\\SKZR\\out\\log.txt -Pattern DONE -Quiet) { 'ISDONE' }", 60)
    return r


t0 = time.time()
last, still = None, 0
while time.time() - t0 < LIMIT:
    time.sleep(8)
    r = log_len()
    if "ISDONE" in r:
        print("log DONE"); break
    if r == last:
        still += 1
    else:
        still, last = 0, r
    if still >= 2:
        score, y = find_dialog()
        print("stuck; dialog match %.1f at y=%d" % (score, y))
        if score < 12:
            x = 2882 if OK else 2791
            print(vmjob.ginput("click", x=x, y=y)[-60:])
        still = 0
print("autodlg end after %ds" % (time.time() - t0))
