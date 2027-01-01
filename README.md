# StarWeave Developer & Android Development Tools

StarWeave 的外部引擎电脑转安卓 APK 工具集合：**一个引擎，一个独立压缩包**。

## 工具包

`engine-packages/` 下按引擎区分：
- `StarWeave-renpy-APK-Tool-v0.8.0.zip` — Ren'Py/RP（官方 RAPT 云端构建）
- `StarWeave-kirikiri-APK-Tool-v0.8.0.zip` — KiriKiri/KAG
- `StarWeave-onscripter-APK-Tool-v0.8.0.zip` — ONScripter/NScripter
- `StarWeave-tyrano-APK-Tool-v0.8.0.zip` — TyranoScript/TyranoBuilder
- `StarWeave-rpgmaker-APK-Tool-v0.8.0.zip` — RPG Maker
- `StarWeave-unity-APK-Tool-v0.8.0.zip` — Unity
- `StarWeave-siglus-APK-Tool-v0.8.0.zip` — SiglusEngine
- `StarWeave-bgi-APK-Tool-v0.8.0.zip` — BGI/Ethornell
- `StarWeave-reallive-APK-Tool-v0.8.0.zip` — RealLive
- `StarWeave-yuris-APK-Tool-v0.8.0.zip` — YU-RIS

另附 `StarWeave-Android-Tools-v0.8.0.zip`（工具源码合集，供 SDK 开发引用）。

## 说明

- StarWeave SDK 选择游戏目录后自动检测引擎，弹出“接下来您将会进入{引擎名}的电脑转APK工具…”确认，再进入进度条页面后台加载对应工具。
- GitHub Actions 工作流会为每个引擎包和源码包自动发布 Release，正文带直链下载和更新日志。
- 商业引擎（RPG Maker / Unity / Siglus / BGI / RealLive / YU-RIS）无公开源码转换工具，包内提供识别、下载入口与适配器占位，需要合法授权或后续兼容层。
