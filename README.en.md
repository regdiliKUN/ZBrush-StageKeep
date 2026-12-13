[简体中文](README.md) | **English** | [日本語](README.ja.md)

# StageKeep · ZBrush Plugin

Once a SubTool has Stager **Home** and **Target** stages stored, any operation that changes the point count, such as **Mirror And Weld**, loses both stages.
Until now you had to save a copy to keep the stages, weld, then copy the stages back. This plugin does all of that for you: **select the SubTool and press one button.**

- Supports **ZBrush 2022.0.5** and **ZBrush 2025.0.1** (tested)
- **Chinese build** (Z插件 → 阶段保留) **English build** (ZPlugin → StageKeep) and **Japanese build** (Zプラグイン → ステージ保持, added in v1.0.1) with identical features
- Besides Mirror And Weld, it also works with other operations that lose stages, such as DynaMesh, ZRemesher and Booleans ("Remember Stages" → do the operation → "Restore Stages")
- **Change only the Target pose, Home stays** (v1.3.0): "Start New Target" → turn it with the Gizmo → "Save New Target". Handy for a head kept straight on Home for symmetric sculpting and turned on Target
- No Python needed: the calculation program is a tiny exe

> If you find it useful, please give it a ⭐ Star!

## Installation

1. Download the zip from [Releases](../../releases) and unzip it.
2. Close ZBrush, double-click `install.bat` and choose **1 = Chinese**, **2 = English** or **3 = Japanese**.
   If ZBrush is not found, run it like this: `install.bat en "ZBrush installation folder" 2025`.
3. Open ZBrush, press **Ctrl+Shift+L** and load `ZStartup\ZPlugs64\StageKeep.txt` once. From then on it loads automatically at every start.
4. Use it from **ZPlugin → StageKeep** on the left.

## Usage

| Button | How to use |
|---|---|
| **Mirror And Weld Keep Stages** | Select a SubTool that has Home/Target stages and press it |
| **Remember Stages** / **Restore Stages** | Press "Remember" before DynaMesh, ZRemesher etc., and "Restore" afterwards |
| **Start New Target** / **Save New Target** | Press "Start" (it goes to Target), turn / move it with the Gizmo, press "Save": only the Target stage changes, Home stays. Subdivision levels are fine |
| **How To Use** | Shows a short guide |

Requirements: Edit mode; the SubTool has no subdivision levels (ZBrush's own Mirror And Weld requires this too); both Home and Target stages are stored.

While it runs you will see other parts flicker briefly. This is normal; they return exactly to their original place at the end. The reason is explained in "How it works" below.

**Works on the Target stage too (v1.1.0)**: ZBrush's Mirror And Weld always mirrors across the world X=0 plane, so welding while the model sits on a rotated Target stage mirrors it to the wrong place and the stages break. When the SubTool is on Target, the plugin now switches to Home, welds there, then switches back. **Center check (v1.2.0)**: if you move a model after storing its stages, ZBrush moves the stages with it, so Home may no longer sit on the center plane and the weld goes wrong. Before welding, the plugin checks that the open edge is on the X, Y or Z = 0 plane at Home; if not, it warns you and lets you choose Weld anyway or Cancel (Cancel changes nothing). Closed parts (e.g. an ear copied to the other side) are not checked. Keep the half you sculpt on the -X side (ZBrush keeps -X).

Full guide: [使用说明.md](使用说明.md) (Chinese)

## How it works

1. The plugin exports the SubTool's current position, Home stage and Target stage.
2. The calculation program works out how the model moves, rotates and scales as a whole from the current position to each stage.
3. After the topology changes, it applies these two transforms to the new model and stores them again as Home and Target.

Stages that differ only by move, rotate and scale are restored exactly. If there is also deformation between the two stages, the plugin warns you: in that case only the overall movement can be kept.

How ZBrush Stager works, as found by testing (same in 2022 and 2025):
- A stage stores a whole-object transform. ZBrush remembers which stage you are currently at, and Switch Stage moves relative to it.
- Each SubTool keeps one overall transform (Home → Target) plus which stage it is on. Moving the model does not change that transform, so turning it on Target drags Home along.
- Once both stages are stored, pressing Home Stage / Target Stage does not overwrite them (by hand either; checked 2026-12-13).
- S.Copy / S.Paste in Geometry copy that transform from another SubTool, and the pasted SubTool counts as on Home. "New Target" stores one transform on each of two temporary SubTools and pastes / switches twice.
- Scripts cannot read which stage you are currently at. Only All To Home / All To Target can tell Home and Target apart, and they switch every SubTool that has stages.
  So the plugin first records each SubTool's position with its bounding box, and afterwards switches each SubTool that changed once more so that they return exactly to how they were.

## Modifying / building

```
build.bat
```

This generates `build/{zh,en,ja}/{2025,2022}/StageKeep.txt`, compiles `engine/StageKeepEngine.exe` with the C# compiler that comes with Windows, and runs the offline tests. Python 3 is required.
`tests/make_test.py` generates a test scene inside ZBrush: two parts with stages, plus Setup / Check buttons.

Tested on ZBrush 2022.0.5 and 2025.0.1. The English build has the same code as the Chinese build, but it has not been tested in ZBrush.

## License

[AGPL-3.0](LICENSE)
