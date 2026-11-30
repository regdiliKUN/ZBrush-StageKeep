# -*- coding: utf-8 -*-
"""Offline test of StageKeepEngine.exe without ZBrush.

A half "part" (x >= 0) has a Home pose and a Target pose (rotate + move + scale).
The user is looking at the Home pose, mirrors and welds it (whole part, new topology),
the engine must place the welded mesh exactly at both poses.
Run:  python tests/test_engine.py
"""
import math
import os
import random
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
EXE = os.path.join(HERE, "..", "engine", "StageKeepEngine.exe")


def rot(axis, ang):
    x, y, z = axis
    n = math.sqrt(x * x + y * y + z * z)
    x, y, z = x / n, y / n, z / n
    c, s = math.cos(ang), math.sin(ang)
    C = 1 - c
    return [[c + x * x * C, x * y * C - z * s, x * z * C + y * s],
            [y * x * C + z * s, c + y * y * C, y * z * C - x * s],
            [z * x * C - y * s, z * y * C + x * s, c + z * z * C]]


def apply(pose, p):
    R, s, t = pose
    return [s * sum(R[i][k] * p[k] for k in range(3)) + t[i] for i in range(3)]


def write_obj(path, verts, faces, extra=True):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", newline="\n") as f:
        f.write("#\n# ZBrush style header\n#\n")
        for v in verts:
            f.write("v %.6f %.6f %.6f\n" % tuple(v))
        if extra:
            f.write("vt 0.5 0.5\n")
            f.write("g Body\n")
        for fc in faces:
            f.write("f " + " ".join(str(i + 1) for i in fc) + "\n")


def read_verts(path):
    out = []
    with open(path) as f:
        for line in f:
            if line.startswith("v "):
                out.append([float(t) for t in line.split()[1:4]])
    return out


def grid(xs, ys, z_of):
    verts, faces = [], []
    for j, y in enumerate(ys):
        for i, x in enumerate(xs):
            verts.append([x, y, z_of(x, y)])
    w = len(xs)
    for j in range(len(ys) - 1):
        for i in range(w - 1):
            a = j * w + i
            faces.append([a, a + 1, a + w + 1, a + w])
    return verts, faces


def run_case(base, name, planar, deform):
    random.seed(1)
    zf = (lambda x, y: 0.0) if planar else (lambda x, y: 0.3 * math.sin(3 * x) + 0.2 * y * y)
    xs = [i / 10 for i in range(0, 11)]          # half: x >= 0
    xs_full = [-x for x in reversed(xs[1:])] + xs  # after mirror + weld
    ys = [j / 8 for j in range(9)]
    half, hf = grid(xs, ys, zf)
    full, ff = grid(xs_full, ys, zf)

    home = ([[1, 0, 0], [0, 1, 0], [0, 0, 1]], 1.0, [0, 0, 0])
    target = (rot((0.3, 1, 0.2), 1.1), 1.25, [5.0, -2.0, 3.5])

    cur_v = [apply(home, p) for p in half]
    home_v = cur_v
    targ_v = [apply(target, p) for p in half]
    if deform:
        targ_v = [[p[0], p[1], p[2] + 0.2 * p[0] * p[0]] for p in targ_v]
    weld_v = [apply(home, p) for p in full]

    for sub, v, f in (("cur", cur_v, hf), ("home", home_v, hf), ("target", targ_v, hf), ("weld", weld_v, ff)):
        write_obj(os.path.join(base, sub, name + ".obj"), v, f)
    with open(os.path.join(base, "job.txt"), "w", encoding="utf-8", newline="\n") as f:
        f.write("mode=apply\nname=%s\nend=1\n" % name)

    subprocess.run([EXE, base], check=True)
    rep = open(os.path.join(base, "report.txt"), encoding="utf-8").read().strip()

    outH = read_verts(os.path.join(base, "outH", name + ".obj"))
    outT = read_verts(os.path.join(base, "outT", name + ".obj"))
    expH = [apply(home, p) for p in full]
    expT = [apply(target, p) for p in full]
    eH = max(math.dist(a, b) for a, b in zip(outH, expH))
    eT = max(math.dist(a, b) for a, b in zip(outT, expT))
    # non-vertex lines must be untouched
    src = [l for l in open(os.path.join(base, "weld", name + ".obj")) if not l.startswith("v ")]
    dst = [l for l in open(os.path.join(base, "outT", name + ".obj")) if not l.startswith("v ")]
    return rep, eH, eT, src == dst, len(outT) == len(full)


def main():
    base = tempfile.mkdtemp(prefix="sk_test_")
    ok = True
    try:
        for name, planar, deform, want in (("Body", False, False, "SK_OK 0 H"),
                                           ("Plate", True, False, "SK_OK 0 H"),
                                           ("身体", False, False, "SK_OK 0 H"),
                                           ("Bent", False, True, "SK_OK 1 H")):
            rep, eH, eT, same, cnt = run_case(base, name, planar, deform)
            good = rep == want and same and cnt and (deform or (eH < 1e-4 and eT < 1e-4))
            ok &= good
            print("%-6s report=%-8s errHome=%.2e errTarget=%.2e lines_kept=%s %s"
                  % (name, rep, eH, eT, same, "PASS" if good else "FAIL"))
        # missing input
        os.remove(os.path.join(base, "home", "Body.obj"))
        with open(os.path.join(base, "job.txt"), "w", newline="\n") as f:
            f.write("name=Body\n")
        subprocess.run([EXE, base], check=True)
        rep = open(os.path.join(base, "report.txt")).read().strip()
        print("missing home ->", rep, "PASS" if rep == "SK_ER NOHOME" else "FAIL")
        ok &= rep == "SK_ER NOHOME"
    finally:
        shutil.rmtree(base, ignore_errors=True)
    print("ALL PASS" if ok else "SOME FAILED")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
