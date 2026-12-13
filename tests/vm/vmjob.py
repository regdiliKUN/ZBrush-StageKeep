"""stagekeep_ 用的 ZBTest 客户机工具（Claude Code，2026-12-06）。

    python vmjob.py run  <名字> <脚本.ps1> [等待秒数]   把 PowerShell 脚本投给客户机代理，等结果并打印
    python vmjob.py shot <名字>                         客户机全屏截图，存到共享目录并缩小一份

规矩：VM_LOCK.txt 必须是 stagekeep_ 的；代理脚本只能是纯 ASCII（PS5.1 按 GBK 读无 BOM 文件）；
任务脚本只往标准输出写，代理会把输出整个写进 results\\<名字>.txt（自己再写同一个文件会冲突）。
"""
import os, subprocess, sys, time

SHARE = os.environ.get("BM_SHARE", r"I:\VMShare\ZBTest")   # 第二台测试机: set BM_SHARE=I:\VMShare\ZBTest2
GSH = r"\\vmware-host\Shared Folders\ZBTest"
STAGE = os.path.join(SHARE, "stagekeep")
PY = r"I:\VMShare\tools\venv\Scripts\python.exe"
VNC = [r"I:\VMShare\tools\venv\Scripts\vncdo.exe", "-s", "127.0.0.1::" + os.environ.get("BM_VNC", "5971")]


def locked():
    try:
        return "stagekeep_" in open(os.path.join(SHARE, "VM_LOCK.txt"), encoding="utf-8-sig").read()
    except OSError:
        return False


def job(name, body, wait=180):
    if not locked():
        raise SystemExit("VM_LOCK.txt 不是 stagekeep_ 的，停下")
    body.encode("ascii")
    name = "stagekeep_" + name
    res = os.path.join(SHARE, "results", name + ".txt")
    if os.path.exists(res):
        os.remove(res)
    os.makedirs(STAGE, exist_ok=True)
    tmp = os.path.join(STAGE, name + ".tmp")
    with open(tmp, "w", encoding="ascii", newline="\r\n") as f:
        f.write(body)
    os.replace(tmp, os.path.join(SHARE, "jobs", name + ".ps1"))
    t0 = time.time()
    while time.time() - t0 < wait:
        time.sleep(1.5)
        if os.path.exists(res):
            t = open(res, encoding="utf-8-sig", errors="replace").read()
            if "__EXIT__" in t or "__ERROR__" in t:
                return t.strip()
    return "JOB TIMEOUT " + name


SHOT = r"""
Add-Type -AssemblyName System.Windows.Forms, System.Drawing
Add-Type 'using System.Runtime.InteropServices; public class DPI { [DllImport("user32.dll")] public static extern bool SetProcessDPIAware(); }'
[void][DPI]::SetProcessDPIAware()
$b = [System.Windows.Forms.Screen]::PrimaryScreen.Bounds
$bmp = New-Object System.Drawing.Bitmap $b.Width, $b.Height
[System.Drawing.Graphics]::FromImage($bmp).CopyFromScreen($b.Location, [System.Drawing.Point]::Empty, $b.Size)
$bmp.Save('__GSH__\stagekeep\shot___NAME__.png')
"screen " + $b.Width + "x" + $b.Height
"""


def shot(name, size=1600):
    print(job("shot", SHOT.replace("__GSH__", GSH).replace("__NAME__", name), wait=60))
    src = os.path.join(STAGE, "shot_%s.png" % name)
    small = src[:-4] + "_s.png"
    subprocess.run([PY, "-c", "from PIL import Image;im=Image.open(r'%s');im.thumbnail((%d,%d));im.save(r'%s')"
                    % (src, size, size, small)])
    return small


def vnc(*a):
    r = subprocess.run(VNC + [str(x) for x in a], capture_output=True, timeout=60)
    if r.returncode:
        raise SystemExit("VNC 断了：停下来告诉用户，不要自动重启虚拟机")


# BM_INPUT=agent：不用 VNC，由客户机代理在桌面会话里发按键/点击（先确认前台和落点都是 ZBrush，否则放弃）
INPUT = os.environ.get("BM_INPUT", "vnc")
GINPUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "jobs", "ginput.ps1")


def ginput(act, key="9", x=0, y=0):
    body = open(GINPUT, encoding="ascii").read()
    body = body.replace("param([string]$Act = 'key', [string]$Key = '9', [int]$X = 0, [int]$Y = 0)",
                        "$Act = '%s'; $Key = '%s'; $X = %d; $Y = %d" % (act, key, x, y))
    r = job("ginput", body, 60)
    if "ABORT" in r or "__EXIT__ 0" not in r:
        raise SystemExit("客户机内输入被放弃：" + r[-300:])
    return r


def click(x, y):
    if INPUT == "agent":
        ginput("click", x=x, y=y)
        return
    vnc("move", x, y, "pause", "0.3", "mousedown", "1", "pause", "0.2", "mouseup", "1")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    cmd = sys.argv[1]
    if cmd == "run":
        body = open(sys.argv[3], encoding="ascii").read()
        print(job(sys.argv[2], body, int(sys.argv[4]) if len(sys.argv) > 4 else 180))
    elif cmd == "shot":
        print(shot(sys.argv[2]))


def nv(steps, wait=300):
    """real input inside the guest (jobs/nv.ps1): steps separated by | e.g. "click 100 200|drag 1 2 3 4|shot a" """
    body = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "jobs", "nv.ps1"), encoding="ascii").read()
    r = job("nv", body.replace("__STEPS__", steps.replace("|", "\n")), wait)
    for line in steps.split("|"):
        if line.strip().startswith("shot "):
            n = line.split()[1]
            src = os.path.join(STAGE, "shot_%s.png" % n)
            if os.path.exists(src):
                small = src[:-4] + "_s.png"
                subprocess.run([PY, "-c", "from PIL import Image;im=Image.open(r'%s');im.thumbnail((1600,1600));im.save(r'%s')" % (src, small)])
    return r
