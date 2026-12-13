# -*- coding: utf-8 -*-
"""StageKeep: can the Target stage be re-stored after moving the SubTool? (Claude Code, 2026-12-13)

  python tgt_test.py make [2025|2022]   write kit to ./kit (Blob home/target/p3 + zz_SKZR.txt)
  python tgt_test.py check <outdir>     classify <outdir>/*.obj against the home / target / p3 poses

Each case: fresh PolySphere, Blob imported at Home -> Home Stage, at Target -> Target Stage,
Switch Stage to the start stage, then MOVE (p3 = Import the p3 pose, rot = Deformation Rotate 30),
then STORE (T = press Target Stage, H = press Home Stage), then export after each Switch Stage.
"""
import os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import zr_test as zt

KIT = zt.KIT

# name, start stage, move, store
CASES = [
    ("q1_T_p3_storeT",   "T", "p3",   "T"),
    ("q2_T_p3_none",     "T", "p3",   "none"),
    ("q3_T_rot_storeT",  "T", "rot",  "T"),
    ("q4_H_p3_storeH",   "H", "p3",   "H"),
    ("q5_H_p3_storeT",   "H", "p3",   "T"),
    ("q6_T_none_storeT", "T", "none", "T"),
    ("q7_H_none_storeT", "H", "none", "T"),
]

TESTX = r'''
[VarDef,ZQMOVE,""]
[VarDef,ZQSTORE,""]
[RoutineDef,ZQBtn,
  [VarSet,ZQLINE,[StrMerge,"  btn home=",[IsEnabled,"Tool:Geometry:Home Stage"]," target=",[IsEnabled,"Tool:Geometry:Target Stage"]," sw=",[IsEnabled,"Tool:Geometry:Switch Stage"]]]
  [If,[IExists,"Tool:Geometry:S.Copy"],[VarSet,ZQLINE,[StrMerge,#ZQLINE," scopy=",[IsEnabled,"Tool:Geometry:S.Copy"]]],[VarSet,ZQLINE,[StrMerge,#ZQLINE," scopy=none"]]]
  [If,[IExists,"Tool:Geometry:S.Paste"],[VarSet,ZQLINE,[StrMerge,#ZQLINE," spaste=",[IsEnabled,"Tool:Geometry:S.Paste"]]],[VarSet,ZQLINE,[StrMerge,#ZQLINE," spaste=none"]]]
  [RoutineCall,ZQLog]
]
[RoutineDef,ZQTCase,
  [VarSet,ZQLINE,[StrMerge,"CASE ",#ZQCN," start=",#ZQSTART," move=",#ZQMOVE," store=",#ZQSTORE]][RoutineCall,ZQLog]
  [VarSet,ZQEXTRA,"none"]
  [RoutineCall,ZQSetup]
  [RoutineCall,ZQBtn]
  [VarSet,ZQF,"0before"][RoutineCall,ZQExp]
  [If,([StrFind,"p3",#ZQMOVE]=0),[VarSet,ZQLINE,"C:/SKZR/in/p3/Blob.obj"][RoutineCall,ZQImp]]
  [If,([StrFind,"rot",#ZQMOVE]=0),[ISet,"Tool:Deformation:Rotate",30]]
  [VarSet,ZQF,"1moved"][RoutineCall,ZQExp]
  [If,([StrFind,"T",#ZQSTORE]=0),[IPress,"Tool:Geometry:Target Stage"]]
  [If,([StrFind,"H",#ZQSTORE]=0),[IPress,"Tool:Geometry:Home Stage"]]
  [RoutineCall,ZQBtn]
  [VarSet,ZQF,"2stored"][RoutineCall,ZQExp]
  [If,[IsEnabled,"Tool:Geometry:Switch Stage"],
    [IPress,"Tool:Geometry:Switch Stage"]
    [VarSet,ZQF,"3switch1"][RoutineCall,ZQExp]
    [IPress,"Tool:Geometry:Switch Stage"]
    [VarSet,ZQF,"4switch2"][RoutineCall,ZQExp]
  ,
    [VarSet,ZQLINE,"  switch stage disabled"][RoutineCall,ZQLog]
  ]
  [IPress,"Tool:SubTool:All To Home"]
  [VarSet,ZQF,"5allhome"][RoutineCall,ZQExp]
  [IPress,"Tool:SubTool:All To Target"]
  [VarSet,ZQF,"6alltarget"][RoutineCall,ZQExp]
]
'''


def make(ver="2025", cases=None):
    cases = CASES if cases is None else cases
    V, F = zt.blob(40, 20)
    zt.write_obj(os.path.join(KIT, "in", "Blob.obj"), zt.apply("home", V), F)
    zt.write_obj(os.path.join(KIT, "in", "target", "Blob.obj"), zt.apply("target", V), F)
    zt.write_obj(os.path.join(KIT, "in", "p3", "Blob.obj"), zt.apply("p3", V), F)
    src = zt.gp.build(ver, "en").replace("__VER__", ver)
    src = src.split("// ------------------------------------------------------------------ UI")[0]
    assert zt.NOTE_OLD in src
    src = src.replace(zt.NOTE_OLD, zt.NOTE_NEW)
    lines = ['  [VarSet,ZQCN,"%s"][VarSet,ZQSTART,"%s"][VarSet,ZQMOVE,"%s"][VarSet,ZQSTORE,"%s"][RoutineCall,ZQTCase]' % c
             for c in cases]
    t2 = zt.TEST2.replace("[RoutineDef,ZQAll,", TESTX + "\n[RoutineDef,ZQAll,").replace("__CASES__", "\n".join(lines))
    txt = (zt.TEST + src + t2).replace("__VER__", ver)
    txt.encode("ascii")
    assert txt.count("[") == txt.count("]")
    with open(os.path.join(KIT, "zz_SKZR.txt"), "w", encoding="ascii", newline="\r\n") as f:
        f.write(txt)
    print("kit written", len(txt), "bytes,", len(cases), "cases")


# round 2: make a helper SubTool, store Home + new Target on it, S.Copy it, S.Paste onto B.
# name, helper method (cp = SubTool Copy+Paste, ex = MaskAll+Extract+Accept, dup = Duplicate),
# helper stages (stage = Home + p3 Target stored on it, empty = copy its stager without storing)
CASES_R = [
    ("r1_cp_stage",   "cp",  "stage"),
    ("r2_ex_stage",   "ex",  "stage"),
    ("r3_dup_stage",  "dup", "stage"),
    ("r4_cp_empty",   "cp",  "empty"),
]

TESTR = r'''
[VarDef,ZQHM,""]
[VarDef,ZQHS,""]
[VarDef,ZQB,0]
[VarDef,ZQH,0]
[VarDef,ZQK,0]
[VarDef,ZQNN,0]
// show only SubTool ZQK (export writes every visible SubTool) and select it
[RoutineDef,ZQSolo,
  [VarSet,ZQJ,0]
  [VarSet,ZQNN,[SubToolGetCount]]
  [Loop,ZQNN,
    [If,(ZQJ=ZQK),
      [If,(([SubToolGetStatus,ZQJ]&1)=0),[SubToolSetStatus,ZQJ,([SubToolGetStatus,ZQJ]+1)]]
    ,
      [If,(([SubToolGetStatus,ZQJ]&1)=1),[SubToolSetStatus,ZQJ,([SubToolGetStatus,ZQJ]-1)]]
    ]
    [VarInc,ZQJ]
  ]
  [SubToolSelect,ZQK]
]
[RoutineDef,ZQRCase,
  [VarSet,ZQLINE,[StrMerge,"CASE ",#ZQCN," helper=",#ZQHM," stages=",#ZQHS]][RoutineCall,ZQLog]
  [VarSet,ZQEXTRA,"none"][VarSet,ZQSTART,"T"]
  [RoutineCall,ZQSetup]
  // B = the user's SubTool: on Target, then moved to the new pose p3
  [VarSet,ZQLINE,"C:/SKZR/in/p3/Blob.obj"][RoutineCall,ZQImp]
  [VarSet,ZQF,"0B_moved"][RoutineCall,ZQExp]
  [VarSet,ZQLINE,[StrMerge,"  B count=",[SubToolGetCount]]][RoutineCall,ZQLog]
  [If,([StrFind,"cp",#ZQHM]=0),[IPress,"Tool:SubTool:Copy"][IPress,"Tool:SubTool:Paste"]]
  [If,([StrFind,"dup",#ZQHM]=0),[IPress,"Tool:SubTool:Duplicate"]]
  [If,([StrFind,"ex",#ZQHM]=0),
    [IPress,"Tool:Masking:MaskAll"]
    [IPress,"Tool:SubTool:Extract"]
    [IPress,"Tool:SubTool:Accept"]
  ]
  [VarSet,ZQH,[SubToolGetActiveIndex]]
  [VarSet,ZQLINE,[StrMerge,"  after helper: count=",[SubToolGetCount]," active=",ZQH]][RoutineCall,ZQLog]
  [If,([SubToolGetCount]<2),[VarSet,ZQLINE,"  NO HELPER"][RoutineCall,ZQLog],
    [VarSet,ZQB,(1-ZQH)]
    [SubToolSelect,ZQB]
    [If,([StrFind,"ex",#ZQHM]=0),[IPress,"Tool:Masking:Clear"]]
    [VarSet,ZQLINE,[StrMerge,"  B idx=",ZQB," name=",[IGetTitle,"Tool:ItemInfo"]]][RoutineCall,ZQLog]
    [RoutineCall,ZQBtn]
    [SubToolSelect,ZQH]
    [VarSet,ZQLINE,[StrMerge,"  H idx=",ZQH," name=",[IGetTitle,"Tool:ItemInfo"]]][RoutineCall,ZQLog]
    [RoutineCall,ZQBtn]
    [VarSet,ZQK,ZQH][RoutineCall,ZQSolo]
    [If,([StrFind,"stage",#ZQHS]=0),
      [VarSet,ZQLINE,"C:/SKZR/in/Blob.obj"][RoutineCall,ZQImp]
      [IPress,"Tool:Geometry:Home Stage"]
      [VarSet,ZQLINE,"C:/SKZR/in/p3/Blob.obj"][RoutineCall,ZQImp]
      [IPress,"Tool:Geometry:Target Stage"]
      [VarSet,ZQLINE,"  helper stored:"][RoutineCall,ZQLog]
      [RoutineCall,ZQBtn]
      [VarSet,ZQF,"1H_stored"][RoutineCall,ZQExp]
      [IPress,"Tool:Geometry:Switch Stage"]
      [VarSet,ZQF,"1H_switch"][RoutineCall,ZQExp]
      [IPress,"Tool:Geometry:Switch Stage"]
    ]
    [If,[IsEnabled,"Tool:Geometry:S.Copy"],[IPress,"Tool:Geometry:S.Copy"][VarSet,ZQLINE,"  S.Copy pressed"],[VarSet,ZQLINE,"  S.Copy disabled"]]
    [RoutineCall,ZQLog]
    [VarSet,ZQK,ZQB][RoutineCall,ZQSolo]
    [RoutineCall,ZQBtn]
    [If,[IsEnabled,"Tool:Geometry:S.Paste"],[IPress,"Tool:Geometry:S.Paste"][VarSet,ZQLINE,"  S.Paste pressed"],[VarSet,ZQLINE,"  S.Paste disabled"]]
    [RoutineCall,ZQLog]
    [RoutineCall,ZQBtn]
    [VarSet,ZQF,"2B_pasted"][RoutineCall,ZQExp]
    [If,[IsEnabled,"Tool:Geometry:Switch Stage"],
      [IPress,"Tool:Geometry:Switch Stage"]
      [VarSet,ZQF,"3B_switch1"][RoutineCall,ZQExp]
      [IPress,"Tool:Geometry:Switch Stage"]
      [VarSet,ZQF,"4B_switch2"][RoutineCall,ZQExp]
    ]
    [IPress,"Tool:SubTool:All To Home"]
    [VarSet,ZQK,ZQB][RoutineCall,ZQSolo]
    [VarSet,ZQF,"5B_allhome"][RoutineCall,ZQExp]
    [IPress,"Tool:SubTool:All To Target"]
    [VarSet,ZQK,ZQB][RoutineCall,ZQSolo]
    [VarSet,ZQF,"6B_alltarget"][RoutineCall,ZQExp]
    // delete the helper (Enter answers the confirmation), B must keep its stages
    [VarSet,ZQK,ZQH][RoutineCall,ZQSolo]
    [IKeyPress,13,[IPress,"Tool:SubTool:Delete"]]
    [VarSet,ZQLINE,[StrMerge,"  after delete: count=",[SubToolGetCount]," active=",[SubToolGetActiveIndex]]][RoutineCall,ZQLog]
    [VarSet,ZQK,0][RoutineCall,ZQSolo]
    [RoutineCall,ZQBtn]
    [VarSet,ZQF,"7B_afterdel"][RoutineCall,ZQExp]
    [If,[IsEnabled,"Tool:Geometry:Switch Stage"],
      [IPress,"Tool:Geometry:Switch Stage"]
      [VarSet,ZQF,"8B_del_switch1"][RoutineCall,ZQExp]
      [IPress,"Tool:Geometry:Switch Stage"]
      [VarSet,ZQF,"9B_del_switch2"][RoutineCall,ZQExp]
    ]
  ]
]
'''


def maker(ver="2025"):
    make(ver, cases=[])
    p = os.path.join(KIT, "zz_SKZR.txt")
    txt = open(p, encoding="ascii").read()
    lines = ['  [VarSet,ZQCN,"%s"][VarSet,ZQHM,"%s"][VarSet,ZQHS,"%s"][RoutineCall,ZQRCase]' % c for c in CASES_R]
    txt = txt.replace("[RoutineDef,ZQAll,", TESTR + "\n[RoutineDef,ZQAll,")
    marker = '  [VarSet,ZQLINE,"DONE"][RoutineCall,ZQLog]'
    assert marker in txt
    txt = txt.replace(marker, "\n".join(lines) + "\n" + marker)
    assert txt.count("[") == txt.count("]")
    txt.encode("ascii")
    with open(p, "w", encoding="ascii", newline="\r\n") as f:
        f.write(txt)
    print("kit R written", len(txt))


# round 3: delete variants + the full two-helper procedure.
# helper stager 1 = N->H (paste on B at N, Switch -> B at H), helper stager 2 = H->N (paste, Switch -> N)
CASES_S = [
    ("s1_delete",      "del",  0),
    ("s2_full",        "full", 0),
    ("s3_full_sdiv",   "full", 1),
]

TESTS = r'''
[VarDef,ZQSM,""]
[VarDef,ZQSD,0]
[VarDef,ZQH2,0]
[VarDef,ZQC0,0]
[RoutineDef,ZQExpB,
  [If,(ZQSD=1),[ISet,"Tool:Geometry:SDiv",1]]
  [RoutineCall,ZQExp]
  [If,(ZQSD=1),[ISet,"Tool:Geometry:SDiv",[IGetMax,"Tool:Geometry:SDiv"]]]
]
// try to delete the selected SubTool, several ways, log the count after each
[RoutineDef,ZQDel,
  [VarSet,ZQC0,[SubToolGetCount]]
  [VarSet,ZQLINE,[StrMerge,"  delete: count=",ZQC0," enabled=",[IsEnabled,"Tool:SubTool:Delete"]," active=",[SubToolGetActiveIndex]]][RoutineCall,ZQLog]
  [IKeyPress,13,[IPress,"Tool:SubTool:Delete"]]
  [VarSet,ZQLINE,[StrMerge,"   after key13: ",[SubToolGetCount]]][RoutineCall,ZQLog]
  [If,([SubToolGetCount]=ZQC0),
    [IKeyPress,'Y',[IPress,"Tool:SubTool:Delete"]]
    [VarSet,ZQLINE,[StrMerge,"   after keyY: ",[SubToolGetCount]]][RoutineCall,ZQLog]
  ]
  [If,([SubToolGetCount]=ZQC0),
    [IKeyPress,'O',[IPress,"Tool:SubTool:Delete"]]
    [VarSet,ZQLINE,[StrMerge,"   after keyO: ",[SubToolGetCount]]][RoutineCall,ZQLog]
  ]
  [If,([SubToolGetCount]=ZQC0),
    [IKeyPress,32,[IPress,"Tool:SubTool:Delete"]]
    [VarSet,ZQLINE,[StrMerge,"   after key32: ",[SubToolGetCount]]][RoutineCall,ZQLog]
  ]
  [If,([SubToolGetCount]=ZQC0),
    [IKeyPress,'1',[IPress,"Tool:SubTool:Delete"]]
    [VarSet,ZQLINE,[StrMerge,"   after key1: ",[SubToolGetCount]]][RoutineCall,ZQLog]
  ]
]
// new fresh SubTool extracted from the selected one; the selected one's mask is kept
// (Inverse, Extract the masked part, Inverse back). ZQH = the new SubTool.
[RoutineDef,ZQFresh,
  [VarSet,ZQK,[SubToolGetActiveIndex]]
  [VarSet,ZQC0,[SubToolGetCount]]
  [IPress,"Tool:Masking:Inverse"]
  [IPress,"Tool:SubTool:Extract"]
  [IPress,"Tool:SubTool:Accept"]
  [VarSet,ZQH,[SubToolGetActiveIndex]]
  [SubToolSelect,ZQK]
  [IPress,"Tool:Masking:Inverse"]
  [VarSet,ZQLINE,[StrMerge,"  fresh from ",ZQK,": count ",ZQC0,"->",[SubToolGetCount]," new=",ZQH]][RoutineCall,ZQLog]
  [SubToolSelect,ZQH]
  [RoutineCall,ZQBtn]
]
[RoutineDef,ZQSCase,
  [VarSet,ZQLINE,[StrMerge,"CASE ",#ZQCN," mode=",#ZQSM," sdiv=",ZQSD]][RoutineCall,ZQLog]
  [VarSet,ZQEXTRA,"none"][VarSet,ZQSTART,"T"]
  [If,(ZQSD=1),[VarSet,ZQEXTRA,"divide"]]
  [RoutineCall,ZQSetup]
  [VarSet,ZQB,0]
  [If,([StrFind,"del",#ZQSM]=0),
    [RoutineCall,ZQFresh]
    [RoutineCall,ZQDel]
  ]
  [If,([StrFind,"full",#ZQSM]=0),
    // the user turned B on Target to the new pose p3 (B has levels in s3: import at level 1)
    [If,(ZQSD=1),[ISet,"Tool:Geometry:SDiv",1]]
    [VarSet,ZQLINE,"C:/SKZR/in/p3/Blob.obj"][RoutineCall,ZQImp]
    [If,(ZQSD=1),[ISet,"Tool:Geometry:SDiv",[IGetMax,"Tool:Geometry:SDiv"]]]
    [VarSet,ZQK,ZQB][RoutineCall,ZQSolo]
    [VarSet,ZQF,"0B_moved"][RoutineCall,ZQExpB]
    // helper 1 from B, made tiny; helper 2 from helper 1 (both fresh)
    [RoutineCall,ZQFresh]
    [VarSet,ZQLINE,"C:/SKZR/in/tiny/X0.obj"][RoutineCall,ZQImp]
    [RoutineCall,ZQFresh]
    [VarSet,ZQH2,ZQH]
    [VarSet,ZQLINE,"C:/SKZR/in/tiny/X0.obj"][RoutineCall,ZQImp]
    [VarSet,ZQLINE,[StrMerge,"  helpers: B=",ZQB," h1=",(ZQH2-1)," h2=",ZQH2," count=",[SubToolGetCount]]][RoutineCall,ZQLog]
    // helper 2: Home X0, Target D1(X0) (D1 = p3 -> home)
    [SubToolSelect,ZQH2]
    [IPress,"Tool:Geometry:Home Stage"]
    [VarSet,ZQLINE,"C:/SKZR/in/tiny/X0_D1.obj"][RoutineCall,ZQImp]
    [IPress,"Tool:Geometry:Target Stage"]
    [RoutineCall,ZQBtn]
    [IPress,"Tool:Geometry:S.Copy"]
    [SubToolSelect,ZQB]
    [IPress,"Tool:Geometry:S.Paste"]
    [IPress,"Tool:Geometry:Switch Stage"]
    [VarSet,ZQK,ZQB][RoutineCall,ZQSolo]
    [VarSet,ZQF,"1B_transit"][RoutineCall,ZQExpB]
    // helper 1: Home X0, Target D2(X0) (D2 = home -> p3)
    [SubToolSelect,(ZQH2-1)]
    [IPress,"Tool:Geometry:Home Stage"]
    [VarSet,ZQLINE,"C:/SKZR/in/tiny/X0_D2.obj"][RoutineCall,ZQImp]
    [IPress,"Tool:Geometry:Target Stage"]
    [RoutineCall,ZQBtn]
    [IPress,"Tool:Geometry:S.Copy"]
    [SubToolSelect,ZQB]
    [IPress,"Tool:Geometry:S.Paste"]
    [IPress,"Tool:Geometry:Switch Stage"]
    [VarSet,ZQK,ZQB][RoutineCall,ZQSolo]
    [RoutineCall,ZQBtn]
    [VarSet,ZQF,"2B_done"][RoutineCall,ZQExpB]
    // remove the helpers (last one first)
    [SubToolSelect,ZQH2][RoutineCall,ZQDel]
    [SubToolSelect,(ZQH2-1)][RoutineCall,ZQDel]
    [VarSet,ZQLINE,[StrMerge,"  after helpers deleted: count=",[SubToolGetCount]]][RoutineCall,ZQLog]
    [VarSet,ZQK,ZQB][RoutineCall,ZQSolo]
    [RoutineCall,ZQBtn]
    [VarSet,ZQLINE,[StrMerge,"  B sdiv=",[IGet,"Tool:Geometry:SDiv"],"/",[IGetMax,"Tool:Geometry:SDiv"]]][RoutineCall,ZQLog]
    [VarSet,ZQF,"3B_final"][RoutineCall,ZQExpB]
    [IPress,"Tool:Geometry:Switch Stage"]
    [VarSet,ZQF,"4B_switch1"][RoutineCall,ZQExpB]
    [IPress,"Tool:Geometry:Switch Stage"]
    [VarSet,ZQF,"5B_switch2"][RoutineCall,ZQExpB]
    [IPress,"Tool:SubTool:All To Home"]
    [VarSet,ZQK,ZQB][RoutineCall,ZQSolo]
    [VarSet,ZQF,"6B_allhome"][RoutineCall,ZQExpB]
    [IPress,"Tool:SubTool:All To Target"]
    [VarSet,ZQK,ZQB][RoutineCall,ZQSolo]
    [VarSet,ZQF,"7B_alltarget"][RoutineCall,ZQExpB]
  ]
]
'''


def makes(ver="2025"):
    make(ver, cases=[])
    import zr_test as z
    Vt, Ft = z.blob(12, 6)
    X0 = Vt * 0.3 + np.array([0.4, -0.2, 0.7])
    Rp, tp = z.POSE["p3"]
    z.write_obj(os.path.join(KIT, "in", "tiny", "X0.obj"), X0, Ft)
    z.write_obj(os.path.join(KIT, "in", "tiny", "X0_D2.obj"), X0 @ Rp.T + tp, Ft)
    z.write_obj(os.path.join(KIT, "in", "tiny", "X0_D1.obj"), (X0 - tp) @ Rp, Ft)
    p = os.path.join(KIT, "zz_SKZR.txt")
    txt = open(p, encoding="ascii").read()
    lines = ['  [VarSet,ZQCN,"%s"][VarSet,ZQSM,"%s"][VarSet,ZQSD,%d][RoutineCall,ZQSCase]' % c for c in CASES_S]
    txt = txt.replace("[RoutineDef,ZQAll,", TESTR.split("[RoutineDef,ZQRCase,")[0] + TESTS + "\n[RoutineDef,ZQAll,")
    marker = '  [VarSet,ZQLINE,"DONE"][RoutineCall,ZQLog]'
    txt = txt.replace(marker, "\n".join(lines) + "\n" + marker)
    assert txt.count("[") == txt.count("]")
    txt.encode("ascii")
    with open(p, "w", encoding="ascii", newline="\r\n") as f:
        f.write(txt)
    print("kit S written", len(txt))


# round 4: which IKeyPress confirms the Delete dialog (ZBrush 2025: Cancel / OK / Always OK)
KEYS = ["'2'", "'O'", "32", "9", "'A'", "'K'", "13,[IKeyPress,9"]

def makek(ver="2025"):
    make(ver, cases=[])
    p = os.path.join(KIT, "zz_SKZR.txt")
    txt = open(p, encoding="ascii").read()
    body = ['[RoutineDef,ZQKCase,',
            '  [VarSet,ZQLINE,"CASE keys"][RoutineCall,ZQLog]',
            '  [VarSet,ZQEXTRA,"none"][VarSet,ZQSTART,"T"]',
            '  [RoutineCall,ZQSetup]']
    for k in KEYS:
        close = "]]" if "[IKeyPress" in k else "]"
        body += ['  [SubToolSelect,0][RoutineCall,ZQFresh]',
                 '  [VarSet,ZQC0,[SubToolGetCount]]',
                 '  [IKeyPress,%s,[IPress,"Tool:SubTool:Delete"]%s' % (k, close),
                 '  [VarSet,ZQLINE,[StrMerge,"  key %s: count ",ZQC0,"->",[SubToolGetCount]]][RoutineCall,ZQLog]' % k.replace('"', "").replace("'", "q").replace("[", "(").replace(",", "_")]
    body.append(']')
    tests_defs = TESTS.split("[RoutineDef,ZQSCase,")[0]
    txt = txt.replace("[RoutineDef,ZQAll,", TESTR.split("[RoutineDef,ZQRCase,")[0] + tests_defs + "\n".join(body) + "\n[RoutineDef,ZQAll,")
    marker = '  [VarSet,ZQLINE,"DONE"][RoutineCall,ZQLog]'
    txt = txt.replace(marker, "  [RoutineCall,ZQKCase]\n" + marker)
    assert txt.count("[") == txt.count("]"), (txt.count("["), txt.count("]"))
    txt.encode("ascii")
    with open(p, "w", encoding="ascii", newline="\r\n") as f:
        f.write(txt)
    print("kit K written", len(txt))


# ---------------------------------------------------------------- round 5: the real New Target buttons
# name, start stage, extra (none/divide/multi), action (full = Start, move to p3, Save;
#   norec = Save only; same = Start then Save without moving)
CASES_U = [
    ("u1_T_full",       "T", "none",   "full"),
    ("u2_H_full",       "H", "none",   "full"),
    ("u3_T_sdiv_full",  "T", "divide", "full"),
    ("u4_T_norec",      "T", "none",   "norec"),
    ("u5_T_same",       "T", "none",   "same"),
    ("u6_T_twice",      "T", "none",   "twice"),
    ("u7_multi_full",   "T", "multi",  "full"),
]

TESTU = r"""
[VarDef,ZQUA,""]
[RoutineDef,ZQUBtnLog,
  [VarSet,ZQLINE,[StrMerge,"  count=",[SubToolGetCount]," active=",[SubToolGetActiveIndex]," sdiv=",[IGet,"Tool:Geometry:SDiv"],"/",[IGetMax,"Tool:Geometry:SDiv"]," sw=",[IsEnabled,"Tool:Geometry:Switch Stage"]]][RoutineCall,ZQLog]
]
[RoutineDef,ZQUExp,
  [If,([StrFind,"multi",#ZQEXTRA]=0),[RoutineCall,ZQExpAll],
    [VarSet,ZQSD,0]
    [If,([IGetMax,"Tool:Geometry:SDiv"]>1),[VarSet,ZQSD,1]]
    [RoutineCall,ZQExpB]
  ]
]
[RoutineDef,ZQUMove,
  // the user turns the SubTool (here: put the p3 pose on it, at the lowest level)
  [VarSet,ZQLV,[IGet,"Tool:Geometry:SDiv"]]
  [If,([IGetMax,"Tool:Geometry:SDiv"]>1),[ISet,"Tool:Geometry:SDiv",1]]
  [VarSet,ZQLINE,"C:/SKZR/in/p3/Blob.obj"][RoutineCall,ZQImp]
  [If,(ZQLV>1),[ISet,"Tool:Geometry:SDiv",ZQLV]]
]
[RoutineDef,ZQUCase,
  [VarSet,ZQLINE,[StrMerge,"CASE ",#ZQCN," start=",#ZQSTART," extra=",#ZQEXTRA," action=",#ZQUA]][RoutineCall,ZQLog]
  [If,([StrFind,"multi",#ZQEXTRA]=0),
    [VarSet,ZQEXTRA,"BT"][RoutineCall,ZQMSetup][VarSet,ZQEXTRA,"multi"]
    [SubToolSelect,1]
  ,
    [RoutineCall,ZQSetup]
  ]
  [RoutineCall,ZQUBtnLog]
  [VarSet,ZQF,"0before"][RoutineCall,ZQUExp]
  [If,([StrFind,"norec",#ZQUA]=0),
    [RoutineCall,SKDoRpSave]
  ,
    [RoutineCall,SKDoRpStart]
    [VarSet,ZQLINE,[StrMerge,"  start ok=",SKOK," pose=",#SKPOSE," code=",#SKCODE]][RoutineCall,ZQLog]
    [RoutineCall,ZQUBtnLog]
    [VarSet,ZQF,"1started"][RoutineCall,ZQUExp]
    [If,([StrFind,"same",#ZQUA]=0),,[RoutineCall,ZQUMove]]
    [RoutineCall,SKDoRpSave]
  ]
  [VarSet,ZQLINE,[StrMerge,"  save rpok=",SKRPOK," ok=",SKOK," code=",#SKCODE," delf=",SKDELF," def=",SKDEF2]][RoutineCall,ZQLog]
  [RoutineCall,ZQUBtnLog]
  [VarSet,ZQF,"2saved"][RoutineCall,ZQUExp]
  [If,([StrFind,"twice",#ZQUA]=0),
    // change it again: Start, move back to the old Target pose, Save
    [RoutineCall,SKDoRpStart]
    [VarSet,ZQLV,0]
    [VarSet,ZQLINE,"C:/SKZR/in/target/Blob.obj"][RoutineCall,ZQImp]
    [RoutineCall,SKDoRpSave]
    [VarSet,ZQLINE,[StrMerge,"  save2 rpok=",SKRPOK," ok=",SKOK," code=",#SKCODE]][RoutineCall,ZQLog]
    [VarSet,ZQF,"2saved2"][RoutineCall,ZQUExp]
  ]
  [If,[IsEnabled,"Tool:Geometry:Switch Stage"],
    [IPress,"Tool:Geometry:Switch Stage"]
    [VarSet,ZQF,"3switch1"][RoutineCall,ZQUExp]
    [IPress,"Tool:Geometry:Switch Stage"]
    [VarSet,ZQF,"4switch2"][RoutineCall,ZQUExp]
  ]
  [IPress,"Tool:SubTool:All To Home"]
  [VarSet,ZQF,"5allhome"][RoutineCall,ZQUExp]
  [IPress,"Tool:SubTool:All To Target"]
  [VarSet,ZQF,"6alltarget"][RoutineCall,ZQUExp]
  [RoutineCall,ZQUBtnLog]
]
"""


def make_rp(ver="2025", lang="en"):
    V, F = zt.blob(40, 20)
    zt.write_obj(os.path.join(KIT, "in", "Blob.obj"), zt.apply("home", V), F)
    zt.write_obj(os.path.join(KIT, "in", "target", "Blob.obj"), zt.apply("target", V), F)
    zt.write_obj(os.path.join(KIT, "in", "p3", "Blob.obj"), zt.apply("p3", V), F)
    Vh, Fh = zt.half(); Vp, Fp = zt.blob(30, 15)
    zt.write_obj(os.path.join(KIT, "in", "m", "Plain.obj"), zt.plain_pos(Vp), Fp)
    zt.write_obj(os.path.join(KIT, "in", "m", "home", "Blob.obj"), zt.apply("home", V), F)
    zt.write_obj(os.path.join(KIT, "in", "m", "target", "Blob.obj"), zt.apply("target", V), F)
    zt.write_obj(os.path.join(KIT, "in", "m", "home", "Half.obj"), zt.apply("home", Vh), Fh)
    zt.write_obj(os.path.join(KIT, "in", "m", "target", "Half.obj"), zt.apply("target", Vh), Fh)
    src = zt.gp.build(ver, lang).replace("__VER__", ver)
    src = src.split("// ------------------------------------------------------------------ UI")[0]
    assert zt.NOTE_OLD in src
    src = src.replace(zt.NOTE_OLD, zt.NOTE_NEW)
    lines = ['  [VarSet,ZQCN,"%s"][VarSet,ZQSTART,"%s"][VarSet,ZQEXTRA,"%s"][VarSet,ZQUA,"%s"][RoutineCall,ZQUCase]' % c
             for c in CASES_U]
    defs = TESTX + TESTR.split("[RoutineDef,ZQRCase,")[0] + TESTS.split("[RoutineDef,ZQFresh,")[0] + zt.TEST3 + "[VarDef,ZQLV,0]\n" + TESTU
    t2 = zt.TEST2.replace("[RoutineDef,ZQAll,", defs + "\n[RoutineDef,ZQAll,").replace("__CASES__", "\n".join(lines))
    txt = (zt.TEST + src + t2).replace("__VER__", ver)
    txt.encode("ascii")
    assert txt.count("[") == txt.count("]")
    with open(os.path.join(KIT, "zz_SKZR.txt"), "w", encoding="ascii", newline="\r\n") as f:
        f.write(txt)
    print("kit U written", len(txt), "bytes", ver, lang)


def check_u(outdir):
    from scipy.spatial import cKDTree
    Vd, _ = zt.blob(400, 200)
    poses = ("home", "target", "p3")
    trees = {p: cKDTree(zt.apply(p, Vd)) for p in poses}
    V, _ = zt.blob(40, 20); Vh, _ = zt.half(); Vp, _ = zt.blob(30, 15)
    log = open(os.path.join(outdir, "log.txt"), "rb").read().replace(b"\0", b"").decode("utf-8", "replace")
    print(log)
    for n in sorted(f[:-4] for f in os.listdir(outdir) if f.endswith(".obj")):
        P = zt.read_obj(os.path.join(outdir, n + ".obj"))
        if len(P) == 0:
            print("%-30s EMPTY" % n); continue
        if n.endswith("_s0"):        # Plain, no stages
            e = np.max(np.linalg.norm(P - zt.plain_pos(Vp), axis=1)); print("%-30s PLAIN err=%.5f" % (n, e)); continue
        if n.endswith("_s2"):        # Half with stages
            eh = np.max(np.linalg.norm(P - zt.apply("home", Vh), axis=1)); et = np.max(np.linalg.norm(P - zt.apply("target", Vh), axis=1))
            print("%-30s HALF %s home=%.5f target=%.5f" % (n, "HOME" if eh < 1e-3 else ("TARGET" if et < 1e-3 else "??"), eh, et)); continue
        res = {p: float(np.max(trees[p].query(P)[0])) for p in poses}
        best = min(res, key=res.get)
        tag = best.upper() if res[best] < 0.01 else "NEITHER"
        print("%-30s pts=%5d  %-8s  " % (n, len(P), tag) + "  ".join("%s=%.4f" % (p, res[p]) for p in poses))


# ---------------------------------------------------------------- round 6: real Gizmo drag, real notes
# Ctrl+Shift+5 setup (Blob with 3 levels on Target, Move mode), Ctrl+Shift+6 = Start New Target,
# (driver drags a Gizmo ring), Ctrl+Shift+7 = exports + Save New Target + exports.
TESTGZ = r"""
[RoutineDef,ZQGzExp2,
  // export lowest level and highest level: <ZQF>_l1.obj and <ZQF>_mx.obj
  [VarSet,ZQLV,[IGet,"Tool:Geometry:SDiv"]]
  [ISet,"Tool:Geometry:SDiv",1]
  [VarSet,ZQSV,#ZQF][VarSet,ZQF,[StrMerge,#ZQSV,"_l1"]][RoutineCall,ZQExp]
  [ISet,"Tool:Geometry:SDiv",[IGetMax,"Tool:Geometry:SDiv"]]
  [VarSet,ZQF,[StrMerge,#ZQSV,"_mx"]][RoutineCall,ZQExp]
  [ISet,"Tool:Geometry:SDiv",ZQLV]
]
[RoutineDef,ZQGzSetup,
  [MemDelete,ZQMEM][MemCreate,ZQMEM,200000,0][VarSet,ZQOFF,0]
  [VarSet,ZQLINE,[StrMerge,"GZ SETUP ver=",[ZBrushInfo,0]]][RoutineCall,ZQLog]
  [VarSet,ZQCN,"g"][VarSet,ZQEXTRA,"divide"][VarSet,ZQSTART,"T"]
  [RoutineCall,ZQSetup]
  [VarSet,ZQF,"0T"][RoutineCall,ZQGzExp2]
  [IPress,"Tool:Geometry:Switch Stage"]
  [VarSet,ZQF,"0H"][RoutineCall,ZQGzExp2]
  [IPress,"Tool:Geometry:Switch Stage"]
  [IPress,"Transform:Move"]
  [VarSet,ZQLINE,[StrMerge,"  setup sdiv=",[IGet,"Tool:Geometry:SDiv"],"/",[IGetMax,"Tool:Geometry:SDiv"]]][RoutineCall,ZQLog]
]
[RoutineDef,ZQGzStart,
  [RoutineCall,SKDoRpStart]
  [VarSet,ZQLINE,[StrMerge,"  start ok=",SKOK," pose=",#SKPOSE]][RoutineCall,ZQLog]
  [VarSet,ZQF,"1started"][RoutineCall,ZQGzExp2]
]
[RoutineDef,ZQGzSave,
  [VarSet,ZQF,"2turned"][RoutineCall,ZQGzExp2]
  [RoutineCall,SKDoRpSave]
  [VarSet,ZQLINE,[StrMerge,"  save rpok=",SKRPOK," ok=",SKOK," code=",#SKCODE," delf=",SKDELF]]
  [VarSet,ZQLINE,[StrMerge,#ZQLINE," def=",SKDEF2," count=",[SubToolGetCount]," sdiv=",[IGet,"Tool:Geometry:SDiv"]]][RoutineCall,ZQLog]
  [VarSet,ZQF,"3saved"][RoutineCall,ZQGzExp2]
  [IPress,"Tool:Geometry:Switch Stage"]
  [VarSet,ZQF,"4home"][RoutineCall,ZQGzExp2]
  [IPress,"Tool:Geometry:Switch Stage"]
  [VarSet,ZQF,"5target"][RoutineCall,ZQGzExp2]
  [VarSet,ZQLINE,"DONE"][RoutineCall,ZQLog]
]
"""


def make_giz(ver="2025", lang="zh"):
    V, F = zt.blob(40, 20)
    zt.write_obj(os.path.join(KIT, "in", "Blob.obj"), zt.apply("home", V), F)
    zt.write_obj(os.path.join(KIT, "in", "target", "Blob.obj"), zt.apply("target", V), F)
    src = zt.gp.build(ver, lang).replace("__VER__", ver)
    src = src.split("// ------------------------------------------------------------------ UI")[0]
    defs = TESTX + "[VarDef,ZQLV,0][VarDef,ZQSV,\"\"]\n" + TESTGZ
    t2 = zt.TEST2.replace("[RoutineDef,ZQAll,", defs + "\n[RoutineDef,ZQAll,").replace("__CASES__", "")
    t2 += """
[IButton,"ZPlugin:SKZR:GzSetup","gizmo setup",[IShowActions,0][IConfig,__VER__][RoutineCall,ZQGzSetup],0,1,CTRL+SHIFT+'5']
[IButton,"ZPlugin:SKZR:GzStart","start new target",[IShowActions,0][IConfig,__VER__][RoutineCall,ZQGzStart],0,1,CTRL+SHIFT+'6']
[IButton,"ZPlugin:SKZR:GzSave","save new target",[IShowActions,0][IConfig,__VER__][RoutineCall,ZQGzSave],0,1,CTRL+SHIFT+'7']
"""
    txt = (zt.TEST + src + t2).replace("__VER__", ver)
    txt.encode("ascii")
    assert txt.count("[") == txt.count("]")
    with open(os.path.join(KIT, "zz_SKZR.txt"), "w", encoding="ascii", newline="\r\n") as f:
        f.write(txt)
    print("gizmo kit written", len(txt), ver, lang)


def check_giz(outdir):
    R = lambda n: zt.read_obj(os.path.join(outdir, n + ".obj"))
    def rigid(a, b):
        ca, cb = a.mean(0), b.mean(0)
        U, S_, Vt = np.linalg.svd((a - ca).T @ (b - cb))
        d = np.sign(np.linalg.det(Vt.T @ U.T))
        Rm = Vt.T @ np.diag([1, 1, d]) @ U.T
        return np.max(np.linalg.norm((a - ca) @ Rm.T + cb - b, axis=1))
    log = open(os.path.join(outdir, "log.txt"), "rb").read().replace(b"\0", b"").decode("utf-8", "replace")
    print(log)
    for lv in ("l1", "mx"):
        H0, T0 = R("g_0H_" + lv), R("g_0T_" + lv)
        N2, N3, H4, N5 = R("g_2turned_" + lv), R("g_3saved_" + lv), R("g_4home_" + lv), R("g_5target_" + lv)
        diag = np.linalg.norm(H0.max(0) - H0.min(0))
        print("[%s] pts=%d diag=%.3f" % (lv, len(H0), diag))
        print("  gizmo turn is rigid (T0 -> turned): %.2e" % rigid(T0, N2))
        print("  turned really moved (T0 vs turned): %.3f" % np.max(np.linalg.norm(T0 - N2, axis=1)))
        print("  saved == turned:                    %.2e" % np.max(np.linalg.norm(N3 - N2, axis=1)))
        print("  Home after Save == Home before:     %.2e" % np.max(np.linalg.norm(H4 - H0, axis=1)))
        print("  back on Target == turned:           %.2e" % np.max(np.linalg.norm(N5 - N2, axis=1)))


# ---------------------------------------------------------------- round 7: rigid turn by ZBrush itself
# Deformation Rotate at the top level (or level 1) between Start and Save; all levels checked.
def make_rot(ver="2025", lvl="max", lang="en"):
    make_giz(ver, lang)
    p = os.path.join(KIT, "zz_SKZR.txt")
    txt = open(p, encoding="ascii").read()
    if lang == "en":
        txt = txt.replace(zt.NOTE_OLD, zt.NOTE_NEW)
    run = r"""
[RoutineDef,ZQRotCase,
  [RoutineCall,ZQGzSetup]
  [RoutineCall,ZQGzStart]
  [VarSet,ZQLV,[IGet,"Tool:Geometry:SDiv"]]
  __LVL__
  [If,[IExists,"Tool:Deformation:Rotate"],[ISet,"Tool:Deformation:Rotate",40]]
  [ISet,"Tool:Geometry:SDiv",ZQLV]
  [VarSet,ZQLINE,[StrMerge,"  turned sdiv=",[IGet,"Tool:Geometry:SDiv"]]][RoutineCall,ZQLog]
  [RoutineCall,ZQGzSave]
]
[IButton,"ZPlugin:SKZR:Run","rot test",[IShowActions,0][IConfig,__VER__][RoutineCall,ZQRotCase],0,1,CTRL+SHIFT+'4']
""".replace("__VER__", ver).replace("__LVL__", '[ISet,"Tool:Geometry:SDiv",1]' if lvl == "1" else "")
    old_btn = '[IButton,"ZPlugin:SKZR:Run","test",'
    i = txt.index(old_btn); j = txt.index("\n", i)
    txt = txt[:i] + txt[j + 1:]
    txt = txt.replace('[IButton,"ZPlugin:SKZR:GzSetup"', run + '\n[IButton,"ZPlugin:SKZR:GzSetup"')
    assert txt.count("[") == txt.count("]")
    with open(p, "w", encoding="ascii", newline="\r\n") as f:
        f.write(txt)
    print("rot kit", ver, lvl, lang, len(txt))


# Gizmo test (real mouse input): Ctrl+Shift+5 sets up a Blob on its Target stage with the Gizmo on;
# the test driver then drags a Gizmo ring; Ctrl+Shift+6 exports, presses Target Stage, switches
# and exports; Ctrl+Shift+7 does the same without pressing Target Stage.
TESTG = r'''
[RoutineDef,ZQGSetup,
  [MemDelete,ZQMEM][MemCreate,ZQMEM,200000,0][VarSet,ZQOFF,0]
  [VarSet,ZQLINE,[StrMerge,"GSETUP ",#ZQCN," ver=",[ZBrushInfo,0]]][RoutineCall,ZQLog]
  [VarSet,ZQEXTRA,"none"][VarSet,ZQSTART,#ZQGST]
  [RoutineCall,ZQSetup]
  [RoutineCall,ZQBtn]
  [VarSet,ZQF,"0before"][RoutineCall,ZQExp]
  [IPress,"Transform:Move"]
]
[RoutineDef,ZQGAfter,
  [VarSet,ZQF,"1moved"][RoutineCall,ZQExp]
  [If,(ZQGSTORE=1),[IPress,"Tool:Geometry:Target Stage"]]
  [If,(ZQGSTORE=2),[IPress,"Tool:Geometry:Home Stage"]]
  [RoutineCall,ZQBtn]
  [VarSet,ZQF,"2stored"][RoutineCall,ZQExp]
  [IPress,"Tool:Geometry:Switch Stage"]
  [VarSet,ZQF,"3switch1"][RoutineCall,ZQExp]
  [IPress,"Tool:Geometry:Switch Stage"]
  [VarSet,ZQF,"4switch2"][RoutineCall,ZQExp]
  [IPress,"Tool:SubTool:All To Home"]
  [VarSet,ZQF,"5allhome"][RoutineCall,ZQExp]
  [IPress,"Tool:SubTool:All To Target"]
  [VarSet,ZQF,"6alltarget"][RoutineCall,ZQExp]
  [VarSet,ZQLINE,"DONE"][RoutineCall,ZQLog]
]
'''


def makeg(ver="2025"):
    """kit for the Gizmo test; case names are set by the buttons"""
    make(ver, cases=[])
    p = os.path.join(KIT, "zz_SKZR.txt")
    txt = open(p, encoding="ascii").read()
    extra = TESTG + r'''
[VarDef,ZQGST,"T"]
[VarDef,ZQGSTORE,0]
[IButton,"ZPlugin:SKZR:GSetT","gizmo setup on Target",[IShowActions,0][IConfig,__VER__][VarSet,ZQCN,"g"][VarSet,ZQGST,"T"][RoutineCall,ZQGSetup],0,1,CTRL+SHIFT+'5']
[IButton,"ZPlugin:SKZR:GSetH","gizmo setup on Home",[IShowActions,0][IConfig,__VER__][VarSet,ZQCN,"g"][VarSet,ZQGST,"H"][RoutineCall,ZQGSetup],0,1,CTRL+SHIFT+'8']
[IButton,"ZPlugin:SKZR:GAfterT","after: store Target",[IShowActions,0][IConfig,__VER__][VarSet,ZQGSTORE,1][VarSet,ZQCN,#ZQGNAME][RoutineCall,ZQGAfter],0,1,CTRL+SHIFT+'6']
[IButton,"ZPlugin:SKZR:GAfter0","after: no store",[IShowActions,0][IConfig,__VER__][VarSet,ZQGSTORE,0][VarSet,ZQCN,#ZQGNAME][RoutineCall,ZQGAfter],0,1,CTRL+SHIFT+'7']
'''.replace("__VER__", ver)
    # the case name of the "after" step comes from a file the driver writes before pressing the key
    extra = extra.replace("[VarDef,ZQGSTORE,0]", '[VarDef,ZQGSTORE,0]\n[VarDef,ZQGNAME,"g"]')
    txt = txt.replace("[ISubPalette,\"ZPlugin:SKZR\"]", extra + "\n[ISubPalette,\"ZPlugin:SKZR\"]")
    assert txt.count("[") == txt.count("]")
    txt.encode("ascii")
    with open(p, "w", encoding="ascii", newline="\r\n") as f:
        f.write(txt)
    print("gizmo kit written", len(txt))


def check(outdir):
    from scipy.spatial import cKDTree
    Vd, _ = zt.blob(400, 200)
    poses = ("home", "target", "p3")
    trees = {p: cKDTree(zt.apply(p, Vd)) for p in poses}
    log = open(os.path.join(outdir, "log.txt"), "rb").read().replace(b"\0", b"").decode("utf-8", "replace")
    print(log)
    for n in sorted(f[:-4] for f in os.listdir(outdir) if f.endswith(".obj")):
        P = zt.read_obj(os.path.join(outdir, n + ".obj"))
        if len(P) == 0:
            print("%-30s EMPTY" % n); continue
        res = {p: float(np.max(trees[p].query(P)[0])) for p in poses}
        best = min(res, key=res.get)
        tag = best.upper() if res[best] < 0.01 else "NEITHER"
        print("%-30s pts=%5d  %-8s  " % (n, len(P), tag) + "  ".join("%s=%.4f" % (p, res[p]) for p in poses))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if sys.argv[1] == "make":
        make(sys.argv[2] if len(sys.argv) > 2 else "2025")
    elif sys.argv[1] == "check":
        check(sys.argv[2])
    elif sys.argv[1] == "make_rp":
        make_rp(*(sys.argv[2:4]))
    elif sys.argv[1] == "check_u":
        check_u(sys.argv[2])
    elif sys.argv[1] == "make_rot":
        make_rot(*(sys.argv[2:5]))
    elif sys.argv[1] == "make_giz":
        make_giz(*(sys.argv[2:4]))
    elif sys.argv[1] == "check_giz":
        check_giz(sys.argv[2])
