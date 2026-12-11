# -*- coding: utf-8 -*-
"""StageKeep x ZRemesher field test (Claude Code, 2026-12-11).

  python zr_test.py make     write kit to ./kit (meshes + SKZR.txt test plugin, VM paths C:/SKZR/)
  python zr_test.py check    classify ./out/*.obj against the Home / Target poses

The test plugin contains the real StageKeep routines (generate_plugin.build, en 2025) with the
message box replaced by a log line, plus ZPlugin:SKZR:Run (Ctrl+Shift+4) which runs every case:
for each case it loads a fresh PolySphere, imports the test blob, stores Home + Target the
normal way, optionally moves to Target / deforms, then ZRemesher (or DynaMesh) with or without
Remember/Restore, and exports: before, after, after Switch Stage, after Switch Stage again.
"""
import math, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.join(HERE, "kit")
OUT = os.path.join(HERE, "out")
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
import generate_plugin as gp

VM = "C:/SKZR/"


def rot(axis, ang):
    x, y, z = np.array(axis, float) / np.linalg.norm(axis)
    c, s = math.cos(ang), math.sin(ang); C = 1 - c
    return np.array([[c + x*x*C, x*y*C - z*s, x*z*C + y*s],
                     [y*x*C + z*s, c + y*y*C, y*z*C - x*s],
                     [z*x*C - y*s, z*y*C + x*s, c + z*z*C]])


POSE = {"home": (np.eye(3), np.zeros(3)),
        "target": (rot((0.3, 1, 0.2), 1.1), np.array([2.6, 1.2, -1.8])),
        "target2": (np.eye(3), np.array([0.0, 1.5, -1.0]))}


def half(nu=20, nv=20):
    """open half shell x>=0 (edge exactly on x=0), asymmetric top/bottom and front/back"""
    def f(th, a):
        p = np.array([1.2 * math.sin(th) * math.cos(a), 0.8 * math.cos(th), 0.6 * math.sin(th) * math.sin(a)])
        b = 0.35 * math.exp(-((th - 0.9) ** 2 + (a - 0.6) ** 2) * 6) + 0.2 * math.exp(-((th - 2.2) ** 2 + (a + 0.9) ** 2) * 8)
        q = p * (1 + b)
        if abs(abs(a) - math.pi / 2) < 1e-9:
            q[0] = 0.0
        return q
    V, idx = [], {}
    for j in range(1, nv):
        for i in range(nu + 1):
            idx[i, j] = len(V); V.append(f(math.pi * j / nv, -math.pi / 2 + math.pi * i / nu))
    top = len(V); V.append(f(0, 0)); bot = len(V); V.append(f(math.pi, 0))
    V[top][0] = 0.0; V[bot][0] = 0.0
    F = []
    for i in range(nu):
        F.append([top, idx[i + 1, 1], idx[i, 1]])
        for j in range(1, nv - 1):
            F.append([idx[i, j], idx[i + 1, j], idx[i + 1, j + 1], idx[i, j + 1]])
        F.append([bot, idx[i, nv - 1], idx[i + 1, nv - 1]])
    # ZBrush 2025 Mirror And Weld keeps the -X side (a +X half gives "no polygons"), so use x<=0
    return mirx(np.array(V)), [fc[::-1] for fc in F]


def mirx(V):
    return V * np.array([-1.0, 1.0, 1.0])


def blob(nu, nv):
    """closed asymmetric blob (ellipsoid + two bumps), quads + pole tris"""
    def f(th, a):
        p = np.array([1.2 * math.sin(th) * math.cos(a), 0.8 * math.cos(th), 0.6 * math.sin(th) * math.sin(a)])
        b = 0.35 * math.exp(-((th - 0.9) ** 2 + (a - 0.6) ** 2) * 6) + 0.2 * math.exp(-((th - 2.2) ** 2 + (a + 2.0) ** 2) * 8)
        return p * (1 + b)
    V, idx = [], {}
    for j in range(1, nv):
        for i in range(nu):
            idx[i, j] = len(V); V.append(f(math.pi * j / nv, -math.pi + 2 * math.pi * i / nu))
    top = len(V); V.append(f(0, 0)); bot = len(V); V.append(f(math.pi, 0))
    F = []
    for i in range(nu):
        i1 = (i + 1) % nu
        F.append([top, idx[i1, 1], idx[i, 1]])
        for j in range(1, nv - 1):
            F.append([idx[i, j], idx[i1, j], idx[i1, j + 1], idx[i, j + 1]])
        F.append([bot, idx[i, nv - 1], idx[i1, nv - 1]])
    return np.array(V), F


def apply(pose, V):
    R, t = POSE[pose]
    return V @ R.T + t


def write_obj(path, V, F):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", newline="\n") as f:
        for p in V:
            f.write("v %.6f %.6f %.6f\n" % tuple(p))
        for fc in F:
            f.write("f " + " ".join(str(i + 1) for i in fc) + "\n")


def read_obj(path):
    V = []
    with open(path) as f:
        for line in f:
            if line.startswith("v "):
                V.append([float(t) for t in line.split()[1:4]])
    return np.array(V)


# ---------------------------------------------------------------- test ZScript
# case table: name, start stage (H/T), extra (none/inflate), op (zr/dyna), plugin (0/1)
CASES = [
    ("c1_H_zr_plain",    "H", "none",    "zr",   0),
    ("c2_T_zr_plain",    "T", "none",    "zr",   0),
    ("c3_H_zr_plugin",   "H", "none",    "zr",   1),
    ("c4_T_zr_plugin",   "T", "none",    "zr",   1),
    ("c5_H_sculpt_zr_plain",  "H", "inflate", "zr", 0),
    ("c6_H_sculpt_zr_plugin", "H", "inflate", "zr", 1),
    ("c7_H_dyna_plain",  "H", "none",    "dyna", 0),
    ("c8_T_sculpt_zr_plugin", "T", "inflate", "zr", 1),
]

# round 2: things other than a plain ZRemesher
CASES2 = [
    ("d1_H_weld_plain",      "H", "none",   "weld",  0),
    ("d2_H_dup_zr",          "H", "none",   "dupzr", 0),
    ("d3_H_divide_switch",   "H", "divide", "none",  0),
    ("d4_H_divide_delzr",    "H", "divide", "delzr", 0),
    ("d5_T_divide_delzr",    "T", "divide", "delzr", 0),
    ("d6_H_move_switch",     "H", "move",   "none",  0),
    ("d7_H_move_zr",         "H", "move",   "zr",    0),
    ("d8_T_weld_plugin",     "T", "none",   "weld",  2),
]

# round 3: retopo done outside ZBrush and imported back into the same SubTool
CASES3 = [
    ("e1_H_import_plain",  "H", "none", "imp", 0),
    ("e2_H_import_plugin", "H", "none", "imp", 1),
    ("e3_T_import_plain",  "T", "none", "imp", 0),
    ("e4_T_import_plugin", "T", "none", "imp", 1),
]
CASES4 = [
    ("f1_T_import_homefile",   "T", "none", "wrongimp", 0),
    ("f2_H_import_targetfile", "H", "none", "wrongimp", 0),
]
# round 5: half model (open edge on x=0) + Mirror And Weld; target2 = moved only along Y/Z
# extra: "half" = Target is rotated+moved (POSE target), "halfty" = Target only moved up/back
CASES5 = [
    ("g1_H_mw_plain",     "H", "half",   "weld", 0),
    ("g2_T_mw_plain",     "T", "half",   "weld", 0),
    ("g3_H_mw_plugin",    "H", "half",   "weld", 2),
    ("g4_T_mw_plugin",    "T", "half",   "weld", 2),
    ("g5_H_mw_remember",  "H", "half",   "weld", 1),
    ("g6_T_mw_remember",  "T", "half",   "weld", 1),
    ("g7_T_ty_mw_plain",  "T", "halfty", "weld", 0),
    ("g8_T_ty_mw_plugin", "T", "halfty", "weld", 2),
    ("g9_H_ty_mw_plugin", "H", "halfty", "weld", 2),
]
# round 6: plugin weld after the fix (always weld at Home)
CASES6 = [
    ("h1_H_mw_plugin",     "H", "half",   "weld", 2),
    ("h2_T_mw_plugin",     "T", "half",   "weld", 2),
    ("h3_T_ty_mw_plugin",  "T", "halfty", "weld", 2),
    ("h4_T_moved_mw_plugin", "T", "halfmv", "weld", 2),
    ("h5_T_mw_plain",      "T", "half",   "weld", 0),
]
# ZBrush 2022 subset
CASES22 = [c for c in CASES if c[0][:2] in ("c1", "c2", "c3", "c4")] +           [c for c in CASES2 if c[0][:2] in ("d2", "d4", "d6")] + CASES3

TEST = r'''
// ================================================================ SKZR test harness
[IConfig,__VER__]
[VarDef,ZQOFF,0]
[VarDef,ZQLL,0]
[VarDef,ZQSTART,""]
[VarDef,ZQEXTRA,""]
[VarDef,ZQOP,""]
[VarDef,ZQPLUG,0]
[VarDef,ZQCN,""]
[VarDef,ZQLINE,""]
[VarDef,ZQF,""]
[VarDef,ZQSW,0]
[VarDef,ZQT0,0]
[RoutineDef,ZQLog,
  [VarSet,ZQLL,[StrLength,#ZQLINE]]
  [MemWriteString,ZQMEM,#ZQLINE,ZQOFF,0]
  [VarSet,ZQOFF,(ZQOFF+ZQLL)]
  [MemWriteString,ZQMEM,[StrFromAsc,10],ZQOFF,0]
  [VarSet,ZQOFF,(ZQOFF+1)]
  [MemSaveToFile,ZQMEM,"C:/SKZR/out/log.txt",1]
]
'''

TEST2 = r'''
// export the selected SubTool (only one SubTool in these tests) as <case>_<ZQF>.obj
[RoutineDef,ZQExp,
  [If,[IExists,"Tool:Export:QUD"],[ISet,"Tool:Export:QUD",1]]
  [If,[IExists,"Tool:Export:TRI"],[ISet,"Tool:Export:TRI",0]]
  [VarSet,ZQLINE,[StrMerge,"C:/SKZR/out/",#ZQCN,"_",#ZQF,".obj"]]
  [If,[FileExists,#ZQLINE],[FileDelete,#ZQLINE]]
  [FileNameSetNext,#ZQLINE]
  [IPress,"Tool:Export"]
  [VarSet,ZQLINE,[StrMerge,"  ",#ZQF," pts=",[Mesh3DGet,0]," sw=",[IsEnabled,"Tool:Geometry:Switch Stage"]]][RoutineCall,ZQLog]
]
[RoutineDef,ZQImp,
  [FileNameSetNext,#ZQLINE]
  [IPress,"Tool:Import"]
]
[RoutineDef,ZQSetup,
  [FileNameSetNext,"C:/SKZR/PolySphere.ZTL"]
  [IPress,"Tool:Load Tool"]
  [CanvasClick,700,500,900,700]
  [If,([IGet,"Transform:Edit"]=0),[IPress,"Transform:Edit"]]
  [If,([IGetMax,"Tool:Geometry:SDiv"]>1),[ISet,"Tool:Geometry:SDiv",1][IPress,"Tool:Geometry:Del Higher"]]
  [If,[IExists,"Tool:Import:Weld"],[ISet,"Tool:Import:Weld",0]]
  [If,[IExists,"Tool:Import:Tri2Quad"],[ISet,"Tool:Import:Tri2Quad",0]]
  [If,([StrFind,"half",#ZQEXTRA]=0),[VarSet,ZQLINE,"C:/SKZR/in/half/Blob.obj"],[VarSet,ZQLINE,"C:/SKZR/in/Blob.obj"]]
  [RoutineCall,ZQImp]
  [IPress,"Tool:Geometry:Home Stage"]
  [VarSet,ZQLINE,"C:/SKZR/in/target/Blob.obj"]
  [If,([StrFind,"half",#ZQEXTRA]=0),[VarSet,ZQLINE,"C:/SKZR/in/halfT/Blob.obj"]]
  [If,([StrFind,"halfty",#ZQEXTRA]=0),[VarSet,ZQLINE,"C:/SKZR/in/halfT2/Blob.obj"]]
  [RoutineCall,ZQImp]
  [IPress,"Tool:Geometry:Target Stage"]
  // back to Home through the stage system, like a user would
  [IPress,"Tool:Geometry:Switch Stage"]
  [If,([StrFind,"T",#ZQSTART]=0),[IPress,"Tool:Geometry:Switch Stage"]]
  [If,([StrFind,"inflate",#ZQEXTRA]=0),
    [If,[IExists,"Tool:Deformation:Inflate"],[ISet,"Tool:Deformation:Inflate",8]]
  ]
  [If,([StrFind,"divide",#ZQEXTRA]=0),
    [IPress,"Tool:Geometry:Divide"][IPress,"Tool:Geometry:Divide"]
    [VarSet,ZQLINE,[StrMerge,"  divided sdiv=",[IGet,"Tool:Geometry:SDiv"],"/",[IGetMax,"Tool:Geometry:SDiv"]]][RoutineCall,ZQLog]
  ]
  [If,([StrFind,"halfmv",#ZQEXTRA]=0),[ISet,"Tool:Deformation:Offset",50]]
  [If,([StrFind,"move",#ZQEXTRA]=0),
    [ISet,"Tool:Deformation:Offset",50]
  ]
]
[RoutineDef,ZQZR,
  [If,[IExists,"Tool:Geometry:ZRemesher:Target Polygons Count"],[ISet,"Tool:Geometry:ZRemesher:Target Polygons Count",1]]
  [If,[IExists,"Tool:Geometry:Target Polygons Count"],[ISet,"Tool:Geometry:Target Polygons Count",1]]
  [If,[IExists,"Tool:Geometry:ZRemesher:ZRemesher"],
    [IPress,"Tool:Geometry:ZRemesher:ZRemesher"]
  ,
    [IPress,"Tool:Geometry:ZRemesher"]
  ]
]
[RoutineDef,ZQRetopo,
  [If,([StrFind,"zr",#ZQOP]=0),[RoutineCall,ZQZR]]
  [If,([StrFind,"dyna",#ZQOP]=0),
    [If,[IExists,"Tool:Geometry:DynaMesh:Resolution"],[ISet,"Tool:Geometry:DynaMesh:Resolution",64]]
    [IPress,"Tool:Geometry:DynaMesh:DynaMesh"]
    [If,[IGet,"Tool:Geometry:DynaMesh:DynaMesh"],[IUnPress,"Tool:Geometry:DynaMesh:DynaMesh"]]
  ]
  [If,([StrFind,"weld",#ZQOP]=0),[IPress,"Tool:Geometry:Mirror And Weld"]]
  [If,([StrFind,"delzr",#ZQOP]=0),
    [ISet,"Tool:Geometry:SDiv",[IGetMax,"Tool:Geometry:SDiv"]]
    [IPress,"Tool:Geometry:Del Lower"]
    [VarSet,ZQLINE,[StrMerge,"  del lower sdiv max=",[IGetMax,"Tool:Geometry:SDiv"]," sw=",[IsEnabled,"Tool:Geometry:Switch Stage"]]][RoutineCall,ZQLog]
    [RoutineCall,ZQZR]
  ]
  [If,([StrFind,"wrongimp",#ZQOP]=0),
    [If,([StrFind,"T",#ZQSTART]=0),[VarSet,ZQLINE,"C:/SKZR/in/retopoH/Blob.obj"],[VarSet,ZQLINE,"C:/SKZR/in/retopoT/Blob.obj"]]
    [RoutineCall,ZQImp]
  ]
  [If,([StrFind,"imp",#ZQOP]=0),
    [If,([StrFind,"T",#ZQSTART]=0),[VarSet,ZQLINE,"C:/SKZR/in/retopoT/Blob.obj"],[VarSet,ZQLINE,"C:/SKZR/in/retopoH/Blob.obj"]]
    [RoutineCall,ZQImp]
  ]
  [If,([StrFind,"dupzr",#ZQOP]=0),
    [IPress,"Tool:SubTool:Duplicate"]
    [VarSet,ZQSW,[SubToolGetActiveIndex]]
    [VarSet,ZQLINE,[StrMerge,"  duplicated active=",ZQSW," count=",[SubToolGetCount]," sw(copy)=",[IsEnabled,"Tool:Geometry:Switch Stage"]]][RoutineCall,ZQLog]
    [SubToolSetStatus,0,([SubToolGetStatus,0]&(255-1))]
    [SubToolSelect,ZQSW]
    [RoutineCall,ZQZR]
  ]
]
[RoutineDef,ZQCase,
  [VarSet,ZQLINE,[StrMerge,"CASE ",#ZQCN," start=",#ZQSTART," extra=",#ZQEXTRA," op=",#ZQOP," plugin=",ZQPLUG]][RoutineCall,ZQLog]
  [RoutineCall,ZQSetup]
  [VarSet,ZQF,"0before"][RoutineCall,ZQExp]
  [If,(ZQPLUG=2),[RoutineCall,SKDoWeld]]
  [If,(ZQPLUG=1),
    [RoutineCall,SKDoSave]
    [VarSet,ZQLINE,[StrMerge,"  remember ok=",SKOK," code=",#SKCODE]][RoutineCall,ZQLog]
  ]
  [If,(ZQPLUG<2),[RoutineCall,ZQRetopo]]
  [VarSet,ZQF,"1after"][RoutineCall,ZQExp]
  [If,(ZQPLUG=1),
    [RoutineCall,SKDoLoad]
    [VarSet,ZQLINE,[StrMerge,"  restore ok=",SKOK," pose=",#SKPOSE," def=",SKDEF," code=",#SKCODE]][RoutineCall,ZQLog]
    [VarSet,ZQF,"2restored"][RoutineCall,ZQExp]
  ]
  [If,[IsEnabled,"Tool:Geometry:Switch Stage"],
    [IPress,"Tool:Geometry:Switch Stage"]
    [VarSet,ZQF,"3switch1"][RoutineCall,ZQExp]
    [IPress,"Tool:Geometry:Switch Stage"]
    [VarSet,ZQF,"4switch2"][RoutineCall,ZQExp]
  ,
    [VarSet,ZQLINE,"  switch stage disabled"][RoutineCall,ZQLog]
  ]
  [If,[IExists,"Tool:SubTool:All To Home"],
    [IPress,"Tool:SubTool:All To Home"]
    [VarSet,ZQF,"5allhome"][RoutineCall,ZQExp]
    [IPress,"Tool:SubTool:All To Target"]
    [VarSet,ZQF,"6alltarget"][RoutineCall,ZQExp]
  ]
]
[RoutineDef,ZQAll,
  [MemDelete,ZQMEM][MemCreate,ZQMEM,200000,0][VarSet,ZQOFF,0]
  [VarSet,ZQLINE,[StrMerge,"START ver=",[ZBrushInfo,0]]][RoutineCall,ZQLog]
__CASES__
  [VarSet,ZQLINE,"DONE"][RoutineCall,ZQLog]
]
[ISubPalette,"ZPlugin:SKZR"]
[IButton,"ZPlugin:SKZR:Run","test",[IShowActions,0][IConfig,__VER__][RoutineCall,ZQAll],0,1,CTRL+SHIFT+'4']
'''

NOTE_OLD = '''[RoutineDef,SKNote,
  [NoteIButton,#M_OK,,,,,,,,,0xffffff,,,]
  [VarSet,SKANS,[Note,#SKMSG,,,0x1f1f1f,,600,,,,,,]]
]'''
NOTE_NEW = '''[RoutineDef,SKNote,
  [VarSet,ZQLINE,[StrMerge,"  NOTE: ",#SKMSG]][RoutineCall,ZQLog]
  [VarSet,SKANS,1]
]'''


def make(cases=None, ver="2025"):
    cases = cases or CASES
    V, F = blob(40, 20)
    write_obj(os.path.join(KIT, "in", "Blob.obj"), apply("home", V), F)
    write_obj(os.path.join(KIT, "in", "target", "Blob.obj"), apply("target", V), F)
    src = gp.build(ver, "en").replace("__VER__", ver)
    Vr, Fr = blob(30, 15)
    write_obj(os.path.join(KIT, "in", "retopoH", "Blob.obj"), apply("home", Vr), Fr)
    write_obj(os.path.join(KIT, "in", "retopoT", "Blob.obj"), apply("target", Vr), Fr)
    Vh, Fh = half()
    write_obj(os.path.join(KIT, "in", "half", "Blob.obj"), apply("home", Vh), Fh)
    write_obj(os.path.join(KIT, "in", "halfT", "Blob.obj"), apply("target", Vh), Fh)
    write_obj(os.path.join(KIT, "in", "halfT2", "Blob.obj"), apply("target2", Vh), Fh)
    src = src.split("// ------------------------------------------------------------------ UI")[0]
    assert NOTE_OLD in src
    src = src.replace(NOTE_OLD, NOTE_NEW)
    lines = []
    for name, st, ex, op, pl in cases:
        lines.append('  [VarSet,ZQCN,"%s"][VarSet,ZQSTART,"%s"][VarSet,ZQEXTRA,"%s"][VarSet,ZQOP,"%s"][VarSet,ZQPLUG,%d][RoutineCall,ZQCase]'
                     % (name, st, ex, op, pl))
    txt = (TEST + src + TEST2.replace("__CASES__", "\n".join(lines))).replace("__VER__", ver)
    txt.encode("ascii")
    assert txt.count("[") == txt.count("]")
    with open(os.path.join(KIT, "zz_SKZR.txt"), "w", encoding="ascii", newline="\r\n") as f:
        f.write(txt)
    print("kit written", len(V), "verts,", len(txt), "bytes")


# ---------------------------------------------------------------- check
def check():
    from scipy.spatial import cKDTree
    Vd, _ = blob(400, 200)
    trees = {p: cKDTree(apply(p, Vd)) for p in POSE}
    log = open(os.path.join(OUT, "log.txt"), "rb").read().replace(b"\0", b"").decode("utf-8", "replace")
    print(log)
    names = sorted(f[:-4] for f in os.listdir(OUT) if f.endswith(".obj"))
    for n in names:
        P = read_obj(os.path.join(OUT, n + ".obj"))
        d = {p: trees[p].query(P)[0] for p in POSE}
        res = {p: (np.median(d[p]), np.max(d[p])) for p in POSE}
        best = min(res, key=lambda p: res[p][0])
        other = res["target" if best == "home" else "home"][0]
        tag = best.upper() if res[best][0] < 0.03 else (("near " + best.upper() + " (shape changed)") if res[best][0] < 0.3 * other else "LOST(neither)")
        print("%-34s pts=%5d  home med/max=%.4f/%.4f  target med/max=%.4f/%.4f  -> %s"
              % (n, len(P), res["home"][0], res["home"][1], res["target"][0], res["target"][1], tag))


def check5():
    """half-model cases: compare each export with full / half / wrongly-mirrored references"""
    from scipy.spatial import cKDTree
    Vd, _ = half()
    refs = {"HOME_full": np.vstack([Vd, mirx(Vd)]), "HOME_half": Vd}
    for p in ("target", "target2"):
        H = apply(p, Vd)
        refs[p.upper() + "_full"] = apply(p, np.vstack([Vd, mirx(Vd)]))
        refs[p.upper() + "_half"] = H
        refs[p.upper() + "_mirroredAtWorldX"] = np.vstack([H, mirx(H)])
    trees = {k: cKDTree(v) for k, v in refs.items()}
    log = open(os.path.join(OUT, "log.txt"), "rb").read().replace(b"\0", b"").decode("utf-8", "replace")
    print(log)
    for n in sorted(f[:-4] for f in os.listdir(OUT) if f.endswith(".obj")):
        P = read_obj(os.path.join(OUT, n + ".obj"))
        tp = cKDTree(P)
        sc = {}
        for k in refs:
            a = np.max(trees[k].query(P)[0]); b = np.max(tp.query(refs[k])[0])
            sc[k] = (max(a, b), a)
        best = min(sc, key=lambda k: sc[k][0])
        tag = best if sc[best][0] < 0.002 else "?? " + best
        print("%-30s pts=%5d  best=%-28s med=%.4f max=%.4f" % (n, len(P), tag, sc[best][0], sc[best][1]))


if __name__ == "__main__":
    if sys.argv[1] == "make5":
        make(CASES5, sys.argv[2] if len(sys.argv) > 2 else "2025"); sys.exit()
    if sys.argv[1] == "make6":
        make(CASES6, sys.argv[2] if len(sys.argv) > 2 else "2025"); sys.exit()
    if sys.argv[1] == "check5":
        check5(); sys.exit()
    {"make": make, "make2": lambda: make(CASES2), "make3": lambda: make(CASES3), "make22": lambda: make(CASES22, "2022"), "make4": lambda: make(CASES4, "2022"), "check": check}[sys.argv[1]]()
