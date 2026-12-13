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


def job(base, text):
    with open(os.path.join(base, "job.txt"), "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    subprocess.run([EXE, base], check=True)
    return open(os.path.join(base, "report.txt"), encoding="utf-8").read().strip()


def run_repose(base, name, sculpt):
    """New Target: H remembered, user turned the part on Target to N.
    ZBrush model (checked in the VM, 2025.0.1): a SubTool keeps one transform D (Home->Target);
    S.Paste copies D and marks the SubTool as on Home; Switch from Home applies D."""
    zf = lambda x, y: 0.3 * math.sin(3 * x) + 0.2 * y * y
    xs = [i / 10 - 0.5 for i in range(11)]
    ys = [j / 8 for j in range(9)]
    part, pf = grid(xs, ys, zf)
    H = [apply(([[1, 0, 0], [0, 1, 0], [0, 0, 1]], 1.0, [0, 0, 0]), p) for p in part]
    turn = (rot((0.2, 1, 0.4), 0.8), 1.0, [1.5, 3.0, -2.0])
    N = [apply(turn, p) for p in H]
    if sculpt:
        N = [[p[0], p[1], p[2] + 0.002 * math.sin(7 * p[0])] for p in N]
    write_obj(os.path.join(base, "rp", "home", name + ".obj"), H, pf)
    write_obj(os.path.join(base, "rp", "new", name + ".obj"), N, pf)
    rep = job(base, "mode=repose\nsub=rp/\nname=%s\nend=1\n" % name)
    if not rep.startswith("SK_OK"):
        return rep, 9, 9, ""
    x0 = read_verts(os.path.join(base, "rp", "t0", "SK_tmp.obj"))
    x1 = read_verts(os.path.join(base, "rp", "t1", "SK_tmp.obj"))
    x2 = read_verts(os.path.join(base, "rp", "t2", "SK_tmp.obj"))

    # ZBrush's D from a helper = rigid fit Home->Target of its points; recover it exactly from
    # 4 corners (the box is not planar): solve p' = A p + t with the first 4 points
    def solve(src, dst):
        import itertools
        # affine from 4 point pairs (exact for a rigid map)
        M = [[src[i][0] - src[0][0], src[i][1] - src[0][1], src[i][2] - src[0][2]] for i in (1, 2, 4)]
        D = [[dst[i][0] - dst[0][0], dst[i][1] - dst[0][1], dst[i][2] - dst[0][2]] for i in (1, 2, 4)]
        # A = D^T * inv(M^T)
        def inv3(m):
            a, b, c = m[0]; d, e, f = m[1]; g, h, i = m[2]
            det = a * (e * i - f * h) - b * (d * i - f * g) + c * (d * h - e * g)
            return [[(e * i - f * h) / det, (c * h - b * i) / det, (b * f - c * e) / det],
                    [(f * g - d * i) / det, (a * i - c * g) / det, (c * d - a * f) / det],
                    [(d * h - e * g) / det, (b * g - a * h) / det, (a * e - b * d) / det]]
        MT = [list(r) for r in zip(*M)]
        DT = [list(r) for r in zip(*D)]
        iMT = inv3(MT)
        A = [[sum(DT[r][k] * iMT[k][c] for k in range(3)) for c in range(3)] for r in range(3)]
        t = [dst[0][r] - sum(A[r][k] * src[0][k] for k in range(3)) for r in range(3)]
        return lambda p: [sum(A[r][k] * p[k] for k in range(3)) + t[r] for r in range(3)]

    D1 = solve(x0, x1)
    D2 = solve(x0, x2)
    atH = [D1(p) for p in N]          # paste D1 on the part at N, Switch Stage
    atN = [D2(p) for p in atH]        # paste D2 on it at H, Switch Stage
    eH = max(math.dist(a, b) for a, b in zip(atH, H))
    eN = max(math.dist(a, b) for a, b in zip(atN, N))
    # verify mode: vn = at N, vh = after Switch = D2^-1(N)
    write_obj(os.path.join(base, "rp", "vn", name + ".obj"), atN, pf)
    write_obj(os.path.join(base, "rp", "vh", name + ".obj"), atH, pf)
    ver = job(base, "mode=verify\nsub=rp/\nname=%s\nend=1\n" % name)
    return rep, eH, eN, ver


def main():
    base = tempfile.mkdtemp(prefix="sk_test_")
    ok = True
    try:
        rep = job(base, "mode=prep\nname=x\nend=1\n")
        good = rep == "SK_OK 0 N" and os.path.isdir(os.path.join(base, "rp", "t2"))
        print("prep ->", rep, "PASS" if good else "FAIL")
        ok &= good
        for name, sculpt, want in (("Head", False, "SK_OK 0 N"), ("头部", False, "SK_OK 0 N"), ("Sculpted", True, "SK_OK 1 N")):
            rep, eH, eN, ver = run_repose(base, name, sculpt)
            done = os.path.exists(os.path.join(base, "rp", "done", name + ".obj"))
            good = rep == want and ver == "SK_OK 0 OK" and done and (sculpt or (eH < 1e-6 and eN < 1e-6))
            ok &= good
            print("repose %-8s report=%-9s back-to-Home=%.1e new-Target=%.1e verify=%s %s"
                  % (name, rep, eH, eN, ver, "PASS" if good else "FAIL"))
        # same pose (user pressed Save without turning it) and no record
        xs = [i / 4 for i in range(5)]
        g, gf = grid(xs, xs, lambda x, y: x * y)
        write_obj(os.path.join(base, "rp", "home", "Same.obj"), g, gf)
        write_obj(os.path.join(base, "rp", "new", "Same.obj"), g, gf)
        rep = job(base, "mode=repose\nsub=rp/\nname=Same\nend=1\n")
        print("same pose ->", rep, "PASS" if rep == "SK_ER SAMEPOSE" else "FAIL")
        ok &= rep == "SK_ER SAMEPOSE"
        rep = job(base, "mode=repose\nsub=rp/\nname=Nothing\nend=1\n")
        print("no record ->", rep, "PASS" if rep == "SK_ER NOREC" else "FAIL")
        ok &= rep == "SK_ER NOREC"
        # which with sub=rp/
        for d in ("cur", "home", "target"):
            write_obj(os.path.join(base, "rp", d, "W.obj"), g if d != "target" else [[p[0] + 3, p[1], p[2]] for p in g], gf)
        rep = job(base, "mode=which\nsub=rp/\nname=W\nend=1\n")
        print("which rp/ ->", rep, "PASS" if rep == "SK_OK 0 H" else "FAIL")
        ok &= rep == "SK_OK 0 H"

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
