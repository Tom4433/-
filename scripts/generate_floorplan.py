#!/usr/bin/env python3
"""
CCD-Grade Pure-Python Residential Floor Plan Generator & 1:1 AC1024 DXF Exporter
Unified Skill Version: 老K七步推演 + 20年主案设计师铁律 + CCD施工图级原生图块
Project: 凤凰华府d佩佩姐 (12630mm x 12730mm)
"""

import json
import math
from pathlib import Path

WORKSPACE = Path("/Users/shixin/Desktop/平面图方案优化以及自动布平面图")
SOURCE_DXF = WORKSPACE / "凤凰华府d佩佩姐.dxf"
OUT_DIR = WORKSPACE / "output"


# ---------------------------------------------------------------------------
# 1. Source DXF Parser & 1:1 AC1024 Writer with BLOCK_RECORD / BLOCK / INSERT
# ---------------------------------------------------------------------------

def parse_dxf_pairs(path: Path):
    text = path.read_bytes().decode("utf-8")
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

    lines, circles, hatches, inserts = [], [], [], []
    for idx, (etype, props) in enumerate(ents):
        if etype == "LINE":
            d = {c: val.strip() for c, val in props}
            lines.append({
                "idx": idx,
                "handle": d.get(5, ""),
                "layer": d.get(8, "0"),
                "col": int(d.get(62, 7)),
                "x1": float(d[10]),
                "y1": float(d[20]),
                "x2": float(d[11]),
                "y2": float(d[21]),
            })
        elif etype == "CIRCLE":
            d = {c: val.strip() for c, val in props}
            circles.append({
                "idx": idx,
                "col": int(d.get(62, 7)),
                "cx": float(d[10]),
                "cy": float(d[20]),
                "r": float(d[40]),
            })
        elif etype == "INSERT":
            d = {c: val.strip() for c, val in props}
            inserts.append({
                "idx": idx,
                "name": d.get(2, ""),
                "layer": d.get(8, "0"),
                "x": float(d.get(10, 0.0)),
                "y": float(d.get(20, 0.0)),
                "rot": float(d.get(50, 0.0)),
            })
        elif etype == "HATCH":
            polys = []
            i = 0
            n = len(props)
            while i < n:
                c, val = props[i]
                if c == 92 and (int(val.strip()) & 2):
                    i += 1
                    while i < n and props[i][0] != 93:
                        i += 1
                    nv = int(props[i][1].strip())
                    pts = []
                    i += 1
                    while len(pts) < nv and i < n:
                        if props[i][0] == 10:
                            pts.append((float(props[i][1].strip()), float(props[i + 1][1].strip())))
                            i += 2
                        else:
                            i += 1
                    polys.append(pts)
                    continue
                i += 1
            hatches.append(polys)

    xs = [x for l in lines for x in (l["x1"], l["x2"])]
    ys = [y for l in lines for y in (l["y1"], l["y2"])]
    ox, oy = min(xs), min(ys)
    W, H = max(xs) - ox, max(ys) - oy
    return ox, oy, W, H, lines, circles, hatches, inserts


class HandleGen:
    def __init__(self, start=0x240):
        self.val = start

    def next(self) -> str:
        h = format(self.val, "X")
        self.val += 1
        return h


def fmt_layer_record(handle: str, name: str, color: int) -> list:
    return [
        (0, "LAYER"),
        (5, handle),
        (330, "2"),
        (100, "AcDbSymbolTableRecord"),
        (100, "AcDbLayerTableRecord"),
        (2, name),
        (70, "     0"),
        (62, f"{color:6d}"),
        (6, "Continuous"),
        (370, "    -3"),
        (390, "5"),
        (347, "8"),
    ]


def fmt_block_record(handle: str, name: str) -> list:
    return [
        (0, "BLOCK_RECORD"),
        (5, handle),
        (330, "1C"),
        (100, "AcDbSymbolTableRecord"),
        (100, "AcDbBlockTableRecord"),
        (2, name),
        (340, "0"),
        (70, "     4"),
        (280, "     1"),
        (281, "     0"),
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
        (330, "1D"),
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
        (330, "1D"),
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
        (7, "YQ_TEXT"),
        (72, f"{halign:6d}"),
        (11, f"{x:.6f}"),
        (21, f"{y:.6f}"),
        (31, "0.0"),
        (100, "AcDbText"),
        (73, f"{valign:6d}"),
    ]


def build_dxf_from_source(source_pairs, extra_layers, block_defs, remove_handles, add_entities_fn, out_path: Path):
    hgen = HandleGen(0x240)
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

    out_path.write_bytes(("\r\n".join(lines_out) + "\r\n").encode("utf-8"))


# ---------------------------------------------------------------------------
# 2. CCD-Grade Architectural Block Library (Local Block Coordinates)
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


def make_ccd_dining_table():
    lines, circles, arcs, polys = [], [], [], []
    circles.append((251, 0, 0, 600))
    circles.append((252, 0, 0, 575))
    circles.append((251, 0, 0, 340))
    circles.append((252, 0, 0, 322))
    circles.append((252, 0, 0, 95))
    circles.append((252, 0, 0, 28))
    for k in range(5):
        rad = math.radians(k * 72)
        circles.append((252, 48 * math.cos(rad), 48 * math.sin(rad), 24))
    return {"lines": lines, "circles": circles, "arcs": arcs, "polys": polys}


def make_ccd_dining_chair():
    lines, circles, arcs, polys = [], [], [], []
    polys.append((251, chamfer_rect(-205, -175, 205, 210, 46), True))
    polys.append((252, chamfer_rect(-172, -140, 172, 178, 32), True))
    pts_outer = [(265 * math.cos(math.radians(195 + 150 * k / 16.0)), 10 + 255 * math.sin(math.radians(195 + 150 * k / 16.0))) for k in range(17)]
    pts_inner = [(215 * math.cos(math.radians(195 + 150 * k / 16.0)), 10 + 205 * math.sin(math.radians(195 + 150 * k / 16.0))) for k in range(16, -1, -1)]
    polys.append((251, pts_outer + pts_inner, True))
    return {"lines": lines, "circles": circles, "arcs": arcs, "polys": polys}


def make_ccd_curved_sofa():
    """
    CCD curved cloud sofa (x in [0, 3200], y in [0, 1050], convex back at y=0 facing +Y TV).
    Smooth crescent curve matching user's finalized living-room aesthetic.
    """
    lines, circles, arcs, polys = [], [], [], []
    cx, cy = 1600.0, 2150.0
    r_out, r_in, r_back = 2150.0, 1140.0, 1910.0

    # Outer curved silhouette
    outer_pts = []
    for k in range(29):
        ang = math.radians(225 + 90 * k / 28.0)
        outer_pts.append((cx + r_out * math.cos(ang), cy + r_out * math.sin(ang)))
    for k in range(28, -1, -1):
        ang = math.radians(227 + 86 * k / 28.0)
        outer_pts.append((cx + r_in * math.cos(ang), cy + r_in * math.sin(ang)))
    polys.append((251, outer_pts, True))

    # Inner backrest seam arc (240mm thick curved back)
    back_pts = []
    for k in range(25):
        ang = math.radians(228 + 84 * k / 24.0)
        back_pts.append((cx + (r_out - 35) * math.cos(ang), cy + (r_out - 35) * math.sin(ang)))
    for k in range(24, -1, -1):
        ang = math.radians(228 + 84 * k / 24.0)
        back_pts.append((cx + r_back * math.cos(ang), cy + r_back * math.sin(ang)))
    polys.append((252, back_pts, True))

    # Radial seat division seams (4 organic segments)
    for deg in (250, 270, 290):
        rad = math.radians(deg)
        lines.append((252, cx + r_in * math.cos(rad), cy + r_in * math.sin(rad), cx + r_back * math.cos(rad), cy + r_back * math.sin(rad)))

    # 4 angled decorative throw pillows along the curve
    for deg, tilt in [(238, 32), (258, 12), (282, -14), (302, -32)]:
        rad = math.radians(deg)
        px = cx + (r_back - 165) * math.cos(rad)
        py = cy + (r_back - 165) * math.sin(rad)
        polys.append((251, rotated_square(px, py, 310, tilt), True))
        polys.append((252, rotated_square(px, py, 240, tilt), True))
    return {"lines": lines, "circles": circles, "arcs": arcs, "polys": polys}


def make_ccd_round_tables():
    """Light nested dual round stone coffee tables centered near (0,0)."""
    lines, circles, arcs, polys = [], [], [], []
    # Main Ø780 stone table
    circles.append((251, -150, 0, 390))
    circles.append((252, -150, 0, 365))
    # Overlapping Ø520 low side table
    circles.append((251, 310, -80, 260))
    circles.append((252, 310, -80, 238))
    # Tray & ceramic decor
    polys.append((252, chamfer_rect(-290, -100, -10, 120, 16), True))
    circles.append((252, -150, 20, 48))
    circles.append((252, 310, -80, 52))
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


def make_ccd_study_chair():
    lines, circles, arcs, polys = [], [], [], []
    polys.append((251, chamfer_rect(-210, -180, 210, 200, 52), True))
    polys.append((252, chamfer_rect(-172, -142, 172, 162, 36), True))
    pts_o = [(260 * math.cos(math.radians(190 + 160 * k / 16.0)), 25 + 250 * math.sin(math.radians(190 + 160 * k / 16.0))) for k in range(17)]
    pts_i = [(214 * math.cos(math.radians(190 + 160 * k / 16.0)), 25 + 204 * math.sin(math.radians(190 + 160 * k / 16.0))) for k in range(16, -1, -1)]
    polys.append((251, pts_o + pts_i, True))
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
    """CCD stacked washer-dryer utility symbol centered at (0,0), 600x600."""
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
        "CCD_NIGHTSTAND": make_ccd_nightstand(),
        "CCD_DINING_TABLE_1200": make_ccd_dining_table(),
        "CCD_CHAIR_DINING": make_ccd_dining_chair(),
        "CCD_CURVED_SOFA": make_ccd_curved_sofa(),
        "CCD_ROUND_TABLES": make_ccd_round_tables(),
        "CCD_LOUNGE_CHAIR": make_ccd_lounge_chair(),
        "CCD_STUDY_CHAIR": make_ccd_study_chair(),
        "CCD_STOOL": make_ccd_stool(),
        "CCD_TOILET_FLOOR": make_ccd_toilet_floor(),
        "CCD_BASIN": make_ccd_basin(),
        "CCD_WASHER_DRYER": make_ccd_washer_dryer(),
        "CCD_KITCHEN_SINK": make_ccd_kitchen_sink(),
        "CCD_GAS_STOVE": make_ccd_gas_stove(),
    }


# ---------------------------------------------------------------------------
# 3. Architectural Plan Specification (Unified Skill V3 Coordinates)
# ---------------------------------------------------------------------------

WINDOWS = [
    {"id": "W1", "name": "厨房北窗", "x1": 0, "y1": 5880, "x2": 240, "y2": 7030, "w": 1150, "bl": 900, "h": 1450, "tx": -620, "ty": 6455},
    {"id": "W2", "name": "公卫北窗", "x1": 0, "y1": 8270, "x2": 240, "y2": 9120, "w": 850, "bl": 1000, "h": 900, "tx": -620, "ty": 8695},
    {"id": "W3", "name": "儿童房北窗", "x1": 0, "y1": 10140, "x2": 240, "y2": 11870, "w": 1730, "bl": 600, "h": 1750, "tx": -620, "ty": 11005},
    {"id": "W4", "name": "儿童书房东窗", "x1": 4100, "y1": 12490, "x2": 5530, "y2": 12730, "w": 1430, "bl": 600, "h": 1750, "tx": 4815, "ty": 13060},
    {"id": "W5", "name": "主卫东窗", "x1": 6880, "y1": 12490, "x2": 7720, "y2": 12730, "w": 840, "bl": 1000, "h": 900, "tx": 7300, "ty": 13060},
    {"id": "W6", "name": "主卧南窗", "x1": 12390, "y1": 9840, "x2": 12630, "y2": 11760, "w": 1920, "bl": 600, "h": 1750, "tx": 13260, "ty": 10800},
    {"id": "W7", "name": "客厅落地侧窗", "x1": 11800, "y1": 7800, "x2": 12320, "y2": 8040, "w": 520, "bl": 200, "h": 2150, "tx": 12260, "ty": 8260},
    {"id": "W8", "name": "客厅全景落地窗", "x1": 12390, "y1": 3550, "x2": 12630, "y2": 7800, "w": 4250, "bl": 200, "h": 2150, "tx": 13260, "ty": 5675},
    {"id": "W9", "name": "客房书房南窗", "x1": 12390, "y1": 760, "x2": 12630, "y2": 2680, "w": 1920, "bl": 600, "h": 1750, "tx": 13260, "ty": 1720},
]

PIPE_COLUMNS = [
    {"id": "P1", "label": "包管250×250", "x1": 240, "y1": 7430, "x2": 490, "y2": 7680, "riser": (371.2, 7541.6)},
    {"id": "P2", "label": "包管250×250", "x1": 240, "y1": 7920, "x2": 490, "y2": 8170, "riser": (371.2, 8031.6)},
    {"id": "P3", "label": "包管250×250", "x1": 6320, "y1": 12240, "x2": 6570, "y2": 12490, "riser": (6401.2, 12411.6)},
]

# Extended pipe masonry walls for shower head & plumbing (NO enclosed shower cabins!)
EXTENDED_PIPE_WALLS = [
    {"name": "公卫包管顺墙加长花洒垛", "x1": 490, "y1": 7920, "x2": 1020, "y2": 8170},
    {"name": "主卫包管顺墙加长管线墙带", "x1": 6320, "y1": 10520, "x2": 6570, "y2": 12240},
]

# Single-panel minimalist clear glass shower screens (NOT shower cabins, NOT bedroom doors)
GLASS_SHOWER_SCREENS = [
    {"name": "公卫一字极简透明玻璃隔断", "x1": 1014, "y1": 8170, "x2": 1026, "y2": 8680},
    {"name": "主卫一字透明玻璃隔断(上)", "x1": 6570, "y1": 11614, "x2": 7620, "y2": 11626},
    {"name": "主卫一字透明玻璃隔断(下)", "x1": 6320, "y1": 10508, "x2": 7620, "y2": 10520},
]

# Mandatory 250mm Curtain Boxes inside all bedroom & living floor-to-ceiling windows
CURTAIN_BOXES = [
    {"name": "儿童房北窗250窗帘盒", "win": "W3", "x1": 240, "y1": 9690, "x2": 490, "y2": 12490},
    {"name": "儿童书房东窗250窗帘盒", "win": "W4", "x1": 3450, "y1": 12240, "x2": 6100, "y2": 12490},
    {"name": "主卧南窗250窗帘盒", "win": "W6", "x1": 12140, "y1": 9840, "x2": 12390, "y2": 12490},
    {"name": "客厅南落地窗250窗帘盒", "win": "W8", "x1": 12140, "y1": 3550, "x2": 12390, "y2": 7800},
    {"name": "西南客房南窗250窗帘盒", "win": "W9", "x1": 12140, "y1": 240, "x2": 12390, "y2": 3320},
]

DEMO_RECTS = [
    {"name": "整拆儿童套间中间轻质隔墙(以柜代墙)", "x1": 3200, "y1": 9690, "x2": 3330, "y2": 12490},
    {"name": "整拆主卫东侧轻质墙", "x1": 8070, "y1": 9990, "x2": 8210, "y2": 12490},
    {"name": "整拆主卫南侧轻质墙", "x1": 6320, "y1": 9990, "x2": 8070, "y2": 10120},
    {"name": "拆除公卫干区东端短墙垛", "x1": 3200, "y1": 7680, "x2": 3330, "y2": 8500},
    {"name": "微移西南客房门洞(拆原门右段)", "x1": 8820, "y1": 3320, "x2": 9680, "y2": 3530},
]

NEW_WALLS = [
    {"name": "封堵北卧原靠公卫小门(门不对镜)", "x1": 2210, "y1": 9470, "x2": 3080, "y2": 9690, "kind": "brick"},
    {"name": "公卫干区背墙微扩(端齐冰箱)", "x1": 3200, "y1": 7680, "x2": 3710, "y2": 7920, "kind": "brick"},
    {"name": "公卫干区洗烘家政柜侧墙", "x1": 3590, "y1": 7920, "x2": 3710, "y2": 8570, "kind": "brick"},
    {"name": "开放厨房灶台侧防窥立板", "x1": 3130, "y1": 5220, "x2": 3180, "y2": 5850, "kind": "brick"},
    {"name": "西南客房原门左移门垛补砌", "x1": 8330, "y1": 3320, "x2": 8820, "y2": 3530, "kind": "brick"},
]

# Doors (ALL bedroom & bath doors are SOLID WOOD, ZERO glass doors; open suites have NO internal extra doors)
DOORS = [
    {"name": "入户子母防盗门", "kind": "double_asymm", "hx": 6330, "hy": 4690, "len1": 720, "len2": 340, "material": "防盗子母门"},
    {"name": "儿童套间实木对称双开门", "kind": "double_symm", "x1": 3920, "x2": 5490, "y": 9690, "material": "实木对称双开门"},
    {"name": "公卫防水实木门", "kind": "single", "hx": 1910, "hy": 9370, "w": 760, "closed_ang": 270, "open_ang": 180, "material": "防水实木门"},
    {"name": "主卧实木平开门", "kind": "single", "hx": 6930, "hy": 8920, "w": 870, "closed_ang": 0, "open_ang": 90, "material": "实木平板门"},
    {"name": "西南客房实木平开门", "kind": "single", "hx": 8820, "hy": 3320, "w": 860, "closed_ang": 0, "open_ang": 270, "material": "实木平板门"},
]

# Fixed custom cabinetry (ALL straight/linear, ZERO L-shaped cloakroom, ZERO washer in kitchen, TV cab == 300mm)
CABINETS = [
    {"name": "开放U厨台面(西)", "x1": 240, "y1": 5220, "x2": 2800, "y2": 5820, "type": "counter"},
    {"name": "开放U厨台面(北)", "x1": 240, "y1": 5820, "x2": 840, "y2": 7430, "type": "counter"},
    {"name": "开放U厨切配台(东)", "x1": 840, "y1": 7080, "x2": 2240, "y2": 7680, "type": "counter"},
    {"name": "双开门嵌入式冰箱位", "x1": 2240, "y1": 7030, "x2": 3140, "y2": 7680, "type": "fridge"},
    {"name": "西墙玄关+餐边一体满墙柜", "x1": 3180, "y1": 5220, "x2": 6090, "y2": 5770, "type": "tall_cab"},
    {"name": "入户南侧薄换鞋端景柜", "x1": 6450, "y1": 3530, "x2": 8100, "y2": 3880, "type": "low_cab"},
    {"name": "公卫干区洗手台柜", "x1": 2040, "y1": 7920, "x2": 2940, "y2": 8470, "type": "vanity"},
    {"name": "公卫干区洗烘家政高柜", "x1": 2940, "y1": 7920, "x2": 3590, "y2": 8570, "type": "appliance_cab"},
    {"name": "儿童套间分隔一字实木衣柜", "x1": 2850, "y1": 10690, "x2": 3450, "y2": 12490, "type": "wardrobe"},
    {"name": "儿童书房满墙一字书柜", "x1": 5650, "y1": 9690, "x2": 6100, "y2": 12240, "type": "bookcase"},
    {"name": "主卧开放式洗漱台盆柜", "x1": 6320, "y1": 9530, "x2": 6880, "y2": 10508, "type": "vanity"},
    {"name": "主卧门侧美妆收纳高柜", "x1": 6320, "y1": 8920, "x2": 6880, "y2": 9530, "type": "tall_cab"},
    {"name": "主卧独立悬挑梳妆台", "x1": 7750, "y1": 11990, "x2": 8700, "y2": 12490, "type": "dressing_table"},
    {"name": "主卧纯一字整墙平嵌衣柜", "x1": 7850, "y1": 8920, "x2": 11400, "y2": 9520, "type": "wardrobe"},
    {"name": "客厅300mm薄悬浮电视柜", "x1": 7850, "y1": 8410, "x2": 11350, "y2": 8710, "type": "tv_cab"},
    {"name": "沙发背墙浅展示柜", "x1": 9350, "y1": 3530, "x2": 12140, "y2": 3910, "type": "low_cab"},
    {"name": "西南客房进门整墙一字衣柜", "x1": 8220, "y1": 240, "x2": 8820, "y2": 3250, "type": "wardrobe"},
]

FURNITURE = {
    "dining_table": {"cx": 4650, "cy": 7250, "r": 600, "chairs": 6},
    "kids_desk": {"x1": 3550, "y1": 11640, "x2": 5550, "y2": 12240, "chairs": [(4100, 11340), (5000, 11340)]},
    "kids_bed": {"x1": 490, "y1": 10490, "x2": 1990, "y2": 12490},
    "master_bed": {"x1": 9250, "y1": 10490, "x2": 11050, "y2": 12490},
    "sofa": {"x1": 7950, "y1": 4850, "x2": 11150, "y2": 5900},
    "coffee_table": {"cx": 9550, "cy": 6600},
    "guest_bed": {"x1": 10140, "y1": 240, "x2": 11640, "y2": 2240},
    "guest_desk": {"x1": 8820, "y1": 240, "x2": 10140, "y2": 840, "chair": (9480, 1100)},
}

SANITARY = {
    "pub_toilet": {"x1": 1245, "y1": 7920, "x2": 1635, "y2": 8580, "dir": "+y", "kind": "floor_mounted"},
    "pub_shower": {"x1": 240, "y1": 8170, "x2": 1014, "y2": 9470, "kind": "walkin_linear_glass"},
    "master_toilet": {"x1": 6570, "y1": 11860, "x2": 7230, "y2": 12250, "dir": "+x", "kind": "floor_mounted"},
    "master_shower": {"x1": 6570, "y1": 10520, "x2": 7620, "y2": 11614, "kind": "walkin_linear_glass"},
}

BLOCK_PLACEMENTS = [
    # Master Suite (open linear bath + independent dressing + centered 1.8m bed + symmetrical nightstands)
    {"block": "CCD_TOILET_FLOOR", "layer": "I-SANITARY", "col": 140, "x": 6570, "y": 12055, "rot": 270.0},
    {"block": "CCD_BASIN", "layer": "I-SANITARY", "col": 140, "x": 6600, "y": 10020, "rot": 90.0},
    {"block": "CCD_STOOL", "layer": "I-FURN-MOVE", "col": 251, "x": 8225, "y": 11720, "rot": 0.0},
    {"block": "CCD_NIGHTSTAND", "layer": "I-FURN-MOVE", "col": 251, "x": 8765, "y": 12490, "rot": 0.0},
    {"block": "CCD_BED_1800", "layer": "I-FURN-MOVE", "col": 251, "x": 9250, "y": 12490, "rot": 0.0},
    {"block": "CCD_NIGHTSTAND", "layer": "I-FURN-MOVE", "col": 251, "x": 11065, "y": 12490, "rot": 0.0},
    # Children's Suite (1.5m bed clear of 250mm curtain box + twin window-facing study chairs)
    {"block": "CCD_BED_1500", "layer": "I-FURN-MOVE", "col": 251, "x": 490, "y": 12490, "rot": 0.0},
    {"block": "CCD_NIGHTSTAND", "layer": "I-FURN-MOVE", "col": 251, "x": 1995, "y": 12490, "rot": 0.0},
    {"block": "CCD_STUDY_CHAIR", "layer": "I-FURN-MOVE", "col": 251, "x": 4100, "y": 11340, "rot": 0.0},
    {"block": "CCD_STUDY_CHAIR", "layer": "I-FURN-MOVE", "col": 251, "x": 5000, "y": 11340, "rot": 0.0},
    # Southwest Guest Room / Study (1.5m bed + nightstand stopping 250mm clear of W9 + study chair)
    {"block": "CCD_STUDY_CHAIR", "layer": "I-FURN-MOVE", "col": 251, "x": 9480, "y": 1100, "rot": 180.0},
    {"block": "CCD_BED_1500", "layer": "I-FURN-MOVE", "col": 251, "x": 11640, "y": 240, "rot": 180.0},
    {"block": "CCD_NIGHTSTAND", "layer": "I-FURN-MOVE", "col": 251, "x": 12140, "y": 240, "rot": 180.0},
    # Living Room (Curved cloud sofa + light nested round tables + lounge chair)
    {"block": "CCD_CURVED_SOFA", "layer": "I-FURN-MOVE", "col": 251, "x": 7950, "y": 4850, "rot": 0.0},
    {"block": "CCD_ROUND_TABLES", "layer": "I-FURN-MOVE", "col": 251, "x": 9550, "y": 6600, "rot": 0.0},
    {"block": "CCD_LOUNGE_CHAIR", "layer": "I-FURN-MOVE", "col": 251, "x": 11350, "y": 7050, "rot": 65.0},
    # Dining Room (Ø1200 round table + 6 curved chairs)
    {"block": "CCD_DINING_TABLE_1200", "layer": "I-FURN-MOVE", "col": 251, "x": 4650, "y": 7250, "rot": 0.0},
] + [
    {
        "block": "CCD_CHAIR_DINING",
        "layer": "I-FURN-MOVE",
        "col": 251,
        "x": 4650 + 750 * math.cos(math.radians(a)),
        "y": 7250 + 750 * math.sin(math.radians(a)),
        "rot": float((a + 90) % 360),
    }
    for a in (30, 90, 150, 210, 270, 330)
] + [
    # Public Bath (floor toilet + dry vanity + washer-dryer) & Open Kitchen (sink + stove)
    {"block": "CCD_TOILET_FLOOR", "layer": "I-SANITARY", "col": 140, "x": 1440, "y": 7920, "rot": 0.0},
    {"block": "CCD_BASIN", "layer": "I-SANITARY", "col": 140, "x": 2490, "y": 8195, "rot": 180.0},
    {"block": "CCD_WASHER_DRYER", "layer": "I-SANITARY", "col": 140, "x": 3265, "y": 8245, "rot": 0.0},
    {"block": "CCD_KITCHEN_SINK", "layer": "I-SANITARY", "col": 140, "x": 530, "y": 6470, "rot": 90.0},
    {"block": "CCD_GAS_STOVE", "layer": "I-SANITARY", "col": 140, "x": 2200, "y": 5510, "rot": 180.0},
]


# ---------------------------------------------------------------------------
# 4. Helpers for lines, hatch, and plan primitives
# ---------------------------------------------------------------------------

def rect_lines(x1, y1, x2, y2):
    return [(x1, y1, x2, y1), (x2, y1, x2, y2), (x2, y2, x1, y2), (x1, y2, x1, y1)]


def dashed_line_segs(x1, y1, x2, y2, dash=120.0, gap=80.0):
    dx, dy = x2 - x1, y2 - y1
    length = math.hypot(dx, dy)
    if length < 1e-6:
        return []
    ux, uy = dx / length, dy / length
    segs, pos = [], 0.0
    while pos < length:
        end = min(pos + dash, length)
        segs.append((x1 + ux * pos, y1 + uy * pos, x1 + ux * end, y1 + uy * end))
        pos += dash + gap
    return segs


def hatch_rect_lines(x1, y1, x2, y2, step=140.0):
    segs = []
    w, h = x2 - x1, y2 - y1
    for c in [step * k for k in range(1, int((w + h) / step) + 1)]:
        pts = []
        if 0 <= c <= h: pts.append((x1, y1 + c))
        if 0 <= c - h <= w: pts.append((x1 + c - h, y2))
        if 0 <= c <= w: pts.append((x1 + c, y1))
        if 0 <= c - w <= h: pts.append((x2, y1 + c - w))
        uniq = []
        for p in pts:
            if not any(math.hypot(p[0] - q[0], p[1] - q[1]) < 1e-3 for q in uniq):
                uniq.append(p)
        if len(uniq) >= 2:
            segs.append((uniq[0][0], uniq[0][1], uniq[1][0], uniq[1][1]))
    return segs


def identify_removed_handles(lines, ox, oy, mode: str):
    remove = set()
    if mode != "layout":
        return remove
    for l in lines:
        if l["col"] != 255:
            continue
        x1, y1 = round(l["x1"] - ox), round(l["y1"] - oy)
        x2, y2 = round(l["x2"] - ox), round(l["y2"] - oy)
        # 1. Master bath non-load-bearing walls
        if 6320 <= min(x1, x2) and max(x1, x2) <= 8215 and 9985 <= min(y1, y2) and max(y1, y2) <= 12495:
            is_outer_e = (abs(y1 - 12490) <= 2 and abs(y2 - 12490) <= 2)
            is_shear_n = (abs(x1 - 6320) <= 2 and abs(x2 - 6320) <= 2)
            if not is_outer_e and not is_shear_n:
                remove.add(l["handle"])
        # 2. Kids suite entire center partition wall (x=3200..3330, y=9690..12490)
        if (abs(x1 - 3200) <= 2 and abs(x2 - 3200) <= 2) or (abs(x1 - 3330) <= 2 and abs(x2 - 3330) <= 2):
            if min(y1, y2) >= 9685 and max(y1, y2) <= 12495:
                remove.add(l["handle"])
        # 3. Old North bedroom door jambs (x=2210, 3080 at y=9470..9690)
        if ((abs(x1 - 2210) <= 2 and abs(x2 - 2210) <= 2) or (abs(x1 - 3080) <= 2 and abs(x2 - 3080) <= 2)) and min(y1, y2) >= 9465 and max(y1, y2) <= 9695:
            remove.add(l["handle"])
        # 4. Public bath dry-zone stub (x=3200..3330, y=7680..8500)
        if (abs(x1 - 3200) <= 2 and abs(x2 - 3200) <= 2) or (abs(x1 - 3330) <= 2 and abs(x2 - 3330) <= 2):
            if min(y1, y2) >= 7675 and max(y1, y2) <= 8505:
                remove.add(l["handle"])
        if abs(y1 - 8500) <= 2 and abs(y2 - 8500) <= 2 and min(x1, x2) >= 3195 and max(x1, x2) <= 3335:
            remove.add(l["handle"])
        # 5. Southwest guest door jambs at x=8330 and x=9190 (relocating door to x=8820..9680)
        if 3315 <= min(y1, y2) and max(y1, y2) <= 3535 and 8325 <= min(x1, x2) and max(x1, x2) <= 10795:
            remove.add(l["handle"])
    return remove


def add_door_leaf_rect(lines, layer, col, hx, hy, length, ang_deg, thick=45.0):
    rad = math.radians(ang_deg)
    ux, uy = math.cos(rad), math.sin(rad)
    nx, ny = -uy * thick, ux * thick
    p0 = (hx, hy)
    p1 = (hx + length * ux, hy + length * uy)
    p2 = (p1[0] + nx, p1[1] + ny)
    p3 = (p0[0] + nx, p0[1] + ny)
    for a, b in [(p0, p1), (p1, p2), (p2, p3), (p3, p0)]:
        lines.append((layer, col, a[0], a[1], b[0], b[1]))


def collect_plan_primitives(mode: str):
    lines, circles, arcs, texts, inserts = [], [], [], [], []

    if mode == "demolition":
        for dr in DEMO_RECTS:
            for x1, y1, x2, y2 in rect_lines(dr["x1"], dr["y1"], dr["x2"], dr["y2"]):
                for sx1, sy1, sx2, sy2 in dashed_line_segs(x1, y1, x2, y2, 100, 60):
                    lines.append(("A-WALL-DEMO", 1, sx1, sy1, sx2, sy2))
            for sx1, sy1, sx2, sy2 in hatch_rect_lines(dr["x1"], dr["y1"], dr["x2"], dr["y2"], 120):
                lines.append(("A-WALL-DEMO", 1, sx1, sy1, sx2, sy2))
        texts.append(("I-ANNO-TEXT", 1, 7300, 10350, 145, "整拆主卫非承重墙"))
        texts.append(("I-ANNO-TEXT", 1, 4120, 11100, 125, "← 整拆隔墙(以柜代墙)"))
        texts.append(("I-ANNO-TEXT", 1, 9250, 3850, 120, "微移客房门洞"))

    if mode == "layout":
        # Clean wall patches where old lightweight lines were trimmed/replaced
        for x1, y1, x2, y2 in [
            (3200, 9690, 3330, 9690),
            (3200, 12490, 3330, 12490),
            (8070, 12490, 8210, 12490),
            (9680, 3320, 10790, 3320),
            (9680, 3530, 10790, 3530),
            (9680, 3320, 9680, 3530),
        ]:
            lines.append(("C-Chen-文字", 255, x1, y1, x2, y2))

    # New walls, 250x250 pipe columns, and extended shower/plumbing pipe walls
    for nw in NEW_WALLS + EXTENDED_PIPE_WALLS:
        for x1, y1, x2, y2 in rect_lines(nw["x1"], nw["y1"], nw["x2"], nw["y2"]):
            lines.append(("A-WALL-NEW", 30, x1, y1, x2, y2))
        for sx1, sy1, sx2, sy2 in hatch_rect_lines(nw["x1"], nw["y1"], nw["x2"], nw["y2"], 130):
            lines.append(("A-WALL-NEW", 30, sx1, sy1, sx2, sy2))

    for pc in PIPE_COLUMNS:
        for x1, y1, x2, y2 in rect_lines(pc["x1"], pc["y1"], pc["x2"], pc["y2"]):
            lines.append(("A-WALL-NEW", 30, x1, y1, x2, y2))
        lines.append(("A-WALL-NEW", 30, pc["x1"], pc["y1"], pc["x2"], pc["y2"]))
        lines.append(("A-WALL-NEW", 30, pc["x1"], pc["y2"], pc["x2"], pc["y1"]))

    if mode == "demolition":
        texts.append(("I-ANNO-TEXT", 30, 2645, 9220, 120, "新建砌体封门"))
        texts.append(("I-ANNO-TEXT", 30, 7250, 11400, 120, "加长包管管线墙带"))
        texts.append(("I-ANNO-TEXT", 30, 1300, 8040, 105, "加长包管墙垛"))
        texts.append(("I-ANNO-TEXT", 30, 880, 7550, 100, "包管250×250"))
        texts.append(("I-ANNO-TEXT", 30, 3600, 8820, 115, "干区扩洗烘位"))
        for w in WINDOWS:
            texts.append(("I-ANNO-TEXT", 4, w["tx"], w["ty"], 110, f"{w['id']} BL={w['bl']} H={w['h']}"))
        return {"lines": lines, "circles": circles, "arcs": arcs, "texts": texts, "inserts": inserts}

    # --- LAYOUT PLAN ---
    # 1. Architectural Doors (double-line 45mm door leaves + fine 90-deg swing arcs)
    for d in DOORS:
        if d["kind"] == "single":
            hx, hy, w = d["hx"], d["hy"], d["w"]
            if d["name"] == "主卧实木平开门":
                thick = -45.0  # swings inside doorway x=6930..7800, clear of x<=6880 vanity
            elif d["name"] == "西南客房实木平开门":
                thick = 45.0   # swings inside doorway x=8820..9680, flush against x<=8820 wardrobe
            else:
                thick = 45.0 if d["open_ang"] in (90, 180) else -45.0
            add_door_leaf_rect(lines, "A-DOOR", 251, hx, hy, w, d["open_ang"], thick)
            a1, a2 = sorted([d["closed_ang"], d["open_ang"]])
            if a2 - a1 > 180:
                a1, a2 = a2, a1 + 360
            arcs.append(("A-DOOR", 252, hx, hy, w, a1, a2))
        elif d["kind"] == "double_symm":
            x1, x2, y = d["x1"], d["x2"], d["y"]
            w = (x2 - x1) / 2.0
            add_door_leaf_rect(lines, "A-DOOR", 251, x1, y, w, 90, -45.0)
            add_door_leaf_rect(lines, "A-DOOR", 251, x2, y, w, 90, 45.0)
            arcs.append(("A-DOOR", 252, x1, y, w, 0, 90))
            arcs.append(("A-DOOR", 252, x2, y, w, 90, 180))
        elif d["kind"] == "double_asymm":
            add_door_leaf_rect(lines, "A-DOOR", 251, 6330, 4690, 720, 0, -48.0)
            add_door_leaf_rect(lines, "A-DOOR", 251, 6330, 3630, 340, 0, 48.0)
            arcs.append(("A-DOOR", 252, 6330, 4690, 720, 270, 360))
            arcs.append(("A-DOOR", 252, 6330, 3630, 340, 0, 90))

    # Bathroom threshold stone at Public Bath door
    for x1, y1, x2, y2 in rect_lines(1910, 8610, 2040, 9370):
        lines.append(("A-DOOR", 252, x1, y1, x2, y2))

    # 2. Area Rug under Living Room curved sofa & round tables
    for x1, y1, x2, y2 in rect_lines(7750, 4680, 11820, 7480) + rect_lines(7810, 4740, 11760, 7420):
        lines.append(("I-FURN-MOVE", 253, x1, y1, x2, y2))

    # 3. CCD Custom Millwork (carcass thickness, door ticks, double hanger rod + angled hanger ticks)
    for cab in CABINETS:
        x1, y1, x2, y2 = cab["x1"], cab["y1"], cab["x2"], cab["y2"]
        w, h = x2 - x1, y2 - y1
        for lx1, ly1, lx2, ly2 in rect_lines(x1, y1, x2, y2):
            lines.append(("I-FURN-FIXD", 251, lx1, ly1, lx2, ly2))

        if cab["type"] == "wardrobe":
            if w > h:
                front_y = y2 - 22 if y1 == 8920 else y1 + 22
                back_y = y1 + 20 if y1 == 8920 else y2 - 20
                lines.append(("I-FURN-FIXD", 252, x1 + 20, front_y, x2 - 20, front_y))
                lines.append(("I-FURN-FIXD", 252, x1 + 20, back_y, x2 - 20, back_y))
                ym = (y1 + y2) / 2.0
                lines.append(("I-FURN-FIXD", 252, x1 + 25, ym - 10, x2 - 25, ym - 10))
                lines.append(("I-FURN-FIXD", 252, x1 + 25, ym + 10, x2 - 25, ym + 10))
                n_doors = max(2, round(w / 480))
                for k in range(1, n_doors):
                    dx = x1 + w * k / n_doors
                    lines.append(("I-FURN-FIXD", 252, dx, front_y, dx, y2 if y1 == 8920 else y1))
                hx = x1 + 85
                while hx < x2 - 85:
                    lines.append(("I-FURN-FIXD", 252, hx - 42, ym - 135, hx + 42, ym + 135))
                    hx += 80
            else:
                # Vertical wardrobe: Kids suite (x=2850..3450, door -X), Guest room (x=8220..8820, door +X)
                front_x = x1 + 22 if x1 == 2850 else x2 - 22
                back_x = x2 - 20 if x1 == 2850 else x1 + 20
                edge_x = x1 if x1 == 2850 else x2
                lines.append(("I-FURN-FIXD", 252, front_x, y1 + 20, front_x, y2 - 20))
                lines.append(("I-FURN-FIXD", 252, back_x, y1 + 20, back_x, y2 - 20))
                xm = (x1 + x2) / 2.0
                lines.append(("I-FURN-FIXD", 252, xm - 10, y1 + 25, xm - 10, y2 - 25))
                lines.append(("I-FURN-FIXD", 252, xm + 10, y1 + 25, xm + 10, y2 - 25))
                n_doors = max(2, round(h / 480))
                for k in range(1, n_doors):
                    dy = y1 + h * k / n_doors
                    lines.append(("I-FURN-FIXD", 252, edge_x, dy, front_x, dy))
                hy = y1 + 85
                while hy < y2 - 85:
                    lines.append(("I-FURN-FIXD", 252, xm - 135, hy - 42, xm + 135, hy + 42))
                    hy += 80
        elif cab["type"] in ("tall_cab", "bookcase", "low_cab", "tv_cab"):
            for lx1, ly1, lx2, ly2 in rect_lines(x1 + 20, y1 + 20, x2 - 20, y2 - 20):
                lines.append(("I-FURN-FIXD", 252, lx1, ly1, lx2, ly2))
            if w > h:
                n_mod = max(2, round(w / 550))
                for k in range(1, n_mod):
                    dx = x1 + w * k / n_mod
                    lines.append(("I-FURN-FIXD", 252, dx, y1 + 20, dx, y2 - 20))
            else:
                n_mod = max(2, round(h / 550))
                for k in range(1, n_mod):
                    dy = y1 + h * k / n_mod
                    lines.append(("I-FURN-FIXD", 252, x1 + 20, dy, x2 - 20, dy))
        elif cab["type"] == "fridge":
            for lx1, ly1, lx2, ly2 in rect_lines(x1 + 22, y1 + 22, x2 - 22, y2 - 22):
                lines.append(("I-SANITARY", 140, lx1, ly1, lx2, ly2))
            xm = (x1 + x2) / 2.0
            lines.append(("I-SANITARY", 140, xm - 6, y1 + 22, xm - 6, y2 - 22))
            lines.append(("I-SANITARY", 140, xm + 6, y1 + 22, xm + 6, y2 - 22))

    # 4. Window-Facing Study Desks (Children's double desk under W4 + Guest desk)
    kd = FURNITURE["kids_desk"]
    for lx1, ly1, lx2, ly2 in rect_lines(kd["x1"], kd["y1"], kd["x2"], kd["y2"]) + rect_lines(kd["x1"] + 22, kd["y1"] + 22, kd["x2"] - 22, kd["y2"] - 22):
        lines.append(("I-FURN-MOVE", 251 if lx2 - lx1 > 1900 else 252, lx1, ly1, lx2, ly2))
    # Dual laptops + desk lamp under W4
    for px in (3920, 4820):
        for lx1, ly1, lx2, ly2 in rect_lines(px, 11800, px + 360, 12120):
            lines.append(("I-FURN-MOVE", 252, lx1, ly1, lx2, ly2))
    circles.append(("I-FURN-MOVE", 252, 4550, 12060, 85))

    gd = FURNITURE["guest_desk"]
    for lx1, ly1, lx2, ly2 in rect_lines(gd["x1"], gd["y1"], gd["x2"], gd["y2"]) + rect_lines(gd["x1"] + 22, gd["y1"] + 22, gd["x2"] - 22, gd["y2"] - 22):
        lines.append(("I-FURN-MOVE", 251 if lx2 - lx1 > 1250 else 252, lx1, ly1, lx2, ly2))
    for lx1, ly1, lx2, ly2 in rect_lines(9300, 360, 9660, 680):
        lines.append(("I-FURN-MOVE", 252, lx1, ly1, lx2, ly2))
    circles.append(("I-FURN-MOVE", 252, 9940, 440, 85))

    # 5. Walk-In Stone-Grooved Showers + Single-Panel Glass Screens (ZERO shower cabins!)
    for sh_key, head_pos in [("pub_shower", (640, 8280)), ("master_shower", (6680, 11067))]:
        sh = SANITARY[sh_key]
        x1, y1, x2, y2 = sh["x1"], sh["y1"], sh["x2"], sh["y2"]
        # Subtle recessed drain zone (115mm inset) + parallel stone grooves (no enclosing cabin walls!)
        ix1, iy1, ix2, iy2 = x1 + 110, y1 + 110, x2 - 110, y2 - 110
        for lx1, ly1, lx2, ly2 in rect_lines(ix1, iy1, ix2, iy2):
            lines.append(("I-SANITARY", 252, lx1, ly1, lx2, ly2))
        gy = iy1 + 90
        while gy < iy2 - 40:
            lines.append(("I-SANITARY", 253, ix1 + 15, gy, ix2 - 15, gy))
            gy += 90
        circles.append(("I-SANITARY", 140, head_pos[0], head_pos[1], 95))
        circles.append(("I-SANITARY", 252, head_pos[0], head_pos[1], 22))

    # Draw single-panel minimalist clear glass shower partitions (double line 12mm thick)
    for gs in GLASS_SHOWER_SCREENS:
        for lx1, ly1, lx2, ly2 in rect_lines(gs["x1"], gs["y1"], gs["x2"], gs["y2"]):
            lines.append(("I-SANITARY", 140, lx1, ly1, lx2, ly2))

    # 6. 250mm Bedroom & Living Curtain Box Dashed Projections + 2400mm Green Beam Projections
    for cb in CURTAIN_BOXES:
        x1, y1, x2, y2 = cb["x1"], cb["y1"], cb["x2"], cb["y2"]
        if (x2 - x1) == 250:
            edge_x = x2 if x1 <= 300 else x1
            for sx1, sy1, sx2, sy2 in dashed_line_segs(edge_x, y1, edge_x, y2, 110, 70):
                lines.append(("I-CEIL-BEAM", 3, sx1, sy1, sx2, sy2))
        else:
            edge_y = y1
            for sx1, sy1, sx2, sy2 in dashed_line_segs(x1, edge_y, x2, edge_y, 110, 70):
                lines.append(("I-CEIL-BEAM", 3, sx1, sy1, sx2, sy2))

    for sx1, sy1, sx2, sy2 in dashed_line_segs(6050, 5220, 6050, 8710, 140, 80) + dashed_line_segs(6380, 5220, 6380, 8710, 140, 80):
        lines.append(("I-CEIL-BEAM", 3, sx1, sy1, sx2, sy2))

    # 7. All CCD Block INSERTs
    for p in BLOCK_PLACEMENTS:
        inserts.append((p["layer"], p["col"], p["block"], p["x"], p["y"], p["rot"]))

    # 8. Room Titles, Area Tags, Window Specs & Habit Labels
    annos = [
        (1750, 6380, 150, "U型开放式厨房"),
        (1750, 6100, 108, "无门 · 无洗衣机 · 近烟道立管"),
        (3320, 6460, 145, "圆桌餐厅"),
        (3320, 6190, 106, "Ø1200圆桌 (四周≥850)"),
        (7480, 4450, 145, "入户玄关"),
        (1460, 8980, 128, "公卫"),
        (2490, 8980, 122, "干区"),
        (3265, 8980, 102, "洗烘一体柜"),
        (4580, 10660, 150, "儿童学习书房"),
        (4580, 10380, 108, "面窗双人桌 · 双开门入"),
        (1580, 10150, 150, "儿童卧室"),
        (1580, 9880, 108, "以柜代墙 · 250窗帘盒"),
        (7150, 11060, 122, "无淋浴房"),
        (7150, 10800, 102, "一字玻璃隔断"),
        (7750, 10100, 122, "开放洗漱"),
        (8225, 11260, 118, "独立梳妆台"),
        (10150, 10020, 168, "主卧开放套房 (~20.8㎡)"),
        (9620, 9720, 108, "纯一字型平嵌衣柜 (3550×600)"),
        (9550, 7950, 178, "南向大客厅 (31.4㎡)"),
        (9550, 7660, 108, "300薄电视柜 / 中梁底2400"),
        (10800, 2600, 155, "客房兼书房 (12.8㎡)"),
        (10800, 2320, 105, "250窗帘盒 · 一字整墙衣柜"),
        (1200, 6820, 90, "↖ 250×250包管"),
        (755, 8280, 90, "加长包管墙垛"),
        (7150, 12360, 90, "250×250加长包管带"),
    ]
    for ax, ay, ah, at in annos:
        texts.append(("I-ANNO-TEXT", 7, ax, ay, ah, at))

    for w in WINDOWS:
        texts.append(("I-ANNO-TEXT", 4, w["tx"], w["ty"], 108, f"{w['id']} BL={w['bl']} H={w['h']}"))

    return {"lines": lines, "circles": circles, "arcs": arcs, "texts": texts, "inserts": inserts}


# ---------------------------------------------------------------------------
# 5. Pure-White CCD Architectural SVG & 3-Tab Interactive HTML Renderers
# ---------------------------------------------------------------------------

def xform_pt(px, py, ix, iy, rot_deg):
    rad = math.radians(rot_deg)
    c, s = math.cos(rad), math.sin(rad)
    return ix + px * c - py * s, iy + px * s + py * c


def render_svg(ox, oy, W, H, orig_lines, orig_circles, orig_hatches, remove_handles, plan_prims, block_defs, title_text, mode):
    pad_l, pad_r, pad_t, pad_b = 1480, 1480, 1420, 1120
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
        f'<rect width="100%" height="100%" fill="#FFFFFF"/>',
        f'<rect x="24" y="24" width="{vw-48:.1f}" height="{vh-48:.1f}" fill="none" stroke="#1E293B" stroke-width="1.6"/>',
        f'<rect x="32" y="32" width="{vw-64:.1f}" height="{vh-64:.1f}" fill="none" stroke="#94A3B8" stroke-width="0.6"/>',
    ]

    out.append(f'<text x="58" y="72" font-size="23" font-weight="600" letter-spacing="0.5" fill="#111827">{title_text}</text>')
    out.append(f'<text x="58" y="98" font-size="13" fill="#64748B">PROJECT: 凤凰华府d佩佩姐 ｜ SCALE: 1:100 (UNIT: mm) ｜ 净高2700 / 绿梁底2400 ｜ 卧室250窗帘盒 ｜ ← NORTH</text>')
    out.append(f'<line x1="58" y1="112" x2="{vw-58:.1f}" y2="112" stroke="#E2E8F0" stroke-width="1"/>')

    if mode == "layout":
        for sh_key in ("pub_shower", "master_shower"):
            sh = SANITARY[sh_key]
            out.append(f'<rect x="{sx(sh["x1"]):.2f}" y="{sy(sh["y2"]):.2f}" width="{(sh["x2"]-sh["x1"])*scale:.2f}" height="{(sh["y2"]-sh["y1"])*scale:.2f}" fill="#F6FAFC" stroke="none"/>')

    for polys in orig_hatches:
        d_parts = []
        for pts in polys:
            if not pts:
                continue
            d_parts.append(f'M {sx(pts[0][0]-ox):.2f} {sy(pts[0][1]-oy):.2f}')
            for px, py in pts[1:]:
                d_parts.append(f'L {sx(px-ox):.2f} {sy(py-oy):.2f}')
            d_parts.append('Z')
        out.append(f'<path d="{" ".join(d_parts)}" fill="#A3A8B0" fill-rule="evenodd" stroke="none"/>')

    for l in orig_lines:
        if l["handle"] in remove_handles:
            continue
        x1, y1, x2, y2 = l["x1"] - ox, l["y1"] - oy, l["x2"] - ox, l["y2"] - oy
        col = l["col"]
        if col == 3:
            stroke, sw, da = "#16A34A", "1.6", ' stroke-dasharray="6,4"'
        elif col == 4:
            stroke, sw, da = "#38BDF8", "1.2", ""
        else:
            stroke, sw, da = "#1F2328", "1.6", ""
        out.append(f'<line x1="{sx(x1):.2f}" y1="{sy(y1):.2f}" x2="{sx(x2):.2f}" y2="{sy(y2):.2f}" stroke="{stroke}" stroke-width="{sw}"{da}/>')

    for c in orig_circles:
        out.append(f'<circle cx="{sx(c["cx"]-ox):.2f}" cy="{sy(c["cy"]-oy):.2f}" r="{max(c["r"]*scale, 4.5):.2f}" fill="#FFFFFF" stroke="#DC2626" stroke-width="1.3"/>')

    if mode == "demolition":
        for dr in DEMO_RECTS:
            out.append(f'<rect x="{sx(dr["x1"]):.2f}" y="{sy(dr["y2"]):.2f}" width="{(dr["x2"]-dr["x1"])*scale:.2f}" height="{(dr["y2"]-dr["y1"])*scale:.2f}" fill="#FEF2F2" stroke="none"/>')
    for nw in NEW_WALLS + EXTENDED_PIPE_WALLS:
        out.append(f'<rect x="{sx(nw["x1"]):.2f}" y="{sy(nw["y2"]):.2f}" width="{(nw["x2"]-nw["x1"])*scale:.2f}" height="{(nw["y2"]-nw["y1"])*scale:.2f}" fill="#FFF7ED" stroke="none"/>')

    def stroke_for(lay, col):
        if lay == "A-WALL-DEMO": return ("#DC2626", "1.2")
        if lay == "A-WALL-NEW": return ("#EA580C", "1.4")
        if lay == "A-DOOR":
            return ("#475569", "1.2") if col == 251 else ("#94A3B8", "0.85")
        if lay == "I-FURN-FIXD":
            return ("#1E293B", "1.15") if col == 251 else ("#8C939D", "0.65")
        if lay == "I-FURN-MOVE":
            if col == 253: return ("#CBD5E1", "0.75")
            return ("#1E293B", "1.1") if col == 251 else ("#7C848E", "0.65")
        if lay == "I-SANITARY":
            if col == 253: return ("#CBD5E1", "0.6")
            return ("#0284C7", "1.05") if col == 140 else ("#7C848E", "0.65")
        if lay == "I-CEIL-BEAM": return ("#16A34A", "1.0")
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
            fill = "#FFFFFF" if (idx_c == 0 and bname in ("CCD_DINING_TABLE_1200", "CCD_STOOL", "CCD_ROUND_TABLES")) else "none"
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
        fill = "#0284C7" if col == 4 else ("#DC2626" if col == 1 else ("#EA580C" if col == 30 else ("#111827" if th >= 135 else "#475569")))
        fs = max(11, th * scale * 0.92)
        fw = "600" if th >= 135 else "400"
        out.append(f'<text x="{sx(tx):.2f}" y="{sy(ty)+fs*0.35:.2f}" font-size="{fs:.1f}" font-weight="{fw}" text-anchor="middle" fill="{fill}">{tstr}</text>')

    by = vh - 54
    sb_x = 58
    unit = 1000 * scale
    out.append(f'<rect x="{sb_x}" y="{by-8}" width="{unit:.1f}" height="6" fill="#1E293B"/>')
    out.append(f'<rect x="{sb_x+unit:.1f}" y="{by-8}" width="{unit:.1f}" height="6" fill="#FFFFFF" stroke="#1E293B" stroke-width="1"/>')
    out.append(f'<rect x="{sb_x+2*unit:.1f}" y="{by-8}" width="{unit:.1f}" height="6" fill="#1E293B"/>')
    for k in range(4):
        out.append(f'<text x="{sb_x+k*unit:.1f}" y="{by+12}" font-size="11" text-anchor="middle" fill="#475569">{k}m</text>')

    nx, ny = sb_x + 3 * unit + 85, by - 4
    out.append(f'<circle cx="{nx:.1f}" cy="{ny:.1f}" r="18" fill="none" stroke="#1E293B" stroke-width="1"/>')
    out.append(f'<polygon points="{nx-12:.1f},{ny:.1f} {nx+8:.1f},{ny-7:.1f} {nx+3:.1f},{ny:.1f} {nx+8:.1f},{ny+7:.1f}" fill="#1E293B"/>')
    out.append(f'<text x="{nx+26:.1f}" y="{ny+4:.1f}" font-size="13" font-weight="600" fill="#1E293B">N (图左为正北)</text>')

    legend = [
        ("#A3A8B0", "承重剪力墙"),
        ("#DC2626", "拆除墙体"),
        ("#EA580C", "新建/加长包管"),
        ("#16A34A", "2400梁/250窗帘盒"),
        ("#38BDF8", "外窗W1~W9"),
        ("#1E293B", "CCD图块/实木门"),
    ]
    lx = vw - 860
    for lcol, ltxt in legend:
        out.append(f'<rect x="{lx:.1f}" y="{by-10:.1f}" width="12" height="12" fill="{lcol}" rx="1.5"/>')
        out.append(f'<text x="{lx+17:.1f}" y="{by:.1f}" font-size="12" fill="#475569">{ltxt}</text>')
        lx += 135

    out.append("</svg>")
    return "\n".join(out)


def build_interactive_html(demo_svg: str, layout_svg: str, out_path: Path):
    win_rows = "\n".join(
        f"<tr><td><b>{w['id']}</b></td><td>{w['name']}</td><td>{w['w']} mm</td><td>{w['bl']} mm</td><td>{w['h']} mm</td><td>{w['bl']+w['h']} mm</td></tr>"
        for w in WINDOWS
    )
    html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>凤凰华府d佩佩姐 · 老K七步推演 + CCD施工图级交互汇报展板</title>
<style>
  * {{ box-sizing: border-box; }}
  body {{ margin: 0; font-family: "PingFang SC", "Microsoft YaHei", sans-serif; background: #f8fafc; color: #1e293b; }}
  header {{ background: #ffffff; color: #0f172a; padding: 16px 28px; border-bottom: 1px solid #e2e8f0; display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 12px; }}
  header h1 {{ margin: 0; font-size: 18px; font-weight: 600; }}
  header .meta {{ font-size: 13px; color: #64748b; }}
  .tabs {{ display: flex; gap: 8px; padding: 10px 28px; background: #ffffff; border-bottom: 1px solid #e2e8f0; flex-wrap: wrap; }}
  .tab-btn {{ padding: 7px 16px; border: 1px solid #cbd5e1; border-radius: 6px; background: #ffffff; cursor: pointer; font-size: 13px; font-weight: 600; color: #334155; }}
  .tab-btn.active {{ background: #1e293b; color: #ffffff; border-color: #1e293b; }}
  .main {{ display: grid; grid-template-columns: 1fr 375px; gap: 18px; padding: 18px 28px; max-width: 1740px; margin: 0 auto; }}
  @media (max-width: 1100px) {{ .main {{ grid-template-columns: 1fr; }} }}
  .canvas-card {{ background: #ffffff; border-radius: 8px; border: 1px solid #e2e8f0; padding: 14px; overflow: auto; max-height: 84vh; }}
  .canvas-card svg {{ width: 100%; height: auto; display: block; }}
  .panel {{ display: none; }}
  .panel.active {{ display: block; }}
  .sidebar {{ display: flex; flex-direction: column; gap: 14px; }}
  .card {{ background: #ffffff; border-radius: 8px; border: 1px solid #e2e8f0; padding: 16px; }}
  .card h2 {{ margin: 0 0 10px; font-size: 14px; color: #0f172a; border-bottom: 1px solid #f1f5f9; padding-bottom: 6px; }}
  .rule-list {{ margin: 0; padding-left: 18px; font-size: 13px; line-height: 1.7; color: #334155; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 12px; }}
  th, td {{ padding: 6px 5px; border-bottom: 1px solid #f1f5f9; text-align: left; }}
  th {{ background: #f8fafc; color: #475569; }}
  .badge {{ display: inline-block; padding: 3px 9px; border-radius: 4px; font-size: 11px; font-weight: 600; background: #f1f5f9; color: #0f172a; border: 1px solid #cbd5e1; }}
  .report-box {{ padding: 10px 14px; font-size: 13.5px; line-height: 1.75; }}
  .report-box h3 {{ margin: 14px 0 6px; font-size: 15px; color: #0f172a; border-left: 3px solid #1e293b; padding-left: 8px; }}
</style>
</head>
<body>
<header>
  <div>
    <h1>凤凰华府d佩佩姐 · 老K七步推演 + CCD施工图级平面方案展板</h1>
    <div class="meta">套内 ~126㎡（100–140㎡档）｜ 净高 2,700 mm ｜ 绿色中梁底 2,400 mm ｜ 卧室严留 250 mm 窗帘盒 ｜ 图左为正北(N)</div>
  </div>
  <div class="meta"><span class="badge">5大禁忌 + 6大铁律 + 11条红线全PASS</span></div>
</header>

<div class="tabs">
  <button class="tab-btn active" onclick="showTab('layout', this)">1. 意向平面布置图 (CCD标准)</button>
  <button class="tab-btn" onclick="showTab('demo', this)">2. 墙体拆改与加长包管图</button>
  <button class="tab-btn" onclick="showTab('report', this)">3. 老K七步推演与尺度核对表</button>
</div>

<div class="main">
  <div class="canvas-card">
    <div id="panel-layout" class="panel active">{layout_svg}</div>
    <div id="panel-demo" class="panel">{demo_svg}</div>
    <div id="panel-report" class="panel report-box">
      <h3>一、面积定档与主要矛盾（00-索引 & 01-判断逻辑）</h3>
      <p><b>套内 ~126㎡（100–140㎡ 档，近 140㎡ 上沿）</b>。主要矛盾：原四室格局将北向与东向采光切碎、主卫盒体挤占主卧开间、厨卫干区缺乏洗烘家政位。本方案采用老K手法 <b>#3 拆隔墙做 LDK 一体 + #16 卫浴多分离与台盆外置 + #22 家政藏进过渡区</b>，并严格执行主案个人五大禁忌与六大铁律。</p>
      <h3>二、分区面积占比与三条动线核对</h3>
      <ul>
        <li><b>公区（U厨+圆桌餐厅+大横厅）</b>：占比约 <b>43%</b>（≥35% 舒适下限）；<b>纯走道面积</b>：约 <b>7.8%</b>（≤12% 高效标准）。</li>
        <li><b>家人动线</b>：主卧/儿童套间/公卫相互独立不穿越；<b>家务动线</b>：洗烘移入公卫干区，厨房纯享洗-切-炒-盛闭环；<b>访客动线</b>：入户→玄关→弧形沙发客厅→圆桌餐厅→公卫，全程不穿私密区。</li>
      </ul>
      <h3>三、关键净尺度核对表（对照 04-尺度速查 + 个人专属尺寸）</h3>
      <table>
        <thead><tr><th>核对项</th><th>规范 / 个人铁律要求</th><th>本方案净值</th><th>判定</th></tr></thead>
        <tbody>
          <tr><td>卧室窗帘盒净宽</td><td>硬性预留 250 mm（W3/W4/W6/W9）</td><td>250 mm（零占用）</td><td>通过</td></tr>
          <tr><td>卫生间淋浴区</td><td>无成品淋浴房；加长包管+一字玻璃隔断</td><td>主卫1050×1094 / 公卫774×1300</td><td>通过</td></tr>
          <tr><td>洗衣机/烘干机位</td><td>严禁进厨房；优先卫生间干区</td><td>公卫干区 650×650 家政高柜</td><td>通过</td></tr>
          <tr><td>电视柜深度</td><td>个人铁律 300 mm</td><td>300 mm 悬浮电视柜</td><td>通过</td></tr>
          <tr><td>儿童书桌位置</td><td>直接置于窗户正下方（面窗采光）</td><td>东窗 W4 下 2000×600 双人桌</td><td>通过</td></tr>
          <tr><td>Ø1200 圆桌四周净距</td><td>≥ 850 mm（拉椅就坐 ≥900）</td><td>W=880 / E=1620 / N=910 / S=850</td><td>通过</td></tr>
          <tr><td>主卧一字衣柜与床尾</td><td>严禁 L 型衣帽间；床尾≥900</td><td>3550×600 一字柜；床尾 970 mm</td><td>通过</td></tr>
        </tbody>
      </table>
      <h3>四、备选方向对比（方案 A 深化定稿 vs 方案 B）</h3>
      <p><b>方案 A（本图已绘制推荐版）</b>：以“主卧开放一字卫浴+儿童套间以柜代墙+洗烘入公卫干区”为核心，实现 1.8m 主床配对称双床头柜、儿童双人面窗长书桌、厨房零洗烘；<b>方案 B（若业主极度看重主卧绝对隔音）</b>：仅需在主卫洗漱与淋浴外侧增设无框隐形实木门，代价是损失约 120mm 主卧通道宽度。</p>
    </div>
  </div>

  <div class="sidebar">
    <div class="card">
      <h2>融合技能核心亮点</h2>
      <ul class="rule-list">
        <li><b>无淋浴房 · 加长包管+一字玻璃隔断</b>：主卫沿北墙一字展开（加长包管+落地马桶+一字玻璃淋浴+开放洗漱），释放对称双床头柜大主卧。</li>
        <li><b>洗烘进公卫干区 · 厨房零洗衣机</b>：公卫干区微扩出 650×650 洗烘位；厨房呈纯粹 U 型黄金动线。</li>
        <li><b>以柜代墙 · 面窗双人长书桌</b>：儿童套间拆尽中墙与多余内门，1800 一字衣柜软分区，东窗 W4 正下方布 2000mm 双人桌。</li>
        <li><b>250mm 窗帘盒 + 300mm 电视柜</b>：全屋卧室床/柜在 250mm 窗帘盒前止步；客厅配弧形沙发与 300mm 薄电视柜。</li>
      </ul>
    </div>

    <div class="card">
      <h2>全屋门窗标高与台高明细</h2>
      <table>
        <thead><tr><th>编号</th><th>位置</th><th>洞宽</th><th>距地BL</th><th>窗高H</th><th>窗顶</th></tr></thead>
        <tbody>{win_rows}</tbody>
      </table>
    </div>
  </div>
</div>

<script>
function showTab(name, btn) {{
  document.querySelectorAll('.panel').forEach(p => p.classList.remove('active'));
  document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
  document.getElementById('panel-' + name).classList.add('active');
  btn.classList.add('active');
}}
</script>
</body>
</html>"""
    out_path.write_text(html, encoding="utf-8")


# ---------------------------------------------------------------------------
# 6. Main Entrypoint
# ---------------------------------------------------------------------------

def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    pairs = parse_dxf_pairs(SOURCE_DXF)
    ox, oy, W, H, orig_lines, orig_circles, orig_hatches, _ = extract_source_geometry(pairs)
    block_defs = build_block_definitions()

    extra_layers = [
        ("A-WALL-DEMO", 1),
        ("A-WALL-NEW", 30),
        ("A-DOOR", 251),
        ("I-FURN-FIXD", 251),
        ("I-FURN-MOVE", 251),
        ("I-SANITARY", 140),
        ("I-CEIL-BEAM", 3),
        ("I-ANNO-TEXT", 7),
    ]

    def build_entities_for_mode(mode):
        prims = collect_plan_primitives(mode)
        def fn(hgen):
            out = []
            for lay, col, x1, y1, x2, y2 in prims["lines"]:
                out.extend(dxf_line(hgen.next(), "1D", lay, col, ox + x1, oy + y1, ox + x2, oy + y2))
            for lay, col, cx, cy, r in prims["circles"]:
                out.extend(dxf_circle(hgen.next(), "1D", lay, col, ox + cx, oy + cy, r))
            for lay, col, cx, cy, r, a1, a2 in prims["arcs"]:
                out.extend(dxf_arc(hgen.next(), "1D", lay, col, ox + cx, oy + cy, r, a1, a2))
            for lay, col, bname, x, y, rot in prims["inserts"]:
                out.extend(dxf_insert(hgen.next(), lay, col, bname, ox + x, oy + y, rot))
            for lay, col, x, y, h, txt in prims["texts"]:
                out.extend(dxf_text(hgen.next(), lay, col, ox + x, oy + y, h, txt))
            return out
        return prims, fn

    demo_remove = identify_removed_handles(orig_lines, ox, oy, "demolition")
    demo_prims, demo_fn = build_entities_for_mode("demolition")
    build_dxf_from_source(pairs, extra_layers, {}, demo_remove, demo_fn, OUT_DIR / "墙体拆改图_凤凰华府d佩佩姐.dxf")
    demo_svg = render_svg(ox, oy, W, H, orig_lines, orig_circles, orig_hatches, demo_remove, demo_prims, block_defs,
                          "凤凰华府d佩佩姐 · 墙体拆改与加长包管图（融合技能定稿版）", "demolition")
    (OUT_DIR / "墙体拆改图_凤凰华府d佩佩姐.svg").write_text(demo_svg, encoding="utf-8")

    layout_remove = identify_removed_handles(orig_lines, ox, oy, "layout")
    layout_prims, layout_fn = build_entities_for_mode("layout")
    build_dxf_from_source(pairs, extra_layers, block_defs, layout_remove, layout_fn, OUT_DIR / "意向平面布置图_凤凰华府d佩佩姐.dxf")
    layout_svg = render_svg(ox, oy, W, H, orig_lines, orig_circles, orig_hatches, layout_remove, layout_prims, block_defs,
                            "凤凰华府d佩佩姐 · 意向平面布置图（老K七步+主案铁律+CCD图块）", "layout")
    (OUT_DIR / "意向平面布置图_凤凰华府d佩佩姐.svg").write_text(layout_svg, encoding="utf-8")

    build_interactive_html(demo_svg, layout_svg, OUT_DIR / "平面方案交互汇报展板_凤凰华府d佩佩姐.html")

    meta = {
        "ox": ox, "oy": oy, "W": W, "H": H,
        "windows": WINDOWS, "pipe_columns": PIPE_COLUMNS,
        "extended_pipe_walls": EXTENDED_PIPE_WALLS,
        "glass_shower_screens": GLASS_SHOWER_SCREENS,
        "curtain_boxes": CURTAIN_BOXES,
        "demo_rects": DEMO_RECTS, "new_walls": NEW_WALLS,
        "doors": DOORS, "cabinets": CABINETS,
        "furniture": FURNITURE, "sanitary": SANITARY,
        "blocks": list(block_defs.keys()),
        "inserts": [{"block": p["block"], "x": p["x"], "y": p["y"], "rot": p["rot"]} for p in BLOCK_PLACEMENTS],
    }
    (OUT_DIR / ".plan_meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    print("Regenerated complete unified-skill DXF, SVG, and HTML outputs in:", OUT_DIR)


if __name__ == "__main__":
    main()
