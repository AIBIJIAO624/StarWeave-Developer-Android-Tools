# StarWeave（织星）SDK v0.8.0

> v0.8.0 更新：新增**独立的安卓 APK 打包工具界面**（SDK 左侧「安卓 APK 打包工具…」）：
> - 选择游戏目录后自动检测引擎，也支持在下拉框手动改选
> - 点击开始会先提示：`接下来您将会进入{引擎名}的电脑转APK工具.可能会发生错误.但这不会是绝对的事情\n是否继续？`
> - 确认后切换到进度条页面，在后台线程下载/加载对应引擎的电脑转 APK 工具（不卡界面，带下载进度）
> - 支持一键「下载全部转换工具」：Ren'Py(RAPT)、KiriKiri(Kirikiroid2)、ONScripter、TyranoScript 开源工具源码在后台依次下载到 `engines/<引擎>/tool/`；商业引擎会提示没有公开转换工具
> - RP 工具加载完成后自动生成 GitHub Actions RAPT 云端构建包，可继续上传 GitHub 触发 APK 构建
>
> v0.7.0 更新：新增 **RAPT 安卓打包（GitHub 云端构建）**：SDK 左侧「RAPT 安卓打包（GitHub 云端）…」可为 RP 游戏生成一个 GitHub Actions 构建仓库（内含 `.github/workflows/build-android-apk.yml`、`game_project/`、`README-RAPT.md`）。工作流会自行安装 Android SDK、下载官方 Ren'Py 7.8.7 SDK + RAPT，并执行 `./renpy.sh launcher android_build` 生成 APK，Artifacts 中下载 `rp-android-apk`。SDK 也可用临时 GitHub Token 直接推送生成的构建包。
>
> v0.6.7 更新：新增 **`.rpa` / `.rpi` 资源文件解压**：SDK 左侧新增「解压 .rpa 资源文件…」按钮，支持 RPA-3.0 / 2.0 / 1.0（如 DDLC 的 `scripts.rpa`、`images.rpa`、`audio.rpa`、`fonts.rpa`），会按原目录结构还原 `.rpyc`、图片、字体、音频等资源文件；已用 DDLC `scripts.rpa` 实测解出 42 个文件。
>
> v0.6.6 更新：`.swp` 打包时同时内嵌原始 **`.swv` 源脚本**；解压 `.swp` 现在会还原可编辑的 `.swv` 脚本（以及 `.swproj`、compiled.swc 和资源文件）。旧版没有内嵌 `.swv` 的 `.swp` 也能解压，会自动把 compiled.swc 反编译重建为可运行的 `.swv`。
>
> v0.6.5 更新：恢复并强化外部游戏添加入口，解决“不能选择引擎 / 没有类似添加 RP 游戏”的问题：
> - 左侧恢复独立按钮 **「添加 RP 游戏（Ren'Py）」**，直接走 RP 兼容流程
> - 新增 **引擎类型下拉框**：自动识别引擎 / Ren'Py / KiriKiri / ONScripter / Tyrano / RPG Maker / Unity / Siglus / BGI / RealLive / YU-RIS
> - **「添加外部引擎游戏…」** 会先按你选择的引擎类型处理；选择“自动识别引擎”时会弹出可改选的确认框，识别失败也能手动选
> - `.swp` 打包/解压同时包含**资源文件**（图片、字体、音频）：解压后还原到 `game/assets/`，项目文件与编译脚本也一并还原
>
> v0.6.4 更新：完善 StarWeave 专属特殊文件 `.swp` 的打包与**解压**能力，并在「新建项目」增加选项 **「允许其他人分发时解压特殊文件（不推荐）」**（默认不勾选）：
> - `.swp` 只有 StarWeave 能识别和解压，标准 zip/rar 无法打开
> - 默认策略：未允许其他人解压；SDK「解压 .swp」会拒绝，除非作者确认强制解压
> - 勾选“允许”后，打包的 `.swp` 带上允许标记，接收者可在 StarWeave 中直接解压为可运行项目
> - 解压还原 `.swproj`、编译脚本 `compiled.swc` 与 `game/assets` 资源，解压后的项目可直接运行和检查脚本
>
> v0.6.3 更新：添加/启动外部游戏时新增**引擎选择确认框**——自动识别 RP / KiriKiri / ONScripter / Tyrano / RPG Maker 等后仍可手动改选引擎，自动识别失败时也能手动选择，不再卡在“识别不了 RP 或无法选引擎”；内置示例脚本改为详细介绍 StarWeave 自研引擎的功能与相对其他引擎的优势（体积小、启动快、自研 .swv/项目/资源包、按需拉取其他引擎源码）。
>
> v0.6.2 更新：区分并统一两种 LOGO——**应用内 LOGO**（启动 splash / SDK 内的 StarWeave 品牌图）使用蓝紫旋涡 + StarWeave 字标；**图标 LOGO**（`StarWeave.exe` / `StarWeave-86.exe` 文件图标、窗口图标、`.ico`）使用深底紫色五角星 + 星芒图标。`starweave/assets/starweave_logo*.png` 为应用内字标，`starweave/assets/starweave_icon*.png` 和 `starweave.ico` 为图标。
>
> v0.6.1 更新：Windows 启动器 exe 已嵌入星标图标资源，窗口图标与 SDK 窗口图标使用图标 LOGO。
>
> v0.6.0 更新：新增**外部引擎识别 + 按需拉取引擎源码**。添加或启动其他引擎游戏时自动识别并询问用户是否从网上拉取引擎源码：
> - 支持识别 RP / KiriKiri(KAG) / ONScripter(NScripter) / TyranoScript(TyranoBuilder) / RPG Maker / Unity / SiglusEngine / BGI(Ethornell) / RealLive / YU-RIS
> - 识别后弹出确认框：是 → 从配置的开源源码地址下载并解压到 `engines/<引擎>/source/`，写入 `engine.json` 记录；否 → 不下载，主程序继续保持小体积
> - 商业引擎（RPG Maker / Unity / Siglus / BGI / RealLive / YU-RIS）不自动下载源码，会说明需要合法授权或后续自研兼容层
> - 主 SDK 依然不内置任何 RP/外部引擎运行时，体积保持轻量
>
> 初心：StarWeave 必须比 RP 更小、启动更快。因此 v0.5.0 起 **RP 引擎不再打进 StarWeave 主程序**，只保留可选兼容插件；主程序专注自研 `.swv` 引擎的体积与启动优化。
>
> - 电脑主 SDK：约 46MB（不含 RP 运行时）；需要电脑版原版 RP 启动 DDLC 时，再安装可选 `StarWeave-RP-Bridge-PC-v0.4.1.zip`（解压到 SDK 目录或同级 `StarWeave-RP-Bridge-PC` 目录，SDK 自动识别）
>
> v0.4.1 更新：修复 RP 7.8.7 引擎对旧版 RP 游戏（DDLC）的兼容问题——预加载兼容层不再替换 `renpy.substitutions.formatter`，修复 `[prefix_]` 变成 tuple 导致 DynamicImage 找不到 `choice_[prefix_]background.png`，以及 `splash_warning` 文本插值出现 “Empty text tag” 的两处报错。
>
> v0.4.0 更新：接入 RP 7.8.7 原版引擎，DDLC 等 RP 游戏可用原版开场动画/界面/字体/音乐。
>
> v0.3.1 更新：电脑版 RP 项目启动统一走 RP 7.8.7 原版引擎并保留原版开场动画；清理可能跳过 splashscreen 的环境变量，新增 `StarWeave-native.log` 启动日志；旧「转换版」项目若能找到 `conversion_report.txt` 里的原目录，也会自动改用原版 RP 引擎启动。
>
> v0.2.0 更新：新增 RP 原版适配版项目；文件头统一为 `Made with StarWeave / There is no anyting`。

一个纯 Python 自研视觉小说引擎与 SDK。**不是 Ren'Py 套壳**：拥有自己的脚本语言 `.swv`、项目格式 `.swproj`、运行机制和启动器。

> 引擎启动时会最先显示 StarWeave LOGO（splash，可点击跳过）。

---

## 快速开始（Windows）

1. 解压整个压缩包（保持 `lib/`、`StarWeave.exe`、`StarWeave.py` 在同一目录）
2. 双击 **`StarWeave.exe`**（64 位 Windows）或 **`StarWeave-86.exe`**（32 位）
3. 点击「＋ 新建项目」→ 创建 → 选中项目 → 「▶ 运行游戏」

**不需要安装 Python / pygame / Tkinter**：`lib/py312-windows-x86_64/` 与 `lib/py312-windows-i686/` 已内置完整的 Python 3.12.16 + pygame-ce 2.5.9 + Tkinter。

Linux / macOS：目前用 `bash StarWeave.sh` 调用系统 Python3（需要 `pip install pygame-ce`）；后续补 `lib/` 下的 Linux/macOS 运行时。

导出的游戏目录与 Ren'Py 类似：把 `StarWeave.exe`（可改名为游戏名.exe）、`StarWeave.py`、`starweave/`、`lib/` 和 `game/`（含 `game.swp`）放在一起。exe 发现同目录有 `game/` 时会直接运行游戏，不再打开 SDK。

---

## 目录结构

```
StarWeave-SDK/
├─ StarWeave.exe           # Windows x64 启动器（由 build_exe.bat 生成）
├─ StarWeave-86.exe        # Windows x86 启动器（由 build_exe_32.bat 生成）
├─ StarWeave.py            # 跨平台 Python 启动入口
├─ StarWeave.sh            # Linux / macOS 启动脚本
├─ StarWeave.bat           # Windows 免 exe 的快速启动
├─ build_exe.bat           # 打包 Windows x64 exe（需 64 位 Python）
├─ build_exe_32.bat        # 打包 Windows x86 exe（需 32 位 Python）
├─ requirements.txt
├─ install_deps.bat        # Windows 一键装依赖
├─ starweave/
│  ├─ script.py            # .swv 词法/语法解析与编译
│  ├─ vm.py                # 无界面脚本虚拟机（可测试）
│  ├─ runtime.py           # pygame-ce 运行时（含 LOGO splash）
│  ├─ sdk.py               # Tkinter SDK 启动器
│  ├─ templates.py         # 项目模板与 .swproj 读写
│  ├─ pngutil.py           # 无依赖 PNG 生成（模板背景）
│  └─ assets/              # StarWeave LOGO
├─ projects/               # SDK 创建的项目都在这里
├─ docs/logo_src.jpg       # 原始 LOGO 图
└─ tests/selftest.py       # 无界面自测
```

一个项目：

```
projects/MyFirstVN/
├─ .swproj                 # 项目元数据（JSON）
├─ game/
│  ├─ scripts/script.swv   # 自研脚本
│  └─ assets/
│     ├─ backgrounds/      # scene 背景
│     ├─ sprites/          # show 立绘
│     ├─ audio/music/      # play music
│     └─ fonts/            # 可选自定义字体
└─ saves/                  # 存档 .swsave
```

---

## `.swv` 脚本语言（v0.1）

缩进式语法，注释用 `#`，每个文件由 `label` 块组成：

```swv
label start:
    scene room
    play music bgm_soft loop
    say "？？？" "欢迎来到 StarWeave。"
    say "Narrator" "只有一段文本时表示旁白。"
    show girl at center
    say "少女" "立绘可以出现在 left / center / right。"
    choice:
        "继续了解" -> more
        "直接结束" -> ending

label more:
    set score = 1
    if score == 1:
        say "少女" "变量判断通过。"
    jump ending

label ending:
    hide girl
    say "Narrator" "结束。"
    end
```

### 指令表

| 指令 | 说明 |
|---|---|
| `label 名称:` | 定义标签，入口默认是 `start` |
| `say "文本"` | 旁白 |
| `say "说话人" "文本"` | 对话 |
| `scene 背景名 [with 效果]` | 切换背景（`game/assets/backgrounds/`，支持 png/jpg/jpeg/webp/bmp） |
| `show 立绘名 [at 位置]` | 显示立绘（`game/assets/sprites/`）；位置 `farleft/left/center/right/farright` |
| `hide 立绘名` | 隐藏立绘 |
| `jump 标签` | 跳转 |
| `call 标签` / `return` | 调用/返回子流程 |
| `set 变量 = 表达式` | 设置变量（表达式受限 eval，无内置函数） |
| `if 条件:` / `else:` | 条件分支 |
| `choice:` | 选项块，每个选项 `"文本" -> 标签` |
| `play music 文件名 [loop]` | 播放 `game/assets/audio/music/` 下的 ogg/mp3/wav/flac |
| `stop music` | 停止音乐 |
| `play sound 文件名 [loop]` | 播放音效 `game/assets/audio/sound/` |
| `stop sound` | 停止音效 |
| `persist 变量 = 表达式` | 设置持久变量，跨存档保留（`saves/persistent.json`），可用 `persistent.变量` 读取 |
| `stop music` | 停止音乐 |
| `end` | 结束游戏 |

运行按键：
- 鼠标左键 / 空格 / 回车：推进对话
- 数字键 1-9：选择选项
- **F5** 快速存档，**F9** 快速读档（`saves/quicksave.swsave`）
- **PageUp / Backspace**：回滚到上一句（保留对话记录）
- **H**：打开/关闭对话历史
- **A**：切换自动播放（自动续句）
- **S**：切换快进
- **Esc**：打开/关闭系统菜单（继续游戏 / 存档 / 读档 / 设置 / 退出）
- 系统菜单里：6 个可视化存档槽（时间+文本预览）、文字速度（慢/中/快/瞬间）、字号（小/中/大/特大），设置保存到 `saves/settings.json`

---

## StarWeave 专属资源包 `.swp`

游戏要分发给玩家时，用 SDK 里的 **「打包 .swp」** 按钮（或 `pack_project()`）把：

- 编译后的脚本（`.swv` → 编译指令，不保留源码）
- `assets/` 下所有图像、字体、音频

一起打进 `game/game.swp`。

`.swp` **不是 zip**，也不是 tar：
- 自定义文件头 `SWPKGV1` + 随机 salt
- 索引和数据都用 SHA-256 密钥流逐字节异或后 zlib 压缩
- 索引自身也被加密；普通解压工具（WinRAR / 7-Zip / unzip）直接打不开
- 只有 StarWeave 引擎的 `starweave/archive.py` 能解析

运行时如果 `game/` 里有 `.swp`，会**优先读取资源包**；没有 `.swp` 时才读取散装 `.swv` / 资源文件（开发调试用）。注意：修改散装脚本后如果存在旧 `.swp`，需要重新点「打包 .swp」或删除旧包才会生效。

## 检测到 Ren'Py 游戏时的选项

当目录里存在 `game/*.rpa` 时，StarWeave（SDK「添加 Ren'Py 游戏」按钮或运行时 `--play`）会弹出：

> 已识别到 Ren'Py 游戏，在开始游戏之前，请做出如下选择。
>
> 1. 使用内置 Ren'Py 7.8.7 原版引擎直接启动（推荐：100% 原版画面/动画/字体/音乐）
> 2. 在 StarWeave 项目列表创建原版适配版项目（同一套原版脚本/图片/字体/音乐，同样调用原版 Ren'Py 引擎）

- 选项 1：直接调用内置的 **Ren'Py 7.8.7 原版引擎**（`renpy-7.8.7/`）运行原游戏，不转换、不复制游戏文件，画面/开场动画/屏幕语言/ATL/字体/音乐与原版完全一致
- 选项 2：生成 **StarWeave 原版适配版项目**，在 SDK 项目列表中作为一个项目管理；启动该项目时同样调用内置 Ren'Py 原版引擎，仍使用原游戏目录里的同一套脚本/图片/字体/音乐

## 电脑版引擎

StarWeave 以 **自研 `.swv/.swproj/.swp` 引擎** 为绝对主线：

- 自研脚本语言、VM、pygame 渲染器；启动只导入最小模块，项目目录快速扫描
- 不携带 RP 运行时；如需电脑版原版 RP 启动 DDLC，可另装可选 `StarWeave-RP-Bridge-PC-v0.4.1.zip`，SDK 会自动识别
- `starweave/renpy_vm.py` + `starweave/renpy_screen.py` 的自研 RP 兼容解释器保留为回退/研究实现（SL2 屏幕、ATL 时间线、立绘合成、诗词小游戏、存读档等）

## 其他引擎游戏识别与按需拉取源码

SDK「添加外部引擎游戏（RP / KiriKiri / ONScripter 等）」以及运行时 `StarWeave.py --play <游戏目录>` 会自动识别目录特征。除 RP 走原有兼容流程外，识别到其他引擎时询问：

> 检测到 {引擎名} 游戏：… / 证据：…  
> 是否从网上拉取该引擎源码，用于 StarWeave 适配？

- 同意后下载配置的官方/开源仓库源码包，解压到 `engines/<引擎id>/source/`，并写入 `engines/<引擎id>/engine.json`
- 已拉取过的引擎会直接显示安装位置；当前版本此功能负责“识别 + 按需获取源码”，各引擎适配器后续接入
- 开源源码地址：
  - RP：`https://www.renpy.org/dl/7.8.7/renpy-7.8.7-sdk.tar.bz2`
  - KiriKiri：`https://github.com/zeas2/Kirikiroid2/archive/refs/heads/master.zip`
  - ONScripter：`https://github.com/bitmingw/ONScripter/archive/refs/heads/master.zip`
  - TyranoScript：`https://github.com/ShikemokuMK/tyranoscript/archive/refs/heads/master.zip`
- 商业引擎（RPG Maker / Unity / SiglusEngine / BGI / RealLive / YU-RIS）没有公开源码，不会自动下载，只提示需要授权或后续兼容层
- 识别代码在 `starweave/engines.py`，可继续扩展更多 Gal 引擎指纹

## `.swp` 专属特殊文件与解压策略

- **打包**：SDK「打包 .swp」把编译脚本 `compiled.swc` 和 `game/assets` 资源加密封装成 `.swp`（非 zip，标准解压工具无法识别，只有 StarWeave 能读取）
- **创建项目时**：勾选「允许其他人分发时解压特殊文件（不推荐）」，会把 `allow_recipient_unpack` 写入 `.swproj`，打包时写入 `.swp` 标记
  - 不勾选（默认/不推荐）：接收者无法直接解压，SDK 解压时会提示并需要作者确认强制解压
  - 勾选：接收者可以直接用 SDK「解压 .swp」恢复为可运行项目
- **解压**：SDK「解压 .swp」选择 `.swp` 后选择输出目录，会生成 `<原文件名>_unpacked/`，包含 `.swproj`、**还原的 `.swv` 源脚本**（`game/scripts/`）、`compiled.swc` 和 `game/assets/` 资源；解压后的项目可以直接启动，也可以继续修改脚本和资源。旧 `.swp` 没有内嵌 `.swv` 时，会自动从 `compiled.swc` 反编译重建 `.swv`

## 文件头

所有由 StarWeave 生成的文本/存档/资源包文件（`.swv`、`.swproj`、`.swp`、`.swsave`、`persistent.json`、`settings.json`、直接模式存档槽、转换报告等）在用记事本打开时，文件最上方显示：

```text
Made with StarWeave
There is no anyting
```

读取器会自动跳过该文件头，并兼容旧的无文件头文件；`.swp` 在文件头之后才是原来的 `SWPKGV1` 加密容器数据。

## Ren'Py 转换器（DDLC 实测）

`starweave/renpy_rpyc.py` 是纯 Python 实现的 Ren'Py `.rpyc`（RPC2 AST）读取与转换器，不导入 Ren'Py：

- 解包 `.rpa` 中的字体/图片/音频并映射到 StarWeave `assets/`
- 解析 `.rpyc` 的 AST：Label / Translate / Say / Scene / Show / Hide / Jump / Call / Return / If / Menu 等
- 生成 StarWeave `.swv` 脚本，同时输出 `conversion_report.txt`

DDLC（心跳文学部 1.1.1）实测转换：
- 耗时约 2.3 秒
- 301 个标签、14166 条指令、10297 句对话
- 456 张图片、12 个字体、64 个音频
- `.swv` 脚本检查通过

目前会跳过：Python 代码块、自定义 UserStatement、Screen、ATL/Transform、ShowLayer 等；
这些会记录在转换报告的警告里，后续通过兼容层补齐。

## Ren'Py `.rpa` 资源包支持

`starweave/rpa.py` 可以读取 Ren'Py 的 RPA-3.0 / 2.0 / 1.0 资源包：

```bash
python -m starweave.rpa list "/路径/game/scripts.rpa"
python -m starweave.rpa extract "/路径/game/fonts.rpa" out_fonts
```

已在 DDLC（心跳文学部）上验证：`scripts.rpa`(42 项)、`fonts.rpa`(12 项)、`images.rpa`(455 项) 均可列出并解出。

注意：DDLC 的剧本是 Ren'Py 6.99 编译出的 `.rpyc`，读取 `.rpa` 只是第一步；把 `.rpyc` 转成 StarWeave 的 `.swv` 兼容转换器是下一阶段工作。

## 命令行工具

```bash
# 只检查脚本（不需要 pygame）
python -m starweave.runtime projects/MyFirstVN --check

# 运行游戏
python -m starweave.runtime projects/MyFirstVN

# 无界面自测
python tests/selftest.py
```

---

## 平台与性能路线

| 平台 | 方案 | 状态 |
|---|---|---|
| Windows x64 / ARM64 | Python + pygame-ce + PyInstaller | 已支持（源码运行） |
| Linux x64 / ARM64 | Python + pygame-ce | 已支持 |
| macOS | Python + pygame-ce | 可运行 |

启动速度优化方向：
- 运行时启动阶段只导入最小模块（`runtime` 不导入 GUI/Tk）
- 脚本编译结果可缓存为 `.swc` 字节码式指令表，二次启动免解析
- 资源按需加载 + 统一缓存
- 去掉 Ren'Py 那套 Python 运行时/插件初始化，目标桌面冷启动明显快于 Ren'Py

---

## 版权与许可

StarWeave（织星）Visual Novel Engine
Copyright © HOS. All rights reserved.

本项目基于 Python 构建，并使用 pygame-ce（SDL2）作为运行时图形/音频库。
第三方组件遵循各自的许可证，详见 `THIRD_PARTY_NOTICES.txt` 和 `LICENSE`。
使用 StarWeave 创作的游戏脚本、剧情、图片和音频，其版权归游戏作者所有。

StarWeave 是独立引擎；`.swv`、`.swproj`、`.swp`、`.swsave` 均为 StarWeave 自己的格式。
