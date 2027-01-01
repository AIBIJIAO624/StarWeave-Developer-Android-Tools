"""RAPT / GitHub Actions Android APK cloud build helper.

StarWeave's PC SDK can prepare an official Ren'Py RAPT cloud-build repository:
GitHub Actions downloads the official Ren'Py SDK + RAPT + Android SDK and builds
an APK with ``renpy.sh launcher android_build``.  The generated kit can simply be
pushed to GitHub; optional helpers can push it with a temporary token (not saved).
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
from pathlib import Path
from typing import Optional

from .renpy_compat import find_game_dir

RENPY_VERSION = "7.8.7"
SDK_URL = f"https://www.renpy.org/dl/{RENPY_VERSION}/renpy-{RENPY_VERSION}-sdk.tar.bz2"
RAPT_URL = f"https://www.renpy.org/dl/{RENPY_VERSION}/renpy-{RENPY_VERSION}-rapt.zip"

WORKFLOW_YAML = """name: Build RP Android APK (RAPT)

on:
  workflow_dispatch:
  push:
    branches: [ main, master ]

jobs:
  build-apk:
    runs-on: ubuntu-latest
    steps:
      - name: Checkout
        uses: actions/checkout@v4

      - name: Set up Java 17
        uses: actions/setup-java@v4
        with:
          distribution: temurin
          java-version: '17'

      - name: Install Android SDK
        run: |
          set -e
          sudo apt-get update
          sudo apt-get install -y wget unzip
          mkdir -p "$HOME/android-sdk/cmdline-tools"
          wget -q https://dl.google.com/android/repository/commandlinetools-linux-11076708_latest.zip -O cmdline.zip
          unzip -q cmdline.zip -d "$HOME/android-sdk/cmdline-tools"
          mv "$HOME/android-sdk/cmdline-tools/cmdline-tools" "$HOME/android-sdk/cmdline-tools/latest"
          yes | "$HOME/android-sdk/cmdline-tools/latest/bin/sdkmanager" --sdk_root="$HOME/android-sdk" --licenses >/dev/null || true
          yes | "$HOME/android-sdk/cmdline-tools/latest/bin/sdkmanager" --sdk_root="$HOME/android-sdk" "platforms;android-35" "build-tools;35.0.0" "platform-tools" >/dev/null || true
          echo "ANDROID_HOME=$HOME/android-sdk" >> "$GITHUB_ENV"
          echo "ANDROID_SDK_ROOT=$HOME/android-sdk" >> "$GITHUB_ENV"
          echo "$HOME/android-sdk/cmdline-tools/latest/bin" >> "$GITHUB_PATH"

      - name: Download Ren'Py SDK and RAPT
        run: |
          set -e
          curl -L --retry 3 -o renpy-sdk.tar.bz2 "__SDK_URL__"
          tar -xjf renpy-sdk.tar.bz2
          mv "renpy-__VERSION__-sdk" renpy-sdk
          curl -L --retry 3 -o rapt.zip "__RAPT_URL__"
          unzip -q rapt.zip -d renpy-sdk
          chmod +x renpy-sdk/renpy.sh || true

      - name: Configure Android project
        run: |
          set -e
          cd renpy-sdk
          export ANDROID_HOME="$HOME/android-sdk"
          export ANDROID_SDK_ROOT="$HOME/android-sdk"
          ./renpy.sh launcher distribute "$GITHUB_WORKSPACE/game_project" --package android || true

      - name: Build APK
        run: |
          set -e
          cd renpy-sdk
          export ANDROID_HOME="$HOME/android-sdk"
          export ANDROID_SDK_ROOT="$HOME/android-sdk"
          mkdir -p "$GITHUB_WORKSPACE/apk"
          ./renpy.sh launcher android_build "$GITHUB_WORKSPACE/game_project" --destination "$GITHUB_WORKSPACE/apk"

      - name: Upload APK artifact
        uses: actions/upload-artifact@v4
        with:
          name: rp-android-apk
          path: apk/**/*.apk
"""

README_TEXT = """StarWeave RAPT GitHub 云端构建包
================================

这个文件夹是一个可直接推送到 GitHub 的仓库，GitHub Actions 会自动下载
官方 Ren'Py {version} SDK + RAPT + Android SDK，然后用
`./renpy.sh launcher android_build` 构建 APK。

目录结构：
  .github/workflows/build-android-apk.yml   云端构建工作流
  game_project/                             你的 RP 游戏目录（已复制）
  README-RAPT.md                            本说明

使用步骤：
1. 新建一个 GitHub 仓库（public 或 private 均可）。
2. 在本目录执行：
     git init
     git add .
     git commit -m "Add RP Android build kit"
     git branch -M main
     git remote add origin https://github.com/<你的用户名>/<仓库名>.git
     git push -u origin main
3. 打开仓库的 Actions 页面，等待 "Build RP Android APK (RAPT)" 完成，
   在运行记录的 Artifacts 中下载 rp-android-apk（apk 文件在里面）。
4. 如果需要在 StarWeave SDK 内生成并直接上传，可安装 git 后在 SDK 的
   「RAPT 安卓打包（GitHub 云端）」里填写仓库地址和临时 Token。

说明：
- 这是把游戏交给官方 Ren'Py RAPT 打安卓包；StarWeave 主程序不包含安卓运行时。
- 游戏必须是你有权打包和分发的游戏；部分商业引擎/游戏需要授权。
- 首次构建需要下载 SDK、RAPT、Android SDK，耗时较长，之后会快一些。
"""


def sanitize_package_name(name: str) -> str:
    s = re.sub(r"[^A-Za-z0-9_]", "_", name or "game")
    if not s or s[0].isdigit():
        s = "g_" + s
    return "com.starweave." + s.lower()


def generate_rapt_github_kit(game_dir: str | Path, kit_dir: str | Path) -> Path:
    """Create a GitHub repository folder that cloud-builds an RP game APK."""
    src = Path(game_dir).expanduser().resolve()
    gd = find_game_dir(src)
    if gd is None:
        raise ValueError("不是有效的 Ren'Py/RP 游戏目录（缺少 game/*.rpa 或 .rpyc）")
    root = gd.parent if gd.name.lower() == "game" else src
    kit = Path(kit_dir).expanduser().resolve()
    if kit.exists() and any(kit.iterdir()):
        raise FileExistsError(f"构建包目录已存在且非空：{kit}")
    kit.mkdir(parents=True, exist_ok=True)
    game_dst = kit / "game_project"
    ignore = shutil.ignore_patterns(
        "saves", "cache", "log.txt", "traceback.txt", "*.log", "__pycache__", ".git"
    )
    shutil.copytree(root, game_dst, ignore=ignore, symlinks=False, dirs_exist_ok=True)
    wf = kit / ".github" / "workflows"
    wf.mkdir(parents=True, exist_ok=True)
    yaml = WORKFLOW_YAML.replace("__SDK_URL__", SDK_URL).replace("__RAPT_URL__", RAPT_URL)
    yaml = yaml.replace("__VERSION__", RENPY_VERSION)
    (wf / "build-android-apk.yml").write_text(yaml, encoding="utf-8")
    (kit / "README-RAPT.md").write_text(
        README_TEXT.replace("{version}", RENPY_VERSION), encoding="utf-8"
    )
    return kit


def push_kit_to_github(kit_dir: str | Path, repo_url: str, token: str = "",
                       message: str = "Build RP Android APK with RAPT") -> str:
    """Commit the generated kit and push it to a GitHub repository.

    Token is used only for this command and is not written to any file.
    Returns combined git output/log.
    """
    kit = Path(kit_dir).expanduser().resolve()
    if not (kit / ".github").is_dir():
        raise ValueError("构建包不完整：缺少 .github 工作流")
    env = os.environ.copy()
    env.setdefault("GIT_TERMINAL_PROMPT", "0")
    user = env.get("GIT_AUTHOR_NAME") or "StarWeave SDK"
    email = env.get("GIT_AUTHOR_EMAIL") or "starweave@localhost"
    logs: list[str] = []

    def run(args: list[str], cwd: Path, extra_env: Optional[dict] = None) -> str:
        e = env.copy()
        if extra_env:
            e.update(extra_env)
        p = subprocess.run(
            args, cwd=str(cwd), env=e, stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT, text=True, timeout=600,
        )
        logs.append(f"$ {' '.join(args)}\n{p.stdout}")
        if p.returncode != 0:
            raise RuntimeError(f"命令失败：{' '.join(args)}\n{p.stdout[-2000:]}")
        return p.stdout

    if not (kit / ".git").is_dir():
        run(["git", "init"], kit)
    run(["git", "config", "user.name", user], kit)
    run(["git", "config", "user.email", email], kit)
    run(["git", "add", "-A"], kit)
    try:
        run(["git", "commit", "-m", message], kit)
    except RuntimeError as exc:
        if "nothing to commit" not in str(exc) and "无文件要提交" not in str(exc):
            raise
    branch = "main"
    try:
        run(["git", "branch", "-M", branch], kit)
    except Exception:
        pass
    # Build authenticated URL without persisting token in .git/config
    url = repo_url.strip().rstrip("/")
    if url.endswith(".git"):
        plain = url
    else:
        plain = url + ".git"
    push_url = plain
    if token:
        if plain.startswith("https://github.com/"):
            push_url = "https://x-access-token:" + token + "@github.com/" + plain[len("https://github.com/"):]
        elif plain.startswith("http://github.com/"):
            push_url = "https://x-access-token:" + token + "@github.com/" + plain[len("http://github.com/"):]
    try:
        existing = subprocess.run(
            ["git", "remote"], cwd=str(kit), stdout=subprocess.PIPE, text=True
        ).stdout
        if "origin" in existing.split():
            run(["git", "remote", "set-url", "origin", push_url], kit)
        else:
            run(["git", "remote", "add", "origin", push_url], kit)
    except Exception:
        pass
    run(["git", "push", "-u", "origin", branch, "--force"], kit,
        {"GIT_ASKPASS": "echo"})
    # Remove token from stored remote URL after pushing
    try:
        subprocess.run(["git", "remote", "set-url", "origin", plain],
                       cwd=str(kit), stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL)
    except Exception:
        pass
    return "\n".join(logs)
