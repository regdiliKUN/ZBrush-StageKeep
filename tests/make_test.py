# -*- coding: utf-8 -*-
"""Builds the in-ZBrush test kit in C:/Users/Public/Documents/SKTest/ and checks results.

  python tests/make_test.py          write test OBJs + SKTest.txt (load it with ZScript > Load)
  python tests/make_test.py check    compare SKTest/check/*.obj with the expected poses

In ZBrush: ZPlugin > SKTest > Setup   -> 2 SubTools with Home/Target stages:
     PartA  half sphere (open at x=0), left at its Home pose   (to be mirrored + welded)
     PartB  small box, left at its Target pose                 (must not move)
  then run the plugin on PartA, then ZPlugin > SKTest > Check.
"""
import math
import os
import sys

ROOT = "C:/Users/Public/Documents/SKTest/"


def rot(axis, ang):
    x, y, z = axis
    n = math.sqrt(x * x + y * y + z * z)
    x, y, z = x / n, y / n, z / n
    c, s = math.cos(ang), math.sin(ang)
    C = 1 - c
    return [[c + x * x * C, x * y * C - z * s, x * z * C + y * s],
            [y * x * C + z * s, c + y * y * C, y * z * C - x * s],
            [z * x * C - y * s, z * y * C + x * s, c + z * z * C]]


POSES = {
    "PartA": {"home": ([[1, 0, 0], [0, 1, 0], [0, 0, 1]], 1.0, [0, 0, 0]),
              "target": (rot((0.2, 1, 0.3), 0.9), 1.0, [3.0, 1.5, -2.0])},
    "PartB": {"home": ([[1, 0, 0], [0, 1, 0], [0, 0, 1]], 1.0, [0, 0, 0]),
              "target": (rot((1, 0, 0), 0.7), 1.0, [-2.5, -1.0, 1.0])},
}


def apply(pose, p):
    R, s, t = pose
    return [s * sum(R[i][k] * p[k] for k in range(3)) + t[i] for i in range(3)]


def sphere(half):
    """UV sphere radius 1; half=True keeps x >= 0 (open boundary on x = 0)."""
    nu, nv = 24, 12   # around (longitude), pole to pole
    verts, idx = [], {}
    us = range(0, nu // 2 + 1) if half else range(nu)
    # longitude u: angle from +y? use angle around z axis so x = cos(a)
    for j in range(1, nv):
        th = math.pi * j / nv
        for i in us:
            a = -math.pi / 2 + 2 * math.pi * i / nu
            idx[(i, j)] = len(verts)
            verts.append([math.sin(th) * math.cos(a), math.cos(th), math.sin(th) * math.sin(a)])
    top = len(verts); verts.append([0, 1, 0])
    bot = len(verts); verts.append([0, -1, 0])
    faces = []
    ilist = list(us)
    pairs = list(zip(ilist[:-1], ilist[1:])) + ([] if half else [(ilist[-1], ilist[0])])
    for i0, i1 in pairs:
        faces.append([top, idx[(i1, 1)], idx[(i0, 1)]])
        for j in range(1, nv - 1):
            faces.append([idx[(i0, j)], idx[(i1, j)], idx[(i1, j + 1)], idx[(i0, j + 1)]])
        faces.append([bot, idx[(i0, nv - 1)], idx[(i1, nv - 1)]])
    return verts, faces


def box():
    v = [[x, y, z] for x in (-0.3, 0.3) for y in (-0.3, 0.3) for z in (-0.3, 0.3)]
    v = [[p[0] + 2.0, p[1], p[2]] for p in v]  # off to the side
    f = [[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]]
    return v, f


def write_obj(path, verts, faces):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", newline="\n") as f:
        for p in verts:
            f.write("v %.6f %.6f %.6f\n" % tuple(p))
        for fc in faces:
            f.write("f " + " ".join(str(i + 1) for i in fc) + "\n")


def read_verts(path):
    out = []
    with open(path) as f:
        for line in f:
            if line.startswith("v "):
                out.append([float(t) for t in line.split()[1:4]])
    return out


ZS = r'''
// SKTest - builds the StageKeep test scene and dumps the result. Test only.
[VarDef,TSI,0]
[VarDef,TSN,0]
[VarDef,TSIDX,0]
[VarDef,TSST,0]
[VarDef,TSOFF,0]
[VarDef,TSLEN,0]
[VarDef,TSSW,0]
[VarDef,TSSTAT(64)]
[VarDef,TSNAME,""]
[VarDef,TSLINE,""]
[VarDef,TSP,""]
[VarSet,TSP,"C:/Users/Public/Documents/SKTest/"]

[RoutineDef,TSImp,
  [FileNameSetNext,#TSLINE]
  [IPress,"Tool:Import"]
]

[RoutineDef,TSLog,
  [VarSet,TSLEN,[StrLength,#TSLINE]]
  [MemWriteString,TSM,#TSLINE,TSOFF,0]
  [VarSet,TSOFF,(TSOFF+TSLEN)]
  [MemWriteString,TSM,[StrFromAsc,10],TSOFF,0]
  [VarSet,TSOFF,(TSOFF+1)]
]

[RoutineDef,TSGetNm,
  [VarSet,TSNAME,[IGetTitle,"Tool:ItemInfo"]]
  [VarSet,TSLEN,[StrLength,#TSNAME]]
  [If,([StrExtract,#TSNAME,(TSLEN-1),(TSLEN-1)]=="."),[VarSet,TSNAME,[StrExtract,#TSNAME,0,(TSLEN-2)]]]
]

// export SubTool TSIDX alone to TSLINE
[RoutineDef,TSSolo,
  [VarSet,TSN,[SubToolGetCount]]
  [VarSet,TSI,0]
  [Loop,TSN,[VarSet,TSSTAT(TSI),[SubToolGetStatus,TSI]][VarInc,TSI]]
  [VarSet,TSI,0]
  [Loop,TSN,
    [VarSet,TSST,TSSTAT(TSI)]
    [If,(TSI=TSIDX),
      [If,((TSST&1)=0),[SubToolSetStatus,TSI,(TSST+1)]]
    ,
      [If,((TSST&1)=1),[SubToolSetStatus,TSI,(TSST-1)]]
    ]
    [VarInc,TSI]
  ]
  [SubToolSelect,TSIDX]
  [If,[FileExists,#TSLINE],[FileDelete,#TSLINE]]
  [FileNameSetNext,#TSLINE]
  [IPress,"Tool:Export"]
  [VarSet,TSI,0]
  [Loop,TSN,[SubToolSetStatus,TSI,TSSTAT(TSI)][VarInc,TSI]]
  [SubToolSelect,TSIDX]
]

[ISubPalette,"ZPlugin:SKTest"]

[IButton,"ZPlugin:SKTest:Setup","Build PartA (Home pose) + PartB (Target pose), both with stages",
  [IShowActions,0]
  [If,[IExists,"Tool:Export:QUD"],[ISet,"Tool:Export:QUD",1]]
  [If,[IExists,"Tool:Export:TRI"],[ISet,"Tool:Export:TRI",0]]
  [If,[IExists,"Tool:Export:MRG"],[ISet,"Tool:Export:MRG",0]]
  [If,[IExists,"Tool:Import:Weld"],[ISet,"Tool:Import:Weld",0]]
  // duplicate before any stage exists, so PartB starts clean
  [VarSet,TSLINE,[StrMerge,#TSP,"home/PartA.obj"]][RoutineCall,TSImp]
  [IPress,"Tool:SubTool:Duplicate"]
  [SubToolSelect,1]
  [VarSet,TSLINE,[StrMerge,#TSP,"home/PartB.obj"]][RoutineCall,TSImp]
  [IPress,"Tool:Geometry:Home Stage"]
  [VarSet,TSLINE,[StrMerge,#TSP,"target/PartB.obj"]][RoutineCall,TSImp]
  [IPress,"Tool:Geometry:Target Stage"]
  [SubToolSelect,0]
  [IPress,"Tool:Geometry:Home Stage"]
  [VarSet,TSLINE,[StrMerge,#TSP,"target/PartA.obj"]][RoutineCall,TSImp]
  [IPress,"Tool:Geometry:Target Stage"]
  // back to Home through the stage system (ZBrush remembers the current stage)
  [IPress,"Tool:Geometry:Switch Stage"]
,,1]

[IButton,"ZPlugin:SKTest:Check","Dump every SubTool now + switched stage to SKTest/check",
  [IShowActions,0]
  [MemDelete,TSM]
  [MemCreate,TSM,8192,0]
  [VarSet,TSOFF,0]
  [VarSet,TSIDX,0]
  [Loop,[SubToolGetCount],
    [SubToolSelect,TSIDX]
    [RoutineCall,TSGetNm]
    [VarSet,TSSW,[IsEnabled,"Tool:Geometry:Switch Stage"]]
    [VarSet,TSLINE,[StrMerge,#TSNAME," switch=",TSSW," home=",[IGet,"Tool:Geometry:Home Stage"]," target=",[IGet,"Tool:Geometry:Target Stage"]]]
    [RoutineCall,TSLog]
    [VarSet,TSLINE,[StrMerge,#TSP,"check/",#TSNAME,"_now.obj"]][RoutineCall,TSSolo]
    [If,TSSW,
      [IPress,"Tool:Geometry:Switch Stage"]
      [VarSet,TSLINE,[StrMerge,#TSP,"check/",#TSNAME,"_sw.obj"]][RoutineCall,TSSolo]
      [IPress,"Tool:Geometry:Switch Stage"]
    ]
    [VarInc,TSIDX]
  ]
  [MemResize,TSM,TSOFF]
  [MemSaveToFile,TSM,[StrMerge,#TSP,"check/log.txt"],1]
  [MemDelete,TSM]
,,1]
'''


def make():
    va, fa = sphere(True)
    vb, fb = box()
    for name, (v, f) in (("PartA", (va, fa)), ("PartB", (vb, fb))):
        for st in ("home", "target"):
            write_obj(ROOT + st + "/" + name + ".obj", [apply(POSES[name][st], p) for p in v], f)
    os.makedirs(ROOT + "check", exist_ok=True)
    with open(ROOT + "SKTest.txt", "w", newline="\r\n") as f:
        f.write(ZS)
    print("test kit written to", ROOT, " PartA verts", len(va), " full sphere verts", len(sphere(False)[0]))


def bbox_match(got, want):
    """Order-free check: every got point is near some wanted point and vice versa (small meshes)."""
    def one_way(a, b):
        return max(min(math.dist(p, q) for q in b) for p in a)
    return max(one_way(got, want), one_way(want, got))


def check():
    log = open(ROOT + "check/log.txt").read()
    print(log)
    vfull, _ = sphere(False)
    va, _ = sphere(True)
    vb, _ = box()
    ok = True
    exp = {
        "PartA_now": [apply(POSES["PartA"]["home"], p) for p in vfull],
        "PartA_sw": [apply(POSES["PartA"]["target"], p) for p in vfull],
        "PartB_now": [apply(POSES["PartB"]["target"], p) for p in vb],
        "PartB_sw": [apply(POSES["PartB"]["home"], p) for p in vb],
    }
    for key, want in exp.items():
        path = ROOT + "check/" + key + ".obj"
        if not os.path.exists(path):
            # ZBrush 2025 sometimes reports the SubTool name with a trailing dot ("PartA.")
            name, _, suffix = key.partition("_")
            path = ROOT + "check/" + name + "._" + suffix + ".obj"
        if not os.path.exists(path):
            print(key, "MISSING"); ok = False; continue
        got = read_verts(path)
        # ZBrush may export in its own scale/offset: compare after normalising with the matching file
        err = bbox_match(got, want)
        good = err < 1e-3 * 2
        ok &= good
        print("%-10s verts=%4d (want %4d)  maxErr=%.2e  %s" % (key, len(got), len(want), err, "PASS" if good else "FAIL"))
    print("ALL PASS" if ok else "SOME FAILED")


if __name__ == "__main__":
    check() if sys.argv[1:] == ["check"] else make()
