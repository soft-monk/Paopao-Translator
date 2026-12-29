"""Small, local text files. Read on demand, never overwrite an edited dictionary."""

from __future__ import annotations

import re
import sys
from pathlib import Path

from .core import ROOT
from .terms import _LITERAL, _NAMES, literal_pattern, normalize_ocr, restore_terms

KEEP = "免译词.txt"
FIXED = "固定翻译词典.txt"
_STAT = re.compile(r"(.+?)([ :：]*[+\-]?\d+(?:\.\d+)?(?:/\d+)?%?)")


def key(s):
    return " ".join(normalize_ocr(s).strip().casefold().split())


def entries(text):
    for raw in text.splitlines():
        value = raw.strip()
        if value and not value.startswith("#"):
            yield value


class Lexicon:
    def __init__(self, root: Path = ROOT):
        self.root = Path(root)
        self.pattern = _LITERAL
        self.fixed = {}
        self.status = ""
        self.version = 0
        self._content = None

    def _read(self, name):
        path = self.root / name
        if not path.is_file():
            internal = getattr(sys, "_MEIPASS", None)
            if internal and (Path(internal) / "defaults" / name).is_file():
                path = Path(internal) / "defaults" / name
            else:
                return _NAMES.replace(" ", "\n") if name == KEEP else ""
        with path.open("rb") as f:
            data = f.read(1024 * 1024 + 1)
            if len(data) > 1024 * 1024:
                raise ValueError("词表过大")
        return data.decode("utf-8-sig")

    def refresh(self):
        """Compare contents, even after a same-length save in the same second."""
        try:
            content = (self._read(KEEP), self._read(FIXED))
            if content == self._content:
                self.status = self._last_status
                return False
            names = [normalize_ocr(s) for s in entries(content[0])]
            if any(len(n) > 240 for n in names):
                raise ValueError("词条过长")
            words = {}
            invalid = 0
            for s in entries(content[1]):
                source, _, target = s.partition("=")
                src = key(source)
                if not src or not target.strip() or len(s) > 960:
                    invalid += 1
                    continue
                words[src] = target.strip()
            pattern = literal_pattern(names)
        except (OSError, ValueError, re.error, OverflowError):
            self.status = "词表读取失败，沿用上次规则"
            return False
        self._content = content
        self.pattern, self.fixed = pattern, words
        self.version += 1
        self.status = self._last_status = f"忽略 {invalid} 条无效词典行" if invalid else ""
        return True

    def lookup(self, text):
        """A fixed label can carry an unchanged trailing stat, e.g. Defense +12."""
        if not self.fixed or self.pattern.fullmatch(text.strip()):
            return None
        hit = self.fixed.get(key(text))
        if hit is not None:
            return restore_terms(text, hit, self.pattern) or None
        m = _STAT.fullmatch(text)
        if m and not m[1][-1].isdigit():
            label = self.fixed.get(key(m[1]))
            if label and (not m[2][0].isdigit() or not m[1][-1].isascii()):
                return restore_terms(text, label + m[2], self.pattern) or None
        return None
