"""Visible file header for all StarWeave-generated files.

Opening a .swv / .swp / .swproj / .swsave / save JSON in a text editor shows
the same signature at the very top:

    Made with StarWeave
    There is no anyting

Readers strip the header transparently and still accept older files without it.
"""
from __future__ import annotations

from pathlib import Path

HEADER_LINES = ("Made with StarWeave", "There is no anyting")
FORMAT_HEADER = "\n".join(HEADER_LINES)
_LEGACY_HEADERS = (
    ("StarWeave 文件类型 0.1.0",),
    ("# StarWeave 文件类型 0.1.0",),
    ("// StarWeave 文件类型 0.1.0",),
)
_ALL_HEADERS = (HEADER_LINES,) + _LEGACY_HEADERS


def with_header(text: str) -> str:
    text = "" if text is None else str(text)
    for lines in _ALL_HEADERS:
        if text.startswith("\n".join(lines) + "\n") or text == "\n".join(lines):
            return text
    if text and not text.endswith("\n"):
        text += "\n"
    return FORMAT_HEADER + "\n" + text


def header_bytes() -> bytes:
    return (FORMAT_HEADER + "\n").encode("utf-8")


def strip_header_text(text: str) -> str:
    if text is None:
        return ""
    if text.startswith("\ufeff"):
        text = text[1:]
    for lines in _ALL_HEADERS:
        for sep in ("\n", "\r\n"):
            prefix = sep.join(lines) + sep
            if text.startswith(prefix):
                return text[len(prefix):]
        if text == "\n".join(lines):
            return ""
    return text


def strip_header_bytes(data: bytes) -> bytes:
    if data is None:
        return b""
    for lines in _ALL_HEADERS:
        for sep in ("\n", "\r\n"):
            prefix = sep.join(lines).encode("utf-8") + sep.encode("ascii")
            if data.startswith(prefix):
                return data[len(prefix):]
    return data


def write_with_header(path: str | Path, text: str, encoding: str = "utf-8") -> None:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(with_header(text), encoding=encoding)


def read_with_header(path: str | Path, encoding: str = "utf-8") -> str:
    text = Path(path).read_text(encoding=encoding)
    return strip_header_text(text)


def write_json_with_header(path: str | Path, obj, **kwargs) -> None:
    import json
    write_with_header(path, json.dumps(obj, ensure_ascii=False, **kwargs))


def read_json_with_header(path: str | Path):
    import json
    return json.loads(read_with_header(path))
