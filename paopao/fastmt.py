"""On-device INT8 translation for short independent lines. Never resolves model names online."""

from __future__ import annotations

import ctypes
import os
import re
from pathlib import Path

from .core import MODELS, Cancelled, check

# Keep high-consequence or context-sensitive sentences on the careful path.
_CAUTION = re.compile(
    r"\b(?:not|never|no|without|unless|until|cannot|delete|overwrite|discard|permanent|purchase|"
    r"password|format|except|disable|lose|lost|warning|irreversible|нельзя|удалить|не|нет|сохранена|сохранено)\b|"
    r"n['’]t\b|[な無]い|ません|削除|上書|捨て|消去|取[り消]|ませんか|없|삭제|버리|않|취소",
    re.IGNORECASE,
)
_REPEAT = re.compile(r"([\u3400-\u9fff]{2,6})\1|([\u3400-\u9fff])\2\2")
_LEFTOVER = re.compile(r"[\u0400-\u052fぁ-ゖァ-ヺ가-힣]")
_LETTER = re.compile(r"[A-Za-z]{3,}")


def route(line):
    """Return a neural fast path only when the short text can stand alone."""
    s = line.text
    if line.lang not in {"en", "ja", "ko", "ru"} or line.vertical or _CAUTION.search(s):
        return None
    if line.lang == "en":
        if len(s) > 44 and re.search(
            r"\b[A-Za-z]{11,}\b|\b(before|after|when|while|if|but)\b", s, re.IGNORECASE
        ):
            return None
        return "opus" if len(s) <= 68 and len(s.split()) <= 10 else None
    if len(s) > (60 if line.lang == "ru" else 32):
        return None
    return "m2m"


def simplified(value):
    if os.name == "nt" and value:
        dst = ctypes.create_unicode_buffer(len(value) * 3 + 2)
        # LCMAP_SIMPLIFIED_CHINESE in winnls.h. Input is null-terminated.
        if ctypes.windll.kernel32.LCMapStringEx(
            "zh-CN", 0x02000000, value, -1, dst, len(dst), None, None, 0
        ):
            return dst.value
    return value


def clean(value):
    value = simplified(value.strip())
    value = re.sub(r"(?<=[\u3400-\u9fff])\s+(?=[\u3400-\u9fff])", "", value)

    def punct(m):
        return {"?": "？", "!": "！", ",": "，", ";": "；", ":": "：", ".": "。"}[m[1]]

    value = re.sub(r"(?<=[\u3400-\u9fff])\s*([?!,;:.])(?=\s|$|[\u3400-\u9fff])", punct, value)
    return re.sub(r"\s+([。！？、，：；])", r"\1", value)


def plausible(text, value, pattern):
    rest = pattern.sub(" ", value)
    if not value or _REPEAT.search(rest) or _LEFTOVER.search(rest) or "<unk>" in rest:
        return False
    # Avoid accepting an untranslated sentence with a single Chinese word.
    remains = _LETTER.findall(rest)
    if len(remains) >= 2 or any(token.casefold() not in text.casefold() for token in remains):
        return False
    return len(value) <= max(16, len(text) * 2 + 4)


class FastMT:
    def __init__(self, root: Path = MODELS):
        self.root = root
        self.loaded = {}
        self.disabled = set()

    def load(self, name):
        if name in self.loaded:
            return self.loaded[name]
        if name in self.disabled:
            return None
        try:
            import ctranslate2
            import sentencepiece

            folder = self.root / name
            multi = name == "m2m"

            def tokenizer(filename):
                return sentencepiece.SentencePieceProcessor(
                    model_proto=(folder / filename).read_bytes()
                )

            src = tokenizer("sentencepiece.bpe.model" if multi else "source.spm")
            dst = src if multi else tokenizer("target.spm")
            args = {"device": "cpu", "compute_type": "int8", "inter_threads": 1, "intra_threads": 4}
            try:
                engine = ctranslate2.Translator(str(folder), **args)
            except RuntimeError:
                # Older Windows builds may fail to open non-ASCII file names.
                if str(folder).isascii():
                    raise
                files = {
                    n: (folder / n).read_bytes()
                    for n in ("model.bin", "shared_vocabulary.json", "config.json")
                }
                engine = ctranslate2.Translator(name, files=files, **args)
            self.loaded[name] = engine, src, dst
            return self.loaded[name]
        except (ImportError, OSError, RuntimeError, ValueError, AttributeError):
            self.disabled.add(name)
            return None

    def translate(self, name, lines, cancel):
        check(cancel)
        model = self.load(name)
        if model is None:
            return [""] * len(lines)
        engine, src, dst = model
        multi = name == "m2m"
        check(cancel)
        try:
            chunks = [
                ([f"__{x.lang}__"] if multi else [">>cmn_Hans<<"])
                + src.encode(x.text, out_type=str)
                + ["</s>"]
                for x in lines
            ]
            replies = engine.translate_batch(
                chunks,
                target_prefix=[["__zh__"]] * len(lines) if multi else None,
                beam_size=1,
                max_decoding_length=min(96, max(24, 2 * max(map(len, chunks)) + 10)),
                return_scores=True,
                no_repeat_ngram_size=3,
            )
            check(cancel)
            out = []
            for answer in replies:
                tokens = answer.hypotheses[0]
                if not tokens or (multi and tokens[0] != "__zh__") or answer.scores[0] < -1.05:
                    out.append("")
                    continue
                value = clean(dst.decode(tokens[1:] if multi else tokens))
                out.append(value)
            return out
        except Cancelled:
            raise
        except (RuntimeError, ValueError, IndexError, OSError):
            return [""] * len(lines)

    def close(self):
        self.loaded.clear()
        self.disabled.clear()
