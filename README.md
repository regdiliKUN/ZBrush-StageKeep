**简体中文** | [English](README.en.md) | [日本語](README.ja.md)

# 阶段保留 StageKeep · ZBrush 插件

子工具存了 Stager 的起始（Home）和终止（Target）阶段以后，只要做了**镜像并焊接**这类改变点数的操作，两个阶段就会丢失。
以前只能先复制一份副本保存阶段，焊接完再把阶段拷回去。这个插件把这些步骤全部自动做完：**选中子工具，按一下就好。**

- 支持 **ZBrush 2022.0.5** 和 **ZBrush 2025.0.1**（实测通过）
- **中文版**（Z插件 → 阶段保留）、**英文版**（ZPlugin → StageKeep）和 **日文版**（Zプラグイン → ステージ保持，v1.0.1 新增），功能完全一样
- 除了镜像焊接，DynaMesh、ZRemesher、布尔等会丢阶段的操作也能用（「记住阶段」→ 做操作 →「恢复阶段」）
- **只改终止位置、起始不动**（v1.3.0）：「开始改终止」→ 用移动轴转 →「存为新终止」。适合起始摆正用来对称雕刻、终止转个角度的头
- 不需要装 Python：计算程序是一个很小的 exe

<!-- GIF 占位 / GIF placeholder：录好后放到 docs/demo.gif，删掉下一行首尾的注释符号即可显示 -->
<!-- <p align="center"><img src="docs/demo.gif" width="720" alt="demo"></p> -->

> 觉得好用的话，点个 ⭐ Star 支持一下 · If you find it useful, please give it a ⭐ Star!

## 安装

1. 在 [Releases](../../releases) 里下载 zip 并解压。
2. 关闭 ZBrush，双击 `install.bat`，选 **1 = 中文**、**2 = English** 或 **3 = 日本語**。
   如果没找到 ZBrush，可以这样运行：`install.bat zh "ZBrush 安装文件夹" 2025`。
3. 打开 ZBrush，按 **Ctrl+Shift+L**，选 `ZStartup\ZPlugs64\StageKeep.txt` 加载一次。以后每次启动都会自动加载。
4. 在左侧 **Z插件 → 阶段保留** 里使用。

## 用法

| 按钮 | 用法 |
|---|---|
| **镜像焊接并保留阶段** | 选中带起始/终止阶段的子工具，按一下 |
| **记住阶段** / **恢复阶段** | 做 DynaMesh、ZRemesher 等操作之前按「记住」，做完之后按「恢复」 |
| **开始改终止** / **存为新终止** | 先按「开始改终止」（会切到终止位置），用移动轴转/挪，再按「存为新终止」：只换终止阶段，起始不动；有细分级别也能用 |
| **怎么用** | 弹出简短说明 |

要求：编辑模式；子工具没有细分级别（ZBrush 自带的镜像并焊接也有这个要求）；已经存了起始和终止两个阶段。

运行时你会看到别的零件闪一下，这是正常现象，结束后它们会精确回到原位。原因见下面的「原理」。

**终止位置也能焊（v1.1.0）**：ZBrush 的镜像焊接总是按世界中线（X=0）镜像，模型停在转过角度的终止位置时直接焊会镜像歪、阶段乱。插件发现模型在终止位置，会先切回起始位置焊接，焊完再切回去。**开口不在中线时先提醒（v1.2.0）**：存完阶段后再挪动模型，ZBrush 会让阶段跟着一起走，起始位置就不在中线上了，焊接会错位。插件焊接前会检查起始位置时模型的开口边是否落在中线（X/Y/Z=0）上，不在就提醒，你可以选「直接焊接」或「取消」（取消时模型不动）。封闭的零件（比如要复制到另一边的耳朵）不检查。要雕的那一半放在 -X 一侧（ZBrush 保留 -X）。

完整说明：[使用说明.md](使用说明.md)

## 原理

1. 插件导出这个子工具的当前位置、起始阶段和终止阶段。
2. 计算程序算出从当前位置到两个阶段，各自是怎样整体移动、旋转和缩放的。
3. 拓扑改变后，把这两个变换套到新模型上，重新存成起始和终止阶段。

只做移动、旋转、缩放的阶段可以精确还原。两个阶段之间如果还有形变，插件会提醒你：这种情况只能保留整体的移动部分。

实测得到的 ZBrush Stager 机制（2022 和 2025 一样）：
- 阶段存的是整体变换。ZBrush 会记住当前停在哪个阶段，Switch Stage 是相对它移动的。
- 每个子工具只存一个“起始→终止”的整体变换和“现在在哪个阶段”。挪动模型不改这个变换，所以在终止位置转动后起始也会跟着歪。
- 两个阶段都存好以后，Home Stage / Target Stage 再按也不会覆盖（手动按也一样，2026-12-13 实测）。
- Geometry 里的 S.Copy / S.Paste 能把别的子工具的变换贴过来，贴完当前位置算“起始”。「改终止」就是用两个临时子工具各存一个变换，贴两次、切两次完成的。
- 脚本读不出当前停在哪个阶段。能分清起始和终止的只有 All To Home / All To Target，而它们会让所有带阶段的子工具一起切换。
  所以插件事先用包围盒记下每个子工具的位置，用完后把变了的子工具各切换一次，让它们精确回到原样。

## 修改 / 构建

```
build.bat
```

这一步会生成 `build/{zh,en,ja}/{2025,2022}/StageKeep.txt`，用 Windows 自带的 C# 编译器编译 `engine/StageKeepEngine.exe`，并运行离线测试。需要装 Python 3。
`tests/make_test.py` 能生成 ZBrush 内的测试场景：两个带阶段的零件，加上 Setup / Check 按钮。

---

## English

**StageKeep** keeps a SubTool's Stager **Home** and **Target** stages through **Mirror And Weld**. Select the SubTool and press one button.
It also works around any other operation that changes the point count and loses the stages (DynaMesh, ZRemesher, Booleans…). Use **Remember Stages**, do the operation, then **Restore Stages**.

Install: download the zip from Releases and run `install.bat`, choosing **2 = English**. Then, in ZBrush, press **Ctrl+Shift+L** and load `ZStartup\ZPlugs64\StageKeep.txt` once. The buttons are in **ZPlugin > StageKeep**.

Tested on ZBrush 2022.0.5 and 2025.0.1. The English build has the same code as the Chinese build, but it has not been tested in ZBrush. A Japanese build (option 3) was added in v1.0.1.

## License

[AGPL-3.0](LICENSE)
