"""Cut Poppins down to the glyphs one SVG needs and embed it (standard library only).

Unused outlines are emptied rather than renumbered, so character maps and
Devanagari shaping tables stay valid.
"""

from __future__ import annotations

import base64
import struct
from functools import lru_cache
from pathlib import Path

FONT_DIR = Path(__file__).resolve().parent.parent / "fonts"
FILES = {400: "Poppins-Regular.ttf", 600: "Poppins-SemiBold.ttf", 800: "Poppins-ExtraBold.ttf"}


@lru_cache(maxsize=None)
def _load(weight):
    raw = (FONT_DIR / FILES[weight]).read_bytes()
    tables = {}
    for i in range(struct.unpack(">H", raw[4:6])[0]):
        tag, _, offset, length = struct.unpack(">4sIII", raw[12 + i * 16 : 28 + i * 16])
        tables[tag.decode("latin-1")] = raw[offset : offset + length]
    long_loca = struct.unpack(">h", tables["head"][50:52])[0]
    count = struct.unpack(">H", tables["maxp"][4:6])[0] + 1
    if long_loca:
        loca = struct.unpack(f">{count}I", tables["loca"][: count * 4])
    else:
        loca = [v * 2 for v in struct.unpack(f">{count}H", tables["loca"][: count * 2])]
    glyphs = [tables["glyf"][loca[i] : loca[i + 1]] for i in range(count - 1)]
    return tables, glyphs, _cmap(tables["cmap"])


def _cmap(data):
    mapping = {}
    for i in range(struct.unpack(">H", data[2:4])[0]):
        offset = struct.unpack(">I", data[8 + i * 8 : 12 + i * 8])[0]
        if struct.unpack(">H", data[offset : offset + 2])[0] != 4:
            continue
        segs = struct.unpack(">H", data[offset + 6 : offset + 8])[0] // 2
        array = lambda at: struct.unpack(f">{segs}H", data[at : at + segs * 2])
        ends = array(offset + 14)
        starts = array(offset + 16 + segs * 2)
        deltas = array(offset + 16 + segs * 4)
        range_at = offset + 16 + segs * 6
        ranges = array(range_at)
        for s in range(segs):
            for code in range(starts[s], min(ends[s], 0xFFFE) + 1):
                if ranges[s]:
                    at = range_at + s * 2 + ranges[s] + (code - starts[s]) * 2
                    glyph = struct.unpack(">H", data[at : at + 2])[0]
                    if glyph:
                        glyph = (glyph + deltas[s]) & 0xFFFF
                else:
                    glyph = (code + deltas[s]) & 0xFFFF
                if glyph:
                    mapping[code] = glyph
    return mapping


def _components(glyph):
    if len(glyph) < 10 or struct.unpack(">h", glyph[:2])[0] >= 0:
        return
    at = 10
    while True:
        flags, index = struct.unpack(">HH", glyph[at : at + 4])
        yield index
        at += 4 + (4 if flags & 1 else 2)
        at += 2 if flags & 8 else 4 if flags & 64 else 8 if flags & 128 else 0
        if not flags & 32:
            return


def _subset(weight, chars):
    tables, glyphs, cmap = _load(weight)
    keep = {0} | {cmap[ord(c)] for c in chars if ord(c) in cmap}
    shaped = any("\u0900" <= c <= "\u097f" for c in chars)
    if shaped:  # matras, half forms and conjuncts are reached through GSUB
        latin = {g for code, g in cmap.items() if code < 0x0900 or code > 0x097F}
        keep |= set(range(len(glyphs))) - latin
    todo = list(keep)
    while todo:
        for part in _components(glyphs[todo.pop()]):
            if part not in keep:
                keep.add(part)
                todo.append(part)

    glyf, loca = bytearray(), [0]
    for index, glyph in enumerate(glyphs):
        if index in keep:
            glyf += glyph + b"\0" * (-len(glyph) % 4)
        loca.append(len(glyf))

    names = ["OS/2", "cmap", "head", "hhea", "hmtx", "maxp", "name"]
    if shaped:
        names += ["GDEF", "GPOS", "GSUB"]
    out = {n: tables[n] for n in names if n in tables}
    head = bytearray(out["head"])
    head[8:12] = b"\0\0\0\0"
    head[50:52] = struct.pack(">h", 1)
    out.update(
        head=bytes(head),
        glyf=bytes(glyf),
        loca=struct.pack(f">{len(loca)}I", *loca),
        post=b"\0\3\0\0" + tables["post"][4:32],
    )

    n = len(out)
    power = 1 << (n.bit_length() - 1)
    font = bytearray(struct.pack(">IHHHH", 0x00010000, n, power * 16, power.bit_length() - 1, n * 16 - power * 16))
    offset = 12 + n * 16
    body = bytearray()
    for tag in sorted(out):
        data = out[tag]
        padded = data + b"\0" * (-len(data) % 4)
        checksum = sum(struct.unpack(f">{len(padded) // 4}I", padded)) & 0xFFFFFFFF
        font += struct.pack(">4sIII", tag.encode(), checksum, offset + len(body), len(data))
        body += padded
    return bytes(font + body)


def face(weight, chars):
    encoded = base64.b64encode(_subset(weight, frozenset(chars))).decode()
    return f"@font-face{{font-family:P;font-weight:{weight};src:url(data:font/ttf;base64,{encoded}) format('truetype')}}"
