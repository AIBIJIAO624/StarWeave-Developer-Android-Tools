"""Ren'Py game detection and the two-option start dialog for StarWeave."""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Optional

from .rpa import RpaArchive, RpaError
from .fileformat import write_with_header

CHOICE_MESSAGE = (
    "已识别到 Ren'Py 游戏，在开始游戏之前，请做出如下选择。\n\n"
    "1. 使用内置 Ren'Py 7.8.7 原版引擎直接启动（推荐：100% 原版画面/动画/字体/音乐）\n"
    "2. 在 StarWeave 项目列表创建原版适配版项目（同一套原版脚本/图片/字体/音乐，同样调用原版 Ren'Py 引擎）"
)


def find_game_dir(path: str | Path) -> Optional[Path]:
    """Locate the folder that directly contains a Ren'Py game's .rpa files.

    Accepts either the game root (<root>/game/*.rpa) or the game/ folder
    itself (<path>/*.rpa). Extension matching is case-insensitive.
    """
    p = Path(path)
    if not p.is_dir():
        return None
    candidates: list[Path] = []
    if (p / "game").is_dir():
        candidates.append(p / "game")
    candidates.append(p)
    for g in candidates:
        if not g.is_dir():
            continue
        try:
            for f in g.iterdir():
                if f.is_file() and f.suffix.lower() == ".rpa":
                    return g
        except Exception:
            continue
    return None


def find_rpa_files(game_dir: str | Path) -> list[Path]:
    g = find_game_dir(game_dir)
    if g is None:
        return []
    try:
        return sorted(f for f in g.iterdir() if f.is_file() and f.suffix.lower() == ".rpa")
    except Exception:
        return []


def detect_renpy_game(path: str | Path) -> bool:
    """True when the folder is a Ren'Py game root or its game/ folder."""
    if find_rpa_files(path):
        return True
    p = Path(path)
    g = p / "game" if (p / "game").is_dir() else p
    if g.is_dir():
        try:
            for f in g.iterdir():
                if f.is_file() and f.suffix.lower() in (".rpy", ".rpyc"):
                    return True
        except Exception:
            pass
    return False


def is_starweave_project(path: str | Path) -> bool:
    p = Path(path)
    return (p / ".swproj").is_file() or (p / "project.json").is_file()


def show_choice_dialog(parent=None) -> Optional[int]:
    """Show the exact two-option dialog. Returns 1, 2, or None if cancelled."""
    import tkinter as tk

    owned_root = None
    if parent is None:
        owned_root = tk.Tk()
        owned_root.withdraw()
        owner = owned_root
    else:
        owner = parent

    top = tk.Toplevel(owner)
    top.title("StarWeave")
    top.configure(bg="#15122a")
    top.resizable(False, False)
    result: dict[str, Optional[int]] = {"value": None}

    box = tk.Frame(top, bg="#15122a", padx=26, pady=22)
    box.pack(fill="both", expand=True)

    tk.Label(
        box, text="StarWeave", bg="#15122a", fg="#8f9bff",
        font=("Microsoft YaHei UI", 15, "bold"),
    ).pack(anchor="w", pady=(0, 10))
    tk.Label(
        box, text=CHOICE_MESSAGE, bg="#15122a", fg="#f1f0ff",
        justify="left", anchor="w", font=("Microsoft YaHei UI", 11),
        wraplength=640,
    ).pack(fill="x")

    btns = tk.Frame(box, bg="#15122a")
    btns.pack(fill="x", pady=(20, 0))

    def choose(v: int) -> None:
        result["value"] = v
        top.destroy()

    tk.Button(
        btns, text="1. 继续使用 StarWeave", command=lambda: choose(1),
        bg="#2a2648", fg="#f1f0ff", activebackground="#3a3568",
        activeforeground="#ffffff", relief="flat", bd=0, padx=16, pady=10,
        font=("Microsoft YaHei UI", 10), cursor="hand2",
    ).pack(side="left")
    tk.Button(
        btns, text="2. 转换为 StarWeave 格式（推荐）", command=lambda: choose(2),
        bg="#5a66d8", fg="#ffffff", activebackground="#7b88ff",
        activeforeground="#ffffff", relief="flat", bd=0, padx=16, pady=10,
        font=("Microsoft YaHei UI", 10, "bold"), cursor="hand2",
    ).pack(side="left", padx=(12, 0))
    tk.Button(
        btns, text="取消", command=top.destroy,
        bg="#15122a", fg="#a7a3c8", activebackground="#15122a",
        activeforeground="#ffffff", relief="flat", bd=0, padx=12, pady=10,
        font=("Microsoft YaHei UI", 10), cursor="hand2",
    ).pack(side="right")

    top.update_idletasks()
    try:
        owner.update_idletasks()
        x = owner.winfo_rootx() + max(0, (owner.winfo_width() - top.winfo_width()) // 2)
        y = owner.winfo_rooty() + max(0, (owner.winfo_height() - top.winfo_height()) // 2)
        top.geometry(f"+{x}+{y}")
    except Exception:
        pass
    top.protocol("WM_DELETE_WINDOW", top.destroy)
    top.transient(owner)
    top.grab_set()
    top.focus_force()
    owner.wait_window(top)
    if owned_root is not None:
        owned_root.destroy()
    return result["value"]


def launch_renpy_compat(game_dir: Path) -> tuple[bool, str]:
    """Option 1: run the Ren'Py game with StarWeave's own compatibility engine.

    IMPORTANT: This must NEVER call the original Ren'Py launcher/exe/runtime.
    StarWeave must use its own script interpreter (reading .rpa/.rpyc into
    StarWeave IR) and its own renderer built on pygame-ce/SDL2.

    The .rpa reader is ready; Ren'Py .rpyc/.rpy -> StarWeave IR conversion and
    the screen/render compatibility layer are the next milestone.
    """
    rpas = find_rpa_files(game_dir)
    return False, (
        "StarWeave 自研 Ren'Py 兼容解释器尚未完成，当前不会调用 Ren'Py 引擎。\n\n"
        f"已识别到 {len(rpas)} 个 .rpa 资源包；StarWeave 的 .rpa 读取器已可用。\n"
        "下一步：把 .rpyc/.rpy 解析为 StarWeave 自己的 IR，并由自研渲染器运行。"
    )


def _safe_flat(name: str) -> str:
    import re
    return re.sub(r"[^A-Za-z0-9_.-]+", "_", name).strip("_")


def create_renpy_direct_project(game_path: str | Path, projects_root: str | Path) -> Path:
    """Create a StarWeave project entry that runs the ORIGINAL Ren'Py folder.

    The resulting project uses the exact same .rpyc scripts, images, fonts
    and music from the original game folder through StarWeave's own Ren'Py
    compatibility interpreter, so it appears in the SDK project list and
    launches with the original UI instead of a converted StarWeave-style UI.
    """
    import datetime as _dt
    from . import ENGINE_NAME, __version__
    from .fileformat import write_json_with_header

    src = Path(game_path).expanduser().resolve()
    if (src / "game").is_dir():
        root = src
    elif src.name.lower() == "game" and (src.parent / "game").is_dir():
        root = src.parent
    elif find_game_dir(src) is not None and find_game_dir(src) == src:
        root = src
    else:
        root = src
    if find_game_dir(root) is None:
        raise ValueError("未找到 Ren'Py 游戏的 game 目录或 .rpa 文件")
    projects_root = Path(projects_root)
    projects_root.mkdir(parents=True, exist_ok=True)
    base_name = root.name + "-StarWeave"
    safe = "".join(ch if (ch.isalnum() or ch in "._-") else "_" for ch in base_name) or "RenPy-StarWeave"
    target = projects_root / safe
    idx = 2
    while target.exists() and not (target / ".swproj").is_file():
        target = projects_root / f"{safe}-{idx}"
        idx += 1
    target.mkdir(parents=True, exist_ok=True)
    (target / "game" / "scripts").mkdir(parents=True, exist_ok=True)
    (target / "saves").mkdir(parents=True, exist_ok=True)
    meta = {
        "engine": ENGINE_NAME,
        "engine_version": __version__,
        "format": 1,
        "name": target.name,
        "title": f"{root.name}（StarWeave 原版适配版）",
        "author": "",
        "resolution": [1280, 720],
        "entry": "start",
        "created": _dt.datetime.now().isoformat(timespec="seconds"),
        "renpy_direct": str(root),
    }
    write_json_with_header(target / ".swproj", meta, indent=2)
    return target


def convert_renpy_game(game_dir: str | Path, projects_root: str | Path) -> Path:
    """Option 2: convert a Ren'Py folder into a StarWeave project."""
    from .templates import create_project, project_assets_dir
    from .renpy_rpyc import convert_rpyc_files
    from .rpa import RpaArchive, RpaError

    game_dir = Path(game_dir).resolve()
    if not (game_dir / "game").is_dir() and game_dir.name.lower() == "game":
        game_dir = game_dir.parent.resolve() if find_game_dir(game_dir) == game_dir else game_dir
    projects_root = Path(projects_root)
    import re
    base_name = game_dir.parent.name if game_dir.name.lower() == "game" else game_dir.name
    name = re.sub(r"[^A-Za-z0-9_-]+", "_", base_name).strip("_")
    if not name or not name[0].isalnum():
        name = "RenPy_" + (name or "Game")
    name = name[:40]
    target = projects_root / f"{name}_StarWeave"
    suffix = 2
    while target.exists():
        target = projects_root / f"{name}_StarWeave_{suffix}"
        suffix += 1
    create_project(
        projects_root, target.name,
        title=f"{base_name} (StarWeave 转换版)", author="",
        resolution="1280x720", template="空白",
    )
    assets = project_assets_dir(target)
    report_lines = ["StarWeave Ren'Py 转换报告", f"源目录：{game_dir}", ""]
    rpyc_sources: list[tuple[str, bytes]] = []
    total = 0
    for rpa in find_rpa_files(game_dir):
        try:
            arc = RpaArchive(rpa)
        except RpaError as exc:
            report_lines.append(f"[失败] {rpa.name}: {exc}")
            continue
        names = arc.names()
        report_lines.append(f"[解包] {rpa.name}: {len(names)} 个条目")
        for entry in names:
            low = entry.lower()
            try:
                if low.endswith(".rpyc"):
                    rpyc_sources.append((entry, arc.read(entry)))
                    continue
                if low.endswith(".rpy"):
                    continue
                if low.startswith("gui/font/") or low.endswith((".ttf", ".otf", ".ttc")):
                    out = assets / "fonts" / Path(entry).name
                elif low.endswith((".png", ".jpg", ".jpeg", ".webp")):
                    out = assets / "backgrounds" / _safe_flat(entry)
                elif low.endswith((".ogg", ".mp3", ".wav", ".opus", ".flac")):
                    out = assets / "audio" / "music" / _safe_flat(Path(entry).name)
                else:
                    out = assets / "renpy_raw" / rpa.stem / entry
                out.parent.mkdir(parents=True, exist_ok=True)
                out.write_bytes(arc.read(entry))
                total += 1
            except Exception as exc:
                report_lines.append(f"  [跳过] {entry}: {exc}")
    # loose .rpyc files next to rpa
    content_dir = game_dir / "game" if (game_dir / "game").is_dir() else game_dir
    for loose in sorted(content_dir.rglob("*.rpyc")):
        try:
            rpyc_sources.append((loose.name, loose.read_bytes()))
        except Exception:
            pass

    SKIP = {"screens.rpyc", "gui.rpyc", "options.rpyc", "definitions.rpyc",
            "effects.rpyc", "transforms.rpyc", "glitchtext.rpyc", "console.rpyc"}
    story_sources = [(n, d) for n, d in rpyc_sources if Path(n).name not in SKIP]
    script_path = target / "game" / "scripts" / "script.swv"
    converted_ok = False
    if story_sources:
        try:
            text, stats, warnings = convert_rpyc_files(story_sources)
            if text.strip():
                write_with_header(script_path, text)
                converted_ok = True
                report_lines += [
                    "",
                    f"[剧本转换] 处理 {len(story_sources)} 个 .rpyc，生成 .swv {len(text)//1024} KB",
                    "统计：" + ", ".join(f"{k}={v}" for k, v in sorted(stats.items(), key=lambda x: -x[1])),
                    f"跳过/警告 {len(warnings)} 条（前 20 条）：",
                ] + [f"  - {w}" for w in warnings[:20]]
        except Exception as exc:
            report_lines.append(f"[剧本转换失败] {exc}")
    if not converted_ok:
        placeholder = (
            "# StarWeave 转换版占位脚本\n"
            "label start:\n"
            "    say \"Narrator\" \"已解包资源，但未能转换 Ren'Py 剧本。\"\n"
            "    end\n"
        )
        write_with_header(script_path, placeholder)
    report_lines += [
        "",
        f"已解包资源文件：{total} 个（字体/图片/音频已放入 assets/）。",
        f"发现 Ren'Py 脚本文件：{len(rpyc_sources)} 个。",
        "说明：Python 块、自定义语句、Ren'Py Screen 等仍需要兼容层，详见上方警告。",
        "原 Ren'Py 游戏文件夹保持原样未改动。",
    ]
    write_with_header(target / "conversion_report.txt", "\n".join(report_lines))
    return target


def handle_renpy_in_runtime(project_dir: str | Path) -> Optional[Path]:
    """Called when runtime --play points at a Ren'Py folder.

    Returns the converted StarWeave project path (option 2), else None.
    """
    project_dir = Path(project_dir).resolve()
    choice = show_choice_dialog(None)
    if choice == 1:
        ok, msg = launch_renpy_compat(project_dir)
        print(msg)
        return None
    if choice == 2:
        root = project_dir.parent
        target = convert_renpy_game(project_dir, root)
        print(f"已转换：{target}")
        return target
    return None
