"""External visual-novel engine detection and on-demand source fetching.

StarWeave stays small by not bundling other engines. When a game built with
another engine is detected, the user is asked whether StarWeave should fetch
that engine's source code from the internet for adaptation.
"""
from __future__ import annotations

import datetime
import json
import tarfile
import tempfile
import urllib.request
import zipfile
from pathlib import Path
from typing import Optional


# id, display name, source URL (zip or tar.bz2), homepage, notes.
ENGINE_REGISTRY: list[dict] = [
    {
        "id": "renpy",
        "name": "Ren'Py / RP",
        "url": "https://www.renpy.org/dl/7.8.7/renpy-7.8.7-sdk.tar.bz2",
        "homepage": "https://www.renpy.org/",
        "note": "RP 官方 7.8.7 SDK 源码包（较大，可选）",
    },
    {
        "id": "kirikiri",
        "name": "KiriKiri / KAG",
        "url": "https://github.com/zeas2/Kirikiroid2/archive/refs/heads/master.zip",
        "homepage": "https://github.com/zeas2/Kirikiroid2",
        "note": "Kirikiroid2（KiriKiri 开源移植）源码",
    },
    {
        "id": "onscripter",
        "name": "ONScripter / NScripter",
        "url": "https://github.com/bitmingw/ONScripter/archive/refs/heads/master.zip",
        "homepage": "https://github.com/bitmingw/ONScripter",
        "note": "ONScripter 开源解释器源码",
    },
    {
        "id": "tyrano",
        "name": "TyranoScript / TyranoBuilder",
        "url": "https://github.com/ShikemokuMK/tyranoscript/archive/refs/heads/master.zip",
        "homepage": "https://github.com/ShikemokuMK/tyranoscript",
        "note": "TyranoScript 开源引擎源码",
    },
    {
        "id": "rpgmaker",
        "name": "RPG Maker (XP/VX/VX Ace/MV/MZ)",
        "url": None,
        "homepage": "https://www.rpgmakerweb.com/",
        "note": "商业引擎，未提供公开源码；需要合法授权或兼容运行时",
    },
    {
        "id": "unity",
        "name": "Unity",
        "url": None,
        "homepage": "https://unity.com/",
        "note": "商业引擎，未提供源码；可考虑提取资源后由 StarWeave 适配",
    },
    {
        "id": "siglus",
        "name": "SiglusEngine",
        "url": None,
        "homepage": "",
        "note": "商业引擎，无公开源码；需自研兼容层",
    },
    {
        "id": "bgi",
        "name": "BGI / Ethornell",
        "url": None,
        "homepage": "",
        "note": "商业引擎，无公开源码；需自研兼容层",
    },
    {
        "id": "reallive",
        "name": "RealLive",
        "url": None,
        "homepage": "",
        "note": "商业引擎，无公开源码；需自研兼容层",
    },
    {
        "id": "yuris",
        "name": "YU-RIS",
        "url": None,
        "homepage": "",
        "note": "商业引擎，无公开源码；需自研兼容层",
    },
]

_BY_ID = {e["id"]: e for e in ENGINE_REGISTRY}


def sdk_root() -> Path:
    return Path(__file__).resolve().parent.parent


def engines_root() -> Path:
    return sdk_root() / "engines"


def engine_install_dir(engine: dict) -> Path:
    return engines_root() / engine["id"]


def _marker_path(engine: dict) -> Path:
    return engine_install_dir(engine) / "engine.json"


def is_engine_downloaded(engine: dict) -> bool:
    """True when the engine source/marker or user-supplied adapter exists."""
    d = engine_install_dir(engine)
    if _marker_path(engine).is_file():
        return True
    if (d / "adapter.py").is_file():
        return True
    try:
        for p in d.iterdir():
            if p.name not in ("engine.json",):
                return True
    except Exception:
        pass
    return False


def _top_names(root: Path) -> set[str]:
    try:
        return {p.name.lower() for p in root.iterdir()}
    except Exception:
        return set()


def _exists_any(root: Path, patterns: tuple[str, ...]) -> list[str]:
    found: list[str] = []
    try:
        for pat in patterns:
            for p in root.glob(pat):
                found.append(p.name)
                if len(found) >= 6:
                    return found
    except Exception:
        pass
    return found


def detect_game_engine(game_path: str | Path) -> Optional[dict]:
    """Detect common visual-novel engines. Returns a registry entry + evidence.

    Returns None for StarWeave projects or unrecognized folders.
    """
    root = Path(game_path).expanduser().resolve()
    if not root.is_dir():
        return None
    if (root / ".swproj").is_file() or (root / "game" / "scripts").is_dir():
        # could be a StarWeave project or Ren'Py game; only skip if .swproj.
        if (root / ".swproj").is_file():
            return None

    # Ren'Py (RP)
    try:
        from .renpy_compat import detect_renpy_game
        if detect_renpy_game(root):
            return {**_BY_ID["renpy"], "evidence": ["game/*.rpa 或 .rpyc/.rpy"]}
    except Exception:
        pass

    names = _top_names(root)
    lower_names = names

    # KiriKiri / KAG: .xp3 archives
    try:
        xp3 = list(root.glob("*.xp3"))
        if not xp3 and (root / "data.xp3").is_file():
            xp3 = [root / "data.xp3"]
        if xp3:
            return {**_BY_ID["kirikiri"],
                    "evidence": [f"{p.name} ({p.stat().st_size // 1024}KB)" for p in xp3[:5]]}
    except Exception:
        pass

    # TyranoScript / TyranoBuilder
    if (root / "data" / "scenario").is_dir() or (root / "tyrano").is_dir():
        ks = []
        try:
            ks = [p.name for p in (root / "data" / "scenario").glob("*.ks")][:5]
        except Exception:
            pass
        return {**_BY_ID["tyrano"],
                "evidence": (["data/scenario/*.ks"] if ks else []) + (["tyrano/"] if (root / "tyrano").is_dir() else [])}

    # ONScripter / NScripter
    ons_markers = [n for n in ("nscript.dat", "nscr_sec.dat", "arc.nsa", "0.txt", "nscript.___")
                   if (root / n).is_file()]
    if ons_markers and (len(ons_markers) >= 2 or "nscript.dat" in [x.lower() for x in ons_markers]
                        or "nscr_sec.dat" in [x.lower() for x in ons_markers]):
        return {**_BY_ID["onscripter"], "evidence": ons_markers}

    # RPG Maker
    rpg_archive = _exists_any(root, ("*.rgssad", "*.rgss2a", "*.rgss3a", "Game.rgss3a"))
    rpg_mv = (root / "www" / "data" / "System.json").is_file() or \
             ((root / "js" / "plugins.js").is_file() and (root / "data" / "System.json").is_file()) or \
             ((root / "data" / "System.json").is_file() and (root / "data" / "Map001.json").is_file())
    if rpg_archive or rpg_mv:
        ev = rpg_archive[:3] + (["www/data/System.json"] if rpg_mv else [])
        return {**_BY_ID["rpgmaker"], "evidence": ev}

    # Unity
    try:
        for p in root.iterdir():
            if p.is_dir() and p.name.endswith("_Data"):
                if (p / "globalgamemanagers").is_file() or (p / "Managed").is_dir():
                    return {**_BY_ID["unity"], "evidence": [f"{p.name}/"]}
        if (root / "UnityPlayer.dll").is_file():
            return {**_BY_ID["unity"], "evidence": ["UnityPlayer.dll"]}
    except Exception:
        pass

    # SiglusEngine
    if (root / "SiglusEngine.exe").is_file() or (root / "Scene.pck").is_file():
        return {**_BY_ID["siglus"],
                "evidence": [n for n in ("SiglusEngine.exe", "Scene.pck") if (root / n).is_file()]}

    # BGI / Ethornell
    bgi_names = [n for n in ("BGI.exe", "ethornell.exe") if (root / n).is_file()]
    if bgi_names:
        return {**_BY_ID["bgi"], "evidence": bgi_names}

    # RealLive
    rl_names = [n for n in ("REALLIVE.EXE", "Seen.txt", "RealLive.exe") if (root / n).is_file()]
    if len(rl_names) >= 1 and ("Seen.txt" in rl_names or "REALLIVE.EXE" in rl_names):
        return {**_BY_ID["reallive"], "evidence": rl_names}

    # YU-RIS
    ypf = _exists_any(root, ("*.ypf",))
    if ypf:
        return {**_BY_ID["yuris"], "evidence": ypf[:3]}

    return None


def _ask_yes_no(message: str, parent=None) -> bool:
    try:
        from tkinter import messagebox
        if parent is not None:
            return bool(messagebox.askyesno("StarWeave 引擎适配", message, parent=parent))
        import tkinter as tk
        r = tk.Tk()
        r.withdraw()
        try:
            return bool(messagebox.askyesno("StarWeave 引擎适配", message, parent=r))
        finally:
            try:
                r.destroy()
            except Exception:
                pass
    except Exception:
        return False


def _show_info(message: str, parent=None) -> None:
    try:
        from tkinter import messagebox
        if parent is not None:
            messagebox.showinfo("StarWeave 引擎适配", message, parent=parent)
            return
        import tkinter as tk
        r = tk.Tk()
        r.withdraw()
        try:
            messagebox.showinfo("StarWeave 引擎适配", message, parent=r)
        finally:
            try:
                r.destroy()
            except Exception:
                pass
    except Exception:
        print(message)


def choose_engine_dialog(parent=None, detected: Optional[dict] = None) -> Optional[dict]:
    """Let the user confirm or manually choose which engine a game uses.

    Returns the selected registry entry, or None if cancelled.  This makes
    manual engine selection available even when automatic detection fails.
    """
    try:
        import tkinter as tk
        from tkinter import ttk
    except Exception:
        return detected
    try:
        own_root = parent is None
        root = tk.Tk() if own_root else parent
        if own_root:
            root.withdraw()
        win = tk.Toplevel(root)
        win.title("选择游戏引擎")
        try:
            win.transient(root)
        except Exception:
            pass
        win.resizable(False, False)
        frame = tk.Frame(win, padx=18, pady=14)
        frame.pack(fill="both", expand=True)

        if detected is not None:
            msg = (
                f"自动识别结果：{detected.get('name')}\n"
                f"证据：{', '.join(detected.get('evidence') or []) or '—'}\n\n"
                "如果不是这款引擎，可以在下面手动改选："
            )
            default_name = detected.get("name")
        else:
            msg = (
                "未能自动识别这款游戏使用的引擎。\n"
                "请手动选择你认为对应的游戏引擎，StarWeave 会按你的选择继续："
            )
            default_name = None

        tk.Label(frame, text=msg, justify="left", wraplength=460).pack(anchor="w")
        names = [e["name"] for e in ENGINE_REGISTRY]
        var = tk.StringVar()
        if default_name in names:
            var.set(default_name)
        else:
            var.set("请选择引擎…")
        combo = ttk.Combobox(frame, textvariable=var, values=names, state="readonly", width=46)
        combo.pack(fill="x", pady=(12, 10))

        result: dict = {}

        def on_ok():
            name = var.get()
            chosen = None
            for e in ENGINE_REGISTRY:
                if e["name"] == name:
                    chosen = dict(e)
                    break
            if chosen is None:
                try:
                    from tkinter import messagebox
                    messagebox.showwarning("请选择引擎", "请先从列表中选择一个引擎。", parent=win)
                except Exception:
                    pass
                return
            result["info"] = chosen
            win.destroy()

        def on_cancel():
            win.destroy()

        btns = tk.Frame(frame)
        btns.pack(fill="x")
        tk.Button(btns, text="取消", command=on_cancel, width=12).pack(side="right")
        tk.Button(btns, text="确定", command=on_ok, width=12).pack(side="right", padx=(0, 8))
        win.bind("<Return>", lambda _e: on_ok())
        win.bind("<Escape>", lambda _e: on_cancel())

        if own_root:
            try:
                win.grab_set()
            except Exception:
                pass
            root.wait_window(win)
            try:
                root.destroy()
            except Exception:
                pass
        else:
            try:
                win.grab_set()
            except Exception:
                pass
            parent.wait_window(win)
        return result.get("info")
    except Exception:
        return detected


def _download_to(url: str, dest: Path, timeout: int = 600) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(dest.suffix + ".part")
    req = urllib.request.Request(url, headers={
        "User-Agent": "StarWeave/0.6 engine-source-fetcher",
    })
    with urllib.request.urlopen(req, timeout=60) as resp, tmp.open("wb") as f:
        total = int(resp.headers.get("Content-Length") or 0)
        done = 0
        while True:
            chunk = resp.read(256 * 1024)
            if not chunk:
                break
            f.write(chunk)
            done += len(chunk)
    tmp.replace(dest)


def _extract_archive(archive: Path, out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    low = archive.name.lower()
    if low.endswith(".zip"):
        with zipfile.ZipFile(archive) as z:
            for member in z.infolist():
                # strip top-level folder, reject path traversal
                name = member.filename.replace("\\", "/")
                parts = [p for p in name.split("/") if p not in ("", ".")]
                if not parts or ".." in parts:
                    continue
                if len(parts) > 1 and (out_dir / parts[0]).exists() is False:
                    # keep archives intact but drop a single top-level dir later
                    pass
                target = out_dir.joinpath(*parts)
                try:
                    target.resolve().relative_to(out_dir.resolve())
                except Exception:
                    continue
                if member.is_dir():
                    target.mkdir(parents=True, exist_ok=True)
                else:
                    target.parent.mkdir(parents=True, exist_ok=True)
                    with z.open(member) as src, target.open("wb") as dst:
                        while True:
                            b = src.read(256 * 1024)
                            if not b:
                                break
                            dst.write(b)
    elif low.endswith((".tar.bz2", ".tar.gz", ".tgz", ".tbz2")):
        mode = "r:bz2" if low.endswith((".tar.bz2", ".tbz2")) else "r:gz"
        with tarfile.open(archive, mode) as t:
            for member in t.getmembers():
                name = member.name.replace("\\", "/")
                parts = [p for p in name.split("/") if p not in ("", ".")]
                if not parts or ".." in parts:
                    continue
                target = out_dir.joinpath(*parts)
                try:
                    target.resolve().relative_to(out_dir.resolve())
                except Exception:
                    continue
                if member.isdir():
                    target.mkdir(parents=True, exist_ok=True)
                elif member.isfile():
                    target.parent.mkdir(parents=True, exist_ok=True)
                    src = t.extractfile(member)
                    if src is not None:
                        with src, target.open("wb") as dst:
                            while True:
                                b = src.read(256 * 1024)
                                if not b:
                                    break
                                dst.write(b)
    else:
        # Unknown archive type: keep as-is.
        pass


def prompt_fetch_engine_source(game_path: str | Path, info: dict, parent=None) -> bool:
    """Ask the user and, if agreed, download/extract the engine source."""
    root = Path(game_path).expanduser().resolve()
    engine_id = info.get("id", "unknown")
    name = info.get("name", engine_id)
    url = info.get("url")
    install_dir = engines_root() / engine_id
    if is_engine_downloaded(info):
        _show_info(
            f"检测到 {name} 游戏：\n{root}\n\n"
            f"已拉取过该引擎源码/适配器：\n{install_dir}\n"
            "StarWeave 会优先使用其中的适配器；当前版本对这款引擎的适配仍在进行中。",
            parent=parent,
        )
        return True
    if not url:
        _show_info(
            f"检测到 {name} 游戏：\n{root}\n\n"
            f"{info.get('note', '该引擎没有公开源码')}\n\n"
            "StarWeave 不会自动下载商业引擎；后续版本会提供自研兼容层。",
            parent=parent,
        )
        return False
    msg = (
        f"检测到 {name} 游戏：\n{root}\n\n"
        f"证据：{', '.join(info.get('evidence') or [])}\n\n"
        "是否从网上拉取该引擎源码，用于 StarWeave 适配？\n"
        f"来源：{url}\n"
        f"保存位置：{install_dir}\n"
        f"说明：{info.get('note', '')}"
    )
    if not _ask_yes_no(msg, parent=parent):
        return False
    try:
        install_dir.mkdir(parents=True, exist_ok=True)
        archive = install_dir / ("engine_source" + (".tar.bz2" if url.endswith(".tar.bz2") else ".zip"))
        _download_to(url, archive)
        src_dir = install_dir / "source"
        _extract_archive(archive, src_dir)
        from .fileformat import write_json_with_header
        write_json_with_header(install_dir / "engine.json", {
            "id": engine_id,
            "name": name,
            "url": url,
            "homepage": info.get("homepage", ""),
            "downloaded_at": datetime.datetime.now().isoformat(timespec="seconds"),
            "source_dir": str(src_dir),
            "note": info.get("note", ""),
        }, indent=2)
        _show_info(
            f"已从网上拉取 {name} 引擎源码：\n{src_dir}\n\n"
            "源码已保存，后续 StarWeave 适配器会从这里读取；"
            "当前对这款引擎的适配仍在开发中。",
            parent=parent,
        )
        return True
    except Exception as exc:
        _show_info(
            f"拉取 {name} 引擎源码失败：\n{exc}\n\n"
            f"可以手动从以下地址下载后放到：\n{install_dir}",
            parent=parent,
        )
        return False
