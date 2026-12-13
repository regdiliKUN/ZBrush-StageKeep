# -*- coding: utf-8 -*-
"""
生成 ZBrush 插件 StageKeep（阶段保留）的 ZScript 源文件，中英两个语言版本。

ZScript 编译器会丢掉非 ASCII 字面量，所以 .txt 必须是纯 ASCII，
中文在运行时用 [StrFromAsc, UTF-8字节] 拼出来。改文字就改 TEXT 字典
（每项 = (English, 中文)），然后运行:  python generate_plugin.py
输出: build/{zh,en,ja}/{2025,2022}/StageKeep.txt
ZScript 字符串上限 255 字节，中文每字 3 字节，一条提示别超过约 75 个汉字。

做法（当前子工具 S）:
  记住: 记下每个子工具的包围盒 -> 导出 S 当前摆位 cur -> All To Home 导出 home
        -> All To Target 导出 target -> 包围盒变了的子工具各按一次 Switch Stage
        （All To Home + All To Target 后，原在终止的已精确复位，原在起始的停在终止，
         再切一次即精确复位；所有子工具都回到原样）
  恢复: 导出改过拓扑的新网格 weld -> 计算程序按 cur->home / cur->target 的整体变换
        生成 outH / outT，并判断 cur 是起始(H)/终止(T)/都不是(N)
        -> 先存另一个阶段，最后存 cur 所在的阶段（ZBrush 记住"当前阶段"，
           Switch Stage 相对它移动，所以最后存的必须是实际摆位）；N 时再导回 weld
  一键: 记住 -> Mirror And Weld -> 恢复

ZBrush Stager 实测（2022.0.5 / 2025.0.1 相同）:
  - 阶段存的是整体变换；Switch Stage 对当前点套用相对变换。
  - 两个阶段都存在后，脚本按 Home Stage / Target Stage 不会覆盖；改拓扑后才能重存。
  - 读不出当前在哪个阶段；All To Home / All To Target 会动所有带阶段的子工具（含隐藏的）。
"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = "C:/ZBStageKeep/"

TEXT = {
    # 面板 / 按钮 / 提示（加载时设置）
    "L_PAL":   ("StageKeep",                 "阶段保留"),
    "L_WELD":  ("Mirror And Weld Keep Stages", "镜像焊接并保留阶段"),
    "L_SAVE":  ("Remember Stages",           "记住阶段"),
    "L_LOAD":  ("Restore Stages",            "恢复阶段"),
    "L_HELP":  ("How To Use",                "怎么用"),
    "T_WELD":  ("Select a SubTool with Home and Target stages and press this. It mirrors and welds, and both stages stay.",
                "选中带起始/终止阶段的子工具，按一下：自动镜像并焊接，两个阶段都保留。"),
    "T_SAVE":  ("Before any other operation that loses the stages (DynaMesh, ZRemesher, Boolean...): press this first.",
                "做其他会丢阶段的操作（DynaMesh、ZRemesher、布尔等）之前，先按这个。"),
    "T_LOAD":  ("After that operation, press this: the stages are put back on the new mesh.",
                "操作做完后按这个，把阶段装回新模型上。"),
    "T_HELP":  ("Short instructions.", "简单说明。"),
    "L_RPS":   ("Start New Target",          "开始改终止"),
    "L_RPE":   ("Save New Target",           "存为新终止"),
    "T_RPS":   ("To change only the Target pose (Home stays): press this first. It goes to Target; then turn / move it with the Gizmo.",
                "只想改终止位置（起始不动）时先按这个：会切到终止位置，然后用移动轴随便转、挪。"),
    "T_RPE":   ("After turning it, press this: the pose you see becomes the new Target stage, Home stays where it was.",
                "转好后按这个：现在的位置变成新的终止阶段，起始阶段不变。"),
    # 运行时消息
    "M_OK":    ("OK", "知道了"),
    "M_YES":   ("Weld anyway", "直接焊接"),
    "M_NO":    ("Cancel", "取消"),
    "M_EDIT":  ("Turn on Edit mode (press T) and select a SubTool first.",
                "请先进入编辑模式（按 T 键）并选中一个子工具。"),
    "M_MISS":  ("These ZBrush buttons were not found, the plugin cannot run:",
                "找不到以下 ZBrush 按钮，插件无法运行："),
    "M_NOENG": ("The helper program is missing: C:/ZBStageKeep/StageKeepEngine.exe. Run install.bat again.",
                "找不到计算程序 C:/ZBStageKeep/StageKeepEngine.exe，请重新运行 install.bat。"),
    "M_SDIV":  ("This SubTool has subdivision levels. Delete them first (Geometry > Del Lower / Del Higher).",
                "这个子工具有细分级别，请先删除（几何体 → 删除低级 / 删除高级）再运行。"),
    "M_NOSTG": ("This SubTool does not have both a Home and a Target stage, so there is nothing to keep.",
                "这个子工具没有同时存起始（Home）和终止（Target）两个阶段，没有阶段需要保留。"),
    "M_NOSTGW": ("This SubTool does not have both stages. Just mirror and weld it?",
                 "这个子工具没有同时存两个阶段。要直接镜像并焊接吗？"),
    "M_SAVED": ("Stages remembered. Now do your operation (DynaMesh, ZRemesher...), then press Restore Stages. Do not move this SubTool in between.",
                "阶段已记住。现在去做改拓扑的操作，做完按「恢复阶段」。中间不要移动这个子工具。"),
    "M_SAVEF": ("Could not read the stages (code in brackets). Nothing was welded.",
                "读取阶段失败（括号里是代码），没有焊接。"),
    "M_NOREC": ("No remembered stages for this SubTool. Press Remember Stages first (before changing the mesh).",
                "没有找到这个子工具的阶段记录。请在改模型之前先按「记住阶段」。"),
    "M_NOWELD": ("Mirror And Weld is not available for this SubTool. Nothing was changed.",
                 "这个子工具不能用镜像并焊接（按钮不可用），模型没有改动。"),
    "M_DONE":  ("Done. Home and Target stages are back. Use Switch Stage to check.",
                "完成！起始和终止阶段都已装回，可以按 Switch Stage 切换检查。"),
    "M_DONEW": ("Done. Mirrored and welded, both stages kept. Use Switch Stage to check.",
                "完成！已镜像并焊接，起始和终止阶段都保留了，可以按 Switch Stage 切换检查。"),
    "M_MOVEDW": ("This SubTool was moved after its stages were stored, so it is on neither stage. Mirror And Weld needs the Home stage: store the stages again, or Switch Stage to Home, then press this again. Nothing was changed.",
                 "这个子工具存完阶段后被挪动过，现在不在起始也不在终止位置。镜像焊接要在起始位置做：请重新存阶段，或切到起始阶段后再按。模型没有改动。"),
    "M_OFFMID": ("Warning: at the Home stage the open edge of this SubTool is not on the center plane (moved after the stages were stored?). The mirror will not line up. Better: move it back and store the stages again.",
                 "注意：起始位置时模型的开口不在中线上（可能存完阶段后挪动过），镜像会错位、焊不上。建议摆回中线后重新存阶段。"),
    "M_DEF":   ("Note: the two stages of this SubTool also change its shape. Only the move / rotate / scale was kept.",
                "注意：这个子工具的两个阶段之间不只是移动，还有形变。插件只保留了整体的移动、旋转和缩放。"),
    "M_FAIL":  ("Restoring the stages failed. Code: ",
                "恢复阶段失败，代码："),
    "M_FAIL2": ("The mesh is changed but the stages were not written. Ctrl+Z undoes the last steps.",
                "模型已改动但阶段没写回，可以按 Ctrl+Z 撤销。"),
    "M_SWF":   ("The stages were written but Switch Stage is still off. Please check this SubTool.",
                "阶段已写回，但 Switch Stage 仍不可用，请检查这个子工具。"),
    "M_WORK":  ("StageKeep working...", "阶段保留处理中..."),
    "M_HELP1": ("Mirror And Weld Keep Stages: select the SubTool and press it once. That is all.",
                "【镜像焊接并保留阶段】选中带阶段的子工具，按一下就完成。"),
    "M_HELP2": ("For other operations that lose the stages (DynaMesh, ZRemesher, Boolean...): press Remember Stages, do the operation, press Restore Stages.",
                "【记住阶段 / 恢复阶段】用于其他会丢阶段的操作（DynaMesh、ZRemesher 等）：先按记住，做完操作再按恢复。"),
    "M_HELP3": ("Needs: Edit mode, no subdivision levels, Home and Target stages stored.",
                "要求：编辑模式、没有细分级别、已存起始和终止两个阶段。"),
    "M_HELP4": ("Change only the Target pose: press Start New Target (it goes to Target), turn / move it with the Gizmo, press Save New Target. Home stays. Subdivision levels are fine.",
                "【只改终止位置】先按「开始改终止」，用移动轴转/挪，再按「存为新终止」：\n只换终止，起始不动。有细分级别也可以。"),
    "M_RPSTART": ("Home remembered. You are on Target now: turn / move it with the Gizmo, then press Save New Target. Home will not move.",
                  "已记住起始位置，现在在终止位置。\n用移动轴转/挪好以后，按「存为新终止」。起始位置不会变。"),
    "M_RPMOVED": ("Note: this SubTool was moved after its stages were stored, so the remembered Home moved too. If Home is wrong: Switch Stage to Home, put it right, press Start New Target again.",
                  "注意：这个子工具存完阶段后被挪动过，记住的起始也跟着偏了。起始不对的话：切到起始摆正，再按一次「开始改终止」。"),
    "M_RPNOREC": ("Nothing remembered for this SubTool. Press Start New Target first, turn it, then press Save New Target.",
                  "还没有记录。先按「开始改终止」，转好后再按「存为新终止」。"),
    "M_RPCOUNT": ("The points of this SubTool changed since Start New Target (topology changed). Press Start New Target again.",
                  "这个子工具的点数和开始时不一样（中间改过拓扑），请重新按「开始改终止」。"),
    "M_RPSAME":  ("It is still at the remembered Home pose, so nothing was changed. Turn it to the new Target pose first.",
                  "现在的位置和记住的起始一样，没有改动。请先把它转到新的终止位置。"),
    "M_RPDONE":  ("Done! The Target stage is now this pose and Home did not move. Use Switch Stage to check.",
                  "完成！终止阶段已换成现在的位置，起始阶段没变。可以按 Switch Stage 切换检查。"),
    "M_RPFAIL":  ("New Target failed. Code: ", "改终止失败，代码："),
    "M_RPDEL":   ("Done, but a helper SubTool named SK_tmp could not be deleted. Please delete it by hand.",
                  "已完成，但临时子工具 SK_tmp 没能自动删除，请手动删除它。"),
    "M_RPDEF":   ("Note: the shape also changed since Start New Target; the new Target uses the best overall turn / move.",
                  "注意：开始之后形状也改过，新终止按整体转动/移动的最佳匹配算。"),
}

# 日本語（キーは TEXT と同じ）
JA = {
    "L_PAL":   "ステージ保持",
    "L_WELD":  "ミラー溶接でステージ保持",
    "L_SAVE":  "ステージを記憶",
    "L_LOAD":  "ステージを復元",
    "L_HELP":  "使い方",
    "T_WELD":  "Home/Target ステージのあるサブツールを選んで押すだけ。ミラーして溶接し、両方のステージを残します。",
    "T_SAVE":  "ステージが消える他の操作（DynaMesh、ZRemesher、ブーリアンなど）の前に、まずこれを押します。",
    "T_LOAD":  "操作が終わったらこれを押すと、新しいメッシュにステージを戻します。",
    "T_HELP":  "簡単な説明。",
    "L_RPS":   "Target変更を開始",
    "L_RPE":   "新Targetを保存",
    "T_RPS":   "Homeを動かさずTargetだけ変えたい時、まずこれを押します（Targetに切り替わります）。その後ギズモで回転・移動します。",
    "T_RPE":   "回したらこれを押します。今の位置が新しいTargetステージになり、Homeは変わりません。",
    "M_OK":    "OK",
    "M_YES":   "そのまま溶接",
    "M_NO":    "キャンセル",
    "M_EDIT":  "先に Edit モード（T キー）にしてサブツールを選んでください。",
    "M_MISS":  "次の ZBrush ボタンが見つからないため実行できません：",
    "M_NOENG": "計算プログラム C:/ZBStageKeep/StageKeepEngine.exe が見つかりません。install.bat を再実行してください。",
    "M_SDIV":  "このサブツールにはサブディビジョンレベルがあります。先に削除してください（Geometry → Del Lower / Del Higher）。",
    "M_NOSTG": "このサブツールには Home と Target の両方のステージがないため、保持するものがありません。",
    "M_NOSTGW": "このサブツールには両方のステージがありません。そのままミラーして溶接しますか？",
    "M_SAVED": "ステージを記憶しました。トポロジーを変える操作をしてから「ステージを復元」を押してください。途中でこのサブツールを動かさないで。",
    "M_SAVEF": "ステージの読み取りに失敗しました（括弧内はコード）。溶接していません。",
    "M_NOREC": "このサブツールのステージ記録がありません。メッシュを変える前に「ステージを記憶」を押してください。",
    "M_NOWELD": "このサブツールでは Mirror And Weld が使えません（ボタン無効）。モデルは変更していません。",
    "M_DONE":  "完了！Home と Target ステージを戻しました。Switch Stage で切り替えて確認できます。",
    "M_DONEW": "完了！ミラーして溶接し、Home と Target ステージを保持しました。Switch Stage で確認できます。",
    "M_MOVEDW": "ステージ保存後に動かされ、どちらのステージにもありません。Home に切り替えるかステージを保存し直してから押してください。変更していません。",
    "M_OFFMID": "注意：Home（起点）の開口部が中心面にありません（ステージ保存後に動かした？）。ミラーがずれて溶接できません。中心に戻してステージを保存し直してください。",
    "M_DEF":   "注意：このサブツールの 2 つのステージ間には移動だけでなく変形もあります。全体の移動・回転・拡大縮小だけを保持しました。",
    "M_FAIL":  "ステージの復元に失敗しました。コード：",
    "M_FAIL2": "メッシュは変わりましたがステージは書き戻せていません。Ctrl+Z で元に戻せます。",
    "M_SWF":   "ステージは書き戻しましたが Switch Stage がまだ使えません。このサブツールを確認してください。",
    "M_WORK":  "ステージ保持を処理中...",
    "M_HELP1": "【ミラー溶接でステージ保持】ステージのあるサブツールを選んで一度押せば完了。",
    "M_HELP2": "【記憶/復元】ステージが消える他の操作（DynaMesh、ZRemesherなど）：先に記憶、操作後に復元を押します。",
    "M_HELP3": "条件：Edit モード、サブディビジョンなし、Home と Target の両ステージが保存済み。",
    "M_HELP4": "【Targetだけ変更】「Target変更を開始」（Targetに切り替わります）→ギズモで回転・移動→「新Targetを保存」。Homeは動きません。サブディビジョンがあっても可。",
    "M_RPSTART": "Home（起点）を記憶しました。今はTargetです。ギズモで回転・移動してから「新Targetを保存」を押してください。Homeは動きません。",
    "M_RPMOVED": "注意：ステージ保存後に動かされたため、記憶したHomeもずれています。違う時はHomeに切り替えて直し、もう一度「Target変更を開始」を押してください。",
    "M_RPNOREC": "記録がありません。先に「Target変更を開始」を押し、回してから「新Targetを保存」を押してください。",
    "M_RPCOUNT": "開始時から点数が変わっています（トポロジー変更）。もう一度「Target変更を開始」を押してください。",
    "M_RPSAME":  "まだ記憶したHomeの位置のままなので、何も変えていません。先に新しいTargetの位置へ回してください。",
    "M_RPDONE":  "完了！Targetステージを今の位置に変えました。Homeはそのままです。Switch Stageで確認できます。",
    "M_RPFAIL":  "Targetの変更に失敗しました。コード：",
    "M_RPDEL":   "完了しましたが、一時サブツールSK_tmpを自動で削除できませんでした。手動で削除してください。",
    "M_RPDEF":   "注意：開始後に形も変わっています。新しいTargetは全体の回転・移動の最適値で計算しました。",
}
assert set(JA) == set(TEXT), set(JA) ^ set(TEXT)


def strmerge_chain(var, text):
    """中文 text -> 若干行 [VarSet,var,[StrMerge,...]]，每个 StrMerge 不超过 10 个参数。"""
    bs = list(text.encode("utf-8"))
    assert len(bs) < 250, (var, len(bs))
    lines = []
    chunk = bs[:10]
    lines.append("[VarSet,%s,[StrMerge,%s]]" % (var, ",".join("[StrFromAsc,%d]" % b for b in chunk)))
    i = 10
    while i < len(bs):
        chunk = bs[i:i + 9]
        i += 9
        lines.append("[VarSet,%s,[StrMerge,#%s,%s]]" % (var, var, ",".join("[StrFromAsc,%d]" % b for b in chunk)))
    return lines


def text_lines(var, lang):
    en, zh = TEXT[var]
    if lang == "ja":
        # ZBrush wraps Note text at spaces, so a space early in a long Japanese line breaks
        # the line there (M_OFFMID is worded without one); "Switch Stage" keeps its space.
        return strmerge_chain(var, JA[var]) if not JA[var].isascii() else ['[VarSet,%s,"%s"]' % (var, JA[var])]
    if lang == "en":
        en.encode("ascii")
        assert '"' not in en and len(en) < 250, var
        return ['[VarSet,%s,"%s"]' % (var, en)]
    return strmerge_chain(var, zh)


def build(ver, lang):
    out = []
    w = out.append
    w("// StageKeep - keep the Stager Home/Target stages through Mirror And Weld")
    w("// (or any other topology change). Targets ZBrush 2022.0.5 and 2025.0.1.")
    w("// GENERATED by generate_plugin.py - edit the generator, not this file.")
    w("// Pure ASCII; Chinese text is built with StrFromAsc at run time.")
    w("// Helper: %sStageKeepEngine.exe reads job.txt, writes report.txt." % BASE)
    w("[IConfig,%s]" % ver)
    nums = ["SKIDX", "SKRES", "SKVC", "SKI", "SKST", "SKOFF", "SKLEN", "SKANS", "SKMISS",
            "SKOK", "SKDEF", "SKN", "SKJ", "SKRET", "SKV1", "SKV2", "SKV3", "SKV4", "SKV5", "SKV6", "SKSAME", "SKTOL", "SKMOVED", "SKQUD", "SKTRI", "SKMRG", "SKGRP", "SKT2Q", "SKIWELD", "SKSOLO", "SKH1", "SKH2", "SKH3", "SKH4", "SKH5", "SKH6",
            "SKLV", "SKALLOWSD", "SKC0", "SKC1", "SKC2", "SKSRC", "SKHNEW", "SKHA", "SKHB", "SKDELF", "SKRPOK", "SKDEF2"]
    for n in nums:
        w("[VarDef,%s,0]" % n)
    w("[VarDef,SKSTAT(256)]")
    for arr in "ABCDEF":
        w("[VarDef,SKB%s(256)]" % arr)
    strs = ["SKPAL", "SKMSG", "SKNL", "SKLINE", "SKNAME", "SKTMP", "SKCODE", "SKFILE", "SKMISSTXT",
            "SKB1", "SKB2", "SKB3", "SKB4", "SKBASE", "SKENG", "SKJOB", "SKREP",
            "SKCUR", "SKHOME", "SKTARG", "SKWELD", "SKOUTH", "SKOUTT", "SKMODE", "SKPOSE", "SKOTH", "SKPRB", "SKWHERE",
            "SKSUB", "SKNEW", "SKVN", "SKVH", "SKT0", "SKT1", "SKT2", "SKB5", "SKB6"]
    for s in strs:
        w('[VarDef,%s,""]' % s)
    w('[VarSet,SKBASE,"%s"]' % BASE)
    w('[VarSet,SKENG,"%sStageKeepEngine.exe"]' % BASE)
    w('[VarSet,SKJOB,"%sjob.txt"]' % BASE)
    w('[VarSet,SKREP,"%sreport.txt"]' % BASE)
    w("")
    for k in TEXT:
        w('[VarDef,%s,""]' % k)
    w("// labels and tooltips are needed at load time")
    for k in TEXT:
        if k[0] in "LT":
            out.extend(text_lines(k, lang))
    w("[RoutineDef,SKInitStrings,")
    for k in TEXT:
        if k[0] == "M":
            for line in text_lines(k, lang):
                w("  " + line)
    w("]")
    w(BODY)
    return "\n".join(out) + "\n"


BODY = r'''
// ------------------------------------------------------------------ helpers
[RoutineDef,SKNote,
  [NoteIButton,#M_OK,,,,,,,,,0xffffff,,,]
  [VarSet,SKANS,[Note,#SKMSG,,,0x1f1f1f,,600,,,,,,]]
]

// question with Weld anyway / Cancel -> SKANS = 1 for Weld anyway
[RoutineDef,SKAsk,
  [NoteIButton,#M_YES,,,,,,,,,0xffffff,,,]
  [NoteIButton,#M_NO,,,,,,,,,0xffffff,,,]
  [VarSet,SKANS,[Note,#SKMSG,,,0x1f1f1f,,600,,,,,,]]
]

// name of the selected SubTool without a trailing dot -> SKNAME
[RoutineDef,SKGetName,
  [VarSet,SKNAME,[IGetTitle,"Tool:ItemInfo"]]
  [VarSet,SKLEN,[StrLength,#SKNAME]]
  [If,(SKLEN>1),
    [VarSet,SKTMP,[StrExtract,#SKNAME,(SKLEN-1),(SKLEN-1)]]
    [If,([StrFind,".",#SKTMP]=0),[VarSet,SKNAME,[StrExtract,#SKNAME,0,(SKLEN-2)]]]
  ]
  [VarSet,SKFILE,[StrMerge,#SKNAME,".obj"]]
  // SKSUB = "" (Remember / Restore / weld) or "rp/" (New Target)
  [VarSet,SKCUR,[StrMerge,#SKBASE,#SKSUB,"cur/",#SKFILE]]
  [VarSet,SKHOME,[StrMerge,#SKBASE,#SKSUB,"home/",#SKFILE]]
  [VarSet,SKTARG,[StrMerge,#SKBASE,#SKSUB,"target/",#SKFILE]]
  [VarSet,SKNEW,[StrMerge,#SKBASE,"rp/new/",#SKFILE]]
  [VarSet,SKVN,[StrMerge,#SKBASE,"rp/vn/",#SKFILE]]
  [VarSet,SKVH,[StrMerge,#SKBASE,"rp/vh/",#SKFILE]]
  [VarSet,SKT0,[StrMerge,#SKBASE,"rp/t0/SK_tmp.obj"]]
  [VarSet,SKT1,[StrMerge,#SKBASE,"rp/t1/SK_tmp.obj"]]
  [VarSet,SKT2,[StrMerge,#SKBASE,"rp/t2/SK_tmp.obj"]]
  [VarSet,SKWELD,[StrMerge,#SKBASE,"weld/",#SKFILE]]
  [VarSet,SKOUTH,[StrMerge,#SKBASE,"outH/",#SKFILE]]
  [VarSet,SKOUTT,[StrMerge,#SKBASE,"outT/",#SKFILE]]
  [VarSet,SKOTH,[StrMerge,#SKBASE,"other/",#SKFILE]]
  [VarSet,SKPRB,[StrMerge,#SKBASE,"probe/",#SKFILE]]
]

[RoutineDef,SKCheckButtons,
  [VarSet,SKMISS,0]
  [VarSet,SKMISSTXT,""]
  [If,[IExists,"Tool:Geometry:Home Stage"],,[VarInc,SKMISS][VarSet,SKMISSTXT,[StrMerge,#SKMISSTXT," Home Stage"]]]
  [If,[IExists,"Tool:Geometry:Target Stage"],,[VarInc,SKMISS][VarSet,SKMISSTXT,[StrMerge,#SKMISSTXT," Target Stage"]]]
  [If,[IExists,"Tool:Geometry:Switch Stage"],,[VarInc,SKMISS][VarSet,SKMISSTXT,[StrMerge,#SKMISSTXT," Switch Stage"]]]
  [If,[IExists,"Tool:SubTool:All To Home"],,[VarInc,SKMISS][VarSet,SKMISSTXT,[StrMerge,#SKMISSTXT," All To Home"]]]
  [If,[IExists,"Tool:SubTool:All To Target"],,[VarInc,SKMISS][VarSet,SKMISSTXT,[StrMerge,#SKMISSTXT," All To Target"]]]
  [If,[IExists,"Tool:Geometry:Mirror And Weld"],,[VarInc,SKMISS][VarSet,SKMISSTXT,[StrMerge,#SKMISSTXT," Mirror And Weld"]]]
  [If,[IExists,"Tool:Export"],,[VarInc,SKMISS][VarSet,SKMISSTXT,[StrMerge,#SKMISSTXT," Export"]]]
  [If,[IExists,"Tool:Import"],,[VarInc,SKMISS][VarSet,SKMISSTXT,[StrMerge,#SKMISSTXT," Import"]]]
]

// extra buttons for New Target
[RoutineDef,SKCheckButtons2,
  [If,[IExists,"Tool:Geometry:S.Copy"],,[VarInc,SKMISS][VarSet,SKMISSTXT,[StrMerge,#SKMISSTXT," S.Copy"]]]
  [If,[IExists,"Tool:Geometry:S.Paste"],,[VarInc,SKMISS][VarSet,SKMISSTXT,[StrMerge,#SKMISSTXT," S.Paste"]]]
  [If,[IExists,"Tool:SubTool:Extract"],,[VarInc,SKMISS][VarSet,SKMISSTXT,[StrMerge,#SKMISSTXT," Extract"]]]
  [If,[IExists,"Tool:SubTool:Accept"],,[VarInc,SKMISS][VarSet,SKMISSTXT,[StrMerge,#SKMISSTXT," Accept"]]]
  [If,[IExists,"Tool:SubTool:Delete"],,[VarInc,SKMISS][VarSet,SKMISSTXT,[StrMerge,#SKMISSTXT," Delete"]]]
  [If,[IExists,"Tool:Masking:Inverse"],,[VarInc,SKMISS][VarSet,SKMISSTXT,[StrMerge,#SKMISSTXT," Inverse"]]]
]

// SKRES = 1 when the selected SubTool can be processed
[RoutineDef,SKPreflight,
  [RoutineCall,SKInitStrings]
  [VarSet,SKNL,[StrFromAsc,10]]
  [VarSet,SKRES,0]
  [RoutineCall,SKCheckButtons]
  [If,(SKALLOWSD=1),[RoutineCall,SKCheckButtons2]]
  [If,(SKMISS>0),
    [VarSet,SKMSG,[StrMerge,#M_MISS,#SKMISSTXT]][RoutineCall,SKNote]
  ,
    [If,([IGet,"Transform:Edit"]=0)||([SubToolGetCount]<1),
      [VarSet,SKMSG,#M_EDIT][RoutineCall,SKNote]
    ,
      [VarSet,SKLEN,[IGetMax,"Tool:Geometry:SDiv"]]
      [If,(SKLEN>1)&&(SKALLOWSD=0),
        [VarSet,SKMSG,#M_SDIV][RoutineCall,SKNote]
      ,
        [If,[FileExists,#SKENG],
          [VarSet,SKRES,1]
        ,
          [VarSet,SKMSG,#M_NOENG][RoutineCall,SKNote]
        ]
      ]
    ]
  ]
  [If,(SKRES=1),
    [VarSet,SKIDX,[SubToolGetActiveIndex]]
    [RoutineCall,SKGetName]
  ]
]

// show only SubTool SKIDX (OBJ export writes every visible SubTool; the
// All To Home / All To Target buttons then only move this one)
[RoutineDef,SKSoloOn,
  [VarSet,SKVC,[SubToolGetCount]]
  [If,(SKVC>256),[VarSet,SKVC,256]]
  [VarSet,SKI,0]
  [Loop,SKVC,
    [VarSet,SKSTAT(SKI),[SubToolGetStatus,SKI]]
    [VarInc,SKI]
  ]
  [VarSet,SKI,0]
  [Loop,SKVC,
    [VarSet,SKST,SKSTAT(SKI)]
    [If,(SKI=SKIDX),
      [If,((SKST&1)=0),[SubToolSetStatus,SKI,(SKST+1)]]
    ,
      [If,((SKST&1)=1),[SubToolSetStatus,SKI,(SKST-1)]]
    ]
    [VarInc,SKI]
  ]
  [SubToolSelect,SKIDX]
  // remember the user's export / import options, then set ours
  [VarSet,SKQUD,-1][VarSet,SKTRI,-1][VarSet,SKMRG,-1][VarSet,SKGRP,-1][VarSet,SKT2Q,-1][VarSet,SKIWELD,-1]
  [If,[IExists,"Tool:Export:QUD"],[VarSet,SKQUD,[IGet,"Tool:Export:QUD"]][ISet,"Tool:Export:QUD",1]]
  [If,[IExists,"Tool:Export:TRI"],[VarSet,SKTRI,[IGet,"Tool:Export:TRI"]][ISet,"Tool:Export:TRI",0]]
  [If,[IExists,"Tool:Export:MRG"],[VarSet,SKMRG,[IGet,"Tool:Export:MRG"]][ISet,"Tool:Export:MRG",0]]
  [If,[IExists,"Tool:Export:GRP"],[VarSet,SKGRP,[IGet,"Tool:Export:GRP"]][ISet,"Tool:Export:GRP",1]]
  [If,[IExists,"Tool:Import:Tri2Quad"],[VarSet,SKT2Q,[IGet,"Tool:Import:Tri2Quad"]][ISet,"Tool:Import:Tri2Quad",0]]
  [If,[IExists,"Tool:Import:Weld"],[VarSet,SKIWELD,[IGet,"Tool:Import:Weld"]][ISet,"Tool:Import:Weld",0]]
  [VarSet,SKSOLO,1]
]

[RoutineDef,SKSoloOff,
  [If,(SKSOLO=1),
    [VarSet,SKI,0]
    [Loop,SKVC,
      [SubToolSetStatus,SKI,SKSTAT(SKI)]
      [VarInc,SKI]
    ]
    [SubToolSelect,SKIDX]
    [If,(SKQUD>=0),[ISet,"Tool:Export:QUD",SKQUD]]
    [If,(SKTRI>=0),[ISet,"Tool:Export:TRI",SKTRI]]
    [If,(SKMRG>=0),[ISet,"Tool:Export:MRG",SKMRG]]
    [If,(SKGRP>=0),[ISet,"Tool:Export:GRP",SKGRP]]
    [If,(SKT2Q>=0),[ISet,"Tool:Import:Tri2Quad",SKT2Q]]
    [If,(SKIWELD>=0),[ISet,"Tool:Import:Weld",SKIWELD]]
    [VarSet,SKSOLO,0]
  ]
]

// export the selected SubTool to SKTMP
[RoutineDef,SKExport,
  [If,[FileExists,#SKTMP],[FileDelete,#SKTMP]]
  [FileNameSetNext,#SKTMP]
  [IPress,"Tool:Export"]
]

// import SKTMP into the selected SubTool (same topology: only the points move;
// the SubTool takes the file name, which is its own name)
[RoutineDef,SKImport,
  [FileNameSetNext,#SKTMP]
  [IPress,"Tool:Import"]
]

// ------------------------------------------------------------------ remember
// SKOK = 1 on success
// bounding box of the selected SubTool -> SKV1..SKV6 (Mesh3DGet property 2)
[RoutineDef,SKBox,
  [VarSet,SKV1,0][VarSet,SKV2,0][VarSet,SKV3,0][VarSet,SKV4,0][VarSet,SKV5,0][VarSet,SKV6,0]
  [VarSet,SKRET,[Mesh3DGet,2,,,SKV1,SKV2,SKV3,SKV4,SKV5,SKV6]]
]

// SKSAME = 1 when SKV1..SKV6 match the box stored for SubTool SKJ
[RoutineDef,SKBoxSame,
  [VarSet,SKTOL,(SKBD(SKJ)-SKBA(SKJ))+(SKBE(SKJ)-SKBB(SKJ))+(SKBF(SKJ)-SKBC(SKJ))]
  [VarSet,SKTOL,(SKTOL*0.0001)+0.000001]
  [VarSet,SKSAME,1]
  [If,(SKV1-SKBA(SKJ))*(SKV1-SKBA(SKJ))>(SKTOL*SKTOL),[VarSet,SKSAME,0]]
  [If,(SKV2-SKBB(SKJ))*(SKV2-SKBB(SKJ))>(SKTOL*SKTOL),[VarSet,SKSAME,0]]
  [If,(SKV3-SKBC(SKJ))*(SKV3-SKBC(SKJ))>(SKTOL*SKTOL),[VarSet,SKSAME,0]]
  [If,(SKV4-SKBD(SKJ))*(SKV4-SKBD(SKJ))>(SKTOL*SKTOL),[VarSet,SKSAME,0]]
  [If,(SKV5-SKBE(SKJ))*(SKV5-SKBE(SKJ))>(SKTOL*SKTOL),[VarSet,SKSAME,0]]
  [If,(SKV6-SKBF(SKJ))*(SKV6-SKBF(SKJ))>(SKTOL*SKTOL),[VarSet,SKSAME,0]]
]

// SKSAME = 1 when SKV1..SKV6 match the Home box SKH1..SKH6
[RoutineDef,SKBoxHome,
  [VarSet,SKTOL,(SKH4-SKH1)+(SKH5-SKH2)+(SKH6-SKH3)]
  [VarSet,SKTOL,(SKTOL*0.0001)+0.000001]
  [VarSet,SKSAME,1]
  [If,(SKV1-SKH1)*(SKV1-SKH1)>(SKTOL*SKTOL),[VarSet,SKSAME,0]]
  [If,(SKV2-SKH2)*(SKV2-SKH2)>(SKTOL*SKTOL),[VarSet,SKSAME,0]]
  [If,(SKV3-SKH3)*(SKV3-SKH3)>(SKTOL*SKTOL),[VarSet,SKSAME,0]]
  [If,(SKV4-SKH4)*(SKV4-SKH4)>(SKTOL*SKTOL),[VarSet,SKSAME,0]]
  [If,(SKV5-SKH5)*(SKV5-SKH5)>(SKTOL*SKTOL),[VarSet,SKSAME,0]]
  [If,(SKV6-SKH6)*(SKV6-SKH6)>(SKTOL*SKTOL),[VarSet,SKSAME,0]]
]

// SKOK = 1 when home/target of SubTool SKIDX were exported and every SubTool is back
// where it was.
// ZBrush cannot report which stage a SubTool is on, so this uses All To Home / All To
// Target (the only buttons that know Home from Target) and then undoes their effect on
// every SubTool: after All To Home + All To Target a SubTool that was on Target is back
// exactly where it was; one that was on Home is now on Target and one Switch Stage
// brings it back exactly. Which ones moved is seen from their bounding boxes.
[RoutineDef,SKRemember,
  [VarSet,SKOK,0]
  [VarSet,SKCODE,"EXPORT"]
  [VarSet,SKN,[SubToolGetCount]]
  [If,(SKN>256),[VarSet,SKN,256]]
  [VarSet,SKJ,0]
  [Loop,SKN,
    [SubToolSelect,SKJ]
    [RoutineCall,SKBox]
    [VarSet,SKBA(SKJ),SKV1][VarSet,SKBB(SKJ),SKV2][VarSet,SKBC(SKJ),SKV3]
    [VarSet,SKBD(SKJ),SKV4][VarSet,SKBE(SKJ),SKV5][VarSet,SKBF(SKJ),SKV6]
    [VarInc,SKJ]
  ]
  [RoutineCall,SKSoloOn]
  [VarSet,SKTMP,#SKCUR][RoutineCall,SKExport]
  [IPress,"Tool:SubTool:All To Home"]
  [SubToolSelect,SKIDX]
  [VarSet,SKTMP,#SKHOME][RoutineCall,SKExport]
  [RoutineCall,SKBox]
  [VarSet,SKH1,SKV1][VarSet,SKH2,SKV2][VarSet,SKH3,SKV3][VarSet,SKH4,SKV4][VarSet,SKH5,SKV5][VarSet,SKH6,SKV6]
  [IPress,"Tool:SubTool:All To Target"]
  [SubToolSelect,SKIDX]
  [VarSet,SKTMP,#SKTARG][RoutineCall,SKExport]
  [RoutineCall,SKSoloOff]
  // put every SubTool back
  [VarSet,SKMOVED,0]
  [VarSet,SKJ,0]
  [Loop,SKN,
    [SubToolSelect,SKJ]
    [RoutineCall,SKBox]
    [RoutineCall,SKBoxSame]
    [If,(SKSAME=0),
      [If,[IsEnabled,"Tool:Geometry:Switch Stage"],
        [IPress,"Tool:Geometry:Switch Stage"]
        [RoutineCall,SKBox]
        [RoutineCall,SKBoxSame]
      ]
      [If,(SKSAME=0),[VarInc,SKMOVED]]
    ]
    [VarInc,SKJ]
  ]
  [SubToolSelect,SKIDX]
  [If,[FileExists,#SKCUR]&&[FileExists,#SKHOME]&&[FileExists,#SKTARG],
    [VarSet,SKOK,1]
  ]
  [If,(SKMOVED>0),[VarSet,SKOK,0][VarSet,SKCODE,[StrMerge,"MOVED ",SKMOVED]]]
]

// ------------------------------------------------------------------ restore
// helper run on job.txt -> SKOK = 1 and SKDEF on success, SKCODE otherwise
[RoutineDef,SKRunEngine,
  [VarSet,SKOK,0]
  [VarSet,SKCODE,"TIMEOUT"]
  [MemDelete,SKJM]
  [MemCreate,SKJM,4096,0]
  [VarSet,SKOFF,0]
  [VarSet,SKPOSE,"N"]
  [VarSet,SKDEF,0]
  [VarSet,SKLINE,[StrMerge,"mode=",#SKMODE,#SKNL,"sub=",#SKSUB,#SKNL]]
  [VarSet,SKLINE,[StrMerge,#SKLINE,"name=",#SKNAME,#SKNL,"end=1",#SKNL]]
  [VarSet,SKLEN,[StrLength,#SKLINE]]
  [MemWriteString,SKJM,#SKLINE,0,0]
  [MemResize,SKJM,SKLEN]
  [If,[FileExists,#SKJOB],[FileDelete,#SKJOB]]
  [MemSaveToFile,SKJM,#SKJOB,1]
  [MemDelete,SKJM]
  [If,[FileExists,#SKREP],[FileDelete,#SKREP]]
  [ShellExecute,#SKENG]
  [Loop,120,
    [If,[FileExists,#SKREP],[LoopExit],[Delay,0.5]]
  ]
  [If,[FileExists,#SKREP],
    [VarSet,SKLINE,""]
    [MemDelete,SKRM]
    [MemCreateFromFile,SKRM,#SKREP]
    [MemReadString,SKRM,SKLINE,0,1]
    [MemDelete,SKRM]
    [VarSet,SKLEN,[StrLength,#SKLINE]]
    [If,([StrFind,"SK_OK ",#SKLINE]=0),
      [VarSet,SKOK,1]
      // "SK_OK d P": d = 1 when the stages deform, P = H / T / N
      [If,(SKLEN>6),[If,([StrFind,"1",[StrExtract,#SKLINE,6,6]]=0),[VarSet,SKDEF,1]]]
      [If,(SKLEN>8),[VarSet,SKPOSE,[StrExtract,#SKLINE,8,8]]]
    ,
      [If,(SKLEN>6),[VarSet,SKCODE,[StrExtract,#SKLINE,6,(SKLEN-1)]],[VarSet,SKCODE,#SKLINE]]
    ]
  ]
]

// SKOK = 1 on success; shows its own error messages
[RoutineDef,SKRestore,
  [VarSet,SKOK,0]
  [RoutineCall,SKSoloOn]
  [VarSet,SKTMP,#SKWELD][RoutineCall,SKExport]
  [VarSet,SKMODE,"apply"]
  [RoutineCall,SKRunEngine]
  [If,(SKOK=1),
    // store the stage the user is on LAST, so ZBrush's "current stage" matches the mesh
    [If,([StrFind,"T",#SKPOSE]=0),
      [VarSet,SKTMP,#SKOUTH][RoutineCall,SKImport]
      [IPress,"Tool:Geometry:Home Stage"]
      [VarSet,SKTMP,#SKOUTT][RoutineCall,SKImport]
      [IPress,"Tool:Geometry:Target Stage"]
    ,
      [VarSet,SKTMP,#SKOUTT][RoutineCall,SKImport]
      [IPress,"Tool:Geometry:Target Stage"]
      [VarSet,SKTMP,#SKOUTH][RoutineCall,SKImport]
      [IPress,"Tool:Geometry:Home Stage"]
      // the user was on neither stage: put the mesh back where it was
      [If,([StrFind,"N",#SKPOSE]=0),[VarSet,SKTMP,#SKWELD][RoutineCall,SKImport]]
    ]
  ]
  [RoutineCall,SKSoloOff]
  [If,(SKOK=1),
    [If,[IsEnabled,"Tool:Geometry:Switch Stage"],,
      [VarSet,SKOK,0]
      [VarSet,SKMSG,#M_SWF][RoutineCall,SKNote]
    ]
  ,
    [VarSet,SKMSG,[StrMerge,#M_FAIL,#SKCODE,#SKNL,#M_FAIL2]][RoutineCall,SKNote]
  ]
]

[RoutineDef,SKShowDone,
  [VarSet,SKMSG,#SKTMP]
  [RoutineCall,SKNote]
  [If,(SKDEF=1),[VarSet,SKMSG,#M_DEF][RoutineCall,SKNote]]
]

// ------------------------------------------------------------------ button actions
[RoutineDef,SKDoWeld,
  [VarSet,SKSUB,""][VarSet,SKALLOWSD,0]
  [RoutineCall,SKPreflight]
  [If,(SKRES=1),
    [If,[IsEnabled,"Tool:Geometry:Mirror And Weld"],,
      [VarSet,SKRES,0]
      [VarSet,SKMSG,#M_NOWELD][RoutineCall,SKNote]
    ]
  ]
  [If,(SKRES=1),
    [If,[IsEnabled,"Tool:Geometry:Switch Stage"],
      [NoteBar,#M_WORK,0.2]
      [RoutineCall,SKRemember]
      [If,(SKOK=1),
        [NoteBar,#M_WORK,0.5]
        // Mirror And Weld mirrors across the world X=0 plane. On a Target that was rotated
        // or moved sideways the model's own middle is no longer there, so always weld at
        // Home: put the Home points on the mesh (same topology), weld, restore, go back.
        // Home is reached with ZBrush's own Switch Stage (importing the points would leave
        // ZBrush's "current stage" wrong). SKH1..6 = box on Home, read by SKRemember.
        // Mirror And Weld mirrors across the world X/Y/Z = 0 plane: the open seam must be on it
        // at Home. If it is not (e.g. moved after the stages were stored), ask first.
        [VarSet,SKANS,1]
        [VarSet,SKMODE,"mid"][RoutineCall,SKRunEngine]
        [If,(SKOK=1)&&([StrFind,"X",#SKPOSE]=0),
          [NoteBar,"",1]
          [VarSet,SKMSG,#M_OFFMID][RoutineCall,SKAsk]
        ]
        [If,(SKANS=1),
          [SubToolSelect,SKIDX]
          [VarSet,SKWHERE,"H"]
          [RoutineCall,SKBox][RoutineCall,SKBoxHome]
          [If,(SKSAME=0),
            [IPress,"Tool:Geometry:Switch Stage"]
            [RoutineCall,SKBox][RoutineCall,SKBoxHome]
            [If,(SKSAME=1),
              [VarSet,SKWHERE,"T"]
              // the engine measures the welded mesh against cur: it is on Home now
              [RoutineCall,SKSoloOn]
              [VarSet,SKTMP,#SKCUR][RoutineCall,SKExport]
              [RoutineCall,SKSoloOff]
            ,
              // moved after the stages were stored: put it back and stop
              [VarSet,SKWHERE,"N"]
              [IPress,"Tool:Geometry:Switch Stage"]
            ]
          ]
          [If,([StrFind,"N",#SKWHERE]=0),
            [NoteBar,"",1]
            [VarSet,SKMSG,#M_MOVEDW][RoutineCall,SKNote]
          ,
            [SubToolSelect,SKIDX]
            [IPress,"Tool:Geometry:Mirror And Weld"]
            [RoutineCall,SKRestore]
            // restore leaves it on Home (stored last); the user was on Target -> back there
            [If,(SKOK=1)&&([StrFind,"T",#SKWHERE]=0),
              [If,[IsEnabled,"Tool:Geometry:Switch Stage"],[IPress,"Tool:Geometry:Switch Stage"]]
            ]
            [NoteBar,"",1]
            [If,(SKOK=1),[VarSet,SKTMP,#M_DONEW][RoutineCall,SKShowDone]]
          ]
        ]
      ,
        [NoteBar,"",1]
        [VarSet,SKMSG,[StrMerge,#M_SAVEF," (",#SKCODE,")"]][RoutineCall,SKNote]
      ]
    ,
      // no stages to keep: offer the plain ZBrush function
      [NoteIButton,#M_YES,,,,,,,,,0xffffff,,,]
      [NoteIButton,#M_NO,,,,,,,,,0xffffff,,,]
      [VarSet,SKANS,[Note,#M_NOSTGW,,,0x1f1f1f,,600,,,,,,]]
      [If,(SKANS=1),[IPress,"Tool:Geometry:Mirror And Weld"]]
    ]
  ]
]

[RoutineDef,SKDoSave,
  [VarSet,SKSUB,""][VarSet,SKALLOWSD,0]
  [RoutineCall,SKPreflight]
  [If,(SKRES=1),
    [If,[IsEnabled,"Tool:Geometry:Switch Stage"],
      [NoteBar,#M_WORK,0.5]
      [RoutineCall,SKRemember]
      [NoteBar,"",1]
      [If,(SKOK=1),[VarSet,SKMSG,#M_SAVED],[VarSet,SKMSG,[StrMerge,#M_SAVEF," (",#SKCODE,")"]]]
      [RoutineCall,SKNote]
    ,
      [VarSet,SKMSG,#M_NOSTG][RoutineCall,SKNote]
    ]
  ]
]

[RoutineDef,SKDoLoad,
  [VarSet,SKSUB,""][VarSet,SKALLOWSD,0]
  [RoutineCall,SKPreflight]
  [If,(SKRES=1),
    [If,[FileExists,#SKCUR]&&[FileExists,#SKHOME]&&[FileExists,#SKTARG],
      [NoteBar,#M_WORK,0.5]
      [RoutineCall,SKRestore]
      [NoteBar,"",1]
      [If,(SKOK=1),[VarSet,SKTMP,#M_DONE][RoutineCall,SKShowDone]]
    ,
      [VarSet,SKMSG,#M_NOREC][RoutineCall,SKNote]
    ]
  ]
]

// ------------------------------------------------------------------ New Target
// ZBrush keeps ONE world transform D (Home -> Target) per SubTool plus which stage it is on.
// Turning a SubTool on Target never changes D (so Home moves too), and Home Stage / Target
// Stage cannot be stored again once both exist. S.Copy / S.Paste copy D from another SubTool
// and mark the pasted one as "on Home". So: two fresh helper SubTools (Extract) get
// D1 = now -> Home and D2 = Home -> now; paste D1, Switch (-> Home), paste D2, Switch (-> now,
// on Target). ZBrush itself moves the SubTool, so levels, colors and masks are untouched.

// work on the lowest subdivision level (fast export, same point count at Start and Save)
[RoutineDef,SKLowOn,
  [VarSet,SKLV,[IGet,"Tool:Geometry:SDiv"]]
  [VarSet,SKLEN,[IGetMax,"Tool:Geometry:SDiv"]]
  [If,(SKLEN>1),[ISet,"Tool:Geometry:SDiv",1]]
]
[RoutineDef,SKLowOff,
  [If,(SKLV>1),[ISet,"Tool:Geometry:SDiv",SKLV]]
]

// new SubTool without stages, extracted from the selected one -> SKHNEW (-1 if none).
// The selected SubTool keeps its mask: Inverse, Extract the masked part, Inverse back.
[RoutineDef,SKFresh,
  [VarSet,SKSRC,[SubToolGetActiveIndex]]
  [VarSet,SKC1,[SubToolGetCount]]
  [VarSet,SKHNEW,-1]
  [IPress,"Tool:Masking:Inverse"]
  [IPress,"Tool:SubTool:Extract"]
  [IPress,"Tool:SubTool:Accept"]
  [VarSet,SKC2,[SubToolGetCount]]
  [If,(SKC2>SKC1),[VarSet,SKHNEW,[SubToolGetActiveIndex]]]
  [SubToolSelect,SKSRC]
  [IPress,"Tool:Masking:Inverse"]
]

// delete the selected helper; the "not undoable" note is answered with its 2nd button (OK)
[RoutineDef,SKDelSel,
  [VarSet,SKC1,[SubToolGetCount]]
  [IKeyPress,'2',[IPress,"Tool:SubTool:Delete"]]
  [VarSet,SKC2,[SubToolGetCount]]
  [If,(SKC2=SKC1),
    [IKeyPress,13,[IPress,"Tool:SubTool:Delete"]]
    [VarSet,SKC2,[SubToolGetCount]]
  ]
  [If,(SKC2=SKC1),[VarSet,SKDELF,1]]
]

// SubTool SKIDX (shown alone, lowest level) gets Home = rp/home, Target = its current pose.
// SKRPOK = 1 when both stagers were pasted.
[RoutineDef,SKRepose,
  [VarSet,SKRPOK,0]
  [VarSet,SKDELF,0]
  [VarSet,SKHA,-1][VarSet,SKHB,-1]
  [SubToolSelect,SKIDX]
  [RoutineCall,SKFresh]
  [VarSet,SKHA,SKHNEW]
  [If,(SKHA>=0),
    [SubToolSelect,SKHA]
    [VarSet,SKTMP,#SKT0][RoutineCall,SKImport]
    [RoutineCall,SKFresh]
    [VarSet,SKHB,SKHNEW]
  ]
  [If,(SKHB>=0),
    // helper B: D1 = now -> Home; paste it, Switch Stage takes the SubTool to Home
    [SubToolSelect,SKHB]
    [VarSet,SKTMP,#SKT0][RoutineCall,SKImport]
    [IPress,"Tool:Geometry:Home Stage"]
    [VarSet,SKTMP,#SKT1][RoutineCall,SKImport]
    [IPress,"Tool:Geometry:Target Stage"]
    [IPress,"Tool:Geometry:S.Copy"]
    [SubToolSelect,SKIDX]
    [IPress,"Tool:Geometry:S.Paste"]
    [IPress,"Tool:Geometry:Switch Stage"]
    // helper A: D2 = Home -> now; paste it on the SubTool at Home, Switch Stage -> Target
    [SubToolSelect,SKHA]
    [IPress,"Tool:Geometry:Home Stage"]
    [VarSet,SKTMP,#SKT2][RoutineCall,SKImport]
    [IPress,"Tool:Geometry:Target Stage"]
    [IPress,"Tool:Geometry:S.Copy"]
    [SubToolSelect,SKIDX]
    [IPress,"Tool:Geometry:S.Paste"]
    [IPress,"Tool:Geometry:Switch Stage"]
    [VarSet,SKRPOK,1]
  ,
    [VarSet,SKCODE,"EXTRACT"]
  ]
  // helpers away, the later one first (indices stay valid)
  [If,(SKHB>=0),[SubToolSelect,SKHB][RoutineCall,SKDelSel]]
  [If,(SKHA>=0),[SubToolSelect,SKHA][RoutineCall,SKDelSel]]
  [SubToolSelect,SKIDX]
]

[RoutineDef,SKDoRpStart,
  [VarSet,SKSUB,"rp/"][VarSet,SKALLOWSD,1]
  [RoutineCall,SKPreflight]
  [If,(SKRES=1),
    [If,[IsEnabled,"Tool:Geometry:Switch Stage"],
      [NoteBar,#M_WORK,0.3]
      [VarSet,SKMODE,"prep"][RoutineCall,SKRunEngine]
      [RoutineCall,SKLowOn]
      [RoutineCall,SKRemember]
      [SubToolSelect,SKIDX]
      [If,(SKOK=1),
        [VarSet,SKMODE,"which"][RoutineCall,SKRunEngine]
        [SubToolSelect,SKIDX]
        // on Home -> go to Target, the pose to change
        [If,(SKOK=1)&&([StrFind,"H",#SKPOSE]=0),[IPress,"Tool:Geometry:Switch Stage"]]
      ]
      [RoutineCall,SKLowOff]
      [NoteBar,"",1]
      [If,(SKOK=1),
        [If,([StrFind,"N",#SKPOSE]=0),[VarSet,SKMSG,#M_RPMOVED][RoutineCall,SKNote]]
        [VarSet,SKMSG,#M_RPSTART][RoutineCall,SKNote]
      ,
        [VarSet,SKMSG,[StrMerge,#M_RPFAIL,#SKCODE]][RoutineCall,SKNote]
      ]
    ,
      [VarSet,SKMSG,#M_NOSTG][RoutineCall,SKNote]
    ]
  ]
]

[RoutineDef,SKDoRpSave,
  [VarSet,SKSUB,"rp/"][VarSet,SKALLOWSD,1]
  [RoutineCall,SKPreflight]
  [If,(SKRES=1),
    [If,[FileExists,#SKHOME],,
      [VarSet,SKRES,0]
      [VarSet,SKMSG,#M_RPNOREC][RoutineCall,SKNote]
    ]
  ]
  [If,(SKRES=1),
    [NoteBar,#M_WORK,0.2]
    [VarSet,SKMODE,"prep"][RoutineCall,SKRunEngine]
    [RoutineCall,SKLowOn]
    [RoutineCall,SKSoloOn]
    [VarSet,SKTMP,#SKNEW][RoutineCall,SKExport]
    [VarSet,SKMODE,"repose"][RoutineCall,SKRunEngine]
    [VarSet,SKDEF2,SKDEF]
    [VarSet,SKRPOK,0]
    [If,(SKOK=1),
      [NoteBar,#M_WORK,0.5]
      [RoutineCall,SKRepose]
    ]
    [If,(SKRPOK=1),
      // check: now on the new Target; one Switch Stage must give the remembered Home
      [NoteBar,#M_WORK,0.8]
      [SubToolSelect,SKIDX]
      [VarSet,SKTMP,#SKVN][RoutineCall,SKExport]
      [IPress,"Tool:Geometry:Switch Stage"]
      [VarSet,SKTMP,#SKVH][RoutineCall,SKExport]
      [IPress,"Tool:Geometry:Switch Stage"]
      [VarSet,SKMODE,"verify"][RoutineCall,SKRunEngine]
    ]
    [RoutineCall,SKSoloOff]
    [RoutineCall,SKLowOff]
    [NoteBar,"",1]
    [If,(SKRPOK=1)&&(SKOK=1),
      [If,(SKDELF=1),[VarSet,SKMSG,#M_RPDEL],[VarSet,SKMSG,#M_RPDONE]]
      [RoutineCall,SKNote]
      [If,(SKDEF2=1),[VarSet,SKMSG,#M_RPDEF][RoutineCall,SKNote]]
    ,
      [VarSet,SKMSG,[StrMerge,#M_RPFAIL,#SKCODE]]
      [If,([StrFind,"COUNT",#SKCODE]=0),[VarSet,SKMSG,#M_RPCOUNT]]
      [If,([StrFind,"SAMEPOSE",#SKCODE]=0),[VarSet,SKMSG,#M_RPSAME]]
      [If,([StrFind,"NOREC",#SKCODE]=0),[VarSet,SKMSG,#M_RPNOREC]]
      [RoutineCall,SKNote]
    ]
  ]
]

// ------------------------------------------------------------------ UI
[VarSet,SKPAL,[StrMerge,"ZPlugin:",#L_PAL]]
[VarSet,SKB1,[StrMerge,#SKPAL,":",#L_WELD]]
[VarSet,SKB2,[StrMerge,#SKPAL,":",#L_SAVE]]
[VarSet,SKB3,[StrMerge,#SKPAL,":",#L_LOAD]]
[VarSet,SKB4,[StrMerge,#SKPAL,":",#L_HELP]]
[VarSet,SKB5,[StrMerge,#SKPAL,":",#L_RPS]]
[VarSet,SKB6,[StrMerge,#SKPAL,":",#L_RPE]]

[ISubPalette,#SKPAL]

[IButton,#SKB1,#T_WELD,
  [IShowActions,0]
  [IConfig,__VER__]
  [RoutineCall,SKDoWeld]
,,1,,,]

[IButton,#SKB2,#T_SAVE,
  [IShowActions,0]
  [IConfig,__VER__]
  [RoutineCall,SKDoSave]
,,0.5,,,]

[IButton,#SKB3,#T_LOAD,
  [IShowActions,0]
  [IConfig,__VER__]
  [RoutineCall,SKDoLoad]
,,0.5,,,]

[IButton,#SKB5,#T_RPS,
  [IShowActions,0]
  [IConfig,__VER__]
  [RoutineCall,SKDoRpStart]
,,0.5,,,]

[IButton,#SKB6,#T_RPE,
  [IShowActions,0]
  [IConfig,__VER__]
  [RoutineCall,SKDoRpSave]
,,0.5,,,]

[IButton,#SKB4,#T_HELP,
  [IShowActions,0]
  [IConfig,__VER__]
  [RoutineCall,SKInitStrings]
  [VarSet,SKNL,[StrFromAsc,10]]
  [VarSet,SKMSG,[StrMerge,#M_HELP1,#SKNL,#SKNL,#M_HELP3]][RoutineCall,SKNote]
  [VarSet,SKMSG,#M_HELP2][RoutineCall,SKNote]
  [VarSet,SKMSG,#M_HELP4][RoutineCall,SKNote]
,,1,,,]
'''


def main():
    for lang in ("zh", "en", "ja"):
        for ver in ("2025", "2022"):
            d = os.path.join(HERE, "build", lang, ver)
            os.makedirs(d, exist_ok=True)
            txt = build(ver, lang).replace("__VER__", ver)
            txt.encode("ascii")
            assert txt.count("[") == txt.count("]"), "bracket mismatch"
            with open(os.path.join(d, "StageKeep.txt"), "w", encoding="ascii", newline="\r\n") as f:
                f.write(txt)
            print("written", lang, ver, len(txt), "bytes")


if __name__ == "__main__":
    main()
