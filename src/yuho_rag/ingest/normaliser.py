import re
import unicodedata

# Zero-width / invisible characters that NFKC does not strip.
_INVISIBLE = re.compile(r"[\u200b\u200c\u200d\ufeff\xad]")

# Whitespace adjacent to a non-ASCII (Japanese) character is PDF layout noise;
# any remaining whitespace runs sit between ASCII tokens and collapse to one space.
_JP_GAP = re.compile(r"(?<=[^\x00-\x7f])[ \t]+|[ \t]+(?=[^\x00-\x7f])")
_ASCII_GAP = re.compile(r"[ \t]+")

_HEADING = re.compile(
    r"^(?:第[一二三四五六七八九十]+部\s*【|第[0-9０-９]+\s*【|[0-9０-９]+\s*【)[^。]*】\s*$"
)
LIST_START = re.compile(
    r"^(?:・|●|■|◆|○|□|▪|•|※|[①-⑳]|[（(][0-9０-９]+[）)]|[0-9０-９]+[．.](?![0-9０-９]))"
)


def _normalise_line(line: str) -> str:
    line = _JP_GAP.sub("", line)
    line = _ASCII_GAP.sub(" ", line)
    return line


def needs_space_on_join(prev: str, nxt: str) -> bool:
    if not (prev.isascii() and nxt.isascii()):
        return False
    return (prev.isalnum() or prev in ",.;:)]%") and (nxt.isalnum() or nxt in "([")


def normalise_text(text: str) -> str:
    """Normalise prose text extracted from a PDF text block."""
    # Re-join wrapped prose lines while preserving intentional blank lines and
    # detect list markers before NFKC folds compatibility characters.
    out: list[str] = []
    pending_break = False

    for raw_line in text.splitlines():
        raw_line = _INVISIBLE.sub("", raw_line.strip())
        is_list_item = LIST_START.match(raw_line) is not None
        line = _normalise_line(unicodedata.normalize("NFKC", raw_line))
        if not line:
            if out:
                pending_break = True
            continue

        if not out:
            out.append(line)
        elif pending_break:
            out.append("")
            out.append(line)
        elif (
            is_list_item
            or _HEADING.match(line)
            or _HEADING.match(out[-1])
            or out[-1].endswith(("。", "！", "？", "!", "?"))
            or (line.startswith("「") and out[-1].endswith(":"))
        ):
            out.append(line)
        else:
            sep = " " if needs_space_on_join(out[-1][-1], line[0]) else ""
            out[-1] += sep + line
        pending_break = False

    return "\n".join(out).strip()

