"""Dedicated Android APK packaging tool UI for StarWeave SDK."""
from __future__ import annotations

import queue
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from . import __version__
from .engines import ENGINE_REGISTRY, detect_game_engine
from .renpy_compat import detect_renpy_game
from .apk_tool import available_tools, download_tool, tool_dir, tool_spec
from .rapt import generate_rapt_github_kit

BG = "#110f1c"
PANEL = "#1a172b"
PANEL_2 = "#221e38"
FG = "#f1f0ff"
DIM = "#a7a3c8"
ACCENT = "#7b88ff"


class ApkPackDialog(tk.Toplevel):
    """UI: pick a game -> auto-detect engine -> confirm -> progress page."""

    def __init__(self, master):
        super().__init__(master)
        self.master = master
        self.title("StarWeave 安卓 APK 打包工具")
        self.configure(bg=BG)
        self.geometry("680x470")
        self.resizable(False, False)
        self.transient(master)
        try:
            self.grab_set()
        except Exception:
            pass
        self.game_path: Path | None = None
        self.engine: dict | None = None
        self.q: queue.Queue = queue.Queue()
        self.worker: threading.Thread | None = None
        self.cancel_flag = False
        self._build_ui()
        self._poll()

    def _btn(self, parent, text, command, primary=False, width=14):
        b = tk.Button(
            parent, text=text, command=command, width=width,
            bg=ACCENT if primary else PANEL_2,
            fg="#ffffff" if primary else FG,
            activebackground="#6b78f0" if primary else "#2c2748",
            activeforeground="#ffffff",
            relief="flat", bd=0, padx=12, pady=8,
            font=("Microsoft YaHei UI", 10, "bold" if primary else "normal"),
        )
        return b

    def _build_ui(self):
        self.header = tk.Frame(self, bg=BG, padx=24, pady=18)
        self.header.pack(fill="x")
        tk.Label(
            self.header, text="安卓 APK 转换/打包工具", bg=BG, fg=FG,
            font=("Microsoft YaHei UI", 17, "bold"),
        ).pack(anchor="w")
        tk.Label(
            self.header,
            text=(
                "选择电脑上的 Gal 游戏目录，自动检测引擎后进入对应的电脑转 APK 工具。\n"
                "工具会在后台从网络加载，转换过程不一定一次成功，请以实际结果为准。"
            ),
            bg=BG, fg=DIM, justify="left",
            font=("Microsoft YaHei UI", 9),
        ).pack(anchor="w", pady=(6, 0))

        self.config_frame = tk.Frame(self, bg=PANEL, padx=20, pady=16)
        self.config_frame.pack(fill="both", expand=True, padx=24, pady=(0, 18))
        tk.Label(self.config_frame, text="游戏目录", bg=PANEL, fg=DIM).grid(
            row=0, column=0, sticky="w", pady=5
        )
        self.var_path = tk.StringVar(value="尚未选择游戏")
        tk.Entry(
            self.config_frame, textvariable=self.var_path, bg=PANEL_2, fg=FG,
            relief="flat", highlightthickness=1, highlightbackground=PANEL_2,
            highlightcolor=ACCENT, font=("Microsoft YaHei UI", 10), width=42,
        ).grid(row=0, column=1, sticky="ew", pady=5, padx=(8, 8))
        self._btn(self.config_frame, "选择游戏目录…", self._choose_game, width=13).grid(
            row=0, column=2, pady=5
        )

        tk.Label(self.config_frame, text="自动识别引擎", bg=PANEL, fg=DIM).grid(
            row=1, column=0, sticky="w", pady=5
        )
        self.var_engine = tk.StringVar(value="未选择游戏")
        self.cb_engine = ttk.Combobox(
            self.config_frame, textvariable=self.var_engine,
            values=[e["name"] for e in ENGINE_REGISTRY], state="readonly", width=38,
        )
        self.cb_engine.grid(row=1, column=1, columnspan=2, sticky="ew", pady=5, padx=(8, 0))

        tk.Label(
            self.config_frame,
            text="选择目录后会自动识别：Ren'Py/RP、KiriKiri、ONScripter、TyranoScript、RPG Maker、Unity 等；如识别失败可在下拉框手动改选。",
            bg=PANEL, fg=DIM, justify="left", wraplength=580,
            font=("Microsoft YaHei UI", 9),
        ).grid(row=2, column=0, columnspan=3, sticky="w", pady=(8, 10))

        btns = tk.Frame(self.config_frame, bg=PANEL)
        btns.grid(row=3, column=0, columnspan=3, sticky="ew", pady=(8, 0))
        self._btn(btns, "开始打包 APK", self._start_selected, primary=True, width=16).pack(
            side="left"
        )
        self._btn(btns, "下载全部转换工具", self._start_all, width=17).pack(
            side="left", padx=(10, 0)
        )
        self._btn(btns, "关闭", self.destroy, width=9).pack(side="right")
        self.config_frame.grid_columnconfigure(1, weight=1)

        # Progress page
        self.progress_frame = tk.Frame(self, bg=PANEL, padx=20, pady=16)
        self.var_stage = tk.StringVar(value="准备中…")
        self.var_result = tk.StringVar(value="")
        self.progress_title = tk.Label(
            self.progress_frame, text="正在加载电脑转 APK 工具", bg=PANEL, fg=FG,
            font=("Microsoft YaHei UI", 14, "bold"),
        )
        self.progress_title.pack(anchor="w")
        self.lbl_stage = tk.Label(
            self.progress_frame, textvariable=self.var_stage, bg=PANEL, fg=FG,
            justify="left", wraplength=590, font=("Microsoft YaHei UI", 10),
        )
        self.lbl_stage.pack(anchor="w", pady=(12, 6))
        self.pbar = ttk.Progressbar(
            self.progress_frame, orient="horizontal", length=590, mode="determinate",
            maximum=100,
        )
        self.pbar.pack(fill="x", pady=(4, 10))
        self.lbl_result = tk.Label(
            self.progress_frame, textvariable=self.var_result, bg=PANEL, fg=DIM,
            justify="left", wraplength=590, font=("Microsoft YaHei UI", 9),
        )
        self.lbl_result.pack(anchor="w", pady=(4, 8))
        self.progress_btns = tk.Frame(self.progress_frame, bg=PANEL)
        self.progress_btns.pack(fill="x", pady=(8, 0))
        self._btn(self.progress_btns, "关闭", self.destroy, width=10).pack(side="right")
        self._btn(self.progress_btns, "打开工具目录", self._open_tool_dir, width=14).pack(
            side="right", padx=(0, 8)
        )

    def _set_engine_from_name(self, name: str):
        for e in ENGINE_REGISTRY:
            if e["name"] == name:
                self.engine = dict(e)
                return
        self.engine = None

    def _choose_game(self):
        d = filedialog.askdirectory(
            title="选择 Gal 游戏目录（将自动检测引擎）", parent=self
        )
        if not d:
            return
        self.game_path = Path(d)
        self.var_path.set(str(self.game_path))
        info = None
        try:
            if detect_renpy_game(self.game_path):
                info = next((dict(e) for e in ENGINE_REGISTRY if e["id"] == "renpy"), None)
                if info:
                    info["evidence"] = ["game/*.rpa 或 .rpyc/.rpy"]
            else:
                info = detect_game_engine(self.game_path)
        except Exception:
            info = None
        if info is not None:
            self.engine = info
            self.var_engine.set(info["name"])
        else:
            self.engine = None
            self.var_engine.set("未识别，请下拉手动选择")

    def _show_progress_page(self):
        self.header.pack_forget()
        self.config_frame.pack_forget()
        self.progress_frame.pack(fill="both", expand=True, padx=24, pady=18)

    def _start_selected(self):
        if self.game_path is None or not self.game_path.is_dir():
            messagebox.showinfo("请选择游戏", "请先选择要转换/打包的游戏目录。", parent=self)
            return
        # allow manual override via combobox
        chosen = next((e for e in ENGINE_REGISTRY if e["name"] == self.var_engine.get()), None)
        if chosen is not None:
            self.engine = dict(chosen)
        if self.engine is None:
            messagebox.showinfo("未识别引擎", "没有识别到游戏引擎，请在下拉框手动选择。", parent=self)
            return
        engine_name = self.engine.get("name", "未知")
        msg = (
            f"接下来您将会进入{engine_name}的电脑转APK工具."
            "可能会发生错误.但这不会是绝对的事情\n是否继续？"
        )
        if not messagebox.askyesno("提示", msg, parent=self):
            return
        self._show_progress_page()
        self.progress_title.config(text=f"正在加载 {engine_name} 电脑转 APK 工具")
        self.var_stage.set("准备下载/加载转换工具…")
        self.var_result.set("")
        self.pbar.config(mode="indeterminate")
        self.pbar.start(12)
        self.worker = threading.Thread(target=self._worker_selected, daemon=True)
        self.worker.start()

    def _worker_selected(self):
        try:
            eng = self.engine
            game = self.game_path
            spec = tool_spec(eng["id"])
            if spec is None:
                raise RuntimeError("未知引擎类型")
            if not spec.get("url"):
                raise RuntimeError(
                    f"{eng.get('name')} 暂未提供公开的电脑转 APK 工具。\n{spec.get('note','')}"
                )
            dest = download_tool(
                eng["id"],
                progress=lambda d, t, s: self.q.put(("progress", d, t, s)),
            )
            extra = ""
            if eng["id"] == "renpy":
                self.q.put(("progress", 0, 0, "RAPT 已加载，正在生成 GitHub Actions 云端构建包…"))
                builds = Path(__file__).resolve().parent.parent / "builds"
                builds.mkdir(parents=True, exist_ok=True)
                base = game.name + "_rapt_github"
                kit = builds / base
                idx = 2
                while kit.exists() and any(kit.iterdir()):
                    kit = builds / f"{base}_{idx}"
                    idx += 1
                kit = generate_rapt_github_kit(game, kit)
                extra = (
                    f"\n已生成 GitHub Actions 云端构建包：\n{kit}\n\n"
                    "可用 SDK「RAPT 安卓打包（GitHub 云端）」推送到 GitHub，"
                    "推送后 Actions 会自动构建 APK。"
                )
            else:
                extra = (
                    f"\n转换工具已加载到：\n{dest}\n\n"
                    "该引擎的自动转换适配器仍在接入中，可先保留工具源码和资源。"
                )
            self.q.put(("done", eng, extra))
        except Exception as exc:
            self.q.put(("error", str(exc)))

    def _start_all(self):
        tools = available_tools()
        if not tools:
            messagebox.showinfo("没有工具", "没有可下载的转换工具。", parent=self)
            return
        self._show_progress_page()
        self.progress_title.config(text="正在下载全部引擎转换工具")
        self.var_stage.set(f"共 {len(tools)} 个引擎工具，开始下载…")
        self.var_result.set("")
        self.pbar.config(mode="indeterminate")
        self.pbar.start(12)

        def worker_all():
            try:
                for i, spec in enumerate(tools):
                    prefix = f"[{i+1}/{len(tools)}] {spec.get('name')}："
                    download_tool(
                        spec["id"],
                        progress=lambda d, t, s, prefix=prefix: self.q.put(
                            ("progress", d, t, prefix + s)
                        ),
                    )
                self.q.put(("all_done", None,
                             f"已下载/加载 {len(tools)} 个引擎的转换工具，"
                             "位置在 SDK 的 engines/<引擎id>/tool/。"))
            except Exception as exc:
                self.q.put(("error", str(exc)))

        self.worker = threading.Thread(target=worker_all, daemon=True)
        self.worker.start()

    def _poll(self):
        try:
            while True:
                item = self.q.get_nowait()
                kind = item[0]
                if kind == "progress":
                    _, done, total, stage = item
                    self.var_stage.set(stage)
                    if total and total > 0:
                        if self.pbar.cget("mode") != "determinate":
                            self.pbar.stop()
                            self.pbar.config(mode="determinate")
                        self.pbar.config(maximum=100)
                        self.pbar["value"] = min(100.0, done * 100.0 / total)
                    else:
                        if self.pbar.cget("mode") != "indeterminate":
                            self.pbar.config(mode="indeterminate")
                            self.pbar.start(12)
                elif kind == "done":
                    _, eng, extra = item
                    self.pbar.stop()
                    self.pbar.config(mode="determinate")
                    self.pbar["value"] = 100
                    self.var_stage.set(f"{eng.get('name')} 电脑转 APK 工具已加载完成。")
                    self.var_result.set(extra.strip())
                elif kind == "all_done":
                    _, _eng, extra = item
                    self.pbar.stop()
                    self.pbar.config(mode="determinate")
                    self.pbar["value"] = 100
                    self.var_stage.set("全部转换工具已下载/加载完成。")
                    self.var_result.set(extra)
                elif kind == "error":
                    self.pbar.stop()
                    self.var_stage.set("加载失败：" + str(item[1]))
                    self.var_result.set("请检查网络，或稍后重试。")
        except queue.Empty:
            pass
        if self.winfo_exists():
            self.after(100, self._poll)

    def _open_tool_dir(self):
        try:
            if self.engine is not None:
                d = tool_dir(self.engine["id"])
                import os
                import sys
                if sys.platform.startswith("win"):
                    os.startfile(str(d))  # type: ignore[attr-defined]
                elif sys.platform == "darwin":
                    import subprocess
                    subprocess.Popen(["open", str(d)])
                else:
                    import subprocess
                    subprocess.Popen(["xdg-open", str(d)])
        except Exception:
            pass
