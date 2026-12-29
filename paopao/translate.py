"""Batch short interface strings, never assign unnumbered results by position."""

from __future__ import annotations

import re
import unicodedata
from collections import OrderedDict

from .core import Cancelled, check
from .fastmt import plausible, route, simplified
from .lexicon import Lexicon
from .terms import _LITERAL, fragments, has_terms, needs_translation, restore_terms

_DIGITS = re.compile(r"\d+")
_HAN = re.compile(r"[\u3400-\u9fff]")
_PREFIX = re.compile(r"^\s*(?:[-*]\s*)?(?:\[|【)?(\d{1,3})(?:[\]】.、．:：)）])\s*(.+?)\s*$")


def wanted(line, pattern=_LITERAL):
    s = line.text.strip()
    if line.lang not in {"ja", "ko", "ru", "en", "zh"} or line.confidence < 0.57:
        return False
    return needs_translation(s, line.lang, pattern)


def validate(source, output, pattern=_LITERAL):
    value = output.strip()
    if not value or not _HAN.search(value) or len(value) > 4 * len(source) + 16 or "\n" in value:
        return ""
    norm = lambda s: unicodedata.normalize("NFKC", s)
    before, after = norm(source), norm(value)
    if _DIGITS.findall(before) != _DIGITS.findall(after):
        return ""
    # A sign lost in a stat or a changed percent reverses meaning in a game.
    if re.findall(r"[+\-]\s*(?=\d)|%", before.replace(" ", "")) != re.findall(
        r"[+\-]\s*(?=\d)|%", after.replace(" ", "")
    ):
        return ""
    return restore_terms(source, simplified(value), pattern)


def parse_batch(inputs, response, pattern=_LITERAL):
    if len(inputs) == 1:
        return [validate(inputs[0], response, pattern)]
    indexed = {}
    for s in response.splitlines():
        match = _PREFIX.fullmatch(s)
        if not s.strip():
            continue
        if not match:
            return [""] * len(inputs)
        key = int(match[1])
        if key in indexed or not 1 <= key <= len(inputs):
            return [""] * len(inputs)
        indexed[key] = match[2]
    return [validate(s, indexed.get(i, ""), pattern) for i, s in enumerate(inputs, 1)]


def _prompt(strings, pattern=_LITERAL):
    clean = [s.replace("<｜", "< |").replace("<|", "< |").replace("\n", " ") for s in strings]
    extra = (
        "原样保留术语、技术缩写、型号、网址和快捷键，"
        if any(has_terms(s, pattern) for s in clean)
        else ""
    )
    if len(clean) == 1:
        return (
            f"将以下文本翻译为简体中文，保留数字和符号，{extra}只需要输出翻译后的结果，不要额外解释：\n\n"
            + clean[0]
        )
    return (
        f"将以下文本逐行翻译为简体中文，保留每行的编号、数字和符号，{extra}每行一条译文，不要额外解释：\n\n"
        + "\n".join(f"{i}. {s}" for i, s in enumerate(clean, 1))
    )


def batches(lines):
    chunk = []
    size = 0
    for item in lines:
        n = len(item.text.encode("utf8"))
        if chunk and (size + n > 740 or len(chunk) >= 8):
            yield chunk
            chunk, size = [], 0
        chunk.append(item)
        size += n
    if chunk:
        yield chunk


class Translator:
    def __init__(self, mt, fast=None, lexicon=None):
        self.mt = mt
        self.fast = fast
        self.words = lexicon or Lexicon()
        self.version = self.words.version
        self.cache = OrderedDict()
        self.stats = {}

    def _translate_parts(self, line, cancel):
        # Preserve embedded Chinese and literals verbatim. For normal mixed
        # sentences try full context first, since translation can reorder words.
        pattern = self.words.pattern
        parts = list(fragments(line.text, keep_chinese=line.lang == "zh", pattern=pattern))
        if len(parts) > 24:
            return ""
        output = []
        for literal, part in parts:
            check(cancel)
            text = part.strip()
            if literal or not needs_translation(text, line.lang, pattern):
                output.append(part)
                continue
            translated = self.words.lookup(text) or validate(
                text,
                self.mt.complete(_prompt([text], pattern), min(768, 60 + len(text) * 2), cancel),
                pattern,
            )
            if not translated:
                return ""
            output.append(part.replace(text, translated, 1))
        return validate(line.text, "".join(output), pattern)

    def _large(self, batch, cancel):
        pattern = self.words.pattern
        src = [x.text for x in batch if x.lang != "zh"]
        values = {}
        if src:
            limit = min(768, 36 * len(src) + sum(len(s) * 2 for s in src))
            response = self.mt.complete(_prompt(src, pattern), limit, cancel)
            values = dict(zip(src, parse_batch(src, response, pattern)))
        for line in batch:
            check(cancel)
            value = values.get(line.text, "")
            if line.lang == "zh":
                value = self._translate_parts(line, cancel)
            elif not value and len(src) > 1:
                value = validate(
                    line.text,
                    self.mt.complete(
                        _prompt([line.text], pattern), min(768, 60 + len(line.text) * 2), cancel
                    ),
                    pattern,
                )
            if not value and line.lang != "zh" and has_terms(line.text, pattern):
                value = self._translate_parts(line, cancel)
            yield line, value

    def translate(self, lines, mode, cancel, report=None):
        if self.version != self.words.version:
            self.cache.clear()
            self.version = self.words.version
        pattern = self.words.pattern
        selected = []
        pending = {}
        result = {}
        key = lambda x: (x.lang, x.text)
        stats = self.stats = {
            "fixed": 0,
            "cache": 0,
            "opus": 0,
            "m2m": 0,
            "hy": 0,
            "retried": 0,
            "failed": 0,
            "uncertain": 0,
            "protected": 0,
            "other": 0,
        }
        for x in lines:
            check(cancel)
            if x.confidence < 0.57:
                stats["uncertain"] += 1
                continue
            override = self.words.lookup(x.text)
            if not override and not wanted(x, pattern):
                stats["protected" if has_terms(x.text, pattern) else "other"] += 1
                continue
            selected.append(x)
            k = key(x)
            if override:
                result[k] = override
                stats["fixed"] += 1
            elif k in self.cache:
                result[k] = self.cache[k]
                self.cache.move_to_end(k)
                stats["cache"] += 1
            else:
                pending[k] = x

        def pairs():
            return [(x, result[key(x)]) for x in selected if key(x) in result]

        def accept(x, z, engine):
            if z:
                self.cache[key(x)] = result[key(x)] = z
                stats[engine] += 1
                if len(self.cache) > 2048:
                    self.cache.popitem(last=False)

        def publish():
            if report:
                report(pairs(), len(selected))

        if pending:
            publish()
        groups = {"opus": [], "m2m": []}
        heavy = []
        for x in pending.values():
            name = route(x) if self.fast else None
            if name:
                groups[name].append(x)
            else:
                heavy.append(x)

        def fast_batch(name, batch):
            check(cancel)
            values = self.fast.translate(name, batch, cancel)
            for x, z in zip(batch, values):
                z = validate(x.text, z, pattern)
                if plausible(x.text, z, pattern):
                    accept(x, z, name)
                else:
                    yield x

        attempted = set()
        for name, items in groups.items():
            for batch in batches(items):
                attempted.update(map(key, batch))
                failed = list(fast_batch(name, batch))
                stats["retried"] += len(failed)
                heavy.extend(failed)
                publish()
        if heavy:
            try:
                self.mt.start(mode, cancel)
                for batch in batches(heavy):
                    check(cancel)
                    for x, z in self._large(batch, cancel):
                        accept(x, z, "hy")
                    publish()
            except Cancelled:
                raise
            except (OSError, RuntimeError, ValueError):
                check(cancel)
                self.mt.close()
                stats["engine_error"] = 1
                if not self.fast:
                    raise
        if self.fast:
            # A failed complex line can get one independent second opinion.
            # Do not recycle a failed fast translation or feed a mixed Chinese line.
            retry = {"opus": [], "m2m": []}
            for line in heavy:
                if (
                    key(line) not in attempted
                    and key(line) not in result
                    and line.lang != "zh"
                    and len(line.text) <= 155
                ):
                    retry["opus" if line.lang == "en" else "m2m"].append(line)
            for name, items in retry.items():
                for batch in batches(items):
                    stats["retried"] += len(batch)
                    list(fast_batch(name, batch))
                    publish()
        done = pairs()
        stats["failed"] = len(selected) - len(done)
        return done, len(selected)
