"""Repair, shift and convert SRT/VTT subtitles. Standard library only."""
import argparse
import re
import sys
from dataclasses import dataclass
from pathlib import Path

STAMP = r"(?:(\d+):)?(\d{1,2}):(\d{1,2})[,.](\d{1,3})"
TIMING = re.compile(rf"^\s*{STAMP}\s*-+>\s*{STAMP}")


@dataclass
class Cue:
    start: int  # milliseconds
    end: int
    text: str


def _ms(h, m, s, frac):
    return (int(h or 0) * 3600 + int(m) * 60 + int(s)) * 1000 + int(frac.ljust(3, "0"))


def parse(source):
    """Read SRT or WebVTT text, tolerating missing numbers and blank lines."""
    source = source.lstrip("\ufeff").replace("\r\n", "\n").replace("\r", "\n")
    is_vtt = source.startswith("WEBVTT")
    cues = []
    for block in re.split(r"\n\s*\n", source):
        lines = block.strip("\n").split("\n")
        marks = [i for i, line in enumerate(lines) if TIMING.match(line)]
        if not marks:
            # A blank line inside SRT text splits a cue; VTT uses such blocks for notes.
            if cues and not is_vtt and block.strip() and not block.strip().isdigit():
                cues[-1].text = (cues[-1].text + "\n" + block.strip()).strip()
            continue
        for n, i in enumerate(marks):
            last = n + 1 == len(marks)
            body = lines[i + 1:] if last else lines[i + 1:marks[n + 1]]
            if not last and body and body[-1].strip().isdigit():
                body = body[:-1]
            g = TIMING.match(lines[i]).groups()
            cues.append(Cue(_ms(*g[:4]), _ms(*g[4:]), "\n".join(x.strip() for x in body).strip()))
    return cues


def shift(cues, ms):
    """Move all cues. Cues that would end before zero are dropped."""
    return [Cue(max(0, c.start + ms), c.end + ms, c.text) for c in cues if c.end + ms > 0]


def clean(cues, gap=0):
    """Sort, drop empty or backwards cues, and trim overlaps."""
    cues = sorted((c for c in cues if c.text and c.end > c.start), key=lambda c: c.start)
    out = []
    for i, c in enumerate(cues):
        end = c.end
        if i + 1 < len(cues) and end > cues[i + 1].start - gap:
            trimmed = cues[i + 1].start - gap
            if trimmed > c.start:
                end = trimmed
        out.append(Cue(c.start, end, c.text))
    return out


def _stamp(ms, sep):
    s, ms = divmod(ms, 1000)
    return f"{s // 3600:02}:{s // 60 % 60:02}:{s % 60:02}{sep}{ms:03}"


def to_srt(cues):
    strip = lambda t: re.sub(r"</?(?:c|v|lang|ruby|rt)\b[^<>\n]*>|<\d[\d:.]+>", "", t)
    return "\n".join(
        f"{n}\n{_stamp(c.start, ',')} --> {_stamp(c.end, ',')}\n{strip(c.text)}\n" for n, c in enumerate(cues, 1)
    )


def to_vtt(cues):
    return "WEBVTT\n\n" + "\n".join(f"{_stamp(c.start, '.')} --> {_stamp(c.end, '.')}\n{c.text}\n" for c in cues)


def main(argv=None):
    p = argparse.ArgumentParser(prog="srtfix", description="Repair, shift and convert SRT/VTT subtitles.")
    p.add_argument("input", type=Path)
    p.add_argument("output", type=Path, help="format is chosen by extension: .srt or .vtt")
    p.add_argument("--shift", type=float, default=0, metavar="SECONDS", help="negative makes subtitles earlier")
    p.add_argument("--gap", type=int, default=0, metavar="MS", help="minimum gap between cues")
    p.add_argument("--encoding", default="utf-8", help="input encoding, for example cp1251")
    p.add_argument("--force", action="store_true", help="overwrite the output file")
    a = p.parse_args(argv)
    writers = {".srt": to_srt, ".vtt": to_vtt}
    writer = writers.get(a.output.suffix.lower())
    if not writer:
        p.error("output must end in .srt or .vtt")
    if a.output.exists() and not a.force:
        p.error(f"{a.output} exists; use --force to overwrite")
    try:
        source = a.input.read_text(encoding=a.encoding)
    except UnicodeDecodeError:
        p.error(f"{a.input} is not {a.encoding}; try --encoding cp1251")
    except (OSError, LookupError) as e:
        p.error(str(e))
    cues = parse(source)
    if not cues:
        p.error("no subtitles found")
    fixed = clean(shift(cues, round(a.shift * 1000)), a.gap)
    a.output.write_text(writer(fixed), encoding="utf-8")
    print(f"{len(cues)} cues read, {len(fixed)} written to {a.output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
