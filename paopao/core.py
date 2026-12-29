from __future__ import annotations

import sys
from dataclasses import dataclass
from pathlib import Path
from threading import Event

ROOT = (
    Path(sys.executable).parent
    if getattr(sys, "frozen", False)
    else Path(__file__).resolve().parents[1]
)
MODELS = ROOT / "models"
MT = MODELS / "Hy-MT2-1.8B-Q4_K_M.gguf"
SERVER = ROOT / "runtime" / "llama-server.exe"
DEVICES = {"cpu": "CPU · 游戏优先", "gpu": "独立显卡 · 翻译优先"}


class Cancelled(Exception):
    """The overlay no longer needs this image."""


def check(cancel: Event):
    if cancel.is_set():
        raise Cancelled


@dataclass(frozen=True)
class Line:
    box: tuple[int, int, int, int]
    text: str
    lang: str
    confidence: float
    vertical: bool = False


def missing():
    files = [MT, SERVER, SERVER.with_name("llama.dll"), SERVER.with_name("llama-server-impl.dll")]
    for model in ("det", "en", "ja", "ko", "ru"):
        files.extend([MODELS / (model + ext) for ext in (".onnx", ".yml")])
    return [p.name for p in files if not p.is_file() or not p.stat().st_size]
