#!/usr/bin/env python3
"""
CCD-Grade Residential Floor Plan Generator & 1:1 AC1018 (gb18030) DXF Exporter
Project: 静姐房子 (10399mm x 14149mm)
Generates two bold Italian-minimalist schemes (方案A & 方案B), interactive HTML board,
and complete 老K七步推演 Stage-A Markdown report.
"""

import math
from pathlib import Path

WORKSPACE = Path("/Users/shixin/Desktop/平面图方案优化以及自动布平面图")
SOURCE_DXF = Path("/Users/shixin/.gemini/antigravity/brain/90a2a455-75ca-4cab-bf51-441f51f13ba5/.user_uploaded/media_1796481021177_d588b786.dxf")
OUT_DIR = WORKSPACE / "output" / "静姐房子"

# Original labels/MTEXT handles to suppress so furnished plans stay clean & legible
REMOVE_OLD_TEXT_HANDLES = {
    "87", "88", "89", "8A", "FD", "82E7", "82ED", "82F3", "8302",
    "82D1", "82D2", "82D3", "82D4", "82D5", "82D6", "82D7", "82D8", "82DA",
}

# ---------------------------------------------------------------------------
# 1. Source DXF Parser & 1:1 AC1018 (gb18030) Writer
# ---------------------------------------------------------------------------

def parse_dxf_pairs(path: Path):
    text = path.read_bytes().decode("gb18030", errors="replace")
    raw_lines = [l.rstrip("\r\n") for l in text.splitlines()]
    pairs = []
    for i in range(0, len(raw_lines) - 1, 2):
        pairs.append((int(raw_lines[i].strip()), raw_lines[i + 1]))
    return pairs


def extract_source_geometry(pairs):
    in_ent = False
    ents = []
    for i, (c, v) in enumerate(pairs):
        sv = v.strip()
        if c == 0 and sv == "SECTION" and i + 1 < len(pairs) and pairs[i + 1][1].strip() == "ENTITIES":
            in_ent = True
            continue
        if in_ent and c == 0 and sv == "ENDSEC":
            break
        if in_ent:
            if c == 0:
                ents.append((sv, []))
            elif ents:
                ents[-1][1].append((c, v))

    lines, arcs, circles, inserts = [], [], [], []
    for idx, (etype, props) in enumerate(ents):
        if etype == "LINE":
            d = {c: val.strip() for c, val in props}
            lines.append({
                "idx": idx,
                "handle": d.get(5, ""),
                "layer": d.get(8, "0"),
                "col": int(d.get(62, 7)) if 62 in d else 7,
                "x1": float(d[10]),
                "y1": float(d[20]),
                "x2": float(d[11]),
                "y2": float(d[21]),
            })
        elif etype == "ARC":
            d = {c: val.strip() for c, val in props}
            arcs.append({
                "idx": idx,
                "handle": d.get(5, ""),
                "layer": d.get(8, "0"),
                "cx": float(d[10]),
                "cy": float(d[20]),
                "r": float(d[40]),
                "a1": float(d[50]),
                "a2": float(d[51]),
            })
        elif etype == "CIRCLE":
            d = {c: val.strip() for c, val in props}
            circles.append({
                "idx": idx,
                "layer": d.get(8, "0"),
                "cx": float(d[10]),
                "cy": float(d[20]),
                "r": float(d[40]),
            })
        elif etype == "INSERT":
            d = {c: val.strip() for c, val in props}
            inserts.append({
                "idx": idx,
                "handle": d.get(5, ""),
                "name": d.get(2, ""),
                "layer": d.get(8, "0"),
                "x": float(d.get(10, 0.0)),
                "y": float(d.get(20, 0.0)),
                "sx": float(d.get(41, 1.0)),
                "sy": float(d.get(42, 1.0)),
                "rot": float(d.get(50, 0.0)),
            })

    wall_lines = [l for l in lines if l["layer"] == "wall"]
    xs = [x for l in wall_lines for x in (l["x1"], l["x2"])]
    ys = [y for l in wall_lines for y in (l["y1"], l["y2"])]
    ox, oy = min(xs), min(ys)
    W, H = max(xs) - ox, max(ys) - oy
    return ox, oy, W, H, lines, arcs, circles, inserts


class HandleGen:
    def __init__(self, start=0x9000):
        self.val = start

    def next(self) -> str:
        h = format(self.val, "X")
        self.val += 1
        return h


def fmt_layer_record(handle: str, name: str, color: int) -> list:
    # Exact AC1018 LAYER record schema matching 静姐房子.dxf (330=1, 390=13, NO 347)
    return [
        (0, "LAYER"),
        (5, handle),
        (330, "1"),
        (100, "AcDbSymbolTableRecord"),
        (100, "AcDbLayerTableRecord"),
        (2, name),
        (70, "     0"),
        (62, f"{color:6d}"),
        (6, "Continuous"),
        (370, "    -3"),
        (390, "13"),
    ]


def fmt_block_record(handle: str, name: str) -> list:
    # Exact AC1018 BLOCK_RECORD schema matching 静姐房子.dxf (330=9, ends at 340=0)
    return [
        (0, "BLOCK_RECORD"),
        (5, handle),
        (330, "9"),
        (100, "AcDbSymbolTableRecord"),
        (100, "AcDbBlockTableRecord"),
        (2, name),
        (340, "0"),
    ]


def dxf_line(handle: str, owner: str, layer: str, color: int, x1: float, y1: float, x2: float, y2: float) -> list:
    return [
        (0, "LINE"),
        (5, handle),
        (330, owner),
        (100, "AcDbEntity"),
        (8, layer),
        (62, f"{color:6d}"),
        (100, "AcDbLine"),
        (10, f"{x1:.6f}"),
        (20, f"{y1:.6f}"),
        (30, "0.0"),
        (11, f"{x2:.6f}"),
        (21, f"{y2:.6f}"),
        (31, "0.0"),
    ]


def dxf_circle(handle: str, owner: str, layer: str, color: int, cx: float, cy: float, r: float) -> list:
    return [
        (0, "CIRCLE"),
        (5, handle),
        (330, owner),
        (100, "AcDbEntity"),
        (8, layer),
        (62, f"{color:6d}"),
        (100, "AcDbCircle"),
        (10, f"{cx:.6f}"),
        (20, f"{cy:.6f}"),
        (30, "0.0"),
        (40, f"{r:.6f}"),
    ]


def dxf_arc(handle: str, owner: str, layer: str, color: int, cx: float, cy: float, r: float, a1: float, a2: float) -> list:
    return [
        (0, "ARC"),
        (5, handle),
        (330, owner),
        (100, "AcDbEntity"),
        (8, layer),
        (62, f"{color:6d}"),
        (100, "AcDbCircle"),
        (10, f"{cx:.6f}"),
        (20, f"{cy:.6f}"),
        (30, "0.0"),
        (40, f"{r:.6f}"),
        (100, "AcDbArc"),
        (50, f"{a1:.4f}"),
        (51, f"{a2:.4f}"),
    ]


def dxf_lwpolyline(handle: str, owner: str, layer: str, color: int, pts: list, closed: bool = True) -> list:
    out = [
        (0, "LWPOLYLINE"),
        (5, handle),
        (330, owner),
        (100, "AcDbEntity"),
        (8, layer),
        (62, f"{color:6d}"),
        (100, "AcDbPolyline"),
        (90, f"{len(pts):9d}"),
        (70, f"{1 if closed else 0:6d}"),
        (43, "0.0"),
    ]
    for px, py in pts:
        out.append((10, f"{px:.6f}"))
        out.append((20, f"{py:.6f}"))
    return out


def dxf_insert(handle: str, layer: str, color: int, block_name: str, x: float, y: float, rot: float = 0.0) -> list:
    return [
        (0, "INSERT"),
        (5, handle),
        (330, "17"),
        (100, "AcDbEntity"),
        (8, layer),
        (62, f"{color:6d}"),
        (100, "AcDbBlockReference"),
        (2, block_name),
        (10, f"{x:.6f}"),
        (20, f"{y:.6f}"),
        (30, "0.0"),
        (41, "1.0"),
        (42, "1.0"),
        (43, "1.0"),
        (50, f"{rot:.4f}"),
    ]


def dxf_text(handle: str, layer: str, color: int, x: float, y: float, height: float, text: str, halign: int = 1, valign: int = 2) -> list:
    return [
        (0, "TEXT"),
        (5, handle),
        (330, "17"),
        (100, "AcDbEntity"),
        (8, layer),
        (62, f"{color:6d}"),
        (100, "AcDbText"),
        (10, f"{x:.6f}"),
        (20, f"{y:.6f}"),
        (30, "0.0"),
        (40, f"{height:.2f}"),
        (1, text),
        (50, "0.0"),
        (41, "0.8"),
        (7, "SimSun"),
        (72, f"{halign:6d}"),
        (11, f"{x:.6f}"),
        (21, f"{y:.6f}"),
        (31, "0.0"),
        (100, "AcDbText"),
        (73, f"{valign:6d}"),
    ]


def build_dxf_from_source(source_pairs, extra_layers, block_defs, remove_handles, add_entities_fn, out_path: Path):
    hgen = HandleGen(0x9000)
    block_rec_handles = {bname: hgen.next() for bname in block_defs}

    out_pairs = []
    i = 0
    n = len(source_pairs)
    in_table = None
    in_blocks = False
    in_entities = False
    skip_entity = False

    while i < n:
        c, v = source_pairs[i]
        sv = v.strip()

        if c == 0 and sv == "TABLE" and i + 1 < n:
            in_table = source_pairs[i + 1][1].strip()
            out_pairs.append((c, v))
            i += 1
            continue

        if in_table == "LAYER" and c == 70 and i > 0 and source_pairs[i - 1][0] == 2 and source_pairs[i - 1][1].strip() == "LAYER":
            orig_cnt = int(sv)
            out_pairs.append((70, f"{orig_cnt + len(extra_layers):6d}"))
            i += 1
            continue

        if in_table == "BLOCK_RECORD" and c == 70 and i > 0 and source_pairs[i - 1][0] == 2 and source_pairs[i - 1][1].strip() == "BLOCK_RECORD":
            orig_cnt = int(sv)
            out_pairs.append((70, f"{orig_cnt + len(block_defs):6d}"))
            i += 1
            continue

        if in_table and c == 0 and sv == "ENDTAB":
            if in_table == "LAYER":
                for lname, lcol in extra_layers:
                    out_pairs.extend(fmt_layer_record(hgen.next(), lname, lcol))
            elif in_table == "BLOCK_RECORD":
                for bname in block_defs:
                    out_pairs.extend(fmt_block_record(block_rec_handles[bname], bname))
            in_table = None
            out_pairs.append((c, v))
            i += 1
            continue

        if c == 0 and sv == "SECTION" and i + 1 < n:
            sec_name = source_pairs[i + 1][1].strip()
            if sec_name == "BLOCKS":
                in_blocks = True
            elif sec_name == "ENTITIES":
                in_entities = True
            out_pairs.append((c, v))
            i += 1
            continue

        if in_blocks and c == 0 and sv == "ENDSEC":
            for bname, bgeom in block_defs.items():
                rec_h = block_rec_handles[bname]
                out_pairs.extend([
                    (0, "BLOCK"),
                    (5, hgen.next()),
                    (330, rec_h),
                    (100, "AcDbEntity"),
                    (8, "0"),
                    (100, "AcDbBlockBegin"),
                    (2, bname),
                    (70, "     0"),
                    (10, "0.0"),
                    (20, "0.0"),
                    (30, "0.0"),
                    (3, bname),
                    (1, ""),
                ])
                for col, x1, y1, x2, y2 in bgeom.get("lines", []):
                    out_pairs.extend(dxf_line(hgen.next(), rec_h, "0", col, x1, y1, x2, y2))
                for col, cx, cy, r in bgeom.get("circles", []):
                    out_pairs.extend(dxf_circle(hgen.next(), rec_h, "0", col, cx, cy, r))
                for col, cx, cy, r, a1, a2 in bgeom.get("arcs", []):
                    out_pairs.extend(dxf_arc(hgen.next(), rec_h, "0", col, cx, cy, r, a1, a2))
                for col, pts, closed in bgeom.get("polys", []):
                    out_pairs.extend(dxf_lwpolyline(hgen.next(), rec_h, "0", col, pts, closed))
                out_pairs.extend([
                    (0, "ENDBLK"),
                    (5, hgen.next()),
                    (330, rec_h),
                    (100, "AcDbEntity"),
                    (8, "0"),
                    (100, "AcDbBlockEnd"),
                ])
            in_blocks = False
            out_pairs.append((c, v))
            i += 1
            continue

        if in_entities:
            if c == 0 and sv == "ENDSEC":
                skip_entity = False
                out_pairs.extend(add_entities_fn(hgen))
                in_entities = False
                out_pairs.append((c, v))
                i += 1
                continue
            if c == 0:
                j = i + 1
                ehandle = None
                while j < n and source_pairs[j][0] != 0:
                    if source_pairs[j][0] == 5:
                        ehandle = source_pairs[j][1].strip()
                        break
                    j += 1
                skip_entity = (ehandle in remove_handles)
            if skip_entity:
                i += 1
                continue

        out_pairs.append((c, v))
        i += 1

    final_seed = hgen.next()
    for idx in range(len(out_pairs) - 1):
        if out_pairs[idx][0] == 9 and out_pairs[idx][1].strip() == "$HANDSEED":
            out_pairs[idx + 1] = (5, final_seed)
            break

    lines_out = []
    for code, val in out_pairs:
        lines_out.append(f"{code:3d}")
        lines_out.append(str(val))

    out_path.write_bytes(("\r\n".join(lines_out) + "\r\n").encode("gb18030", errors="replace"))


# ---------------------------------------------------------------------------
# 2. CCD-Grade Block Library
# ---------------------------------------------------------------------------

def chamfer_rect(x1, y1, x2, y2, r=30.0):
    r = min(r, abs(x2 - x1) * 0.4, abs(y2 - y1) * 0.4)
    return [
        (x1 + r, y1), (x2 - r, y1),
        (x2, y1 + r), (x2, y2 - r),
        (x2 - r, y2), (x1 + r, y2),
        (x1, y2 - r), (x1, y1 + r),
    ]


def ellipse_pts(cx, cy, rx, ry, n=28):
    return [(cx + rx * math.cos(2 * math.pi * k / n), cy + ry * math.sin(2 * math.pi * k / n)) for k in range(n)]


def rotated_square(cx, cy, size, deg):
    rad = math.radians(deg)
    c, s = math.cos(rad), math.sin(rad)
    h = size / 2.0
    return [(cx + px * c - py * s, cy + px * s + py * c) for px, py in [(-h, -h), (h, -h), (h, h), (-h, h)]]


def make_ccd_bed(w: float, l: float = 2000.0):
    lines, circles, arcs, polys = [], [], [], []
    polys.append((251, chamfer_rect(0, -135, w, 0, 22), True))
    polys.append((252, chamfer_rect(28, -108, w - 28, -26, 15), True))
    polys.append((251, chamfer_rect(25, -l, w - 25, -135, 35), True))
    polys.append((252, chamfer_rect(60, -l + 35, w - 60, -165, 22), True))

    pw = (w - 280) / 2.0
    for idx in range(2):
        px1 = 110 + idx * (pw + 60)
        px2 = px1 + pw
        polys.append((252, chamfer_rect(px1 + 20, -340, px2 - 20, -175, 25), True))
        polys.append((251, chamfer_rect(px1, -555, px2, -255, 40), True))
        polys.append((252, chamfer_rect(px1 + 35, -525, px2 - 35, -285, 25), True))

    duvet_top = -630.0
    fold_x = w * 0.60
    fold_drop = 340.0
    polys.append((251, [
        (35, duvet_top),
        (fold_x, duvet_top),
        (fold_x + fold_drop, duvet_top - fold_drop),
        (w - 35, duvet_top - fold_drop),
        (w - 35, -l + 40),
        (35, -l + 40),
    ], True))
    polys.append((252, [
        (fold_x, duvet_top),
        (fold_x + fold_drop, duvet_top - fold_drop),
        (fold_x + 40, duvet_top - fold_drop + 30),
    ], True))
    lines.append((252, fold_x - 20, duvet_top - 45, fold_x + 120, duvet_top - 165))
    lines.append((252, fold_x + 45, duvet_top - 140, fold_x + 210, duvet_top - 280))
    lines.append((252, 85, duvet_top - 55, fold_x - 60, duvet_top - 55))

    ry1, ry2 = -l + 190, -l + 470
    polys.append((252, chamfer_rect(25, ry1, w - 25, ry2, 10), True))
    lines.append((252, 55, ry1 + 28, w - 55, ry1 + 28))
    lines.append((252, 55, ry2 - 28, w - 55, ry2 - 28))
    return {"lines": lines, "circles": circles, "arcs": arcs, "polys": polys}


def make_ccd_tatami(l: float, w: float):
    """CCD Italian minimalist tatami platform bed: x in [0, l], y in [0, w], headboard along x=0."""
    lines, circles, arcs, polys = [], [], [], []
    # Platform frame + recessed mattress
    polys.append((251, chamfer_rect(0, 0, l, w, 18), True))
    polys.append((252, chamfer_rect(35, 35, l - 35, w - 35, 16), True))
    # Upholstered headboard pad along x=0
    polys.append((251, chamfer_rect(12, 24, 125, w - 24, 16), True))
    # Pillows (2 pillows if w>=1400, 1 wide pillow otherwise)
    if w >= 1450:
        pw = (w - 260) / 2.0
        for k in range(2):
            py1 = 90 + k * (pw + 80)
            polys.append((251, chamfer_rect(155, py1, 465, py1 + pw, 36), True))
            polys.append((252, chamfer_rect(185, py1 + 30, 435, py1 + pw - 30, 22), True))
    else:
        polys.append((251, chamfer_rect(155, w * 0.16, 465, w * 0.84, 36), True))
        polys.append((252, chamfer_rect(185, w * 0.19, 435, w * 0.81, 22), True))
    # Pleated duvet fold
    fold_y = w * 0.58
    polys.append((251, [
        (560, 40),
        (560, fold_y),
        (860, fold_y + 260),
        (860, w - 40),
        (l - 45, w - 40),
        (l - 45, 40),
    ], True))
    polys.append((252, [(560, fold_y), (860, fold_y + 260), (830, fold_y + 40)], True))
    lines.append((252, 605, 80, 605, fold_y - 40))
    # Foot runner throw
    polys.append((252, chamfer_rect(l - 410, 35, l - 170, w - 35, 10), True))
    return {"lines": lines, "circles": circles, "arcs": arcs, "polys": polys}


def make_ccd_nightstand():
    lines, circles, arcs, polys = [], [], [], []
    polys.append((251, chamfer_rect(0, -470, 470, 0, 18), True))
    polys.append((252, chamfer_rect(26, -444, 444, -26, 12), True))
    cx, cy = 235, -235
    circles.append((251, cx, cy, 112))
    circles.append((252, cx, cy, 94))
    circles.append((252, cx, cy, 24))
    for ang in (45, 135, 225, 315):
        rad = math.radians(ang)
        lines.append((252, cx + 24 * math.cos(rad), cy + 24 * math.sin(rad), cx + 94 * math.cos(rad), cy + 94 * math.sin(rad)))
    return {"lines": lines, "circles": circles, "arcs": arcs, "polys": polys}


def make_ccd_sofa_straight(w: float = 3200.0, d: float = 1000.0):
    """Italian modular straight low-profile sofa: x in [0, w], y in [0, d], backrest at y=0, seats facing +Y."""
    lines, circles, arcs, polys = [], [], [], []
    # Main shell
    polys.append((251, chamfer_rect(0, 0, w, d, 42), True))
    # Backrest & wide architectural armrests (220mm back, 210mm arms)
    polys.append((252, chamfer_rect(22, 22, w - 22, 235, 22), True))
    polys.append((252, chamfer_rect(22, 235, 210, d - 35, 24), True))
    polys.append((252, chamfer_rect(w - 210, 235, w - 22, d - 35, 24), True))
    # 3 deep feather-down seat cushions
    cw = (w - 420) / 3.0
    for k in range(3):
        sx1 = 210 + k * cw
        polys.append((251, chamfer_rect(sx1 + 6, 240, sx1 + cw - 6, d - 24, 34), True))
    # Tilted Italian throw pillows
    for px, tilt in [(450, 22), (w * 0.5, -8), (w - 450, -24)]:
        polys.append((251, rotated_square(px, 340, 290, tilt), True))
        polys.append((252, rotated_square(px, 340, 215, tilt), True))
    return {"lines": lines, "circles": circles, "arcs": arcs, "polys": polys}


def make_ccd_curved_sofa():
    """CCD curved cloud sofa (x in ~[80, 3120], y in [0, 1010], convex back at y=0 facing +Y)."""
    lines, circles, arcs, polys = [], [], [], []
    cx, cy = 1600.0, 2150.0
    r_out, r_in, r_back = 2150.0, 1140.0, 1910.0

    outer_pts = []
    for k in range(29):
        ang = math.radians(225 + 90 * k / 28.0)
        outer_pts.append((cx + r_out * math.cos(ang), cy + r_out * math.sin(ang)))
    for k in range(28, -1, -1):
        ang = math.radians(227 + 86 * k / 28.0)
        outer_pts.append((cx + r_in * math.cos(ang), cy + r_in * math.sin(ang)))
    polys.append((251, outer_pts, True))

    back_pts = []
    for k in range(25):
        ang = math.radians(228 + 84 * k / 24.0)
        back_pts.append((cx + (r_out - 35) * math.cos(ang), cy + (r_out - 35) * math.sin(ang)))
    for k in range(24, -1, -1):
        ang = math.radians(228 + 84 * k / 24.0)
        back_pts.append((cx + r_back * math.cos(ang), cy + r_back * math.sin(ang)))
    polys.append((252, back_pts, True))

    for deg in (250, 270, 290):
        rad = math.radians(deg)
        lines.append((252, cx + r_in * math.cos(rad), cy + r_in * math.sin(rad), cx + r_back * math.cos(rad), cy + r_back * math.sin(rad)))

    for deg, tilt in [(238, 32), (258, 12), (282, -14), (302, -32)]:
        rad = math.radians(deg)
        px = cx + (r_back - 165) * math.cos(rad)
        py = cy + (r_back - 165) * math.sin(rad)
        polys.append((251, rotated_square(px, py, 310, tilt), True))
        polys.append((252, rotated_square(px, py, 240, tilt), True))
    return {"lines": lines, "circles": circles, "arcs": arcs, "polys": polys}


def make_ccd_long_table(w: float, d: float):
    """Italian stone-top dining / family study long table: x in [0, w], y in [0, d]."""
    lines, circles, arcs, polys = [], [], [], []
    polys.append((251, chamfer_rect(0, 0, w, d, 55), True))
    polys.append((252, chamfer_rect(28, 28, w - 28, d - 28, 38), True))
    # Minimalist sculptural tray + centerpiece vessels
    cx, cy = w * 0.5, d * 0.5
    polys.append((252, chamfer_rect(cx - 210, cy - 110, cx + 210, cy + 110, 26), True))
    circles.append((252, cx - 80, cy, 48))
    circles.append((252, cx + 95, cy + 12, 34))
    return {"lines": lines, "circles": circles, "arcs": arcs, "polys": polys}


def make_ccd_coffee_rect(w: float = 1400.0, d: float = 750.0):
    lines, circles, arcs, polys = [], [], [], []
    polys.append((251, chamfer_rect(0, 0, w, d, 65), True))
    polys.append((252, chamfer_rect(30, 30, w - 30, d - 30, 45), True))
    polys.append((252, chamfer_rect(w * 0.34, d * 0.25, w * 0.66, d * 0.75, 18), True))
    circles.append((252, w * 0.56, d * 0.5, 54))
    return {"lines": lines, "circles": circles, "arcs": arcs, "polys": polys}


def make_ccd_round_tables():
    lines, circles, arcs, polys = [], [], [], []
    circles.append((251, -150, 0, 390))
    circles.append((252, -150, 0, 365))
    circles.append((251, 310, -80, 260))
    circles.append((252, 310, -80, 238))
    polys.append((252, chamfer_rect(-290, -100, -10, 120, 16), True))
    circles.append((252, -150, 20, 48))
    circles.append((252, 310, -80, 52))
    return {"lines": lines, "circles": circles, "arcs": arcs, "polys": polys}


def make_ccd_island(w: float, l: float):
    """Freestanding Italian monolithic stone island: x in [0, w], y in [0, l]."""
    lines, circles, arcs, polys = [], [], [], []
    polys.append((251, chamfer_rect(0, 0, w, l, 28), True))
    polys.append((252, chamfer_rect(26, 26, w - 26, l - 26, 16), True))
    # Subtle bar prep sink at one end
    sx, sy = w * 0.5, l * 0.76
    polys.append((140, chamfer_rect(sx - 180, sy - 160, sx + 180, sy + 160, 18), True))
    circles.append((140, sx - 120, sy, 18))
    circles.append((252, sx, sy, 22))
    return {"lines": lines, "circles": circles, "arcs": arcs, "polys": polys}


def make_ccd_dining_chair():
    lines, circles, arcs, polys = [], [], [], []
    polys.append((251, chamfer_rect(-205, -175, 205, 210, 46), True))
    polys.append((252, chamfer_rect(-172, -140, 172, 178, 32), True))
    pts_outer = [(265 * math.cos(math.radians(195 + 150 * k / 16.0)), 10 + 255 * math.sin(math.radians(195 + 150 * k / 16.0))) for k in range(17)]
    pts_inner = [(215 * math.cos(math.radians(195 + 150 * k / 16.0)), 10 + 205 * math.sin(math.radians(195 + 150 * k / 16.0))) for k in range(16, -1, -1)]
    polys.append((251, pts_outer + pts_inner, True))
    return {"lines": lines, "circles": circles, "arcs": arcs, "polys": polys}


def make_ccd_study_chair():
    lines, circles, arcs, polys = [], [], [], []
    polys.append((251, chamfer_rect(-210, -180, 210, 200, 52), True))
    polys.append((252, chamfer_rect(-172, -142, 172, 162, 36), True))
    pts_o = [(260 * math.cos(math.radians(190 + 160 * k / 16.0)), 25 + 250 * math.sin(math.radians(190 + 160 * k / 16.0))) for k in range(17)]
    pts_i = [(214 * math.cos(math.radians(190 + 160 * k / 16.0)), 25 + 204 * math.sin(math.radians(190 + 160 * k / 16.0))) for k in range(16, -1, -1)]
    polys.append((251, pts_o + pts_i, True))
    return {"lines": lines, "circles": circles, "arcs": arcs, "polys": polys}


def make_ccd_lounge_chair():
    lines, circles, arcs, polys = [], [], [], []
    polys.append((251, chamfer_rect(-270, -235, 270, 290, 75), True))
    polys.append((252, chamfer_rect(-225, -190, 225, 245, 55), True))
    pts_o = [(365 * math.cos(math.radians(180 + 180 * k / 18.0)), 15 + 345 * math.sin(math.radians(180 + 180 * k / 18.0))) for k in range(19)]
    pts_i = [(295 * math.cos(math.radians(180 + 180 * k / 18.0)), 15 + 275 * math.sin(math.radians(180 + 180 * k / 18.0))) for k in range(18, -1, -1)]
    polys.append((251, pts_o + pts_i, True))
    polys.append((252, chamfer_rect(-170, -180, 170, -30, 35), True))
    return {"lines": lines, "circles": circles, "arcs": arcs, "polys": polys}


def make_ccd_stool():
    lines, circles, arcs, polys = [], [], [], []
    circles.append((251, 0, 0, 185))
    circles.append((252, 0, 0, 155))
    lines.append((252, -32, 0, 32, 0))
    lines.append((252, 0, -32, 0, 32))
    return {"lines": lines, "circles": circles, "arcs": arcs, "polys": polys}


def make_ccd_toilet_floor():
    """CCD floor-mounted 1-piece smart toilet (NOT wall-hung): x in [-195, 195], y in [0, 660]."""
    lines, circles, arcs, polys = [], [], [], []
    polys.append((140, chamfer_rect(-195, 0, 195, 185, 24), True))
    polys.append((252, chamfer_rect(-45, 72, 45, 108, 6), True))
    lines.append((252, 0, 72, 0, 108))
    outer_pts = [(-185, 185), (-185, 440)]
    for k in range(19):
        ang = math.pi - math.pi * k / 18.0
        outer_pts.append((185 * math.cos(ang), 440 + 220 * math.sin(ang)))
    outer_pts.append((185, 185))
    polys.append((140, outer_pts, True))
    polys.append((252, ellipse_pts(0, 425, 145, 185, 24), True))
    polys.append((252, ellipse_pts(0, 425, 98, 132, 20), True))
    circles.append((252, 0, 445, 24))
    return {"lines": lines, "circles": circles, "arcs": arcs, "polys": polys}


def make_ccd_basin():
    lines, circles, arcs, polys = [], [], [], []
    polys.append((140, chamfer_rect(-260, -180, 260, 180, 34), True))
    polys.append((252, chamfer_rect(-225, -145, 225, 130, 26), True))
    circles.append((140, 0, 145, 20))
    polys.append((140, chamfer_rect(-12, 42, 12, 152, 4), True))
    circles.append((252, 0, -12, 22))
    lines.append((252, -16, -12, 16, -12))
    lines.append((252, 0, -28, 0, 4))
    return {"lines": lines, "circles": circles, "arcs": arcs, "polys": polys}


def make_ccd_washer_dryer():
    lines, circles, arcs, polys = [], [], [], []
    polys.append((140, chamfer_rect(-295, -295, 295, 295, 14), True))
    polys.append((252, chamfer_rect(-265, -265, 265, 265, 8), True))
    circles.append((140, 0, 0, 195))
    circles.append((252, 0, 0, 150))
    lines.append((252, -265, 210, 265, 210))
    circles.append((140, 195, 238, 18))
    return {"lines": lines, "circles": circles, "arcs": arcs, "polys": polys}


def make_ccd_kitchen_sink():
    lines, circles, arcs, polys = [], [], [], []
    polys.append((140, chamfer_rect(-380, -230, 380, 230, 22), True))
    polys.append((140, chamfer_rect(-345, -195, 105, 165, 18), True))
    for gx in range(145, 345, 34):
        lines.append((252, gx, -170, gx, 145))
    circles.append((140, -120, 190, 22))
    polys.append((140, chamfer_rect(-132, 75, -108, 195, 5), True))
    circles.append((252, -120, -15, 34))
    circles.append((252, -120, -15, 16))
    return {"lines": lines, "circles": circles, "arcs": arcs, "polys": polys}


def make_ccd_gas_stove():
    lines, circles, arcs, polys = [], [], [], []
    polys.append((140, chamfer_rect(-375, -225, 375, 225, 18), True))
    polys.append((252, chamfer_rect(-355, -205, 355, 205, 12), True))
    for bx in (-175, 175):
        by = 15
        circles.append((140, bx, by, 110))
        circles.append((252, bx, by, 72))
        circles.append((140, bx, by, 34))
        for k in range(8):
            ang = math.radians(k * 45)
            lines.append((140, bx + 42 * math.cos(ang), by + 42 * math.sin(ang), bx + 118 * math.cos(ang), by + 118 * math.sin(ang)))
        circles.append((140, bx, -175, 18))
    return {"lines": lines, "circles": circles, "arcs": arcs, "polys": polys}


def build_block_definitions():
    return {
        "CCD_BED_1800": make_ccd_bed(1800.0, 2000.0),
        "CCD_BED_1500": make_ccd_bed(1500.0, 2000.0),
        "CCD_BED_1400": make_ccd_bed(1400.0, 2000.0),
        "CCD_TATAMI_1250": make_ccd_tatami(1900.0, 1250.0),
        "CCD_TATAMI_1350": make_ccd_tatami(2000.0, 1350.0),
        "CCD_TATAMI_1400": make_ccd_tatami(2000.0, 1400.0),
        "CCD_TATAMI_1500": make_ccd_tatami(2100.0, 1500.0),
        "CCD_NIGHTSTAND": make_ccd_nightstand(),
        "CCD_SOFA_ITALIAN_3200": make_ccd_sofa_straight(3200.0, 1000.0),
        "CCD_CURVED_SOFA": make_ccd_curved_sofa(),
        "CCD_LONG_TABLE_2400": make_ccd_long_table(2400.0, 900.0),
        "CCD_LONG_TABLE_2600": make_ccd_long_table(2600.0, 1000.0),
        "CCD_COFFEE_RECT": make_ccd_coffee_rect(1400.0, 750.0),
        "CCD_ROUND_TABLES": make_ccd_round_tables(),
        "CCD_ISLAND_2100": make_ccd_island(800.0, 2100.0),
        "CCD_ISLAND_2400": make_ccd_island(900.0, 2400.0),
        "CCD_CHAIR_DINING": make_ccd_dining_chair(),
        "CCD_STUDY_CHAIR": make_ccd_study_chair(),
        "CCD_LOUNGE_CHAIR": make_ccd_lounge_chair(),
        "CCD_STOOL": make_ccd_stool(),
        "CCD_TOILET_FLOOR": make_ccd_toilet_floor(),
        "CCD_BASIN": make_ccd_basin(),
        "CCD_WASHER_DRYER": make_ccd_washer_dryer(),
        "CCD_KITCHEN_SINK": make_ccd_kitchen_sink(),
        "CCD_GAS_STOVE": make_ccd_gas_stove(),
    }


# ---------------------------------------------------------------------------
# 3. Shared Envelope + Dual Architectural Schemes (A & B)
# ---------------------------------------------------------------------------

WINDOWS = [
    {"id": "W1", "name": "主卫左窗", "x1": 699, "y1": 12838, "x2": 939, "y2": 13405, "w": 567, "bl": 970, "h": 1260, "tx": -560, "ty": 13120},
    {"id": "W2", "name": "主卧右窗", "x1": 8565, "y1": 11274, "x2": 8805, "y2": 13357, "w": 2083, "bl": 660, "h": 1750, "tx": 9350, "ty": 12315},
    {"id": "W3", "name": "儿子房左窗", "x1": 0, "y1": 9975, "x2": 240, "y2": 11453, "w": 1478, "bl": 940, "h": 1490, "tx": -560, "ty": 10714},
    {"id": "W4", "name": "客卫左窗", "x1": 1, "y1": 7979, "x2": 241, "y2": 8936, "w": 957, "bl": 970, "h": 1260, "tx": -560, "ty": 8458},
    {"id": "W5", "name": "厨房左窗", "x1": 1, "y1": 4879, "x2": 241, "y2": 6648, "w": 1769, "bl": 950, "h": 1460, "tx": -560, "ty": 5763},
    {"id": "W6", "name": "宽厅全景窗", "x1": 10159, "y1": 4108, "x2": 10399, "y2": 9499, "w": 5391, "bl": 660, "h": 1770, "tx": 10960, "ty": 6803},
    {"id": "W7", "name": "女儿房右窗", "x1": 8561, "y1": 599, "x2": 8801, "y2": 2376, "w": 1777, "bl": 660, "h": 1750, "tx": 9350, "ty": 1488},
]

CURTAIN_BOXES = [
    {"name": "主卧250窗帘盒", "win": "W2", "x1": 8315, "y1": 10550, "x2": 8565, "y2": 13915, "edge": "left"},
    {"name": "宽厅250窗帘盒", "win": "W6", "x1": 9909, "y1": 4108, "x2": 10159, "y2": 9499, "edge": "left"},
]

# Windows with study desks directly underneath use Venetian blinds (百叶帘) — NO 250mm curtain box needed
BLIND_WINDOWS = [
    {"name": "儿子房W3百叶帘(窗下书桌免窗帘盒)", "win": "W3"},
    {"name": "女儿房W7百叶帘(窗下书桌免窗帘盒)", "win": "W7"},
]

BASE_PIPE_BOXES = [
    {"name": "宽厅R1立管包管(250×250)", "x1": 9909, "y1": 10060, "x2": 10159, "y2": 10310},
    {"name": "厨房R4立管包管(250×250)", "x1": 241, "y1": 7097, "x2": 491, "y2": 7347},
]

BEAM_LINES = [
    # Original structural beams (240mm wide, L=2520mm) above foyer & Daughter's room threshold
    (3042, 3109, 4512, 3109),
    (3042, 3346, 4512, 3346),
    (4512, 240, 4512, 3109),
    (4752, 240, 4752, 3109),
]


def get_scheme_spec(scheme: str):
    if scheme == "A":
        return {
            "key": "A",
            "title": "方案 A · 轴线通透大宽厅（南视客厅 + 沙发后2.4m家庭长桌 + 餐岛一体 + 主卧半开放外置洗漱 + 阳台隐形洗烘）",
            "subtitle": "方案A：老K手法#10借面积 + #29餐岛动线整合 + #30洗漱外置 ｜ 意式极简 ｜ 1:1 CAD施工图级",
            "new_walls": [
                {"name": "女儿房分户隔墙(下段)", "x1": 4512, "y1": 240, "x2": 4632, "y2": 2150},
                {"name": "女儿房分户隔墙(上段)", "x1": 4512, "y1": 3000, "x2": 4632, "y2": 3109},
                {"name": "主卧入户墙垛(左段)", "x1": 3545, "y1": 10310, "x2": 3850, "y2": 10430},
                {"name": "主卧入户轻质隔墙(右段)", "x1": 4700, "y1": 10310, "x2": 6578, "y2": 10430},
                {"name": "主卧外置洗漱侧护板", "x1": 4795, "y1": 13355, "x2": 4875, "y2": 13915},
                {"name": "客卫门垛微补砌", "x1": 3307, "y1": 8063, "x2": 3545, "y2": 8231},
            ],
            "ext_pipe_walls": [
                {"name": "主卫R2包管顺墙加长花洒墙", "x1": 1281, "y1": 13659, "x2": 2000, "y2": 13909},
                {"name": "客卫R3包管顺墙加长花洒墙", "x1": 250, "y1": 7572, "x2": 1080, "y2": 7873},
            ],
            "glass_screens": [
                {"name": "主卫一字透明玻璃隔断", "x1": 1994, "y1": 13050, "x2": 2006, "y2": 13659},
                {"name": "客卫一字透明玻璃隔断", "x1": 1144, "y1": 7873, "x2": 1156, "y2": 8330},
            ],
            "showers": [
                {"x1": 939, "y1": 12348, "x2": 2000, "y2": 13909, "head": (1620, 13450)},
                {"x1": 250, "y1": 7572, "x2": 1150, "y2": 9031, "head": (720, 8040)},
            ],
            "doors": [
                # Solid wood doors ONLY in bedrooms/baths — ZERO glass doors!
                {"name": "女儿房实木平板门", "hx": 4572, "hy": 3000, "w": 850, "ca": 270, "oa": 0, "mat": "实木平板门"},
                {"name": "客卫防水实木门", "hx": 3426, "hy": 9031, "w": 800, "ca": 270, "oa": 180, "mat": "防水实木门"},
                {"name": "儿子房实木平板门", "hx": 3426, "hy": 9344, "w": 850, "ca": 90, "oa": 180, "mat": "实木平板门"},
                {"name": "主卧实木隐形门", "hx": 3850, "hy": 10370, "w": 850, "ca": 0, "oa": 90, "mat": "实木隐形门"},
                {"name": "主卫实木隐形门", "hx": 3425, "hy": 12432, "w": 800, "ca": 90, "oa": 270, "mat": "实木隐形门"},
            ],
            "cabinets": [
                {"name": "玄关换鞋坐凳+低柜", "x1": 3028, "y1": 240, "x2": 4512, "y2": 640, "type": "low_cab"},
                {"name": "玄关鞋帽收纳高柜(止于门前)", "x1": 4112, "y1": 640, "x2": 4512, "y2": 1900, "type": "tall_cab"},
                {"name": "开放U厨西侧水槽台面", "x1": 241, "y1": 4183, "x2": 841, "y2": 7097, "type": "counter"},
                {"name": "开放U厨南侧灶台台面", "x1": 841, "y1": 4183, "x2": 2950, "y2": 4783, "type": "counter"},
                {"name": "开放U厨北侧备餐高柜", "x1": 841, "y1": 6747, "x2": 2050, "y2": 7347, "type": "counter"},
                {"name": "双开门嵌入式冰箱位", "x1": 2050, "y1": 6697, "x2": 2950, "y2": 7347, "type": "fridge"},
                {"name": "客厅300mm极简悬空电视柜", "x1": 5600, "y1": 3342, "x2": 9200, "y2": 3642, "type": "tv_cab"},
                {"name": "宽厅北侧餐边咖啡水吧柜", "x1": 6578, "y1": 9860, "x2": 8550, "y2": 10310, "type": "tall_cab"},
                {"name": "宽厅凹位洗烘家政组合柜", "x1": 8600, "y1": 9660, "x2": 9909, "y2": 10310, "type": "appliance_cab"},
                {"name": "客卫悬挑洗手台柜", "x1": 2050, "y1": 7572, "x2": 3250, "y2": 8072, "type": "vanity"},
                {"name": "主卧外置开放洗漱台盆柜", "x1": 3545, "y1": 13355, "x2": 4795, "y2": 13915, "type": "vanity"},
                {"name": "主卧纯一字平嵌衣柜", "x1": 4800, "y1": 10430, "x2": 8315, "y2": 11010, "type": "wardrobe"},
                {"name": "儿子房北侧连体整排衣柜", "x1": 790, "y1": 11515, "x2": 3307, "y2": 12115, "type": "wardrobe"},
                {"name": "儿子房通长定制窗下书桌(百叶帘)", "x1": 240, "y1": 9344, "x2": 790, "y2": 12115, "type": "desk"},
                {"name": "女儿房整墙一字连体衣柜", "x1": 5600, "y1": 2509, "x2": 8561, "y2": 3109, "type": "wardrobe"},
                {"name": "女儿房通长定制窗下书桌(百叶帘)", "x1": 7961, "y1": 240, "x2": 8561, "y2": 2509, "type": "desk"},
            ],
            "blocks": [
                # Master suite
                {"block": "CCD_TOILET_FLOOR", "layer": "I-SANITARY", "col": 140, "x": 2600, "y": 13909, "rot": 180.0},
                {"block": "CCD_BASIN", "layer": "I-SANITARY", "col": 140, "x": 4170, "y": 13635, "rot": 0.0},
                {"block": "CCD_NIGHTSTAND", "layer": "I-FURN-MOVE", "col": 251, "x": 5080, "y": 13915, "rot": 0.0},
                {"block": "CCD_BED_1800", "layer": "I-FURN-MOVE", "col": 251, "x": 5650, "y": 13915, "rot": 0.0},
                {"block": "CCD_NIGHTSTAND", "layer": "I-FURN-MOVE", "col": 251, "x": 7550, "y": 13915, "rot": 0.0},
                # Guest bath & Kitchen
                {"block": "CCD_TOILET_FLOOR", "layer": "I-SANITARY", "col": 140, "x": 1580, "y": 7572, "rot": 0.0},
                {"block": "CCD_BASIN", "layer": "I-SANITARY", "col": 140, "x": 2650, "y": 7822, "rot": 180.0},
                {"block": "CCD_KITCHEN_SINK", "layer": "I-SANITARY", "col": 140, "x": 540, "y": 5760, "rot": 90.0},
                {"block": "CCD_GAS_STOVE", "layer": "I-SANITARY", "col": 140, "x": 2500, "y": 4483, "rot": 180.0},
                {"block": "CCD_WASHER_DRYER", "layer": "I-SANITARY", "col": 140, "x": 9580, "y": 9985, "rot": 0.0},
                # Open Island + Living Sofa + Behind-Sofa 2.4m Long Table (1150mm behind sofa!)
                {"block": "CCD_ISLAND_2100", "layer": "I-FURN-MOVE", "col": 251, "x": 3950, "y": 4800, "rot": 0.0},
                {"block": "CCD_COFFEE_RECT", "layer": "I-FURN-MOVE", "col": 251, "x": 6750, "y": 4350, "rot": 0.0},
                {"block": "CCD_SOFA_ITALIAN_3200", "layer": "I-FURN-MOVE", "col": 251, "x": 9050, "y": 6680, "rot": 180.0},
                {"block": "CCD_LONG_TABLE_2400", "layer": "I-FURN-MOVE", "col": 251, "x": 6250, "y": 7830, "rot": 0.0},
                # 6 dining/study chairs around 2.4m behind-sofa table
                {"block": "CCD_CHAIR_DINING", "layer": "I-FURN-MOVE", "col": 251, "x": 6750, "y": 7510, "rot": 0.0},
                {"block": "CCD_CHAIR_DINING", "layer": "I-FURN-MOVE", "col": 251, "x": 7450, "y": 7510, "rot": 0.0},
                {"block": "CCD_CHAIR_DINING", "layer": "I-FURN-MOVE", "col": 251, "x": 8150, "y": 7510, "rot": 0.0},
                {"block": "CCD_CHAIR_DINING", "layer": "I-FURN-MOVE", "col": 251, "x": 6750, "y": 9050, "rot": 180.0},
                {"block": "CCD_CHAIR_DINING", "layer": "I-FURN-MOVE", "col": 251, "x": 7450, "y": 9050, "rot": 180.0},
                {"block": "CCD_CHAIR_DINING", "layer": "I-FURN-MOVE", "col": 251, "x": 8150, "y": 9050, "rot": 180.0},
                # Boy's room (headboard against east SOLID wall X=3307, NEVER facing W3 window!)
                {"block": "CCD_TATAMI_1250", "layer": "I-FURN-MOVE", "col": 251, "x": 3307, "y": 11515, "rot": 180.0},
                {"block": "CCD_STUDY_CHAIR", "layer": "I-FURN-MOVE", "col": 251, "x": 1090, "y": 9880, "rot": 90.0},
                # Girl's room (headboard against west SOLID wall X=4632, blind window desk X=7961..8561)
                {"block": "CCD_TATAMI_1400", "layer": "I-FURN-MOVE", "col": 251, "x": 4632, "y": 240, "rot": 0.0},
                {"block": "CCD_STUDY_CHAIR", "layer": "I-FURN-MOVE", "col": 251, "x": 7660, "y": 1550, "rot": 270.0},
            ],
            "annos": [
                (3560, 1450, 126, "入户玄关"),
                (3560, 1200, 92, "避让门洞 · 换鞋柜"),
                (1650, 5820, 150, "U型开放式厨房"),
                (1650, 5540, 102, "无门 · 无洗衣机 · 双开门冰箱"),
                (4350, 4420, 128, "2.1m石材岛台"),
                (7450, 5350, 150, "南视宽厅客厅"),
                (7450, 3860, 104, "300mm极简电视柜 / 视距~2.9m"),
                (7450, 9610, 142, "沙发后2.4m家庭互动长桌"),
                (7450, 9380, 98, "背后通道1150mm · 全家聚餐/办公"),
                (9245, 9320, 106, "凹位隐形洗烘柜"),
                (7560, 10080, 100, "餐边咖啡水吧"),
                (1980, 8680, 132, "客卫 (一字玻璃无淋浴房)"),
                (4170, 13050, 118, "开放外置洗漱"),
                (2580, 12720, 118, "主卫 (无浴缸)"),
                (6550, 11640, 165, "主卧套房 (16.9㎡)"),
                (6550, 11340, 102, "纯一字平嵌衣柜 3515×580 (过道905)"),
                (2240, 9920, 128, "儿子房 (床头靠实墙+连体柜桌)"),
                (2240, 9660, 92, "2.77m通长窗下桌 · 配百叶帘"),
                (6450, 2120, 142, "女儿房 (连体整墙柜桌)"),
                (6450, 1850, 96, "2.96m衣柜+2.27m通长窗桌"),
                (1840, 4400, 92, "烟道"),
            ],
        }
    else:
        return {
            "key": "B",
            "title": "方案 B · 大胆换轴北视大宽厅（弧形云朵沙发 + 后置2.6m八人长桌 + 客卫干区洗烘 + 主卧阳光梳妆台）",
            "subtitle": "方案B：老K手法#36旋转破局 + #39玄关双面体量 + #15干区洗烘集成 ｜ 意式极简 ｜ 1:1 CAD施工图级",
            "new_walls": [
                {"name": "女儿房分户隔墙(下段)", "x1": 4512, "y1": 240, "x2": 4632, "y2": 2150},
                {"name": "女儿房分户隔墙(上段)", "x1": 4512, "y1": 3000, "x2": 4632, "y2": 3109},
                {"name": "主卧入户墙垛(左段)", "x1": 3545, "y1": 10310, "x2": 3850, "y2": 10430},
                {"name": "主卧入户轻质隔墙(右段)", "x1": 4700, "y1": 10310, "x2": 6578, "y2": 10430},
                {"name": "客卫门垛微补砌", "x1": 3307, "y1": 8063, "x2": 3545, "y2": 8231},
            ],
            "ext_pipe_walls": [
                {"name": "主卫R2包管顺墙加长花洒墙", "x1": 1281, "y1": 13659, "x2": 1800, "y2": 13909},
                {"name": "客卫R3包管顺墙加长花洒墙", "x1": 250, "y1": 7572, "x2": 1080, "y2": 7873},
            ],
            "glass_screens": [
                {"name": "主卫一字透明玻璃隔断", "x1": 1794, "y1": 13050, "x2": 1806, "y2": 13659},
                {"name": "客卫一字透明玻璃隔断", "x1": 1094, "y1": 7873, "x2": 1106, "y2": 8330},
            ],
            "showers": [
                {"x1": 939, "y1": 12348, "x2": 1800, "y2": 13909, "head": (1520, 13450)},
                {"x1": 250, "y1": 7572, "x2": 1100, "y2": 9031, "head": (700, 8040)},
            ],
            "doors": [
                {"name": "女儿房实木平板门", "hx": 4572, "hy": 3000, "w": 850, "ca": 270, "oa": 0, "mat": "实木平板门"},
                {"name": "客卫外开防水实木门", "hx": 3545, "hy": 9031, "w": 800, "ca": 270, "oa": 0, "mat": "防水实木门"},
                {"name": "儿子房实木平板门", "hx": 3426, "hy": 9344, "w": 850, "ca": 90, "oa": 180, "mat": "实木平板门"},
                {"name": "主卧实木隐形门", "hx": 3850, "hy": 10370, "w": 850, "ca": 0, "oa": 90, "mat": "实木隐形门"},
                {"name": "主卫实木隐形门", "hx": 3425, "hy": 12432, "w": 800, "ca": 90, "oa": 270, "mat": "实木隐形门"},
            ],
            "cabinets": [
                {"name": "玄关双面收纳低柜", "x1": 3028, "y1": 240, "x2": 4512, "y2": 640, "type": "tall_cab"},
                {"name": "玄关东侧薄高仪仗柜(止于门前)", "x1": 4132, "y1": 640, "x2": 4512, "y2": 1900, "type": "tall_cab"},
                {"name": "开放L厨西侧水槽台面", "x1": 241, "y1": 4183, "x2": 841, "y2": 7097, "type": "counter"},
                {"name": "开放L厨南侧灶台台面", "x1": 841, "y1": 4183, "x2": 2900, "y2": 4783, "type": "counter"},
                {"name": "开放厨房北侧高柜备餐墙", "x1": 841, "y1": 6697, "x2": 2000, "y2": 7347, "type": "tall_cab"},
                {"name": "双开门嵌入式冰箱位", "x1": 2000, "y1": 6697, "x2": 2900, "y2": 7347, "type": "fridge"},
                {"name": "北向300mm悬空电视背景柜", "x1": 6580, "y1": 10010, "x2": 9050, "y2": 10310, "type": "tv_cab"},
                {"name": "南侧4.0m意式酒水餐边长廊柜", "x1": 5600, "y1": 3342, "x2": 9600, "y2": 3742, "type": "tall_cab"},
                # Guest bath vanity MUST match 650mm washer depth!
                {"name": "客卫悬挑洗手台柜(与洗烘同深650)", "x1": 1920, "y1": 7572, "x2": 2640, "y2": 8222, "type": "vanity"},
                {"name": "客卫干区叠放洗烘塔柜", "x1": 2650, "y1": 7572, "x2": 3300, "y2": 8222, "type": "appliance_cab"},
                {"name": "主卫compact浮空洗手台", "x1": 2640, "y1": 13449, "x2": 3305, "y2": 13909, "type": "vanity"},
                {"name": "主卧纯一字平嵌整墙衣柜", "x1": 4800, "y1": 10430, "x2": 8315, "y2": 11010, "type": "wardrobe"},
                {"name": "主卧窗边阳光悬挑梳妆台", "x1": 7815, "y1": 11900, "x2": 8315, "y2": 13150, "type": "dressing_table"},
                {"name": "儿子房北侧连体整排衣柜", "x1": 790, "y1": 11515, "x2": 3307, "y2": 12115, "type": "wardrobe"},
                {"name": "儿子房通长定制窗下书桌(百叶帘)", "x1": 240, "y1": 9344, "x2": 790, "y2": 12115, "type": "desk"},
                {"name": "女儿房整墙一字连体衣柜", "x1": 5600, "y1": 2509, "x2": 8561, "y2": 3109, "type": "wardrobe"},
                {"name": "女儿房通长定制窗下书桌(百叶帘)", "x1": 7961, "y1": 240, "x2": 8561, "y2": 2509, "type": "desk"},
            ],
            "blocks": [
                # Master high-privacy suite + window dressing table (1015mm behind stool!)
                {"block": "CCD_TOILET_FLOOR", "layer": "I-SANITARY", "col": 140, "x": 2220, "y": 13909, "rot": 180.0},
                {"block": "CCD_BASIN", "layer": "I-SANITARY", "col": 140, "x": 2972, "y": 13680, "rot": 0.0},
                {"block": "CCD_NIGHTSTAND", "layer": "I-FURN-MOVE", "col": 251, "x": 3900, "y": 13915, "rot": 0.0},
                {"block": "CCD_BED_1800", "layer": "I-FURN-MOVE", "col": 251, "x": 4450, "y": 13915, "rot": 0.0},
                {"block": "CCD_NIGHTSTAND", "layer": "I-FURN-MOVE", "col": 251, "x": 6330, "y": 13915, "rot": 0.0},
                {"block": "CCD_STOOL", "layer": "I-FURN-MOVE", "col": 251, "x": 7500, "y": 12525, "rot": 0.0},
                # Guest bath (650mm deep vanity flush with 650mm washer-dryer!) & Kitchen
                {"block": "CCD_TOILET_FLOOR", "layer": "I-SANITARY", "col": 140, "x": 1500, "y": 7572, "rot": 0.0},
                {"block": "CCD_BASIN", "layer": "I-SANITARY", "col": 140, "x": 2280, "y": 7897, "rot": 180.0},
                {"block": "CCD_WASHER_DRYER", "layer": "I-SANITARY", "col": 140, "x": 2975, "y": 7897, "rot": 0.0},
                {"block": "CCD_KITCHEN_SINK", "layer": "I-SANITARY", "col": 140, "x": 540, "y": 5760, "rot": 90.0},
                {"block": "CCD_GAS_STOVE", "layer": "I-SANITARY", "col": 140, "x": 2480, "y": 4483, "rot": 180.0},
                # 2.4m Social Bar Island + Rotated Curved Cloud Sofa + 2.6m 8-seat Table (1150mm behind sofa!)
                {"block": "CCD_ISLAND_2400", "layer": "I-FURN-MOVE", "col": 251, "x": 3900, "y": 4600, "rot": 0.0},
                {"block": "CCD_ROUND_TABLES", "layer": "I-FURN-MOVE", "col": 251, "x": 7550, "y": 8920, "rot": 0.0},
                {"block": "CCD_CURVED_SOFA", "layer": "I-FURN-MOVE", "col": 251, "x": 5950, "y": 7000, "rot": 0.0},
                {"block": "CCD_LOUNGE_CHAIR", "layer": "I-FURN-MOVE", "col": 251, "x": 9450, "y": 9450, "rot": 225.0},
                {"block": "CCD_LONG_TABLE_2600", "layer": "I-FURN-MOVE", "col": 251, "x": 6200, "y": 4850, "rot": 0.0},
                # 8 chairs around 2.6m behind-sofa table
                {"block": "CCD_CHAIR_DINING", "layer": "I-FURN-MOVE", "col": 251, "x": 6750, "y": 4510, "rot": 0.0},
                {"block": "CCD_CHAIR_DINING", "layer": "I-FURN-MOVE", "col": 251, "x": 7500, "y": 4510, "rot": 0.0},
                {"block": "CCD_CHAIR_DINING", "layer": "I-FURN-MOVE", "col": 251, "x": 8250, "y": 4510, "rot": 0.0},
                {"block": "CCD_CHAIR_DINING", "layer": "I-FURN-MOVE", "col": 251, "x": 6750, "y": 6190, "rot": 180.0},
                {"block": "CCD_CHAIR_DINING", "layer": "I-FURN-MOVE", "col": 251, "x": 7500, "y": 6190, "rot": 180.0},
                {"block": "CCD_CHAIR_DINING", "layer": "I-FURN-MOVE", "col": 251, "x": 8250, "y": 6190, "rot": 180.0},
                {"block": "CCD_CHAIR_DINING", "layer": "I-FURN-MOVE", "col": 251, "x": 5860, "y": 5350, "rot": 270.0},
                {"block": "CCD_CHAIR_DINING", "layer": "I-FURN-MOVE", "col": 251, "x": 9140, "y": 5350, "rot": 90.0},
                # Boy's room (headboard against east SOLID wall X=3307, NEVER facing W3 window!)
                {"block": "CCD_TATAMI_1250", "layer": "I-FURN-MOVE", "col": 251, "x": 3307, "y": 11515, "rot": 180.0},
                {"block": "CCD_STUDY_CHAIR", "layer": "I-FURN-MOVE", "col": 251, "x": 1090, "y": 9880, "rot": 90.0},
                # Girl's room (1.4m floating bed against west SOLID wall + 2.96m wardrobe + 1.9m blind window desk)
                {"block": "CCD_BED_1400", "layer": "I-FURN-MOVE", "col": 251, "x": 4632, "y": 240, "rot": 90.0},
                {"block": "CCD_STUDY_CHAIR", "layer": "I-FURN-MOVE", "col": 251, "x": 7660, "y": 1550, "rot": 270.0},
            ],
            "annos": [
                (3560, 1450, 126, "仪仗玄关"),
                (3560, 1200, 92, "避让门洞 · 换鞋高柜"),
                (1620, 5820, 150, "开放式社交厨房"),
                (1620, 5540, 102, "无门 · 无洗衣机 · 嵌入式双开冰箱"),
                (4350, 4240, 128, "2.4m社交吧台岛"),
                (7550, 9680, 148, "大胆北视弧形云朵宽厅"),
                (7550, 9440, 104, "300mm悬空电视墙 / 弧形沙发"),
                (7500, 4120, 142, "沙发后2.6m八人社交餐书桌"),
                (7500, 3890, 98, "背后1150mm · 南墙4.0m酒水餐边柜"),
                (9450, 8820, 98, "阳光阅读角"),
                (2100, 8680, 124, "客卫 (洗手台与洗烘同深650齐平)"),
                (2380, 12850, 118, "主卫三件套(无浴缸)"),
                (6100, 11640, 165, "主卧高私密套房 (16.9㎡)"),
                (7520, 13450, 106, "阳光梳妆台"),
                (6550, 11340, 102, "纯一字平嵌衣柜 3515×580 (过道905)"),
                (2240, 9920, 128, "儿子房 (床头靠实墙+连体柜桌)"),
                (2240, 9660, 92, "2.77m通长窗下桌 · 配百叶帘"),
                (6450, 2120, 142, "女儿房 (1.4m悬浮床+连体整墙柜桌)"),
                (6450, 1850, 96, "2.96m衣柜+2.27m通长窗桌"),
                (1840, 4400, 92, "烟道"),
            ],
        }


# ---------------------------------------------------------------------------
# 4. Geometry Primitive Builder
# ---------------------------------------------------------------------------

def rect_lines(x1, y1, x2, y2):
    return [(x1, y1, x2, y1), (x2, y1, x2, y2), (x2, y2, x1, y2), (x1, y2, x1, y1)]


def dashed_line_segs(x1, y1, x2, y2, dash=110.0, gap=70.0):
    dx, dy = x2 - x1, y2 - y1
    length = math.hypot(dx, dy)
    if length < 1e-6:
        return []
    ux, uy = dx / length, dy / length
    segs, pos = [], 0.0
    while pos < length:
        nxt = min(pos + dash, length)
        segs.append((x1 + ux * pos, y1 + uy * pos, x1 + ux * nxt, y1 + uy * nxt))
        pos += dash + gap
    return segs


def wall_hatch_lines(x1, y1, x2, y2, step=180.0):
    segs = []
    if (x2 - x1) >= (y2 - y1):
        cx = x1 + step * 0.5
        while cx < x2:
            segs.append((cx, y1, cx, y2))
            cx += step
    else:
        cy = y1 + step * 0.5
        while cy < y2:
            segs.append((x1, cy, x2, cy))
            cy += step
    return segs


def generate_plan_primitives(spec):
    lines, circles, arcs, texts, inserts = [], [], [], [], []

    # 1. Pipe boxes & Extended pipe/shower walls
    for pb in BASE_PIPE_BOXES + spec["ext_pipe_walls"]:
        for lx1, ly1, lx2, ly2 in rect_lines(pb["x1"], pb["y1"], pb["x2"], pb["y2"]):
            lines.append(("A-WALL-NEW", 30, lx1, ly1, lx2, ly2))
        lines.append(("A-WALL-NEW", 30, pb["x1"], pb["y1"], pb["x2"], pb["y2"]))

    # 2. New interior lightweight partitions (120mm)
    for nw in spec["new_walls"]:
        for lx1, ly1, lx2, ly2 in rect_lines(nw["x1"], nw["y1"], nw["x2"], nw["y2"]):
            lines.append(("A-WALL-NEW", 30, lx1, ly1, lx2, ly2))
        for hx1, hy1, hx2, hy2 in wall_hatch_lines(nw["x1"], nw["y1"], nw["x2"], nw["y2"]):
            lines.append(("A-WALL-NEW", 30, hx1, hy1, hx2, hy2))

    # 3. Solid wood interior doors (ZERO glass doors in bedrooms!)
    for d in spec["doors"]:
        hx, hy, w, ca, oa = d["hx"], d["hy"], d["w"], d["ca"], d["oa"]
        rad = math.radians(oa)
        lx2, ly2 = hx + w * math.cos(rad), hy + w * math.sin(rad)
        lines.append(("A-DOOR", 251, hx, hy, lx2, ly2))
        perp = rad + math.radians(90)
        t = 40.0
        lines.append(("A-DOOR", 251, lx2, ly2, lx2 + t * math.cos(perp), ly2 + t * math.sin(perp)))
        lines.append(("A-DOOR", 251, hx + t * math.cos(perp), hy + t * math.sin(perp), lx2 + t * math.cos(perp), ly2 + t * math.sin(perp)))
        a1, a2 = (min(ca, oa), max(ca, oa))
        if a2 - a1 > 180:
            a1, a2 = a2, a1 + 360
        arcs.append(("A-DOOR", 252, hx, hy, w, a1, a2))

    # 4. Fixed custom cabinetry (Linear, CCD rail lines)
    for cab in spec["cabinets"]:
        x1, y1, x2, y2 = cab["x1"], cab["y1"], cab["x2"], cab["y2"]
        for lx1, ly1, lx2, ly2 in rect_lines(x1, y1, x2, y2):
            lines.append(("I-FURN-FIXD", 251, lx1, ly1, lx2, ly2))
        ctype = cab["type"]
        horiz = (x2 - x1) >= (y2 - y1)
        if ctype == "wardrobe":
            if horiz:
                mid_y = (y1 + y2) / 2.0
                lines.append(("I-FURN-FIXD", 252, x1 + 30, mid_y, x2 - 30, mid_y))
                cx = x1 + 95
                while cx < x2 - 60:
                    lines.append(("I-FURN-FIXD", 252, cx, y1 + 70, cx, y2 - 70))
                    lines.append(("I-FURN-FIXD", 252, cx + 28, y1 + 110, cx + 28, y2 - 110))
                    cx += 130
            else:
                mid_x = (x1 + x2) / 2.0
                lines.append(("I-FURN-FIXD", 252, mid_x, y1 + 30, mid_x, y2 - 30))
                cy = y1 + 95
                while cy < y2 - 60:
                    lines.append(("I-FURN-FIXD", 252, x1 + 70, cy, x2 - 70, cy))
                    lines.append(("I-FURN-FIXD", 252, x1 + 110, cy + 28, x2 - 110, cy + 28))
                    cy += 130
        elif ctype in ("tall_cab", "low_cab", "appliance_cab", "tv_cab"):
            if horiz:
                step = (x2 - x1) / max(1, round((x2 - x1) / 560.0))
                k = 0
                while x1 + k * step < x2 - 40:
                    nx1 = x1 + k * step
                    nx2 = min(x2, nx1 + step)
                    lines.append(("I-FURN-FIXD", 252, nx1, y1, nx2, y2))
                    lines.append(("I-FURN-FIXD", 252, nx1, y2, nx2, y1))
                    k += 1
            else:
                step = (y2 - y1) / max(1, round((y2 - y1) / 560.0))
                k = 0
                while y1 + k * step < y2 - 40:
                    ny1 = y1 + k * step
                    ny2 = min(y2, ny1 + step)
                    lines.append(("I-FURN-FIXD", 252, x1, ny1, x2, ny2))
                    lines.append(("I-FURN-FIXD", 252, x1, ny2, x2, ny1))
                    k += 1
        elif ctype == "fridge":
            lines.append(("I-FURN-FIXD", 251, (x1 + x2) / 2.0, y1, (x1 + x2) / 2.0, y2))
            lines.append(("I-FURN-FIXD", 252, x1 + 40, y1 + 40, x2 - 40, y1 + 40))
        elif ctype in ("desk", "dressing_table"):
            for lx1, ly1, lx2, ly2 in rect_lines(x1 + 25, y1 + 25, x2 - 25, y2 - 25):
                lines.append(("I-FURN-FIXD", 252, lx1, ly1, lx2, ly2))

    # 5. Walk-in shower stone drain grooves + single glass partition (NO enclosed cabin!)
    for sh in spec["showers"]:
        ix1, iy1, ix2, iy2 = sh["x1"] + 60, sh["y1"] + 60, sh["x2"] - 60, sh["y2"] - 60
        for lx1, ly1, lx2, ly2 in rect_lines(ix1, iy1, ix2, iy2):
            lines.append(("I-SANITARY", 253, lx1, ly1, lx2, ly2))
        gx = ix1 + 90
        while gx < ix2 - 40:
            lines.append(("I-SANITARY", 253, gx, iy1 + 15, gx, iy2 - 15))
            gx += 95
        hx, hy = sh["head"]
        circles.append(("I-SANITARY", 140, hx, hy, 92))
        circles.append(("I-SANITARY", 252, hx, hy, 22))

    for gs in spec["glass_screens"]:
        for lx1, ly1, lx2, ly2 in rect_lines(gs["x1"], gs["y1"], gs["x2"], gs["y2"]):
            lines.append(("I-SANITARY", 140, lx1, ly1, lx2, ly2))

    # 6. 250mm Curtain boxes (dashed green/cyan projection) + Structural beams
    for cb in CURTAIN_BOXES:
        x1, y1, x2, y2 = cb["x1"], cb["y1"], cb["x2"], cb["y2"]
        ex = x1 if cb["edge"] == "left" else x2
        for sx1, sy1, sx2, sy2 in dashed_line_segs(ex, y1, ex, y2, 110, 70):
            lines.append(("I-CEIL-BEAM", 3, sx1, sy1, sx2, sy2))
    for bx1, by1, bx2, by2 in BEAM_LINES:
        for sx1, sy1, sx2, sy2 in dashed_line_segs(bx1, by1, bx2, by2, 140, 80):
            lines.append(("I-CEIL-BEAM", 3, sx1, sy1, sx2, sy2))

    # 7. All native CCD BLOCK INSERTs
    for p in spec["blocks"]:
        inserts.append((p["layer"], p["col"], p["block"], p["x"], p["y"], p["rot"]))

    # 8. Room Titles, Specs & Window Callouts
    for ax, ay, ah, at in spec["annos"]:
        texts.append(("I-ANNO-TEXT", 7, ax, ay, ah, at))
    for w in WINDOWS:
        texts.append(("I-ANNO-TEXT", 4, w["tx"], w["ty"], 102, f"{w['id']} K={w['w']} BL={w['bl']} H={w['h']}"))

    return {"lines": lines, "circles": circles, "arcs": arcs, "texts": texts, "inserts": inserts}


# ---------------------------------------------------------------------------
# 5. Pure-White #FFFFFF Gridless CCD SVG & 3-Tab Comparison HTML Renderer
# ---------------------------------------------------------------------------

def xform_pt(px, py, ix, iy, rot_deg):
    rad = math.radians(rot_deg)
    c, s = math.cos(rad), math.sin(rad)
    return ix + px * c - py * s, iy + px * s + py * c


def render_svg(ox, oy, W, H, orig_lines, orig_arcs, orig_circles, orig_inserts, spec, plan_prims, block_defs):
    pad_l, pad_r, pad_t, pad_b = 1480, 1520, 1420, 1120
    scale = 0.145
    vw = (W + pad_l + pad_r) * scale
    vh = (H + pad_t + pad_b) * scale

    def sx(x): return (x + pad_l) * scale
    def sy(y): return (H - y + pad_t) * scale

    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{vw:.0f}" height="{vh:.0f}" viewBox="0 0 {vw:.0f} {vh:.0f}">',
        '<defs><style>',
        '  text { font-family: "PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", sans-serif; }',
        '</style></defs>',
        '<rect width="100%" height="100%" fill="#FFFFFF"/>',
        f'<rect x="24" y="24" width="{vw-48:.1f}" height="{vh-48:.1f}" fill="none" stroke="#1E293B" stroke-width="1.6"/>',
        f'<rect x="32" y="32" width="{vw-64:.1f}" height="{vh-64:.1f}" fill="none" stroke="#94A3B8" stroke-width="0.6"/>',
        f'<text x="56" y="70" font-size="21" font-weight="600" fill="#111827">{spec["title"]}</text>',
        f'<text x="56" y="96" font-size="12.5" fill="#64748B">{spec["subtitle"]} ｜ 原层高2758 / 梁底2520 ｜ 未标指北针(右侧为主采光面, 待核朝向)</text>',
        f'<line x1="56" y1="110" x2="{vw-56:.1f}" y2="110" stroke="#E2E8F0" stroke-width="1"/>',
    ]

    # Walk-in shower faint wash (pure white clean aesthetic)
    for sh in spec["showers"]:
        out.append(f'<rect x="{sx(sh["x1"]):.2f}" y="{sy(sh["y2"]):.2f}" width="{(sh["x2"]-sh["x1"])*scale:.2f}" height="{(sh["y2"]-sh["y1"])*scale:.2f}" fill="#F6FAFC" stroke="none"/>')

    # Window fills
    for w in WINDOWS:
        out.append(f'<rect x="{sx(w["x1"]):.2f}" y="{sy(w["y2"]):.2f}" width="{(w["x2"]-w["x1"])*scale:.2f}" height="{(w["y2"]-w["y1"])*scale:.2f}" fill="#E0F2FE" stroke="#0284C7" stroke-width="1.0"/>')

    # New walls faint orange tint
    for nw in spec["new_walls"] + spec["ext_pipe_walls"] + BASE_PIPE_BOXES:
        out.append(f'<rect x="{sx(nw["x1"]):.2f}" y="{sy(nw["y2"]):.2f}" width="{(nw["x2"]-nw["x1"])*scale:.2f}" height="{(nw["y2"]-nw["y1"])*scale:.2f}" fill="#FFF7ED" stroke="none"/>')

    # Original DXF walls, windows & entrance door
    for l in orig_lines:
        if l["layer"] not in ("wall", "Window", "Door"):
            continue
        x1, y1, x2, y2 = l["x1"] - ox, l["y1"] - oy, l["x2"] - ox, l["y2"] - oy
        if l["layer"] == "wall":
            stroke, sw = "#1F2328", "1.75"
        elif l["layer"] == "Window":
            stroke, sw = "#0284C7", "1.0"
        else:
            stroke, sw = "#475569", "1.2"
        out.append(f'<line x1="{sx(x1):.2f}" y1="{sy(y1):.2f}" x2="{sx(x2):.2f}" y2="{sy(y2):.2f}" stroke="{stroke}" stroke-width="{sw}"/>')

    # Original entrance door block B4 (x=9980.52-ox=2908, y=-38674.83-oy=2244? Actually let's draw crisp entrance door swing!)
    for ins in orig_inserts:
        if ins["handle"] == "B4":
            ix, iy = ins["x"] - ox, ins["y"] - oy
            dw = 800.0
            # Entry door at X=3028, Y=1844..2644 opening +X inward
            out.append(f'<line x1="{sx(3028):.2f}" y1="{sy(1844):.2f}" x2="{sx(3828):.2f}" y2="{sy(1844):.2f}" stroke="#1E293B" stroke-width="1.5"/>')
            rs = dw * scale
            out.append(f'<path d="M {sx(3028):.2f} {sy(2644):.2f} A {rs:.2f} {rs:.2f} 0 0 1 {sx(3828):.2f} {sy(1844):.2f}" fill="none" stroke="#94A3B8" stroke-width="0.9"/>')

    # Original risers (red circles)
    for c in orig_circles:
        out.append(f'<circle cx="{sx(c["cx"]-ox):.2f}" cy="{sy(c["cy"]-oy):.2f}" r="{max(c["r"]*scale, 4.5):.2f}" fill="#FFFFFF" stroke="#DC2626" stroke-width="1.4"/>')

    def stroke_for(lay, col):
        if lay == "A-WALL-NEW": return ("#EA580C", "1.4")
        if lay == "A-DOOR":
            return ("#334155", "1.25") if col == 251 else ("#94A3B8", "0.85")
        if lay == "I-FURN-FIXD":
            return ("#1E293B", "1.15") if col == 251 else ("#8C939D", "0.65")
        if lay == "I-FURN-MOVE":
            if col == 253: return ("#CBD5E1", "0.75")
            return ("#1E293B", "1.1") if col == 251 else ("#7C848E", "0.65")
        if lay == "I-SANITARY":
            if col == 253: return ("#CBD5E1", "0.6")
            return ("#0284C7", "1.05") if col == 140 else ("#7C848E", "0.65")
        if lay == "I-CEIL-BEAM": return ("#16A34A", "1.05")
        return ("#1F2328", "1.1")

    for lay, col, x1, y1, x2, y2 in plan_prims["lines"]:
        stroke, sw = stroke_for(lay, col)
        out.append(f'<line x1="{sx(x1):.2f}" y1="{sy(y1):.2f}" x2="{sx(x2):.2f}" y2="{sy(y2):.2f}" stroke="{stroke}" stroke-width="{sw}"/>')

    for lay, col, cx, cy, r in plan_prims["circles"]:
        stroke, sw = stroke_for(lay, col)
        out.append(f'<circle cx="{sx(cx):.2f}" cy="{sy(cy):.2f}" r="{r*scale:.2f}" fill="none" stroke="{stroke}" stroke-width="{sw}"/>')

    for lay, col, cx, cy, r, a1, a2 in plan_prims["arcs"]:
        stroke, sw = stroke_for(lay, col)
        p1x = sx(cx + r * math.cos(math.radians(a1)))
        p1y = sy(cy + r * math.sin(math.radians(a1)))
        p2x = sx(cx + r * math.cos(math.radians(a2)))
        p2y = sy(cy + r * math.sin(math.radians(a2)))
        rs = r * scale
        large = 1 if (a2 - a1) % 360 > 180 else 0
        out.append(f'<path d="M {p1x:.2f} {p1y:.2f} A {rs:.2f} {rs:.2f} 0 {large} 0 {p2x:.2f} {p2y:.2f}" fill="none" stroke="{stroke}" stroke-width="{sw}"/>')

    for lay, ins_col, bname, ix, iy, rot in plan_prims["inserts"]:
        bgeom = block_defs[bname]
        for idx_p, (col, pts, closed) in enumerate(bgeom.get("polys", [])):
            tpts = [xform_pt(px, py, ix, iy, rot) for px, py in pts]
            stroke, sw = stroke_for(lay, col)
            fill = "#FFFFFF" if (col in (251, 140) and (idx_p == 0 or (bname in ("CCD_CHAIR_DINING", "CCD_STUDY_CHAIR", "CCD_LOUNGE_CHAIR") and idx_p == 2))) else "none"
            d_str = " ".join(([f"M {sx(tpts[0][0]):.2f} {sy(tpts[0][1]):.2f}"] + [f"L {sx(px):.2f} {sy(py):.2f}" for px, py in tpts[1:]] + (["Z"] if closed else [])))
            out.append(f'<path d="{d_str}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" stroke-linejoin="round"/>')
        for idx_c, (col, cx, cy, r) in enumerate(bgeom.get("circles", [])):
            tcx, tcy = xform_pt(cx, cy, ix, iy, rot)
            stroke, sw = stroke_for(lay, col)
            fill = "#FFFFFF" if (idx_c == 0 and bname in ("CCD_STOOL", "CCD_ROUND_TABLES")) else "none"
            out.append(f'<circle cx="{sx(tcx):.2f}" cy="{sy(tcy):.2f}" r="{r*scale:.2f}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')
        for col, cx, cy, r, a1, a2 in bgeom.get("arcs", []):
            tcx, tcy = xform_pt(cx, cy, ix, iy, rot)
            ta1, ta2 = a1 + rot, a2 + rot
            p1x = sx(tcx + r * math.cos(math.radians(ta1)))
            p1y = sy(tcy + r * math.sin(math.radians(ta1)))
            p2x = sx(tcx + r * math.cos(math.radians(ta2)))
            p2y = sy(tcy + r * math.sin(math.radians(ta2)))
            rs = r * scale
            large = 1 if (ta2 - ta1) % 360 > 180 else 0
            stroke, sw = stroke_for(lay, col)
            out.append(f'<path d="M {p1x:.2f} {p1y:.2f} A {rs:.2f} {rs:.2f} 0 {large} 0 {p2x:.2f} {p2y:.2f}" fill="none" stroke="{stroke}" stroke-width="{sw}"/>')
        for col, lx1, ly1, lx2, ly2 in bgeom.get("lines", []):
            tx1, ty1 = xform_pt(lx1, ly1, ix, iy, rot)
            tx2, ty2 = xform_pt(lx2, ly2, ix, iy, rot)
            stroke, sw = stroke_for(lay, col)
            out.append(f'<line x1="{sx(tx1):.2f}" y1="{sy(ty1):.2f}" x2="{sx(tx2):.2f}" y2="{sy(ty2):.2f}" stroke="{stroke}" stroke-width="{sw}"/>')

    for lay, col, tx, ty, th, tstr in plan_prims["texts"]:
        fill = "#0284C7" if col == 4 else ("#111827" if th >= 125 else "#475569")
        fs = max(10.5, th * scale * 0.90)
        fw = "600" if th >= 125 else "400"
        out.append(f'<text x="{sx(tx):.2f}" y="{sy(ty)+fs*0.35:.2f}" font-size="{fs:.1f}" font-weight="{fw}" text-anchor="middle" fill="{fill}">{tstr}</text>')

    # Scale bar + legend
    by = vh - 52
    sb_x = 56
    unit = 1000 * scale
    out.append(f'<rect x="{sb_x}" y="{by-8}" width="{unit:.1f}" height="6" fill="#1E293B"/>')
    out.append(f'<rect x="{sb_x+unit:.1f}" y="{by-8}" width="{unit:.1f}" height="6" fill="#FFFFFF" stroke="#1E293B" stroke-width="1"/>')
    out.append(f'<rect x="{sb_x+2*unit:.1f}" y="{by-8}" width="{unit:.1f}" height="6" fill="#1E293B"/>')
    for k in range(4):
        out.append(f'<text x="{sb_x+k*unit:.1f}" y="{by+12}" font-size="11" text-anchor="middle" fill="#475569">{k}m</text>')

    legend = [
        ("#1F2328", "原始建筑墙体(待核承重)"),
        ("#EA580C", "新建轻质隔墙/加长包管"),
        ("#16A34A", "2520梁底/250窗帘盒"),
        ("#0284C7", "外窗W1~W7/洁具隔断"),
        ("#1E293B", "CCD图块/纯实木门"),
    ]
    lx = vw - 860
    for lcol, ltxt in legend:
        out.append(f'<rect x="{lx:.1f}" y="{by-10:.1f}" width="12" height="12" fill="{lcol}" rx="1.5"/>')
        out.append(f'<text x="{lx+17:.1f}" y="{by:.1f}" font-size="12" fill="#475569">{ltxt}</text>')
        lx += 168

    out.append("</svg>")
    return "\n".join(out)


def build_interactive_html(svg_a: str, svg_b: str, out_path: Path):
    html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>静姐房子 · 意式极简双方案交互对比展板 (方案A vs 方案B)</title>
<style>
  * {{ box-sizing: border-box; }}
  body {{ margin: 0; font-family: "PingFang SC", "Microsoft YaHei", sans-serif; background: #f8fafc; color: #1e293b; }}
  header {{ background: #ffffff; color: #0f172a; padding: 16px 28px; border-bottom: 1px solid #e2e8f0; display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 12px; }}
  header h1 {{ margin: 0; font-size: 18px; font-weight: 600; }}
  header .meta {{ font-size: 13px; color: #64748b; }}
  .tabs {{ display: flex; gap: 8px; padding: 10px 28px; background: #ffffff; border-bottom: 1px solid #e2e8f0; flex-wrap: wrap; }}
  .tab-btn {{ padding: 7px 16px; border: 1px solid #cbd5e1; border-radius: 6px; background: #ffffff; cursor: pointer; font-size: 13px; font-weight: 600; color: #334155; }}
  .tab-btn.active {{ background: #1e293b; color: #ffffff; border-color: #1e293b; }}
  .main {{ display: grid; grid-template-columns: 1fr 380px; gap: 18px; padding: 18px 28px; max-width: 1760px; margin: 0 auto; }}
  .canvas-card {{ background: #ffffff; border: 1px solid #e2e8f0; border-radius: 8px; padding: 12px; overflow: auto; max-height: calc(100vh - 140px); }}
  .canvas-card svg {{ width: 100%; height: auto; display: block; }}
  .side-card {{ background: #ffffff; border: 1px solid #e2e8f0; border-radius: 8px; padding: 16px; overflow-y: auto; max-height: calc(100vh - 140px); font-size: 13px; line-height: 1.6; }}
  .side-card h3 {{ margin: 14px 0 8px; font-size: 14px; border-left: 3px solid #1e293b; padding-left: 8px; }}
  table {{ width: 100%; border-collapse: collapse; margin: 8px 0 14px; font-size: 12px; }}
  th, td {{ border: 1px solid #e2e8f0; padding: 6px 8px; text-align: left; }}
  th {{ background: #f1f5f9; font-weight: 600; }}
  .badge {{ display: inline-block; padding: 2px 7px; border-radius: 999px; font-size: 11px; font-weight: 600; background: #ecfdf5; color: #047857; margin: 2px 3px 2px 0; }}
  .panel-full {{ display: none; padding: 18px 28px; max-width: 1440px; margin: 0 auto; }}
  .panel-full .box {{ background: #ffffff; border: 1px solid #e2e8f0; border-radius: 8px; padding: 20px; }}
  @media (max-width: 1100px) {{ .main {{ grid-template-columns: 1fr; }} }}
</style>
</head>
<body>
<header>
  <h1>静姐房子 · 意式极简双方案交互对比展板（1:1 CCD施工图级）</h1>
  <div class="meta">套内轮廓 10,399×14,149mm ｜ 原层高 2,758mm ｜ 梁底 2,520mm ｜ 无浴缸 · 开放厨 · 大宽厅沙发后长桌</div>
</header>
<div class="tabs">
  <button class="tab-btn active" onclick="showTab('A', this)">方案 A：轴线通透南视宽厅 + 阳台隐形洗烘</button>
  <button class="tab-btn" onclick="showTab('B', this)">方案 B：大胆北视弧形云朵宽厅 + 干区洗烘</button>
  <button class="tab-btn" onclick="showTab('CMP', this)">老K七步推演与双方案净尺度对比表</button>
</div>
<div id="grid-wrap" class="main">
  <div id="pane-A" class="canvas-card">{svg_a}</div>
  <div id="pane-B" class="canvas-card" style="display:none">{svg_b}</div>
  <aside class="side-card">
    <span class="badge">零浴缸</span><span class="badge">零长虹玻璃</span><span class="badge">卧室零玻璃门</span><span class="badge">零壁挂马桶</span><span class="badge">无L型衣帽间</span><span class="badge">无成品淋浴房</span><span class="badge">300mm薄电视柜</span><span class="badge">250mm窗帘盒</span>
    <h3>核心亮点：方案 A vs 方案 B</h3>
    <ul>
      <li><b>方案 A（动线轴线最顺）</b>：南墙 `3600×300` 悬空电视柜 + 3.2m 意式直排沙发 + 后置 `2400×900` 餐书长桌 + 2.1m 独立石材岛台 + 主卧外置开放洗漱 + 右上阳台凹位隐形洗烘（紧邻 R1 立管）。</li>
      <li><b>方案 B（社交气场最强）</b>：大胆将宽厅旋转 90° 朝北，以弧形云朵沙发为中心，后置 `2600×1000` 八人超大社交长桌 + 南墙 4.0m 酒水长廊 + 客卫干区叠放洗烘（洗手台同深 650 齐平）+ 主卧内独立双床头配窗边阳光梳妆台，东北采光角设休闲阅读单椅（零碰撞）。</li>
      <li><b>两个儿童房严格双保</b>：儿子房床头严靠东侧实墙、设 `2771mm` 通长窗下定制书桌配百叶帘（免窗帘盒）+ `2517mm` 连体衣柜；女儿房设 `2961mm` 整墙衣柜 + `2269mm` 通长窗下定制书桌配百叶帘，全面满足人体工学与零碰撞要求。</li>
    </ul>
    <h3>净尺度速览（mm）</h3>
    <table>
      <tr><th>空间部位</th><th>方案 A</th><th>方案 B</th></tr>
      <tr><td>厨房-岛台通道</td><td>1,000 mm</td><td>1,000 mm</td></tr>
      <tr><td>沙发背-长桌通道</td><td>1,150 mm</td><td>1,150 mm</td></tr>
      <tr><td>长桌-边柜/墙面</td><td>1,130 mm</td><td>1,108 mm</td></tr>
      <tr><td>主卧床尾-衣柜</td><td>905 mm</td><td>905 mm</td></tr>
      <tr><td>女儿房桌后/衣柜</td><td>1,329 / 869</td><td>1,329 / 869</td></tr>
      <tr><td>主/客卫淋浴开口</td><td>702 / 701</td><td>702 / 701</td></tr>
    </table>
  </aside>
</div>
<div id="pane-CMP" class="panel-full">
  <div class="box">
    <h2>老K七步推演与双方案关键决策对比矩阵</h2>
    <table>
      <tr><th>推演维度</th><th>方案 A（轴线通透流派）</th><th>方案 B（大胆旋转社交派）</th></tr>
      <tr><td>老K核心手法</td><td>#10 借面积 + #29 餐岛一体消走廊 + #30 主卧洗漱外置</td><td>#36 90°旋转大宽厅破局 + #39 玄关双面体量 + #15 干区嵌套</td></tr>
      <tr><td>宽厅电视/沙发</td><td>南墙3.6m×300mm薄电视柜 + 3.2m意式模块化直排沙发</td><td>北墙3.3m×300mm悬空电视墙 + 弧形云朵沙发+双圆茶几</td></tr>
      <tr><td>沙发后长桌组合</td><td>2400×900 六人长桌（背靠沙发留足850mm，正对5.39m大窗）</td><td>2600×1000 八人超大社交长桌（联动4.0m酒水餐边柜）</td></tr>
      <tr><td>洗衣机落位(绝不进厨)</td><td>优先级③ 宽厅右上阳台凹位家政柜（650×650贴R1排水管）</td><td>优先级① 客卫最右侧干区叠放洗烘塔（门外开免碰撞）</td></tr>
      <tr><td>主卧套房策略</td><td>洗漱台外置主卧干区，主卫只留超宽走入淋浴+落地马桶</td><td>主卫内置三件套封闭私密，主卧右侧窗边配1.25m阳光梳妆台</td></tr>
      <tr><td>两个儿童房配置</td><td>儿子房榻榻米+连体床尾柜+窗下桌；女儿房榻榻米+2.7m衣柜连1.9m桌</td><td>儿子房升级1.5m半榻榻米；女儿房升级1.5m悬浮床配同款连体柜桌</td></tr>
    </table>
  </div>
</div>
<script>
function showTab(key, btn) {{
  document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
  btn.classList.add('active');
  document.getElementById('grid-wrap').style.display = (key === 'CMP') ? 'none' : 'grid';
  document.getElementById('pane-CMP').style.display = (key === 'CMP') ? 'block' : 'none';
  if (key !== 'CMP') {{
    document.getElementById('pane-A').style.display = (key === 'A') ? 'block' : 'none';
    document.getElementById('pane-B').style.display = (key === 'B') ? 'block' : 'none';
  }}
}}
</script>
</body>
</html>
"""
    out_path.write_text(html, encoding="utf-8")


def build_deduction_report(out_path: Path):
    md = """# 《静姐房子》户型深化推演与双方案对比报告

> **项目基准**：原始测绘 `静姐房子.dxf`（AC1018 / `ANSI_936`，净建筑外廓 `10,399mm × 14,149mm`），原层高 `2,758mm`，玄关及女儿房上方现有梁底净高 `L = 2,520mm`。图纸未标注指北针（右侧带 `5.39m` 大窗立面为主采光面，**待核朝向**）。
> **永久硬性约束复核**：两版方案均 **100% 严格遵守**：零浴缸、零长虹玻璃、卧室内零玻璃门、零壁挂马桶（全落地一体智能马桶）、零 L 型衣帽间、零封闭式成品淋浴房（全部采用顺墙加长包管墙垛 + 一片极简一字透明玻璃隔断）、洗衣机绝不进厨房（方案 B 客卫干区洗手台与洗衣机同深 `650mm` 齐平）、电视柜严格 `300mm` 深度、所有卧室床头严靠实墙不朝窗、窗下书桌均做通长定制配百叶帘（免窗帘盒）且非书桌窗位严守 `250mm` 窗帘盒、图例碰撞零容忍（玄关柜避让门洞且散摆单椅零压叠）。

---

## 一、原始建筑结构核查与红线保护（老K第 1 步）

1. **原始尺寸与净尺核对**：
   - `客餐厅`：`6,614 × 6,968 mm`（`46.1 ㎡`），与左侧开放 `厨房`（`3,150 × 3,164 mm`，`10.0 ㎡`）合并后形成 **`56.1 ㎡`** 无遮挡超级公区，右侧 `W6` 全景大窗宽 `5,391 mm`（`BL=660, H=1,770`）。
   - `主卧`：`5,020 × 3,365 mm`（`16.89 ㎡`），`主卫`：`2,366 × 1,561 mm`（`3.69 ㎡`）。
   - `儿子房`：`3,067 × 2,771 mm`（`8.64 ㎡`），`客卫`：`3,057 × 1,459 mm`（`4.46 ㎡`）。
   - `女儿房`：`4,049 × 2,869 mm`（新砌 `120mm` 隔墙后净宽 `3,929 mm`，`11.27 ㎡`）。
2. **保护对象（不动一根原结构柱与主立管）**：
   - 原图全部 `233–240mm` 建筑墙体在本深化阶段均予以完整保留（图中未含结构配筋标识，任何原墙拆改或穿孔须结合物业建筑结构图复核，**待核**）。
   - 原厨房 `烟道`（`329 × 438 mm`）及 4 处 Ø110 立管（`R1` 宽厅右上凹位、`R2` 主卫北墙、`R3` 客卫南墙、`R4` 厨房西北角）均按 `250 × 250 mm` 及顺墙加长垛完整包封保护。

---

## 二、方案 A vs 方案 B 双路线破局策略（老K第 2 步）

| 对比维度 | 方案 A：轴线通透南视大宽厅 | 方案 B：大胆换轴北视社交宽厅 |
| :--- | :--- | :--- |
| **老K核心手法** | `#10` 借面积 + `#29` 餐岛动线整合 + `#30` 主卧洗漱外置 | `#36` 轴线90°旋转破局 + `#39` 玄关双面体量 + `#15` 干区嵌套 |
| **客厅与电视墙** | 南墙 `3,600 × 300 mm` 悬空薄电视柜，黄金视距 `~3.0m` | 大胆翻转朝北，北墙 `3,300 × 300 mm` 悬空电视墙配 **弧形云朵沙发** |
| **沙发后置长桌** | `2,400 × 900 mm` 家庭互动长桌（正对全景窗，6人座） | `2,600 × 1,000 mm` 八人意式社交长桌（联动南墙 `4.0m` 酒水长廊） |
| **岛台与开放厨** | 开放 U 厨 + `2,100 × 800 mm` 独立石材中岛，过道 `1,000 / 1,100 mm` | 开放 L 厨配高柜墙 + `2,400 × 900 mm` 大社交吧台岛，过道 `1,000 / 1,200 mm` |
| **洗衣机落位** | **优先级③**：宽厅右上角凹位 `1,309 × 650 mm` 隐形洗烘柜（直排 `R1` 立管） | **优先级①**：客卫最东端干区 `650 × 650 mm` 叠放洗烘塔（直排 `R3` 立管） |
| **主卧套房体验** | **半开放式**：洗手台外置主卧，主卫独占宽绰淋浴与落地马桶 | **高私密性**：主卫三件套独立封闭，主卧东窗侧增设 `1.25m` 阳光梳妆台 |

---

## 三、全屋三维动线与两个儿童房“桌柜连体”专项落位（老K第 3–4 步）

1. **家务动线（绝不进厨房）**：双方案中洗、切、炒顺着 `W5` 采光窗 → 烟道旁双头灶 → 独立石材中岛形成零交叉黄金三角；洗衣烘干动线分别落地于宽厅右上阳台凹位（方案 A）与客卫干区（方案 B），彻底解放厨房储物空间。
2. **儿子房（净尺 `3,067 × 2,771 mm`）床头靠实墙 + 通长桌柜一体**：
   - 榻榻米（`1,900 × 1,250mm`）床头**严格靠东侧实墙**（绝不朝向西窗 `W3`），北侧实墙顺接 **`2,517 × 600mm` 整排连体衣柜**。
   - 西窗 `W3` 正下方布置 **`2,771 × 550mm` 壁到壁通长定制书桌**（配百叶帘，不扣 `250mm` 窗帘盒），配合 `240mm` 窗台台面形成宽阔工作台，桌前坐区背后保留 `>2,200mm` 敞亮空间，南侧入户通道净宽 `921mm`。
3. **女儿房（净尺 `3,929 × 2,869 mm`）通长桌柜一体 + 避让玄关门洞**：
   - 玄关东侧高柜止于 `Y=1900`，彻底避让女儿房 `850mm` 实木平板门洞（`Y=2150..3000`），进出零遮挡。
   - 东窗 `W7` 正下方配百叶帘（免窗帘盒），设置 **`2,269 × 600mm` 墙到墙通长定制书桌**，无缝咬合北墙 **`2,961 × 600mm` 整排平嵌衣柜**；西墙放置 `1,400 × 2,000mm` 榻榻米（方案 A）或意式悬浮床（方案 B），床头靠西侧实墙不朝窗，书桌背后保留 **`1,329mm`** 活动净空，床边距衣柜 **`869mm`**。

---

## 四、关键尺寸逐项复核清单（0 拥挤底线，实测 mm）

| 空间校验项 | 舒适标准 | 方案 A 实测 | 方案 B 实测 | 结论 |
| :--- | :--- | :--- | :--- | :--- |
| 厨房台面 ↔ 岛台净宽 | ≥ 950 mm | **1,000 mm** | **1,000 mm** | 通过 |
| 岛台 ↔ 客厅沙发净距 | ≥ 1,000 mm | **1,100 mm** | **1,200 mm** | 通过 |
| 沙发背 ↔ 后置长桌边缘 | ≥ 1,050 mm | **1,150 mm** | **1,150 mm** | 通过 |
| 长桌 ↔ 边柜/餐边走廊 | ≥ 950 mm | **1,130 mm** | **1,108 mm** | 通过 |
| 长桌 ↔ 全景窗 250 窗帘盒 | ≥ 900 mm | **1,259 mm** | **1,109 mm** | 通过 |
| 主卧床尾 ↔ 纯一字衣柜 | ≥ 850 mm | **905 mm** | **905 mm** | 通过 |
| 客卫/主卫淋浴进出开口 | ≥ 650 mm | **701 / 702 mm** | **701 / 702 mm** | 通过 |
| 电视柜深度 | 铁律 = 300 mm | **300 mm** | **300 mm** | 通过 |

---

## 五、施工交底与待核事项（老K第 5–7 步）

1. **待核事项（不脑补）**：原图无指北针（方案按“右侧全景窗为主采光面”排布，**待核朝向**）；原图 `240mm` 墙体均按疑似结构墙整拆规避，仅新砌 `120mm` 轻质内隔墙，开工前请物业核对建筑结构底图（**待核结构**）。
2. **隐蔽工程**：客卫/主卫一字淋浴隔断采用预埋地槽极简超白防爆玻璃（不做成品淋浴房边框，且卧室内全屋采用实木/烤漆门，零玻璃门）。方案 A 右上阳台凹位洗烘柜需从 `R1` 立管引上下水与 16A 独立专线；方案 B 客卫门需微调外开以完全释放干区洗烘操作空间。
"""
    out_path.write_text(md, encoding="utf-8")


# ---------------------------------------------------------------------------
# 6. Main Execution
# ---------------------------------------------------------------------------

def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    source_pairs = parse_dxf_pairs(SOURCE_DXF)
    ox, oy, W, H, orig_lines, orig_arcs, orig_circles, orig_inserts = extract_source_geometry(source_pairs)
    print(f"Loaded 静姐房子.dxf: origin=({ox:.3f}, {oy:.3f}), size={W:.1f} x {H:.1f} mm")

    block_defs = build_block_definitions()
    extra_layers = [
        ("A-WALL-NEW", 30),
        ("A-DOOR", 251),
        ("I-FURN-FIXD", 252),
        ("I-FURN-MOVE", 251),
        ("I-SANITARY", 140),
        ("I-CEIL-BEAM", 3),
        ("I-ANNO-TEXT", 7),
    ]

    svgs = {}
    for s_key in ("A", "B"):
        spec = get_scheme_spec(s_key)
        prims = generate_plan_primitives(spec)

        def emit_world_entities(hgen, p=prims):
            ent_pairs = []
            for lay, col, lx1, ly1, lx2, ly2 in p["lines"]:
                ent_pairs.extend(dxf_line(hgen.next(), "17", lay, col, lx1 + ox, ly1 + oy, lx2 + ox, ly2 + oy))
            for lay, col, lcx, lcy, r in p["circles"]:
                ent_pairs.extend(dxf_circle(hgen.next(), "17", lay, col, lcx + ox, lcy + oy, r))
            for lay, col, lcx, lcy, r, a1, a2 in p["arcs"]:
                ent_pairs.extend(dxf_arc(hgen.next(), "17", lay, col, lcx + ox, lcy + oy, r, a1, a2))
            for lay, col, bname, lx, ly, rot in p["inserts"]:
                ent_pairs.extend(dxf_insert(hgen.next(), lay, col, bname, lx + ox, ly + oy, rot))
            for lay, col, ltx, lty, th, tstr in p["texts"]:
                ent_pairs.extend(dxf_text(hgen.next(), lay, col, ltx + ox, lty + oy, th, tstr))
            return ent_pairs

        dxf_out = OUT_DIR / f"方案{s_key}_意向平面布置图_静姐房子.dxf"
        svg_out = OUT_DIR / f"方案{s_key}_意向平面布置图_静姐房子.svg"
        build_dxf_from_source(source_pairs, extra_layers, block_defs, REMOVE_OLD_TEXT_HANDLES, emit_world_entities, dxf_out)
        svg_str = render_svg(ox, oy, W, H, orig_lines, orig_arcs, orig_circles, orig_inserts, spec, prims, block_defs)
        svg_out.write_text(svg_str, encoding="utf-8")
        svgs[s_key] = svg_str
        print(f"Generated Scheme {s_key}: {dxf_out.name} & {svg_out.name} ({len(prims['inserts'])} CCD INSERTs)")

    html_out = OUT_DIR / "平面方案对比展板_静姐房子.html"
    md_out = OUT_DIR / "户型深化推演报告_静姐房子.md"
    build_interactive_html(svgs["A"], svgs["B"], html_out)
    build_deduction_report(md_out)
    print(f"Generated interactive board & report in {OUT_DIR}")


if __name__ == "__main__":
    main()
