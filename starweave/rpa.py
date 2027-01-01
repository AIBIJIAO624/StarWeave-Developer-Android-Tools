"""Read Ren'Py .rpa archives (RPA-3.0 / 2.0 / 1.0) without Ren'Py.

This lets StarWeave read Ren'Py game archives such as DDLC's
scripts.rpa / images.rpa / audio.rpa / fonts.rpa.
"""
from __future__ import annotations

import argparse
import io
import pickle
import struct
import sys
import zlib
from pathlib import Path
from typing import Any

RPA_EXTENSIONS = (".rpa", ".rpi")


class RpaError(Exception):
    pass


class RpaArchive:
    """Read-only access to a Ren'Py .rpa archive."""

    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.version = ""
        self.key = 0
        self.entries: dict[str, tuple[int, int, bytes]] = {}
        self._load_index()

    def _load_index(self) -> None:
        if not self.path.is_file():
            raise RpaError(f"找不到 Ren'Py 资源包：{self.path}")
        with self.path.open("rb") as f:
            header = f.readline()
            text = header.decode("latin-1", "replace").strip()
            if text.startswith("RPA-3.0 "):
                parts = text.split()
                if len(parts) < 3:
                    raise RpaError("RPA-3.0 文件头损坏")
                index_offset = int(parts[1], 16)
                self.key = int(parts[2], 16)
                self.version = "RPA-3.0"
                f.seek(index_offset)
                index = self._load_pickle(zlib.decompress(f.read()))
                for name, items in index.items():
                    off, length, prefix = items[0]
                    prefix = self._to_bytes(prefix)
                    self.entries[str(name)] = (
                        int(off) ^ self.key,
                        int(length) ^ self.key,
                        prefix,
                    )
            elif text.startswith("RPA-2.0 "):
                index_offset = int(text.split()[1], 16)
                self.version = "RPA-2.0"
                f.seek(index_offset)
                index = self._load_pickle(zlib.decompress(f.read()))
                for name, items in index.items():
                    off, length, prefix = items[0]
                    self.entries[str(name)] = (
                        int(off), int(length), self._to_bytes(prefix)
                    )
            elif header[:1] == b"\x78":
                # RPA-1.0 (.rpi): zlib-compressed index at offset 0.
                self.version = "RPA-1.0"
                f.seek(0)
                index = self._load_pickle(zlib.decompress(f.read()))
                for name, items in index.items():
                    off, length, prefix = items[0]
                    self.entries[str(name)] = (
                        int(off), int(length), self._to_bytes(prefix)
                    )
            else:
                raise RpaError(f"不是 Ren'Py RPA 资源包：{self.path}")

    @staticmethod
    def _to_bytes(value: Any) -> bytes:
        if not value:
            return b""
        if isinstance(value, bytes):
            return value
        if isinstance(value, str):
            return value.encode("latin-1", "replace")
        return bytes(value)

    @staticmethod
    def _load_pickle(raw: bytes):
        try:
            return pickle.loads(raw, encoding="latin1")
        except Exception:
            return pickle.loads(raw)

    def names(self, prefix: str = "") -> list[str]:
        return sorted(n for n in self.entries if n.startswith(prefix))

    def has(self, name: str) -> bool:
        return name in self.entries

    def read(self, name: str) -> bytes:
        info = self.entries.get(name)
        if info is None:
            raise RpaError(f"RPA 中没有条目：{name}")
        offset, length, prefix = info
        with self.path.open("rb") as f:
            f.seek(offset)
            raw = f.read(length)
        if prefix:
            if len(raw) >= len(prefix):
                raw = prefix + raw[len(prefix):]
            else:
                raw = prefix
        return raw

    def extract(self, dest: str | Path, prefix: str = "", overwrite: bool = True) -> int:
        dest = Path(dest)
        count = 0
        for name in self.names(prefix):
            if not name:
                continue
            target = dest / name
            try:
                target.resolve().relative_to(dest.resolve())
            except Exception:
                continue
            if target.exists() and not overwrite:
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(self.read(name))
            count += 1
        return count


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="starweave.rpa", description="读取 Ren'Py .rpa 资源包")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p_list = sub.add_parser("list", help="列出资源包内的文件")
    p_list.add_argument("archive")
    p_list.add_argument("--prefix", default="")
    p_ext = sub.add_parser("extract", help="解出指定文件/目录（默认全部）")
    p_ext.add_argument("archive")
    p_ext.add_argument("dest")
    p_ext.add_argument("--prefix", default="")
    p_cat = sub.add_parser("cat", help="输出单个文件到 stdout")
    p_cat.add_argument("archive")
    p_cat.add_argument("name")

    args = ap.parse_args(argv)
    try:
        arc = RpaArchive(args.archive)
    except Exception as exc:
        print(f"错误：{exc}", file=sys.stderr)
        return 1
    if args.cmd == "list":
        print(f"{arc.path.name}: {arc.version}, {len(arc.entries)} 个条目")
        for name in arc.names(args.prefix):
            print(name)
    elif args.cmd == "extract":
        n = arc.extract(args.dest, args.prefix)
        print(f"已解出 {n} 个文件到 {args.dest}")
    elif args.cmd == "cat":
        sys.stdout.buffer.write(arc.read(args.name))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
