"""Download/load PC-to-Android conversion tools for external game engines."""
from __future__ import annotations

import datetime
import json
import tarfile
import urllib.request
import zipfile
from pathlib import Path
from typing import Callable, Optional

from .engines import ENGINE_REGISTRY
from .fileformat import write_json_with_header
from .rapt import RAPT_URL, RENPY_VERSION


def _registry_by_id() -> dict[str, dict]:
    return {e["id"]: e for e in ENGINE_REGISTRY}


def tool_spec(engine_id: str) -> Optional[dict]:
    """Return download spec for a conversion tool, if one exists."""
    base = _registry_by_id().get(engine_id)
    if base is None:
        return None
    e = dict(base)
    if engine_id == "renpy":
        e["url"] = RAPT_URL
        e["tool_name"] = "Ren'Py RAPT 安卓打包工具"
        e["archive"] = "renpy-7.8.7-rapt.zip"
        e["note"] = "官方 Ren'Py Android Packaging Tool（RAPT）"
    else:
        if not e.get("url"):
            e["tool_name"] = e["name"] + " 转换工具"
            e["archive"] = ""
            e["note"] = e.get("note") or "该引擎没有公开的转换工具"
            return e
        e["tool_name"] = e["name"] + " Android 转换工具源码"
        e["archive"] = "tool_source.zip"
    return e


def available_tools() -> list[dict]:
    out = []
    for e in ENGINE_REGISTRY:
        spec = tool_spec(e["id"])
        if spec and spec.get("url"):
            out.append(spec)
    return out


def tool_dir(engine_id: str) -> Path:
    return Path(__file__).resolve().parent.parent / "engines" / engine_id / "tool"


def tool_ready(engine_id: str) -> bool:
    d = tool_dir(engine_id)
    marker = d / "tool.json"
    if marker.is_file():
        return True
    try:
        return any(p.name != "tool.json" for p in d.iterdir())
    except Exception:
        return False


def _extract(archive: Path, out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    low = archive.name.lower()
    if low.endswith(".zip"):
        with zipfile.ZipFile(archive) as z:
            for m in z.infolist():
                parts = [p for p in m.filename.replace("\\", "/").split("/") if p not in ("", ".")]
                if not parts or ".." in parts:
                    continue
                target = out_dir.joinpath(*parts)
                try:
                    target.resolve().relative_to(out_dir.resolve())
                except Exception:
                    continue
                if m.is_dir():
                    target.mkdir(parents=True, exist_ok=True)
                else:
                    target.parent.mkdir(parents=True, exist_ok=True)
                    with z.open(m) as s, target.open("wb") as d:
                        while True:
                            b = s.read(256 * 1024)
                            if not b:
                                break
                            d.write(b)
    elif low.endswith((".tar.bz2", ".tar.gz", ".tgz", ".tbz2")):
        mode = "r:bz2" if low.endswith((".tar.bz2", ".tbz2")) else "r:gz"
        with tarfile.open(archive, mode) as t:
            for m in t.getmembers():
                parts = [p for p in m.name.replace("\\", "/").split("/") if p not in ("", ".")]
                if not parts or ".." in parts:
                    continue
                target = out_dir.joinpath(*parts)
                try:
                    target.resolve().relative_to(out_dir.resolve())
                except Exception:
                    continue
                if m.isdir():
                    target.mkdir(parents=True, exist_ok=True)
                elif m.isfile():
                    target.parent.mkdir(parents=True, exist_ok=True)
                    src = t.extractfile(m)
                    if src is not None:
                        with src, target.open("wb") as d:
                            while True:
                                b = src.read(256 * 1024)
                                if not b:
                                    break
                                d.write(b)


def download_tool(engine_id: str, progress: Optional[Callable[[int, int, str], None]] = None,
                  cancel_check: Optional[Callable[[], bool]] = None) -> Path:
    """Download and extract the engine's Android conversion tool.

    progress(done_bytes, total_bytes, stage_text) is called during download.
    """
    spec = tool_spec(engine_id)
    if spec is None:
        raise ValueError(f"未知引擎：{engine_id}")
    if not spec.get("url"):
        raise ValueError(f"{spec.get('name')} 没有公开可用的安卓转换工具源码。\n{spec.get('note', '')}")
    dest = tool_dir(engine_id)
    if tool_ready(engine_id):
        if progress:
            progress(1, 1, "转换工具已存在，直接加载")
        return dest
    dest.mkdir(parents=True, exist_ok=True)
    archive = dest / (spec.get("archive") or "tool.zip")
    tmp = archive.with_suffix(archive.suffix + ".part")
    url = spec["url"]
    req = urllib.request.Request(url, headers={"User-Agent": "StarWeave/0.7 APK tool loader"})
    if progress:
        progress(0, 0, f"正在连接：{spec.get('tool_name')}")
    with urllib.request.urlopen(req, timeout=60) as resp, tmp.open("wb") as f:
        total = int(resp.headers.get("Content-Length") or 0)
        done = 0
        while True:
            if cancel_check and cancel_check():
                raise InterruptedError("已取消下载")
            chunk = resp.read(128 * 1024)
            if not chunk:
                break
            f.write(chunk)
            done += len(chunk)
            if progress:
                progress(done, total, f"正在下载 {spec.get('tool_name')}…")
    tmp.replace(archive)
    if progress:
        progress(done, total, "正在解压转换工具…")
    src = dest / "src"
    try:
        _extract(archive, src)
    except Exception as exc:
        raise RuntimeError(f"解压转换工具失败：{exc}")
    try:
        write_json_with_header(dest / "tool.json", {
            "engine_id": engine_id,
            "engine_name": spec.get("name"),
            "tool_name": spec.get("tool_name"),
            "url": url,
            "archive": archive.name,
            "downloaded_at": datetime.datetime.now().isoformat(timespec="seconds"),
            "note": spec.get("note", ""),
        }, indent=2)
    except Exception:
        pass
    if progress:
        progress(done, max(done, total), "转换工具已加载完成")
    return dest
