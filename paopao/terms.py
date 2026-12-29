"""Conservative protection for literal text in OCR output."""

import re
from collections import defaultdict, deque
from string import ascii_letters, digits

_NARROW = str.maketrans({chr(ord(c) + 0xFEE0): c for c in ascii_letters + digits + "/+#_@"})


def normalize_ocr(text):
    # A Japanese recognizer can emit mixed widths within a single acronym,
    # e.g. TCＰ. Keep CJK punctuation and kana exactly as recognized.
    return text.translate(_NARROW)


# Use explicit names, not an all-caps rule. SAVE, EXIT, START and ATTACK are
# common menu labels. ASCII boundaries also work next to Chinese and kana.
_NAMES = (
    "DNA RNA mRNA ATP PCR pH HTTP HTTPS TCP/IP TCP UDP IP "
    "IPv4 IPv6 ICMP DNS DHCP FTP SFTP SSH SSL TLS SMTP VPN "
    "LAN WAN Wi-Fi WiFi WLAN MAC URL URI HTML XML CSS JSON "
    "YAML CSV SQL API SDK IDE UI UX CLI GUI UTF-8 ASCII "
    "PDF PNG JPEG JPG GIF SVG MP3 MP4 ZIP USB HDMI VGA "
    "PCIe FPS DPI CPU GPU TPU NPU RAM ROM VRAM DRAM SSD "
    "HDD NVMe DDR3 DDR4 DDR5 RGB RGBa AI LLM OCR HP MP "
    "SP XP EXP NPC DLC PvP PvE RPG Windows Linux macOS Android "
    "iOS Microsoft NVIDIA AMD Intel Python JavaScript TypeScript GitHub OpenGL Vulkan DirectX "
    "CUDA"
)
_STRUCTURAL = (
    r"(?<![A-Za-z0-9_])(?:"
    r"(?:https?://|www\.)[A-Za-z0-9_./?&=:@%#~+\-]*[A-Za-z0-9_/#~=%\-]"
    r"|[A-Za-z0-9_.+\-]+@[A-Za-z0-9_.\-]+\.[a-z]{2,}"
    r"|[a-z]:\\[^\s，。；]+"
    r"|(?:Ctrl|Alt|Shift|Win|Cmd)(?:\s*\+\s*(?:Ctrl|Alt|Shift|Win|Cmd|[a-z0-9]+))+"
    r"|Ctrl|Shift|Alt|Esc|Tab|F\d{1,2}"
    r"|REST(?=\s+API\b)"
    r"|[a-z0-9_.-]+\.(?:cpp|h|py|js|ts|json|xml|dll|exe|md|txt|pdf|png|jpg|zip|csv|yaml)"
    r"|[a-z_][a-z0-9]*_[a-z0-9_]+(?:\(\))?|[a-z_][a-z0-9_]*\(\)"
    r"|(?:Ryzen\s*[3579]\s*|(?:GTX|RTX|RX)\s*|i[3579]-)\d{3,5}(?:[a-z]{1,3}|\s+Ti)?"
    r"|v?\d+(?:\.\d+)*(?:\s*(?:[kmgt]?i?B(?:/s|ps)?|[kmg]?Hz|[mk]?s|kg|m[mg]|km|cm|fps|px|dpi|W|°C))"
    r"|v\d+(?:\.\d+)*|0x[0-9a-f]+|C\+\+|C#|\.NET"
)


def literal_pattern(names):
    # User entries are literal phrases. No regex or substring match inside
    # another Latin identifier. Keep structural rules independent of the list.
    words = "|".join(
        re.escape(s).replace(r"\ ", r"\s+") for s in sorted(set(names), key=lambda x: (-len(x), x))
    )
    user = rf"|(?u:{words})" if words else ""
    return re.compile(_STRUCTURAL + user + r")(?![A-Za-z0-9_])", re.IGNORECASE | re.ASCII)


_LITERAL = literal_pattern(_NAMES.split())
_CODE = re.compile(
    r"(?:[A-Za-z]\d+|[A-Za-z]:\\.*|(?:if|for|while|def|class|return|import)\s+.*[;:{}]"
    r"|[\w.\[\]]+\s*(?:==|!=|=|<=|>=)\s*[\w\d\s().,+/*^%\-]+;?)",
    re.ASCII,
)
_LATIN = re.compile(r"[A-Za-z]{2}")
_FOREIGN = re.compile(r"[ぁ-ゖァ-ヺｦ-ﾟ가-힣ㄱ-ㆎ\u0400-\u052f]")
_HAN = re.compile(r"[\u3400-\u9fff]")


def needs_translation(s, lang, pattern=_LITERAL):
    if not s or len(s) > 480 or _CODE.fullmatch(s):
        return False
    remainder = pattern.sub(" ", s)
    return bool(
        _LATIN.search(remainder)
        or _FOREIGN.search(remainder)
        or (lang == "ja" and _HAN.search(remainder))
    )


def has_terms(s, pattern=_LITERAL):
    return pattern.search(s) is not None


def restore_terms(source, translated, pattern=_LITERAL):
    """Recover original capitalization. Missing or duplicated terms invalidate a result."""
    required = defaultdict(deque)
    for match in pattern.finditer(source):
        required[match[0].lower()].append(match[0])
    if not required:
        return translated
    duplicate = False

    def restore(match):
        nonlocal duplicate
        key = match[0].lower()
        if key not in required:
            return match[0]
        if not required[key]:
            duplicate = True
            return match[0]
        return required[key].popleft()

    result = pattern.sub(restore, translated)
    return "" if duplicate or any(required.values()) else result


def fragments(s, keep_chinese=False, pattern=_LITERAL):
    """Yield (literal, text) chunks for when a full translation loses a term."""
    pos = 0
    for match in pattern.finditer(s):
        if match.start() > pos:
            yield from _other(s[pos : match.start()], keep_chinese)
        yield True, match[0]
        pos = match.end()
    if pos < len(s):
        yield from _other(s[pos:], keep_chinese)


def _other(s, keep_chinese):
    if not keep_chinese:
        yield False, s
        return
    for part in re.split(r"([\u3400-\u9fff]+)", s):
        if part:
            yield bool(_HAN.search(part)), part
