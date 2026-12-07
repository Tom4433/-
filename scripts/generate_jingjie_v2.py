#!/usr/bin/env python3
"""
CCD-Grade 3-Scheme Residential Floor Plan Generator & 1:1 AC1018 (gb18030) Exporter (v2.0.0)
Project: 静姐房子 (10399mm x 14149mm)

Strictly adheres to workspace GEMINI.md & residential-floorplan-designer v2.0.0:
- 3 genuinely distinct Italian-minimalist layouts (方案 A / B / C):
    * 方案 A: 南视轴线大宽厅 (3.8m薄电视墙 + 无茶几直排沙发 + 1.15m后置2.6m长桌 + 餐岛一体 + 主卧洗漱外置 + 阳台凹位隐形洗烘)
    * 方案 B: 北视弧形社交客厅 (2.47m北悬空电视墙 + 弧形云朵沙发 + 轻质小圆几 + 8人长桌 + 主卧4.02m双一字平行贯通衣帽间 + 客卫洗烘台盆650mm齐平)
    * 方案 C: 90°东向全景窗宽厅 (沙发朝东直面5.39m全景窗W6 + 300mm低矮影音地台 + 竖向沙发后2.6m长桌 + 东视窗景主卧 + 女儿房二级靠实墙桌柜连体释放飘窗)
- Native AC1018 (gb18030) BLOCK/INSERT entities (SimSun, HANDSEED updated, Continuous linetype)
- Gray solid fill = existing structural walls; Green solid fill = new walls / extended pipe walls
- Large-X tatami blocks, slim-X cabinetry, ZERO coffee table bulk, 300mm TV console, external fridge
- 4 mandatory CAD sheet elements: 3-tier exterior dim chains, V-cone, CCD_HUMAN, right-side EXPLICATION schedule
"""

import html
import math
from pathlib import Path

WORKSPACE = Path("/Users/shixin/Desktop/平面图方案优化以及自动布平面图")
SOURCE_DXF = Path("/Users/shixin/.gemini/antigravity/brain/90a2a455-75ca-4cab-bf51-441f51f13ba5/.user_uploaded/media_1796636120803_b1cbaef9.dxf")
OUT_DIR = WORKSPACE / "output" / "静姐房子_v2三方案"

REMOVE_OLD_TEXT_HANDLES = {
    "87", "88", "89", "8A", "FD", "82E7", "82ED", "82F3", "8302",
    "82D1", "82D2", "82D3", "82D4", "82D5", "82D6", "82D7", "82D8", "82DA",
}

# 29 original 240mm structural wall rectangles in local mm coordinates
ORIG_WALL_SOLID_RECTS = [
    (2788, 0, 8801, 240),
    (2788, 0, 3028, 1844),
    (2788, 2644, 3042, 4183),
    (1, 3943, 3042, 4183),
    (1, 3943, 241, 4879),
    (1, 6648, 241, 7979),
    (0, 8936, 240, 9975),
    (0, 11453, 240, 12355),
    (241, 7347, 3545, 7572),
    (250, 7572, 595, 7873),
    (1676, 4183, 2005, 4621),
    (240, 9031, 3545, 9344),
    (240, 12115, 3545, 12348),
    (699, 12355, 939, 12838),
    (699, 13405, 939, 13840),
    (939, 13600, 1281, 13909),
    (1041, 13909, 8805, 14149),
    (3307, 7572, 3545, 8063),
    (3307, 9031, 3545, 9341),
    (3307, 10310, 3545, 12432),
    (3305, 13235, 3545, 13915),
    (6578, 10310, 10399, 10550),
    (8565, 10550, 8805, 11274),
    (8565, 13357, 8805, 14149),
    (10159, 9499, 10399, 10550),
    (10159, 3102, 10399, 4108),
    (4512, 3109, 10399, 3342),
    (8561, 0, 8801, 599),
    (8561, 2376, 8801, 3109),
]

WINDOWS = [
    {"id": "W1", "name": "主卫左窗", "x1": 699, "y1": 12838, "x2": 939, "y2": 13405, "w": 567, "bl": 970, "h": 1260, "tx": -560, "ty": 13120},
    {"id": "W2", "name": "主卧右窗", "x1": 8565, "y1": 11274, "x2": 8805, "y2": 13357, "w": 2083, "bl": 660, "h": 1750, "tx": 9320, "ty": 12315},
    {"id": "W3", "name": "儿子房左窗", "x1": 0, "y1": 9975, "x2": 240, "y2": 11453, "w": 1478, "bl": 940, "h": 1490, "tx": -560, "ty": 10714},
    {"id": "W4", "name": "客卫左窗", "x1": 1, "y1": 7979, "x2": 241, "y2": 8936, "w": 957, "bl": 970, "h": 1260, "tx": -560, "ty": 8458},
    {"id": "W5", "name": "厨房左窗", "x1": 1, "y1": 4879, "x2": 241, "y2": 6648, "w": 1769, "bl": 950, "h": 1460, "tx": -560, "ty": 5763},
    {"id": "W6", "name": "宽厅全景窗", "x1": 10159, "y1": 4108, "x2": 10399, "y2": 9499, "w": 5391, "bl": 660, "h": 1770, "tx": 10940, "ty": 6803},
    {"id": "W7", "name": "女儿房右窗", "x1": 8561, "y1": 599, "x2": 8801, "y2": 2376, "w": 1777, "bl": 660, "h": 1750, "tx": 9320, "ty": 1488},
]

BASE_CURTAIN_BOXES = [
    {"name": "主卧250窗帘盒", "win": "W2", "x1": 8315, "y1": 10550, "x2": 8565, "y2": 13909, "edge": "left"},
    {"name": "宽厅250窗帘盒", "win": "W6", "x1": 9909, "y1": 4108, "x2": 10159, "y2": 9499, "edge": "left"},
]

BASE_PIPE_BOXES = [
    {"name": "宽厅R1立管包管(250×250)", "x1": 9909, "y1": 10060, "x2": 10159, "y2": 10310},
    {"name": "厨房R4立管包管(250×250)", "x1": 241, "y1": 7097, "x2": 491, "y2": 7347},
]

BEAM_LINES = [
    (3042, 3109, 4512, 3109),
    (3042, 3346, 4512, 3346),
    (4512, 240, 4512, 3109),
    (4752, 240, 4752, 3109),
]


# ---------------------------------------------------------------------------
# 1. DXF Parser & Exact AC1018 (gb18030) Writer
# ---------------------------------------------------------------------------

def parse_dxf_pairs(path: Path):
    """Parse ASCII DXF group-code/value pairs using gb18030 encoding."""
    text = path.read_bytes().decode("gb18030", errors="replace")
    raw_lines = [line.rstrip("\r\n") for line in text.splitlines()]
    return [(int(raw_lines[i].strip()), raw_lines[i + 1]) for i in range(0, len(raw_lines) - 1, 2)]


def extract_source_geometry(pairs):
    """Extract base geometry and local origin (ox, oy) from ENTITIES section."""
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
        d = {c: val.strip() for c, val in props}
        if etype == "LINE":
            lines.append({
                "idx": idx, "handle": d.get(5, ""), "layer": d.get(8, "0"),
                "col": int(d.get(62, 7)) if 62 in d else 7,
                "x1": float(d[10]), "y1": float(d[20]), "x2": float(d[11]), "y2": float(d[21]),
            })
        elif etype == "ARC":
            arcs.append({
                "idx": idx, "handle": d.get(5, ""), "layer": d.get(8, "0"),
                "cx": float(d[10]), "cy": float(d[20]), "r": float(d[40]),
                "a1": float(d[50]), "a2": float(d[51]),
            })
        elif etype == "CIRCLE":
            circles.append({
                "idx": idx, "layer": d.get(8, "0"),
                "cx": float(d[10]), "cy": float(d[20]), "r": float(d[40]),
            })
        elif etype == "INSERT":
            inserts.append({
                "idx": idx, "handle": d.get(5, ""), "name": d.get(2, ""),
                "layer": d.get(8, "0"), "x": float(d.get(10, 0.0)), "y": float(d.get(20, 0.0)),
                "sx": float(d.get(41, 1.0)), "sy": float(d.get(42, 1.0)), "rot": float(d.get(50, 0.0)),
            })

    wall_lines = [ln for ln in lines if ln["layer"] == "wall"]
    xs = [x for ln in wall_lines for x in (ln["x1"], ln["x2"])]
    ys = [y for ln in wall_lines for y in (ln["y1"], ln["y2"])]
    ox, oy = min(xs), min(ys)
    W, H = max(xs) - ox, max(ys) - oy
    return ox, oy, W, H, lines, arcs, circles, inserts


class HandleGen:
    """Monotonic hex handle allocator starting past source DXF HANDSEED."""

    def __init__(self, start=0x9000):
        self.val = start

    def next(self) -> str:
        h = format(self.val, "X")
        self.val += 1
        return h


def fmt_layer_record(handle: str, name: str, color: int) -> list:
    return [
        (0, "LAYER"), (5, handle), (330, "1"),
        (100, "AcDbSymbolTableRecord"), (100, "AcDbLayerTableRecord"),
        (2, name), (70, "     0"), (62, f"{color:6d}"),
        (6, "Continuous"), (370, "    -3"), (390, "13"),
    ]


def fmt_block_record(handle: str, name: str) -> list:
    return [
        (0, "BLOCK_RECORD"), (5, handle), (330, "9"),
        (100, "AcDbSymbolTableRecord"), (100, "AcDbBlockTableRecord"),
        (2, name), (340, "0"),
    ]


def dxf_line(handle: str, owner: str, layer: str, color: int, x1: float, y1: float, x2: float, y2: float) -> list:
    return [
        (0, "LINE"), (5, handle), (330, owner), (100, "AcDbEntity"),
        (8, layer), (62, f"{color:6d}"), (100, "AcDbLine"),
        (10, f"{x1:.6f}"), (20, f"{y1:.6f}"), (30, "0.0"),
        (11, f"{x2:.6f}"), (21, f"{y2:.6f}"), (31, "0.0"),
    ]


def dxf_circle(handle: str, owner: str, layer: str, color: int, cx: float, cy: float, r: float) -> list:
    return [
        (0, "CIRCLE"), (5, handle), (330, owner), (100, "AcDbEntity"),
        (8, layer), (62, f"{color:6d}"), (100, "AcDbCircle"),
        (10, f"{cx:.6f}"), (20, f"{cy:.6f}"), (30, "0.0"), (40, f"{r:.6f}"),
    ]


def dxf_arc(handle: str, owner: str, layer: str, color: int, cx: float, cy: float, r: float, a1: float, a2: float) -> list:
    return [
        (0, "ARC"), (5, handle), (330, owner), (100, "AcDbEntity"),
        (8, layer), (62, f"{color:6d}"), (100, "AcDbCircle"),
        (10, f"{cx:.6f}"), (20, f"{cy:.6f}"), (30, "0.0"), (40, f"{r:.6f}"),
        (100, "AcDbArc"), (50, f"{a1:.4f}"), (51, f"{a2:.4f}"),
    ]


def dxf_solid_rect(handle: str, owner: str, layer: str, color: int, x1: float, y1: float, x2: float, y2: float) -> list:
    """Emit AC1018 SOLID rectangle (note vertex 3/4 swap required by DXF SOLID)."""
    return [
        (0, "SOLID"), (5, handle), (330, owner), (100, "AcDbEntity"),
        (8, layer), (62, f"{color:6d}"), (100, "AcDbTrace"),
        (10, f"{x1:.6f}"), (20, f"{y1:.6f}"), (30, "0.0"),
        (11, f"{x2:.6f}"), (21, f"{y1:.6f}"), (31, "0.0"),
        (12, f"{x1:.6f}"), (22, f"{y2:.6f}"), (32, "0.0"),
        (13, f"{x2:.6f}"), (23, f"{y2:.6f}"), (33, "0.0"),
    ]


def dxf_lwpolyline(handle: str, owner: str, layer: str, color: int, pts: list, closed: bool = True) -> list:
    out = [
        (0, "LWPOLYLINE"), (5, handle), (330, owner), (100, "AcDbEntity"),
        (8, layer), (62, f"{color:6d}"), (100, "AcDbPolyline"),
        (90, f"{len(pts):9d}"), (70, f"{1 if closed else 0:6d}"), (43, "0.0"),
    ]
    for px, py in pts:
        out.append((10, f"{px:.6f}"))
        out.append((20, f"{py:.6f}"))
    return out


def dxf_insert(handle: str, layer: str, color: int, block_name: str, x: float, y: float, rot: float = 0.0) -> list:
    return [
        (0, "INSERT"), (5, handle), (330, "17"), (100, "AcDbEntity"),
        (8, layer), (62, f"{color:6d}"), (100, "AcDbBlockReference"),
        (2, block_name), (10, f"{x:.6f}"), (20, f"{y:.6f}"), (30, "0.0"),
        (41, "1.0"), (42, "1.0"), (43, "1.0"), (50, f"{rot:.4f}"),
    ]


def dxf_text(handle: str, layer: str, color: int, x: float, y: float, height: float, text: str, halign: int = 1, valign: int = 2) -> list:
    return [
        (0, "TEXT"), (5, handle), (330, "17"), (100, "AcDbEntity"),
        (8, layer), (62, f"{color:6d}"), (100, "AcDbText"),
        (10, f"{x:.6f}"), (20, f"{y:.6f}"), (30, "0.0"),
        (40, f"{height:.2f}"), (1, text), (50, "0.0"), (41, "0.8"),
        (7, "SimSun"), (72, f"{halign:6d}"),
        (11, f"{x:.6f}"), (21, f"{y:.6f}"), (31, "0.0"),
        (100, "AcDbText"), (73, f"{valign:6d}"),
    ]


def build_dxf_from_source(source_pairs, extra_layers, block_defs, remove_handles, add_entities_fn, out_path: Path):
    """Inject extra layers, CCD_* blocks, and entities cleanly into AC1018 DXF."""
    hgen = HandleGen(0x9000)
    block_rec_handles = {bname: hgen.next() for bname in block_defs}

    out_pairs = []
    i, n = 0, len(source_pairs)
    in_table, in_blocks, in_entities, skip_entity = None, False, False, False

    while i < n:
        c, v = source_pairs[i]
        sv = v.strip()

        if c == 0 and sv == "TABLE" and i + 1 < n:
            in_table = source_pairs[i + 1][1].strip()
            out_pairs.append((c, v))
            i += 1
            continue

        if in_table == "LAYER" and c == 70 and i > 0 and source_pairs[i - 1][0] == 2 and source_pairs[i - 1][1].strip() == "LAYER":
            out_pairs.append((70, f"{int(sv) + len(extra_layers):6d}"))
            i += 1
            continue

        if in_table == "BLOCK_RECORD" and c == 70 and i > 0 and source_pairs[i - 1][0] == 2 and source_pairs[i - 1][1].strip() == "BLOCK_RECORD":
            out_pairs.append((70, f"{int(sv) + len(block_defs):6d}"))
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
                    (0, "BLOCK"), (5, hgen.next()), (330, rec_h),
                    (100, "AcDbEntity"), (8, "0"), (100, "AcDbBlockBegin"),
                    (2, bname), (70, "     0"), (10, "0.0"), (20, "0.0"), (30, "0.0"),
                    (3, bname), (1, ""),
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
                    (0, "ENDBLK"), (5, hgen.next()), (330, rec_h),
                    (100, "AcDbEntity"), (8, "0"), (100, "AcDbBlockEnd"),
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
# 2. CCD-Grade Block Library (with Large-X Tatami, Human Figure & No-Coffee-Table Side Tables)
# ---------------------------------------------------------------------------

def chamfer_rect(x1, y1, x2, y2, r=30.0):
    r = min(r, abs(x2 - x1) * 0.4, abs(y2 - y1) * 0.4)
    return [
        (x1 + r, y1), (x2 - r, y1), (x2, y1 + r), (x2, y2 - r),
        (x2 - r, y2), (x1 + r, y2), (x1, y2 - r), (x1, y1 + r),
    ]


def ellipse_pts(cx, cy, rx, ry, n=28):
    return [(cx + rx * math.cos(2 * math.pi * k / n), cy + ry * math.sin(2 * math.pi * k / n)) for k in range(n)]


def rotated_square(cx, cy, size, deg):
    rad = math.radians(deg)
    c, s = math.cos(rad), math.sin(rad)
    h = size / 2.0
    return [(cx + px * c - py * s, cy + px * s + py * c) for px, py in [(-h, -h), (h, -h), (h, h), (-h, h)]]


def make_ccd_bed(w: float, l: float = 2000.0):
    """Bed facing -Y: headboard along y=0, body spans x in [0, w], y in [-l, 0]."""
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

    duvet_top, fold_x, fold_drop = -630.0, w * 0.60, 340.0
    polys.append((251, [
        (35, duvet_top), (fold_x, duvet_top),
        (fold_x + fold_drop, duvet_top - fold_drop), (w - 35, duvet_top - fold_drop),
        (w - 35, -l + 40), (35, -l + 40),
    ], True))
    polys.append((252, [(fold_x, duvet_top), (fold_x + fold_drop, duvet_top - fold_drop), (fold_x + 40, duvet_top - fold_drop + 30)], True))
    lines.append((252, fold_x - 20, duvet_top - 45, fold_x + 120, duvet_top - 165))
    lines.append((252, fold_x + 45, duvet_top - 140, fold_x + 210, duvet_top - 280))
    lines.append((252, 85, duvet_top - 55, fold_x - 60, duvet_top - 55))

    ry1, ry2 = -l + 190, -l + 470
    polys.append((252, chamfer_rect(25, ry1, w - 25, ry2, 10), True))
    lines.append((252, 55, ry1 + 28, w - 55, ry1 + 28))
    lines.append((252, 55, ry2 - 28, w - 55, ry2 - 28))
    return {"lines": lines, "circles": circles, "arcs": arcs, "polys": polys}


def make_ccd_tatami(l: float, w: float):
    """Custom Tatami Bed with Large Diagonal X (v2.0.0 spec): x in [0, l], y in [0, w], headboard at x=0."""
    lines, circles, arcs, polys = [], [], [], []
    polys.append((251, chamfer_rect(0, 0, l, w, 12), True))
    polys.append((252, chamfer_rect(35, 35, l - 35, w - 35, 10), True))
    # Prominent Large Diagonal X marking custom tatami platform
    lines.append((252, 0, 0, l, w))
    lines.append((252, 0, w, l, 0))
    # Headboard pad & pillows
    polys.append((251, chamfer_rect(14, 28, 125, w - 28, 14), True))
    if w >= 1380:
        pw = (w - 260) / 2.0
        for k in range(2):
            py1 = 90 + k * (pw + 80)
            polys.append((251, chamfer_rect(155, py1, 455, py1 + pw, 34), True))
            polys.append((252, chamfer_rect(185, py1 + 28, 425, py1 + pw - 28, 20), True))
    else:
        polys.append((251, chamfer_rect(155, w * 0.16, 455, w * 0.84, 34), True))
        polys.append((252, chamfer_rect(185, w * 0.19, 425, w * 0.81, 20), True))
    return {"lines": lines, "circles": circles, "arcs": arcs, "polys": polys}


def make_ccd_nightstand(w: float = 460.0, d: float = 420.0):
    polys = [(251, chamfer_rect(0, -d, w, 0, 20), True), (252, chamfer_rect(34, -d + 34, w - 34, -34, 14), True)]
    circles = [(252, w * 0.5, -d * 0.5, 82), (252, w * 0.5, -d * 0.5, 24)]
    return {"lines": [], "circles": circles, "arcs": [], "polys": polys}


def make_ccd_sofa_straight(l: float = 3200.0, d: float = 1000.0):
    """Straight Italian sofa: backrest along y=0, open seat front faces +Y, x in [0, l], y in [0, d]."""
    lines, polys = [], []
    polys.append((251, chamfer_rect(0, 0, l, d, 42), True))
    polys.append((252, chamfer_rect(0, 0, l, 220, 28), True))
    polys.append((252, chamfer_rect(0, 0, 210, d, 32), True))
    polys.append((252, chamfer_rect(l - 210, 0, l, d, 32), True))
    cw = (l - 420) / 4.0
    for k in range(4):
        sx1 = 210 + k * cw
        polys.append((252, chamfer_rect(sx1 + 6, 220, sx1 + cw - 6, d - 16, 26), True))
        polys.append((252, chamfer_rect(sx1 + 28, 70, sx1 + cw - 28, 245, 28), True))
    polys.append((251, rotated_square(430, 390, 290, 28), True))
    polys.append((251, rotated_square(l - 430, 390, 290, -24), True))
    return {"lines": lines, "circles": [], "arcs": [], "polys": polys}


def make_ccd_curved_sofa():
    """Curved Italian Cloud Sofa facing +Y: x in [0, 3200], y in [0, 1150]."""
    pts_outer = []
    # Back arc along y ~ 0..280, front arc along y ~ 920..1150
    for k in range(25):
        t = k / 24.0
        x = 0 + t * 3200
        y = 280 - 280 * math.sin(math.pi * t)
        pts_outer.append((x, y))
    for k in range(24, -1, -1):
        t = k / 24.0
        x = 0 + t * 3200
        y = 1150 - 260 * math.sin(math.pi * t)
        pts_outer.append((x, y))
    pts_inner = []
    for k in range(25):
        t = k / 24.0
        x = 180 + t * 2840
        y = 430 - 240 * math.sin(math.pi * t)
        pts_inner.append((x, y))
    for k in range(24, -1, -1):
        t = k / 24.0
        x = 180 + t * 2840
        y = 1090 - 245 * math.sin(math.pi * t)
        pts_inner.append((x, y))
    polys = [(251, pts_outer, True), (252, pts_inner, True)]
    for t in (0.28, 0.50, 0.72):
        cx = 160 + t * 2880
        cy = 480 - 200 * math.sin(math.pi * t)
        polys.append((251, rotated_square(cx, cy, 290, (t - 0.5) * 45), True))
    return {"lines": [], "circles": [], "arcs": [], "polys": polys}


def make_ccd_side_table_round(r: float = 230.0):
    """Light sculptural Italian round side table (NO coffee table bulk)."""
    return {
        "lines": [],
        "circles": [(251, 0.0, 0.0, r), (252, 0.0, 0.0, r - 32.0), (252, 0.0, 0.0, 48.0)],
        "arcs": [], "polys": [],
    }


def make_ccd_round_tables_light():
    """Nested light pebble side tables for curved cloud sofa (Ø600 + Ø420)."""
    return {
        "lines": [],
        "circles": [
            (251, 0.0, 0.0, 300.0), (252, 0.0, 0.0, 268.0),
            (251, 440.0, -130.0, 210.0), (252, 440.0, -130.0, 182.0),
        ],
        "arcs": [], "polys": [],
    }


def make_ccd_long_table(l: float, w: float):
    """Dining/study long table behind sofa: x in [0, l], y in [0, w]."""
    polys = [(251, chamfer_rect(0, 0, l, w, 45), True), (252, chamfer_rect(36, 36, l - 36, w - 36, 30), True)]
    circles = [(252, l * 0.5, w * 0.5, 115), (252, l * 0.5, w * 0.5, 38)]
    lines = [(252, l * 0.5 - 150, w * 0.5, l * 0.5 + 150, w * 0.5)]
    return {"lines": lines, "circles": circles, "arcs": [], "polys": polys}


def make_ccd_island(w: float, l: float):
    """Stone kitchen island: x in [0, w], y in [0, l]."""
    polys = [
        (251, chamfer_rect(0, 0, w, l, 28), True),
        (252, chamfer_rect(35, 35, w - 35, l - 35, 18), True),
        (252, chamfer_rect(120, l * 0.25, w - 120, l * 0.75, 16), True),
    ]
    return {"lines": [(252, w * 0.5, 80, w * 0.5, l * 0.25)], "circles": [(252, w * 0.5, l * 0.85, 85)], "arcs": [], "polys": polys}


def make_ccd_dining_chair():
    """Dining chair centered at X=0, back toward +Y: total 450x450."""
    return {"lines": [], "circles": [], "arcs": [], "polys": [
        (251, chamfer_rect(-220, -210, 220, 210, 52), True),
        (252, chamfer_rect(-185, -175, 185, 110, 38), True),
        (251, chamfer_rect(-210, 125, 210, 215, 35), True),
    ]}


def make_ccd_study_chair():
    """Swivel ergonomic study chair centered at (0,0)."""
    lines = []
    for k in range(5):
        ang = math.radians(k * 72 + 18)
        lines.append((252, 0, 0, 235 * math.cos(ang), 235 * math.sin(ang)))
    polys = [(251, chamfer_rect(-230, -220, 230, 220, 70), True), (252, chamfer_rect(-200, 145, 200, 225, 45), True)]
    return {"lines": lines, "circles": [(252, 0, 0, 255)], "arcs": [], "polys": polys}


def make_ccd_lounge_chair():
    """Italian leisure armchair centered at (0,0), opening toward +Y."""
    return {"lines": [], "circles": [(252, 0, -40, 270)], "arcs": [], "polys": [
        (251, chamfer_rect(-380, -370, 380, 360, 120), True),
        (252, chamfer_rect(-285, -245, 285, 320, 80), True),
        (251, chamfer_rect(-320, -340, 320, -210, 65), True),
    ]}


def make_ccd_stool():
    return {"lines": [], "circles": [(251, 0, 0, 180), (252, 0, 0, 145)], "arcs": [], "polys": []}


def make_ccd_toilet_floor():
    """Conventional floor-mounted smart toilet: x in [-200, 200], y in [0, 680], tank along y=0."""
    return {"lines": [], "circles": [(252, 0, 445, 32)], "arcs": [], "polys": [
        (251, chamfer_rect(-195, 0, 195, 215, 25), True),
        (252, chamfer_rect(-160, 32, 160, 180, 15), True),
        (251, ellipse_pts(0, 445, 185, 235), True),
        (252, ellipse_pts(0, 455, 132, 175), True),
    ]}


def make_ccd_basin(w: float = 520.0, d: float = 380.0):
    return {
        "lines": [],
        "circles": [(252, 0, 20, 22), (252, 0, -d * 0.54, 24)],
        "arcs": [],
        "polys": [(251, chamfer_rect(-w / 2, -d, w / 2, 0, 40), True), (252, chamfer_rect(-w / 2 + 45, -d + 45, w / 2 - 45, -45, 28), True)],
    }


def make_ccd_washer_dryer():
    """650x650mm stacked washer-dryer tower: x in [0, 650], y in [0, 650]."""
    return {
        "lines": [(252, 40, 110, 610, 110), (252, 90, 65, 240, 65)],
        "circles": [(251, 325, 370, 195), (252, 325, 370, 145)],
        "arcs": [],
        "polys": [(251, chamfer_rect(0, 0, 650, 650, 18), True)],
    }


def make_ccd_kitchen_sink():
    """Single-bowl Italian stainless sink: x in [-375, 375], y in [-225, 225]."""
    return {
        "lines": [(252, 0, 195, 0, 95)],
        "circles": [(252, 0, 15, 24), (252, 0, 185, 18)],
        "arcs": [],
        "polys": [(251, chamfer_rect(-375, -225, 375, 225, 22), True), (252, chamfer_rect(-335, -185, 335, 165, 18), True)],
    }


def make_ccd_gas_stove():
    """2-burner gas hob: x in [-380, 380], y in [-225, 225]."""
    lines = []
    for bx in (-190, 190):
        for ang in (0, 45, 90, 135):
            r = math.radians(ang)
            lines.append((252, bx - 115 * math.cos(r), -115 * math.sin(r), bx + 115 * math.cos(r), 115 * math.sin(r)))
    return {
        "lines": lines,
        "circles": [(251, -190, 0, 105), (252, -190, 0, 55), (251, 190, 0, 105), (252, 190, 0, 55)],
        "arcs": [],
        "polys": [(251, chamfer_rect(-380, -225, 380, 225, 18), True)],
    }


def make_ccd_human():
    """Top-down architectural human scale figure (~460x260mm shoulder silhouette facing +Y)."""
    return {
        "lines": [],
        "circles": [(7, 0.0, 20.0, 82.0), (252, 0.0, 35.0, 45.0)],
        "arcs": [],
        "polys": [(7, ellipse_pts(0.0, -10.0, 225.0, 95.0), True)],
    }


def build_block_definitions():
    return {
        "CCD_BED_1800": make_ccd_bed(1800.0, 2000.0),
        "CCD_BED_1500": make_ccd_bed(1500.0, 2000.0),
        "CCD_BED_1400": make_ccd_bed(1400.0, 2000.0),
        "CCD_TATAMI_1250": make_ccd_tatami(1850.0, 1250.0),
        "CCD_TATAMI_1350": make_ccd_tatami(2000.0, 1350.0),
        "CCD_TATAMI_1400": make_ccd_tatami(2000.0, 1400.0),
        "CCD_NIGHTSTAND": make_ccd_nightstand(460.0, 420.0),
        "CCD_NIGHTSTAND_SLIM": make_ccd_nightstand(350.0, 380.0),
        "CCD_SOFA_ITALIAN_3200": make_ccd_sofa_straight(3200.0, 1000.0),
        "CCD_CURVED_SOFA": make_ccd_curved_sofa(),
        "CCD_SIDE_TABLE_R460": make_ccd_side_table_round(230.0),
        "CCD_ROUND_TABLES_LIGHT": make_ccd_round_tables_light(),
        "CCD_LONG_TABLE_2600_950": make_ccd_long_table(2600.0, 950.0),
        "CCD_LONG_TABLE_2600_1000": make_ccd_long_table(2600.0, 1000.0),
        "CCD_ISLAND_2200": make_ccd_island(800.0, 2200.0),
        "CCD_ISLAND_2400": make_ccd_island(900.0, 2400.0),
        "CCD_PENINSULA_2000": make_ccd_island(800.0, 2000.0),
        "CCD_CHAIR_DINING": make_ccd_dining_chair(),
        "CCD_STUDY_CHAIR": make_ccd_study_chair(),
        "CCD_LOUNGE_CHAIR": make_ccd_lounge_chair(),
        "CCD_STOOL": make_ccd_stool(),
        "CCD_TOILET_FLOOR": make_ccd_toilet_floor(),
        "CCD_BASIN": make_ccd_basin(520.0, 380.0),
        "CCD_WASHER_DRYER": make_ccd_washer_dryer(),
        "CCD_KITCHEN_SINK": make_ccd_kitchen_sink(),
        "CCD_GAS_STOVE": make_ccd_gas_stove(),
        "CCD_HUMAN": make_ccd_human(),
    }


# ---------------------------------------------------------------------------
# 3. Three Distinct Bold v2.0.0 Architectural Schemes (A, B, C)
# ---------------------------------------------------------------------------

def get_shared_son_furniture():
    """Son's room (Net 3067x2771mm): headboard strictly East, L-connected 520mm window desk + north wardrobe."""
    return (
        [
            {"name": "儿子房W3盲窗通长书桌", "type": "desk", "x1": 240, "y1": 9344, "x2": 760, "y2": 12115},
            {"name": "儿子房连体整墙衣柜", "type": "wardrobe", "x1": 760, "y1": 11515, "x2": 3307, "y2": 12115},
        ],
        [
            {"block": "CCD_TATAMI_1250", "layer": "I-FURN-MOVE", "col": 251, "x": 3307, "y": 11490, "rot": 180.0},
            {"block": "CCD_STUDY_CHAIR", "layer": "I-FURN-MOVE", "col": 251, "x": 1030, "y": 9850, "rot": 270.0},
        ],
    )


def get_shared_kitchen_counters():
    return [
        {"name": "厨房西向台面", "type": "counter", "x1": 241, "y1": 4183, "x2": 841, "y2": 7097},
        {"name": "厨房南向台面(烟道左)", "type": "counter", "x1": 841, "y1": 4183, "x2": 1676, "y2": 4783},
        {"name": "厨房南向台面(烟道前包边)", "type": "counter", "x1": 1676, "y1": 4621, "x2": 2005, "y2": 4783},
        {"name": "厨房南向台面(烟道右)", "type": "counter", "x1": 2005, "y1": 4183, "x2": 3042, "y2": 4783},
        {"name": "厨房北向台面", "type": "counter", "x1": 841, "y1": 6747, "x2": 2400, "y2": 7347},
    ]


def get_scheme_spec(scheme: str):
    son_cabs, son_blocks = get_shared_son_furniture()

    if scheme == "A":
        # 方案 A: 南视轴线大宽厅 + 餐岛一体 + 主卧洗漱外置 + 阳台凹位隐形洗烘
        return {
            "key": "A",
            "name": "方案 A · 南视轴线大宽厅",
            "title": "方案 A · 南视轴线大宽厅（3.8m薄电视墙 + 无茶几直排沙发 + 后置2.6m长桌 + 餐岛一体 + 主卧洗漱外置）",
            "subtitle": "方案A：老K手法#10借面积 + #29餐岛动线整合 + #30洗漱外置 ｜ 意式极简 ｜ v2.0.0施工图级",
            "curtain_boxes": BASE_CURTAIN_BOXES,
            "blind_windows": ["W3", "W7"],
            "new_walls": [
                {"name": "女儿房分户隔墙(下段)", "x1": 4512, "y1": 240, "x2": 4632, "y2": 2150},
                {"name": "女儿房分户隔墙(上段)", "x1": 4512, "y1": 3000, "x2": 4632, "y2": 3109},
                {"name": "主卧入户墙垛(左段)", "x1": 3545, "y1": 10310, "x2": 3850, "y2": 10430},
                {"name": "主卧入户轻质隔墙(右段)", "x1": 4700, "y1": 10310, "x2": 6578, "y2": 10430},
                {"name": "主卧外置洗漱侧护板", "x1": 4795, "y1": 13315, "x2": 4875, "y2": 13909},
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
                {"name": "女儿房实木平板门", "hx": 4572, "hy": 3000, "w": 850, "ca": 270, "oa": 0},
                {"name": "客卫防水实木门", "hx": 3426, "hy": 9031, "w": 800, "ca": 270, "oa": 180},
                {"name": "儿子房实木平板门", "hx": 3426, "hy": 9344, "w": 850, "ca": 90, "oa": 180},
                {"name": "主卧实木隐形门", "hx": 3850, "hy": 10370, "w": 850, "ca": 0, "oa": 90},
                {"name": "主卫防水实木门", "hx": 3425, "hy": 12432, "w": 800, "ca": 90, "oa": 180},
            ],
            "sliding_doors": [],
            "cabinets": [
                # 玄关（避让入户门扇与女儿房门洞）
                {"name": "玄关南侧悬浮鞋柜", "type": "low_cab", "x1": 3042, "y1": 240, "x2": 4512, "y2": 620},
                # 宽厅北立面：冰箱外置 + 餐边展示高柜 + 阳台隐形洗烘（优先级③）
                {"name": "双开门外置冰箱", "type": "fridge", "x1": 6578, "y1": 9660, "x2": 7478, "y2": 10310},
                {"name": "北侧满墙意式高柜", "type": "tall_cab", "x1": 7478, "y1": 9660, "x2": 9200, "y2": 10310},
                {"name": "阳台凹位隐形洗烘柜", "type": "appliance_cab", "x1": 9200, "y1": 9660, "x2": 9850, "y2": 10310},
                # 南墙 300mm 极简悬空电视柜
                {"name": "南墙300mm薄悬空电视柜", "type": "tv_cab", "x1": 5400, "y1": 3342, "x2": 9200, "y2": 3642},
                # 开放式 U 厨
                *get_shared_kitchen_counters(),
                # 客卫台盆
                {"name": "客卫洗手台", "type": "vanity", "x1": 1850, "y1": 7572, "x2": 2700, "y2": 8092},
                # 主卧外置洗手台 + 南侧齐平纯一字 3.515m 衣柜（600深+480深背靠墙齐平，床尾879mm）
                {"name": "主卧外置干区台盆", "type": "vanity", "x1": 3545, "y1": 13315, "x2": 4795, "y2": 13909},
                {"name": "主卧南侧深挂衣柜(600深)", "type": "wardrobe", "x1": 4800, "y1": 10430, "x2": 6578, "y2": 11030},
                {"name": "主卧南侧浅叠放柜(480深齐平)", "type": "wardrobe", "x1": 6578, "y1": 10550, "x2": 8315, "y2": 11030},
                # 儿子房
                *son_cabs,
                # 女儿房一级盲窗通长桌柜连体 + 大叉榻榻米
                {"name": "女儿房W7盲窗通长书桌", "type": "desk", "x1": 7961, "y1": 240, "x2": 8561, "y2": 2509},
                {"name": "女儿房北侧整排连体衣柜", "type": "wardrobe", "x1": 5600, "y1": 2509, "x2": 8561, "y2": 3109},
            ],
            "blocks": [
                # 去茶几化地毯区旁只放轻盈小圆边几（绝无传统大茶几）
                {"block": "CCD_SOFA_ITALIAN_3200", "layer": "I-FURN-MOVE", "col": 251, "x": 9300, "y": 6600, "rot": 180.0},
                {"block": "CCD_SIDE_TABLE_R460", "layer": "I-FURN-MOVE", "col": 251, "x": 9350, "y": 5150, "rot": 0.0},
                {"block": "CCD_LONG_TABLE_2600_950", "layer": "I-FURN-MOVE", "col": 251, "x": 6000, "y": 7750, "rot": 0.0},
                {"block": "CCD_CHAIR_DINING", "layer": "I-FURN-MOVE", "col": 251, "x": 6500, "y": 7450, "rot": 180.0},
                {"block": "CCD_CHAIR_DINING", "layer": "I-FURN-MOVE", "col": 251, "x": 7300, "y": 7450, "rot": 180.0},
                {"block": "CCD_CHAIR_DINING", "layer": "I-FURN-MOVE", "col": 251, "x": 8100, "y": 7450, "rot": 180.0},
                {"block": "CCD_CHAIR_DINING", "layer": "I-FURN-MOVE", "col": 251, "x": 6500, "y": 9000, "rot": 0.0},
                {"block": "CCD_CHAIR_DINING", "layer": "I-FURN-MOVE", "col": 251, "x": 7300, "y": 9000, "rot": 0.0},
                {"block": "CCD_CHAIR_DINING", "layer": "I-FURN-MOVE", "col": 251, "x": 8100, "y": 9000, "rot": 0.0},
                # 独立中岛 + 吧凳
                {"block": "CCD_ISLAND_2200", "layer": "I-FURN-MOVE", "col": 251, "x": 4300, "y": 4900, "rot": 0.0},
                {"block": "CCD_STOOL", "layer": "I-FURN-MOVE", "col": 251, "x": 5380, "y": 5550, "rot": 0.0},
                {"block": "CCD_STOOL", "layer": "I-FURN-MOVE", "col": 251, "x": 5380, "y": 6450, "rot": 0.0},
                # 厨卫 + 洗烘
                {"block": "CCD_KITCHEN_SINK", "layer": "I-SANITARY", "col": 140, "x": 541, "y": 5760, "rot": 270.0},
                {"block": "CCD_GAS_STOVE", "layer": "I-FURN-FIXD", "col": 251, "x": 2420, "y": 4483, "rot": 0.0},
                {"block": "CCD_TOILET_FLOOR", "layer": "I-SANITARY", "col": 140, "x": 1480, "y": 7572, "rot": 0.0},
                {"block": "CCD_BASIN", "layer": "I-SANITARY", "col": 140, "x": 2275, "y": 8062, "rot": 0.0},
                {"block": "CCD_TOILET_FLOOR", "layer": "I-SANITARY", "col": 140, "x": 2450, "y": 13909, "rot": 180.0},
                {"block": "CCD_BASIN", "layer": "I-SANITARY", "col": 140, "x": 4170, "y": 13850, "rot": 0.0},
                {"block": "CCD_WASHER_DRYER", "layer": "I-FURN-FIXD", "col": 251, "x": 9200, "y": 9660, "rot": 0.0},
                # 主卧大床 + 对称床头柜
                {"block": "CCD_BED_1800", "layer": "I-FURN-MOVE", "col": 251, "x": 5620, "y": 13909, "rot": 0.0},
                {"block": "CCD_NIGHTSTAND", "layer": "I-FURN-MOVE", "col": 251, "x": 5120, "y": 13909, "rot": 0.0},
                {"block": "CCD_NIGHTSTAND", "layer": "I-FURN-MOVE", "col": 251, "x": 7460, "y": 13909, "rot": 0.0},
                # 儿子房
                *son_blocks,
                # 女儿房：大叉定制榻榻米 + 窗边学习椅
                {"block": "CCD_TATAMI_1400", "layer": "I-FURN-MOVE", "col": 251, "x": 4632, "y": 240, "rot": 0.0},
                {"block": "CCD_STUDY_CHAIR", "layer": "I-FURN-MOVE", "col": 251, "x": 7680, "y": 1370, "rot": 90.0},
                # 俯视尺度小黑人（入户/厨房/阳台洗烘）
                {"block": "CCD_HUMAN", "layer": "I-ANNO-TEXT", "col": 7, "x": 3650, "y": 2050, "rot": 90.0},
                {"block": "CCD_HUMAN", "layer": "I-ANNO-TEXT", "col": 7, "x": 1480, "y": 5200, "rot": 90.0},
                {"block": "CCD_HUMAN", "layer": "I-ANNO-TEXT", "col": 7, "x": 9525, "y": 9200, "rot": 0.0},
            ],
            "tv_cone": {"origin": (7300, 3642), "p1": (6100, 5600), "p2": (9300, 5600)},
            "rug": (6100, 4150, 9200, 5450),
            "annos": [
                (7650, 4750, 170, "大宽厅 · 46.1㎡ (无茶几留白)"),
                (7300, 8220, 140, "后置2.6m家庭长桌"),
                (7300, 3850, 120, "300mm悬空薄电视柜"),
                (4700, 6000, 130, "2.2m中岛"),
                (1920, 5850, 160, "开放式厨房 · 10.0㎡"),
                (3800, 1450, 140, "玄关"),
                (6520, 11480, 170, "主卧套房 · 17.5㎡"),
                (6550, 10790, 120, "3.515m纯一字衣柜"),
                (4170, 13020, 115, "外置洗漱干区"),
                (1850, 12920, 135, "主卫 · 3.7㎡"),
                (2150, 8450, 135, "客卫 · 4.5㎡"),
                (2120, 9780, 140, "儿子房 · 8.5㎡"),
                (7250, 820, 140, "女儿房 · 11.3㎡"),
                (7250, 2100, 110, "桌柜连体"),
            ],
            "areas": [
                ("01", "大宽厅 / LIVING & SOCIAL", 46.09),
                ("02", "开放式厨房 / OPEN KITCHEN", 9.97),
                ("03", "入户玄关 / FOYER", 4.26),
                ("04", "主卧套房 / MASTER SUITE", 17.49),
                ("05", "主卫 / MASTER BATH", 3.69),
                ("06", "女儿房 / DAUGHTER RM", 11.27),
                ("07", "儿子房 / SON RM", 8.50),
                ("08", "客卫 / GUEST BATH", 4.46),
            ],
        }

    if scheme == "B":
        # 方案 B: 北视弧形云朵社交客厅 + 主卧4.02m双一字平行贯通衣帽间 + 客卫洗烘台盆650mm齐平
        return {
            "key": "B",
            "name": "方案 B · 弧形宽厅与双一字衣帽间",
            "title": "方案 B · 弧形社交宽厅 + 主卧4.02m双一字平行贯通衣帽间 + 客卫洗烘台盆650mm齐平",
            "subtitle": "方案B：双一字平行贯通衣帽间 + 弧形云朵客厅 + 优先级①洗烘台盆齐平 ｜ 意式极简 ｜ v2.0.0施工图级",
            "curtain_boxes": BASE_CURTAIN_BOXES,
            "blind_windows": ["W3", "W7"],
            "new_walls": [
                {"name": "女儿房分户隔墙(下段)", "x1": 4512, "y1": 240, "x2": 4632, "y2": 2150},
                {"name": "女儿房分户隔墙(上段)", "x1": 4512, "y1": 3000, "x2": 4632, "y2": 3109},
                {"name": "主卧衣帽间左墙垛", "x1": 3545, "y1": 10310, "x2": 4135, "y2": 10430},
                {"name": "主卧入户轻质隔墙(右段)", "x1": 5000, "y1": 10310, "x2": 6578, "y2": 10430},
                {"name": "客卫门垛微补砌", "x1": 3307, "y1": 8063, "x2": 3545, "y2": 8250},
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
                {"name": "女儿房实木平板门", "hx": 4572, "hy": 3000, "w": 850, "ca": 270, "oa": 0},
                {"name": "客卫防水实木门", "hx": 3426, "hy": 9031, "w": 780, "ca": 270, "oa": 180},
                {"name": "儿子房实木平板门", "hx": 3426, "hy": 9344, "w": 850, "ca": 90, "oa": 180},
                {"name": "主卧实木隐形门", "hx": 4150, "hy": 10370, "w": 850, "ca": 0, "oa": 90},
            ],
            # 主卫采用纯木口袋移门（完全零门扇占用，不碰撞主卫洗手台）
            "sliding_doors": [
                {"name": "主卫纯木口袋移门", "x1": 3395, "y1": 12432, "x2": 3455, "y2": 13235},
            ],
            "cabinets": [
                {"name": "玄关南侧悬浮鞋柜", "type": "low_cab", "x1": 3042, "y1": 240, "x2": 4512, "y2": 620},
                # 宽厅北墙 300mm 悬浮薄电视柜 + 弧形客厅
                {"name": "北墙300mm薄悬空电视柜", "type": "tv_cab", "x1": 6650, "y1": 10010, "x2": 9120, "y2": 10310},
                # 南侧冰箱外置 + 意式干吧长廊
                {"name": "南墙双开门外置冰箱", "type": "fridge", "x1": 4800, "y1": 3342, "x2": 5700, "y2": 3992},
                {"name": "南墙意式水吧薄边柜", "type": "low_cab", "x1": 5700, "y1": 3342, "x2": 9800, "y2": 3722},
                # 开放厨
                *get_shared_kitchen_counters(),
                # 客卫优先级①：洗烘塔(650x650) + 台盆柜(750x650) 与 650mm 完全齐平！
                {"name": "客卫洗烘叠放区(650深)", "type": "appliance_cab", "x1": 1800, "y1": 7572, "x2": 2450, "y2": 8222},
                {"name": "客卫台盆柜(与洗衣机650mm齐平)", "type": "vanity", "x1": 2450, "y1": 7572, "x2": 3200, "y2": 8222},
                # 主卫独立防水台盆（东段，避让马桶）
                {"name": "主卫悬空台盆柜", "type": "vanity", "x1": 2680, "y1": 12348, "x2": 3280, "y2": 12848},
                # 主卧 4.02m 双一字平行贯通式步入衣帽间（950mm 中央走道 X=4125..5075）
                {"name": "衣帽间西侧一字高柜(下段)", "type": "wardrobe", "x1": 3545, "y1": 10430, "x2": 4125, "y2": 12348},
                {"name": "衣帽间西侧一字高柜(上段)", "type": "wardrobe", "x1": 3545, "y1": 13235, "x2": 4125, "y2": 13909},
                {"name": "衣帽间东侧一字背靠衣柜", "type": "wardrobe", "x1": 5075, "y1": 11280, "x2": 5655, "y2": 13909},
                {"name": "主卧南窗边阳光梳妆台", "type": "dressing_table", "x1": 6400, "y1": 10550, "x2": 7800, "y2": 11000},
                # 儿子房
                *son_cabs,
                # 女儿房：南墙床 + 西柜 + 北东连体窗桌（另一种创意排布）
                {"name": "女儿房西侧立柜书架", "type": "wardrobe", "x1": 4632, "y1": 240, "x2": 5150, "y2": 1950},
                {"name": "女儿房W7盲窗通长书桌", "type": "desk", "x1": 7961, "y1": 240, "x2": 8561, "y2": 2509},
                {"name": "女儿房北侧整排连体衣柜", "type": "wardrobe", "x1": 6500, "y1": 2509, "x2": 8561, "y2": 3109},
            ],
            "blocks": [
                # 北视弧形云朵沙发 + 轻质大小圆边几（绝无笨重茶几）+ 东北休闲单椅
                {"block": "CCD_CURVED_SOFA", "layer": "I-FURN-MOVE", "col": 251, "x": 6250, "y": 6750, "rot": 0.0},
                {"block": "CCD_ROUND_TABLES_LIGHT", "layer": "I-FURN-MOVE", "col": 251, "x": 7750, "y": 8550, "rot": 0.0},
                {"block": "CCD_LOUNGE_CHAIR", "layer": "I-FURN-MOVE", "col": 251, "x": 9350, "y": 9050, "rot": 135.0},
                # 沙发后 8 人意式社交长桌 (2600x1000)
                {"block": "CCD_LONG_TABLE_2600_1000", "layer": "I-FURN-MOVE", "col": 251, "x": 6200, "y": 4650, "rot": 0.0},
                {"block": "CCD_CHAIR_DINING", "layer": "I-FURN-MOVE", "col": 251, "x": 6650, "y": 4360, "rot": 180.0},
                {"block": "CCD_CHAIR_DINING", "layer": "I-FURN-MOVE", "col": 251, "x": 7500, "y": 4360, "rot": 180.0},
                {"block": "CCD_CHAIR_DINING", "layer": "I-FURN-MOVE", "col": 251, "x": 8350, "y": 4360, "rot": 180.0},
                {"block": "CCD_CHAIR_DINING", "layer": "I-FURN-MOVE", "col": 251, "x": 6650, "y": 5940, "rot": 0.0},
                {"block": "CCD_CHAIR_DINING", "layer": "I-FURN-MOVE", "col": 251, "x": 7500, "y": 5940, "rot": 0.0},
                {"block": "CCD_CHAIR_DINING", "layer": "I-FURN-MOVE", "col": 251, "x": 8350, "y": 5940, "rot": 0.0},
                {"block": "CCD_CHAIR_DINING", "layer": "I-FURN-MOVE", "col": 251, "x": 5900, "y": 5150, "rot": 90.0},
                {"block": "CCD_CHAIR_DINING", "layer": "I-FURN-MOVE", "col": 251, "x": 9100, "y": 5150, "rot": 270.0},
                # 2.4m 大社交岛台 + 吧凳
                {"block": "CCD_ISLAND_2400", "layer": "I-FURN-MOVE", "col": 251, "x": 4350, "y": 5350, "rot": 0.0},
                {"block": "CCD_STOOL", "layer": "I-FURN-MOVE", "col": 251, "x": 5460, "y": 6050, "rot": 0.0},
                {"block": "CCD_STOOL", "layer": "I-FURN-MOVE", "col": 251, "x": 5460, "y": 6950, "rot": 0.0},
                # 厨卫 + 客卫 650mm 齐平洗烘
                {"block": "CCD_KITCHEN_SINK", "layer": "I-SANITARY", "col": 140, "x": 541, "y": 5760, "rot": 270.0},
                {"block": "CCD_GAS_STOVE", "layer": "I-FURN-FIXD", "col": 251, "x": 2420, "y": 4483, "rot": 0.0},
                {"block": "CCD_TOILET_FLOOR", "layer": "I-SANITARY", "col": 140, "x": 1420, "y": 7572, "rot": 0.0},
                {"block": "CCD_WASHER_DRYER", "layer": "I-FURN-FIXD", "col": 251, "x": 1800, "y": 7572, "rot": 0.0},
                {"block": "CCD_BASIN", "layer": "I-SANITARY", "col": 140, "x": 2825, "y": 7620, "rot": 180.0},
                {"block": "CCD_TOILET_FLOOR", "layer": "I-SANITARY", "col": 140, "x": 2450, "y": 13909, "rot": 180.0},
                {"block": "CCD_BASIN", "layer": "I-SANITARY", "col": 140, "x": 2980, "y": 12800, "rot": 0.0},
                # 主卧睡眠区 + 窄边床头柜 (bed foot to dressing table = 1035mm)
                {"block": "CCD_BED_1800", "layer": "I-FURN-MOVE", "col": 251, "x": 6040, "y": 13909, "rot": 0.0},
                {"block": "CCD_NIGHTSTAND_SLIM", "layer": "I-FURN-MOVE", "col": 251, "x": 5675, "y": 13909, "rot": 0.0},
                {"block": "CCD_NIGHTSTAND_SLIM", "layer": "I-FURN-MOVE", "col": 251, "x": 7860, "y": 13909, "rot": 0.0},
                # 儿子房
                *son_blocks,
                # 女儿房（南墙床头不朝窗 + 桌柜连体）
                {"block": "CCD_TATAMI_1350", "layer": "I-FURN-MOVE", "col": 251, "x": 6530, "y": 240, "rot": 90.0},
                {"block": "CCD_STUDY_CHAIR", "layer": "I-FURN-MOVE", "col": 251, "x": 7680, "y": 1370, "rot": 90.0},
                # 尺度小黑人
                {"block": "CCD_HUMAN", "layer": "I-ANNO-TEXT", "col": 7, "x": 3650, "y": 2050, "rot": 90.0},
                {"block": "CCD_HUMAN", "layer": "I-ANNO-TEXT", "col": 7, "x": 4600, "y": 12100, "rot": 0.0},
                {"block": "CCD_HUMAN", "layer": "I-ANNO-TEXT", "col": 7, "x": 2825, "y": 8620, "rot": 180.0},
            ],
            "tv_cone": {"origin": (7885, 10010), "p1": (6250, 7900), "p2": (9450, 7900)},
            "rug": (6500, 7950, 9200, 9650),
            "annos": [
                (7850, 9320, 165, "北视弧形客厅 · 46.1㎡"),
                (7500, 5150, 140, "8人社交长桌"),
                (7885, 9820, 115, "300mm悬空电视柜"),
                (4780, 6550, 130, "2.4m中岛"),
                (1750, 5800, 160, "开放式厨房 · 10.0㎡"),
                (3800, 1450, 140, "玄关"),
                (6950, 11420, 165, "主卧区 · 17.5㎡"),
                (4600, 13450, 115, "双一字衣帽间"),
                (1850, 12920, 135, "主卫 · 3.7㎡"),
                (1850, 8650, 125, "客卫 · 650洗烘齐平"),
                (2120, 9780, 140, "儿子房 · 8.5㎡"),
                (7250, 2000, 135, "女儿房 · 11.3㎡"),
            ],
            "areas": [
                ("01", "大宽厅 / LIVING & SOCIAL", 46.09),
                ("02", "开放式厨房 / OPEN KITCHEN", 9.97),
                ("03", "入户玄关 / FOYER", 4.26),
                ("04", "主卧+双一字衣帽 / MASTER", 17.49),
                ("05", "主卫 / MASTER BATH", 3.69),
                ("06", "女儿房 / DAUGHTER RM", 11.27),
                ("07", "儿子房 / SON RM", 8.50),
                ("08", "客卫干湿齐平 / GUEST BATH", 4.46),
            ],
        }

    # 方案 C: 90°东向全景窗大宽厅 + 沙发背岛式书桌 + 东视窗景主卧 + 女儿房二级靠实墙桌柜连体释放飘窗
    return {
        "key": "C",
        "name": "方案 C · 东向全景窗厅与窗景主卧",
        "title": "方案 C · 东向5.39m全景窗大宽厅 + 竖向后置2.6m长桌 + 东视窗景主卧 + 女儿房靠实墙桌柜一体",
        "subtitle": "方案C：90°全景轴线重构 + 优先级②客厅内嵌洗烘 + 二级靠实墙桌柜释放W7窗景 ｜ v2.0.0施工图级",
        "curtain_boxes": [
            *BASE_CURTAIN_BOXES,
            {"name": "女儿房W7_250窗帘盒", "win": "W7", "x1": 8311, "y1": 240, "x2": 8561, "y2": 2509, "edge": "left"},
        ],
        "blind_windows": ["W3"],
        "new_walls": [
            {"name": "女儿房分户隔墙(下段)", "x1": 4512, "y1": 240, "x2": 4632, "y2": 2150},
            {"name": "女儿房分户隔墙(上段)", "x1": 4512, "y1": 3000, "x2": 4632, "y2": 3109},
            {"name": "主卧入户墙垛(左段)", "x1": 3545, "y1": 10310, "x2": 3680, "y2": 10430},
            {"name": "主卧入户轻质隔墙(右段)", "x1": 4500, "y1": 10310, "x2": 6578, "y2": 10430},
            {"name": "主卧岛式衣柜床头背景墙", "x1": 5080, "y1": 11250, "x2": 5200, "y2": 13909},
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
            {"name": "女儿房实木平板门", "hx": 4572, "hy": 3000, "w": 850, "ca": 270, "oa": 0},
            {"name": "客卫防水实木门", "hx": 3426, "hy": 9031, "w": 800, "ca": 270, "oa": 180},
            {"name": "儿子房实木平板门", "hx": 3426, "hy": 9344, "w": 850, "ca": 90, "oa": 180},
            {"name": "主卧实木隐形门", "hx": 3680, "hy": 10370, "w": 820, "ca": 0, "oa": 90},
            {"name": "主卫防水实木门", "hx": 3425, "hy": 12432, "w": 800, "ca": 90, "oa": 180},
        ],
        "sliding_doors": [],
        "cabinets": [
            {"name": "玄关南侧悬浮鞋柜", "type": "low_cab", "x1": 3042, "y1": 240, "x2": 4512, "y2": 620},
            # 东向全景窗下 300mm 极低矮影音地台（留出 W6 250mm 窗帘盒 X=9909..10159）
            {"name": "东向W6窗前300mm极薄影音地台", "type": "tv_cab", "x1": 9550, "y1": 5000, "x2": 9850, "y2": 8400},
            # 北墙外置双开门冰箱 + 满墙意式展示高柜（冰箱 x1=5200 >= 3545）
            {"name": "双开门外置冰箱", "type": "fridge", "x1": 5200, "y1": 9660, "x2": 6100, "y2": 10310},
            {"name": "北侧满墙意式餐边高柜", "type": "tall_cab", "x1": 6100, "y1": 9660, "x2": 9600, "y2": 10310},
            # 优先级②：沙发后/客卫背墙客厅定制机位隐形洗烘柜
            {"name": "客厅定制家政洗烘高柜(优先级②)", "type": "appliance_cab", "x1": 3545, "y1": 7550, "x2": 4195, "y2": 8200},
            # 开放厨 + 东延半岛操作吧台（南台面贴烟道齐平包边）
            {"name": "厨房西向台面", "type": "counter", "x1": 241, "y1": 4183, "x2": 841, "y2": 7097},
            {"name": "厨房南向台面(烟道左)", "type": "counter", "x1": 841, "y1": 4183, "x2": 1676, "y2": 4783},
            {"name": "厨房南向台面(烟道前包边)", "type": "counter", "x1": 1676, "y1": 4621, "x2": 2005, "y2": 4783},
            {"name": "厨房南向台面(烟道右)", "type": "counter", "x1": 2005, "y1": 4183, "x2": 3550, "y2": 4783},
            {"name": "厨房北向台面", "type": "counter", "x1": 841, "y1": 6747, "x2": 2400, "y2": 7347},
            # 客卫 + 主卫台盆
            {"name": "客卫洗手台", "type": "vanity", "x1": 1850, "y1": 7572, "x2": 2700, "y2": 8092},
            {"name": "主卫悬空台盆柜", "type": "vanity", "x1": 1850, "y1": 12348, "x2": 2580, "y2": 12828},
            # 主卧岛式衣柜墙背后 + 东向窗景梳妆台
            {"name": "主卧岛式衣柜(955mm更衣走廊)", "type": "wardrobe", "x1": 4500, "y1": 11250, "x2": 5080, "y2": 13909},
            {"name": "主卧东北角窗景梳妆台", "type": "dressing_table", "x1": 7250, "y1": 13409, "x2": 8250, "y2": 13909},
            # 儿子房
            *son_cabs,
            # 女儿房：二级靠实墙“北墙通长衣柜+书桌一体”，彻底解放东面 W7 全景窗与 250mm 窗帘盒！
            {"name": "女儿房北墙整排连体衣柜", "type": "wardrobe", "x1": 5600, "y1": 2509, "x2": 7100, "y2": 3109},
            {"name": "女儿房北墙连体书桌(避让W7窗帘盒)", "type": "desk", "x1": 7100, "y1": 2509, "x2": 8311, "y2": 3109},
        ],
        "blocks": [
            # 90° 朝东全景沙发 (X=6550..7550, Y=5100..8300) + 轻盈圆形边几
            {"block": "CCD_SOFA_ITALIAN_3200", "layer": "I-FURN-MOVE", "col": 251, "x": 6550, "y": 8300, "rot": 270.0},
            {"block": "CCD_SIDE_TABLE_R460", "layer": "I-FURN-MOVE", "col": 251, "x": 7950, "y": 4800, "rot": 0.0},
            # 竖向沙发后置 2.6m 家庭长桌 (X=4550..5500, Y=4900..7500 -> 距沙发背1050mm，距半岛1000mm)
            {"block": "CCD_LONG_TABLE_2600_950", "layer": "I-FURN-MOVE", "col": 251, "x": 5500, "y": 4900, "rot": 90.0},
            {"block": "CCD_CHAIR_DINING", "layer": "I-FURN-MOVE", "col": 251, "x": 5800, "y": 5400, "rot": 270.0},
            {"block": "CCD_CHAIR_DINING", "layer": "I-FURN-MOVE", "col": 251, "x": 5800, "y": 6200, "rot": 270.0},
            {"block": "CCD_CHAIR_DINING", "layer": "I-FURN-MOVE", "col": 251, "x": 5800, "y": 7000, "rot": 270.0},
            {"block": "CCD_CHAIR_DINING", "layer": "I-FURN-MOVE", "col": 251, "x": 4250, "y": 5400, "rot": 90.0},
            {"block": "CCD_CHAIR_DINING", "layer": "I-FURN-MOVE", "col": 251, "x": 4250, "y": 6200, "rot": 90.0},
            {"block": "CCD_CHAIR_DINING", "layer": "I-FURN-MOVE", "col": 251, "x": 4250, "y": 7000, "rot": 90.0},
            # 东延厨房吧台半岛
            {"block": "CCD_PENINSULA_2000", "layer": "I-FURN-MOVE", "col": 251, "x": 2750, "y": 4783, "rot": 0.0},
            # 厨卫 + 优先级②洗烘
            {"block": "CCD_KITCHEN_SINK", "layer": "I-SANITARY", "col": 140, "x": 541, "y": 5760, "rot": 270.0},
            {"block": "CCD_GAS_STOVE", "layer": "I-FURN-FIXD", "col": 251, "x": 2440, "y": 4483, "rot": 0.0},
            {"block": "CCD_TOILET_FLOOR", "layer": "I-SANITARY", "col": 140, "x": 1480, "y": 7572, "rot": 0.0},
            {"block": "CCD_BASIN", "layer": "I-SANITARY", "col": 140, "x": 2275, "y": 8062, "rot": 0.0},
            {"block": "CCD_TOILET_FLOOR", "layer": "I-SANITARY", "col": 140, "x": 2450, "y": 13909, "rot": 180.0},
            {"block": "CCD_BASIN", "layer": "I-SANITARY", "col": 140, "x": 2215, "y": 12390, "rot": 180.0},
            {"block": "CCD_WASHER_DRYER", "layer": "I-FURN-FIXD", "col": 251, "x": 3545, "y": 7550, "rot": 0.0},
            # 东视窗景主卧大床（X=5200..7200, Y=11350..13150, 床头靠5200隔墙，面向东窗W2！）
            {"block": "CCD_BED_1800", "layer": "I-FURN-MOVE", "col": 251, "x": 5200, "y": 11350, "rot": 90.0},
            {"block": "CCD_NIGHTSTAND", "layer": "I-FURN-MOVE", "col": 251, "x": 5200, "y": 13190, "rot": 90.0},
            {"block": "CCD_NIGHTSTAND", "layer": "I-FURN-MOVE", "col": 251, "x": 5200, "y": 10850, "rot": 90.0},
            # 儿子房
            *son_blocks,
            # 女儿房：1.4m 意式悬浮床靠西墙，北墙连体桌柜，W7 东窗前完全留白
            {"block": "CCD_BED_1400", "layer": "I-FURN-MOVE", "col": 251, "x": 4632, "y": 240, "rot": 90.0},
            {"block": "CCD_STUDY_CHAIR", "layer": "I-FURN-MOVE", "col": 251, "x": 7700, "y": 2180, "rot": 180.0},
            # 尺度小黑人
            {"block": "CCD_HUMAN", "layer": "I-ANNO-TEXT", "col": 7, "x": 3650, "y": 2050, "rot": 90.0},
            {"block": "CCD_HUMAN", "layer": "I-ANNO-TEXT", "col": 7, "x": 4020, "y": 12580, "rot": 0.0},
            {"block": "CCD_HUMAN", "layer": "I-ANNO-TEXT", "col": 7, "x": 8500, "y": 6700, "rot": 270.0},
        ],
        "tv_cone": {"origin": (9550, 6700), "p1": (7550, 5100), "p2": (7550, 8300)},
        "rug": (7700, 5200, 9300, 8200),
        "annos": [
            (8520, 7450, 165, "东向全景宽厅 · 46.1㎡"),
            (5025, 7200, 120, "2.6m长桌"),
            (9220, 4450, 110, "300mm影音地台"),
            (3150, 5800, 120, "2.0m半岛"),
            (1750, 6050, 155, "开放厨 · 10.0㎡"),
            (3800, 1450, 140, "玄关"),
            (7750, 12250, 165, "窗景主卧 · 17.5㎡"),
            (4020, 11700, 110, "更衣走廊"),
            (1850, 13150, 135, "主卫 · 3.7㎡"),
            (2150, 8450, 135, "客卫 · 4.5㎡"),
            (2120, 9780, 140, "儿子房 · 8.5㎡"),
            (7480, 1100, 140, "女儿房 · 11.3㎡"),
            (7480, 1520, 110, "靠墙桌柜 · 解放W7窗"),
        ],
        "areas": [
            ("01", "东视全景宽厅 / EAST LIVING", 46.09),
            ("02", "开放式厨房 / OPEN KITCHEN", 9.97),
            ("03", "入户玄关 / FOYER", 4.26),
            ("04", "窗景平权主卧 / MASTER", 17.49),
            ("05", "主卫 / MASTER BATH", 3.69),
            ("06", "女儿房(二级桌柜) / DAUGHTER", 11.27),
            ("07", "儿子房 / SON RM", 8.50),
            ("08", "客卫 / GUEST BATH", 4.46),
        ],
    }


# ---------------------------------------------------------------------------
# 4. CAD Geometry Primitives & 4 Mandatory Sheet Elements
# ---------------------------------------------------------------------------

def rect_lines(x1, y1, x2, y2):
    return [(x1, y1, x2, y1), (x2, y1, x2, y2), (x2, y2, x1, y2), (x1, y2, x1, y1)]


def dashed_line_segs(x1, y1, x2, y2, dash=110.0, gap=70.0):
    dx, dy = x2 - x1, y2 - y1
    dist = math.hypot(dx, dy)
    if dist < 1e-6:
        return []
    ux, uy = dx / dist, dy / dist
    segs = []
    pos = 0.0
    while pos < dist:
        p1, p2 = pos, min(dist, pos + dash)
        segs.append((x1 + ux * p1, y1 + uy * p1, x1 + ux * p2, y1 + uy * p2))
        pos += dash + gap
    return segs


def door_entities(hx, hy, w, closed_ang_deg, open_ang_deg):
    ca, oa = math.radians(closed_ang_deg), math.radians(open_ang_deg)
    lx1, ly1 = hx, hy
    lx2, ly2 = hx + w * math.cos(oa), hy + w * math.sin(oa)
    diff = (open_ang_deg - closed_ang_deg) % 360.0
    a1, a2 = (closed_ang_deg, open_ang_deg) if diff <= 180.0 else (open_ang_deg, closed_ang_deg)
    perp = oa + math.pi / 2.0
    t = 42.0
    pts = [
        (lx1, ly1), (lx2, ly2),
        (lx2 + t * math.cos(perp), ly2 + t * math.sin(perp)),
        (lx1 + t * math.cos(perp), ly1 + t * math.sin(perp)),
    ]
    lines = [(pts[k][0], pts[k][1], pts[(k + 1) % 4][0], pts[(k + 1) % 4][1]) for k in range(4)]
    _ = ca
    return lines, (hx, hy, w, a1 % 360.0, a2 % 360.0)


def generate_plan_primitives(spec: dict):
    """Build DXF/SVG CAD primitives including gray/green solid fills, V-cones, and 3-tier exterior dims."""
    lines, circles, arcs, texts, inserts = [], [], [], [], []
    solids = []  # (layer, col, x1, y1, x2, y2)

    # 0. Gray structural wall solid fills + Green new wall / extended pipe wall fills
    for x1, y1, x2, y2 in ORIG_WALL_SOLID_RECTS:
        solids.append(("A-WALL-ORIG-FILL", 253, x1, y1, x2, y2))

    for nw in spec["new_walls"]:
        x1, y1, x2, y2 = nw["x1"], nw["y1"], nw["x2"], nw["y2"]
        solids.append(("A-WALL-NEW-FILL", 3, x1, y1, x2, y2))
        for lx1, ly1, lx2, ly2 in rect_lines(x1, y1, x2, y2):
            lines.append(("A-WALL-NEW", 3, lx1, ly1, lx2, ly2))

    for ep in spec["ext_pipe_walls"] + BASE_PIPE_BOXES:
        x1, y1, x2, y2 = ep["x1"], ep["y1"], ep["x2"], ep["y2"]
        solids.append(("A-WALL-NEW-FILL", 3, x1, y1, x2, y2))
        for lx1, ly1, lx2, ly2 in rect_lines(x1, y1, x2, y2):
            lines.append(("A-WALL-NEW", 3, lx1, ly1, lx2, ly2))
        lines.append(("A-WALL-NEW", 252, x1, y1, x2, y2))
        lines.append(("A-WALL-NEW", 252, x1, y2, x2, y1))

    # 1. Doors (solid wood only; optional wood pocket door)
    for d in spec["doors"]:
        dl, (cx, cy, r, a1, a2) = door_entities(d["hx"], d["hy"], d["w"], d["ca"], d["oa"])
        for lx1, ly1, lx2, ly2 in dl:
            lines.append(("A-DOOR", 251, lx1, ly1, lx2, ly2))
        arcs.append(("A-DOOR", 253, cx, cy, r, a1, a2))

    for sd in spec.get("sliding_doors", []):
        x1, y1, x2, y2 = sd["x1"], sd["y1"], sd["x2"], sd["y2"]
        for lx1, ly1, lx2, ly2 in rect_lines(x1, y1, x2, y2):
            lines.append(("A-DOOR", 251, lx1, ly1, lx2, ly2))
        lines.append(("A-DOOR", 3, (x1 + x2) / 2, y1, (x1 + x2) / 2, y2))

    # 2. Custom built-in cabinetry with slim-X / hanger rails
    for cab in spec["cabinets"]:
        x1, y1, x2, y2 = cab["x1"], cab["y1"], cab["x2"], cab["y2"]
        ctype = cab["type"]
        for lx1, ly1, lx2, ly2 in rect_lines(x1, y1, x2, y2):
            lines.append(("I-FURN-FIXD", 251, lx1, ly1, lx2, ly2))
        horiz = (x2 - x1) >= (y2 - y1)
        if ctype == "wardrobe":
            if horiz:
                mid_y = (y1 + y2) / 2.0
                lines.append(("I-FURN-FIXD", 252, x1 + 30, mid_y, x2 - 30, mid_y))
                cx = x1 + 95
                while cx < x2 - 60:
                    lines.append(("I-FURN-FIXD", 252, cx, y1 + 70, cx, y2 - 70))
                    lines.append(("I-FURN-FIXD", 252, cx + 28, y1 + 110, cx + 28, y2 - 110))
                    cx += 135
            else:
                mid_x = (x1 + x2) / 2.0
                lines.append(("I-FURN-FIXD", 252, mid_x, y1 + 30, mid_x, y2 - 30))
                cy = y1 + 95
                while cy < y2 - 60:
                    lines.append(("I-FURN-FIXD", 252, x1 + 70, cy, x2 - 70, cy))
                    lines.append(("I-FURN-FIXD", 252, x1 + 110, cy + 28, x2 - 110, cy + 28))
                    cy += 135
        elif ctype in ("tall_cab", "low_cab", "appliance_cab", "tv_cab"):
            span = (x2 - x1) if horiz else (y2 - y1)
            nmod = max(1, round(span / 580.0))
            step = span / nmod
            for k in range(nmod):
                if horiz:
                    nx1, nx2 = x1 + k * step, x1 + (k + 1) * step
                    lines.append(("I-FURN-FIXD", 252, nx1, y1, nx2, y2))
                    lines.append(("I-FURN-FIXD", 252, nx1, y2, nx2, y1))
                else:
                    ny1, ny2 = y1 + k * step, y1 + (k + 1) * step
                    lines.append(("I-FURN-FIXD", 252, x1, ny1, x2, ny2))
                    lines.append(("I-FURN-FIXD", 252, x1, ny2, x2, ny1))
        elif ctype == "fridge":
            lines.append(("I-FURN-FIXD", 251, (x1 + x2) / 2.0, y1, (x1 + x2) / 2.0, y2))
            lines.append(("I-FURN-FIXD", 252, x1 + 40, y1 + 40, x2 - 40, y1 + 40))
        elif ctype in ("desk", "dressing_table"):
            for lx1, ly1, lx2, ly2 in rect_lines(x1 + 25, y1 + 25, x2 - 25, y2 - 25):
                lines.append(("I-FURN-FIXD", 252, lx1, ly1, lx2, ly2))

    # 3. Walk-in shower stone drain grooves + single linear glass partition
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

    # 4. 250mm Curtain boxes + Structural beams + Rug + V-Cone dashed sightlines
    for cb in spec["curtain_boxes"]:
        x1, y1, x2, y2 = cb["x1"], cb["y1"], cb["x2"], cb["y2"]
        ex = x1 if cb["edge"] == "left" else x2
        for sx1, sy1, sx2, sy2 in dashed_line_segs(ex, y1, ex, y2, 110, 70):
            lines.append(("I-CEIL-BEAM", 3, sx1, sy1, sx2, sy2))
    for bx1, by1, bx2, by2 in BEAM_LINES:
        for sx1, sy1, sx2, sy2 in dashed_line_segs(bx1, by1, bx2, by2, 140, 80):
            lines.append(("I-CEIL-BEAM", 3, sx1, sy1, sx2, sy2))

    rx1, ry1, rx2, ry2 = spec["rug"]
    for edge in rect_lines(rx1, ry1, rx2, ry2):
        for sx1, sy1, sx2, sy2 in dashed_line_segs(*edge, 130, 85):
            lines.append(("I-FURN-MOVE", 253, sx1, sy1, sx2, sy2))

    cone = spec["tv_cone"]
    for pt in (cone["p1"], cone["p2"]):
        for sx1, sy1, sx2, sy2 in dashed_line_segs(cone["origin"][0], cone["origin"][1], pt[0], pt[1], 145, 95):
            lines.append(("I-ANNO-TEXT", 4, sx1, sy1, sx2, sy2))

    # 5. Native CCD BLOCK INSERTs
    for p in spec["blocks"]:
        inserts.append((p["layer"], p["col"], p["block"], p["x"], p["y"], p["rot"]))

    # 6. Room titles & window callouts
    for ax, ay, ah, at in spec["annos"]:
        texts.append(("I-ANNO-TEXT", 7, ax, ay, ah, at))
    for w in WINDOWS:
        texts.append(("I-ANNO-TEXT", 4, w["tx"], w["ty"], 96, f"{w['id']} K={w['w']} BL={w['bl']} H={w['h']}"))

    return {"lines": lines, "circles": circles, "arcs": arcs, "texts": texts, "inserts": inserts, "solids": solids}


# ---------------------------------------------------------------------------
# 5. Pure-White #FFFFFF Gridless CCD SVG (with 3-Tier Exterior Dims + Right EXPLICATION Title Block)
# ---------------------------------------------------------------------------

def xform_pt(px, py, ix, iy, rot_deg):
    rad = math.radians(rot_deg)
    c, s = math.cos(rad), math.sin(rad)
    return ix + px * c - py * s, iy + px * s + py * c


def draw_dim_chain_h(svg_el, map_x, map_y, segs_x, y_local, label_above=True):
    """Draw continuous horizontal dimension line with architectural 45° tick marks."""
    sy = map_y(y_local)
    x_start, x_end = map_x(segs_x[0]), map_x(segs_x[-1])
    svg_el.append(f'<line x1="{x_start:.2f}" y1="{sy:.2f}" x2="{x_end:.2f}" y2="{sy:.2f}" class="dim-line"/>')
    for i, xval in enumerate(segs_x):
        sx = map_x(xval)
        svg_el.append(f'<line x1="{sx:.2f}" y1="{sy - 8:.2f}" x2="{sx:.2f}" y2="{sy + 8:.2f}" class="dim-line"/>')
        svg_el.append(f'<line x1="{sx - 4:.2f}" y1="{sy + 4:.2f}" x2="{sx + 4:.2f}" y2="{sy - 4:.2f}" class="dim-tick"/>')
        if i + 1 < len(segs_x):
            span = round(abs(segs_x[i + 1] - xval))
            mx = (sx + map_x(segs_x[i + 1])) / 2.0
            ty = sy - 5 if label_above else sy + 12
            svg_el.append(f'<text x="{mx:.2f}" y="{ty:.2f}" class="dim-txt">{span}</text>')


def draw_dim_chain_v(svg_el, map_x, map_y, segs_y, x_local, label_left=True):
    """Draw continuous vertical dimension line with architectural 45° tick marks."""
    sx = map_x(x_local)
    y_start, y_end = map_y(segs_y[0]), map_y(segs_y[-1])
    svg_el.append(f'<line x1="{sx:.2f}" y1="{y_start:.2f}" x2="{sx:.2f}" y2="{y_end:.2f}" class="dim-line"/>')
    for i, yval in enumerate(segs_y):
        sy = map_y(yval)
        svg_el.append(f'<line x1="{sx - 8:.2f}" y1="{sy:.2f}" x2="{sx + 8:.2f}" y2="{sy:.2f}" class="dim-line"/>')
        svg_el.append(f'<line x1="{sx - 4:.2f}" y1="{sy + 4:.2f}" x2="{sx + 4:.2f}" y2="{sy - 4:.2f}" class="dim-tick"/>')
        if i + 1 < len(segs_y):
            span = round(abs(segs_y[i + 1] - yval))
            my = (sy + map_y(segs_y[i + 1])) / 2.0
            tx = sx - 6 if label_left else sx + 12
            svg_el.append(
                f'<text x="{tx:.2f}" y="{my:.2f}" transform="rotate(-90 {tx:.2f} {my:.2f})" class="dim-txt">{span}</text>'
            )


def render_svg(ox, oy, W, H, orig_lines, orig_arcs, orig_circles, spec, prims, block_defs):
    pad_l, pad_r, pad_t, pad_b = 2050, 4100, 1900, 1700
    scale = 0.145
    vw = (W + pad_l + pad_r) * scale
    vh = (H + pad_t + pad_b) * scale

    def mx(lx):
        return (lx + pad_l) * scale

    def my(ly):
        return (H + pad_t - ly) * scale

    s = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {vw:.1f} {vh:.1f}" width="{vw:.1f}" height="{vh:.1f}">',
        '<defs><style>',
        '  text { font-family: "PingFang SC", "Helvetica Neue", "Microsoft YaHei", sans-serif; }',
        '  .wall-gray { fill: #C5CCD6; stroke: none; }',
        '  .wall-green { fill: #4ADE80; fill-opacity: 0.55; stroke: #15803D; stroke-width: 1.5; }',
        '  .orig-wall { stroke: #111827; stroke-width: 1.9; stroke-linecap: square; fill: none; }',
        '  .orig-win { stroke: #0284C7; stroke-width: 1.2; fill: none; }',
        '  .orig-dim { stroke: #CBD5E1; stroke-width: 0.65; fill: none; }',
        '  .door-leaf { stroke: #0F172A; stroke-width: 1.45; fill: #FFFFFF; fill-opacity: 0.7; }',
        '  .door-arc { stroke: #64748B; stroke-width: 0.85; stroke-dasharray: 4 3; fill: none; }',
        '  .cab-main { stroke: #1E293B; stroke-width: 1.3; fill: #F8FAFC; }',
        '  .cab-x { stroke: #94A3B8; stroke-width: 0.7; fill: none; }',
        '  .furn-dark { stroke: #0F172A; stroke-width: 1.35; fill: #FFFFFF; fill-opacity: 0.92; stroke-linejoin: round; }',
        '  .furn-soft { stroke: #475569; stroke-width: 0.9; fill: none; stroke-linejoin: round; }',
        '  .sanitary { stroke: #0369A1; stroke-width: 1.25; fill: #F0F9FF; fill-opacity: 0.65; }',
        '  .glass-screen { stroke: #0284C7; stroke-width: 2.2; fill: #BAE6FD; fill-opacity: 0.5; }',
        '  .ceil-dash { stroke: #10B981; stroke-width: 0.9; stroke-dasharray: 6 4; fill: none; }',
        '  .rug-dash { stroke: #94A3B8; stroke-width: 0.9; stroke-dasharray: 7 5; fill: #F8FAFC; fill-opacity: 0.4; }',
        '  .tv-cone { stroke: #0284C7; stroke-width: 1.05; stroke-dasharray: 7 4; fill: none; }',
        '  .dim-line { stroke: #475569; stroke-width: 0.75; fill: none; }',
        '  .dim-tick { stroke: #0F172A; stroke-width: 1.25; }',
        '  .dim-txt { font-size: 11px; fill: #334155; font-weight: 600; text-anchor: middle; }',
        '  .human-sil { stroke: #0F172A; stroke-width: 1.2; fill: #1E293B; fill-opacity: 0.82; }',
        '  .anno-room { font-size: 17px; font-weight: 700; fill: #0F172A; text-anchor: middle; }',
        '  .anno-sub { font-size: 12.5px; font-weight: 600; fill: #1E293B; text-anchor: middle; }',
        '  .anno-win { font-size: 11.5px; font-weight: 600; fill: #0369A1; text-anchor: middle; }',
        '  .title-main { font-size: 22px; font-weight: 800; fill: #0F172A; }',
        '  .title-sub { font-size: 13px; font-weight: 500; fill: #475569; }',
        '  .panel-hdr { font-size: 15px; font-weight: 800; fill: #0F172A; letter-spacing: 0.5px; }',
        '  .panel-txt { font-size: 12px; font-weight: 500; fill: #334155; }',
        '  .panel-num { font-size: 12px; font-weight: 700; fill: #0F172A; text-anchor: end; }',
        '</style></defs>',
        f'<rect width="{vw:.1f}" height="{vh:.1f}" fill="#FFFFFF"/>',
    ]

    # Title banner (top left)
    s.append(f'<text x="48" y="42" class="title-main">{html.escape(spec["title"])}</text>')
    s.append(f'<text x="48" y="65" class="title-sub">{html.escape(spec["subtitle"])} ｜ 单位: mm ｜ 承重灰填 · 新建绿填 · 严禁长虹/卧玻/壁挂</text>')

    # 1. Gray structural fills
    for x1, y1, x2, y2 in ORIG_WALL_SOLID_RECTS:
        rx, ry = mx(x1), my(y2)
        rw, rh = (x2 - x1) * scale, (y2 - y1) * scale
        s.append(f'<rect x="{rx:.2f}" y="{ry:.2f}" width="{rw:.2f}" height="{rh:.2f}" class="wall-gray"/>')

    # 2. Source architectural lines/arcs
    for ln in orig_lines:
        lay = ln["layer"]
        if lay in ("0", "Defpoints"):
            continue
        x1, y1, x2, y2 = mx(ln["x1"] - ox), my(ln["y1"] - oy), mx(ln["x2"] - ox), my(ln["y2"] - oy)
        cls = "orig-win" if lay == "WINDOW" else ("orig-wall" if lay == "wall" else "orig-dim")
        s.append(f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" class="{cls}"/>')

    for ar in orig_arcs:
        cx, cy = mx(ar["cx"] - ox), my(ar["cy"] - oy)
        r = ar["r"] * scale
        a1, a2 = math.radians(ar["a1"]), math.radians(ar["a2"])
        x1, y1 = cx + r * math.cos(a1), cy - r * math.sin(a1)
        x2, y2 = cx + r * math.cos(a2), cy - r * math.sin(a2)
        large = 1 if ((ar["a2"] - ar["a1"]) % 360) > 180 else 0
        s.append(f'<path d="M {x1:.2f} {y1:.2f} A {r:.2f} {r:.2f} 0 {large} 0 {x2:.2f} {y2:.2f}" class="door-arc"/>')

    # 3. Rug
    rx1, ry1, rx2, ry2 = spec["rug"]
    s.append(f'<rect x="{mx(rx1):.2f}" y="{my(ry2):.2f}" width="{(rx2 - rx1) * scale:.2f}" height="{(ry2 - ry1) * scale:.2f}" rx="8" class="rug-dash"/>')

    # 4. Green new walls & extended pipe boxes
    for nw in spec["new_walls"] + spec["ext_pipe_walls"] + BASE_PIPE_BOXES:
        x1, y1, x2, y2 = nw["x1"], nw["y1"], nw["x2"], nw["y2"]
        s.append(f'<rect x="{mx(x1):.2f}" y="{my(y2):.2f}" width="{(x2 - x1) * scale:.2f}" height="{(y2 - y1) * scale:.2f}" class="wall-green"/>')

    # 5. Built-in cabinets
    for cab in spec["cabinets"]:
        x1, y1, x2, y2 = cab["x1"], cab["y1"], cab["x2"], cab["y2"]
        s.append(f'<rect x="{mx(x1):.2f}" y="{my(y2):.2f}" width="{(x2 - x1) * scale:.2f}" height="{(y2 - y1) * scale:.2f}" class="cab-main"/>')

    for lay, col, x1, y1, x2, y2 in prims["lines"]:
        if lay == "I-FURN-FIXD":
            s.append(f'<line x1="{mx(x1):.2f}" y1="{my(y1):.2f}" x2="{mx(x2):.2f}" y2="{my(y2):.2f}" class="cab-x"/>')
        elif lay == "I-CEIL-BEAM":
            s.append(f'<line x1="{mx(x1):.2f}" y1="{my(y1):.2f}" x2="{mx(x2):.2f}" y2="{my(y2):.2f}" class="ceil-dash"/>')

    # 6. Showers + single linear glass screens
    for sh in spec["showers"]:
        s.append(f'<rect x="{mx(sh["x1"] + 60):.2f}" y="{my(sh["y2"] - 60):.2f}" width="{(sh["x2"] - sh["x1"] - 120) * scale:.2f}" height="{(sh["y2"] - sh["y1"] - 120) * scale:.2f}" class="sanitary"/>')
        hx, hy = sh["head"]
        s.append(f'<circle cx="{mx(hx):.2f}" cy="{my(hy):.2f}" r="{92 * scale:.2f}" class="sanitary"/>')
    for gs in spec["glass_screens"]:
        s.append(f'<rect x="{mx(gs["x1"]):.2f}" y="{my(gs["y2"]):.2f}" width="{max(3.0, (gs["x2"] - gs["x1"]) * scale):.2f}" height="{max(3.0, (gs["y2"] - gs["y1"]) * scale):.2f}" class="glass-screen"/>')

    # 7. Doors + pocket doors
    for d in spec["doors"]:
        dl, (cx, cy, r, a1, a2) = door_entities(d["hx"], d["hy"], d["w"], d["ca"], d["oa"])
        pts_str = " ".join(f"{mx(dl[k][0]):.2f},{my(dl[k][1]):.2f}" for k in range(4))
        s.append(f'<polygon points="{pts_str}" class="door-leaf"/>')
        ra1, ra2 = math.radians(a1), math.radians(a2)
        ax1, ay1 = mx(cx) + r * scale * math.cos(ra1), my(cy) - r * scale * math.sin(ra1)
        ax2, ay2 = mx(cx) + r * scale * math.cos(ra2), my(cy) - r * scale * math.sin(ra2)
        large = 1 if ((a2 - a1) % 360) > 180 else 0
        s.append(f'<path d="M {ax1:.2f} {ay1:.2f} A {r * scale:.2f} {r * scale:.2f} 0 {large} 0 {ax2:.2f} {ay2:.2f}" class="door-arc"/>')

    for sd in spec.get("sliding_doors", []):
        x1, y1, x2, y2 = sd["x1"], sd["y1"], sd["x2"], sd["y2"]
        s.append(f'<rect x="{mx(x1):.2f}" y="{my(y2):.2f}" width="{(x2 - x1) * scale:.2f}" height="{(y2 - y1) * scale:.2f}" class="door-leaf"/>')

    # 8. V-Cone sightlines
    cone = spec["tv_cone"]
    for pt in (cone["p1"], cone["p2"]):
        s.append(f'<line x1="{mx(cone["origin"][0]):.2f}" y1="{my(cone["origin"][1]):.2f}" x2="{mx(pt[0]):.2f}" y2="{my(pt[1]):.2f}" class="tv-cone"/>')

    # 9. Render all CCD BLOCK INSERTs in SVG
    for p in spec["blocks"]:
        bdef = block_defs[p["block"]]
        ix, iy, rot = p["x"], p["y"], p["rot"]
        is_human = (p["block"] == "CCD_HUMAN")
        is_sanitary = (p["layer"] == "I-SANITARY")
        for col, pts, closed in bdef.get("polys", []):
            tpts = [xform_pt(px, py, ix, iy, rot) for px, py in pts]
            pts_str = " ".join(f"{mx(x):.2f},{my(y):.2f}" for x, y in tpts)
            cls = "human-sil" if is_human else ("sanitary" if is_sanitary else ("furn-dark" if col == 251 else "furn-soft"))
            tag = "polygon" if closed else "polyline"
            s.append(f'<{tag} points="{pts_str}" class="{cls}"/>')
        for col, cx, cy, r in bdef.get("circles", []):
            tx, ty = xform_pt(cx, cy, ix, iy, rot)
            cls = "human-sil" if is_human else ("sanitary" if is_sanitary else ("furn-dark" if col == 251 else "furn-soft"))
            s.append(f'<circle cx="{mx(tx):.2f}" cy="{my(ty):.2f}" r="{r * scale:.2f}" class="{cls}"/>')
        for col, x1, y1, x2, y2 in bdef.get("lines", []):
            tx1, ty1 = xform_pt(x1, y1, ix, iy, rot)
            tx2, ty2 = xform_pt(x2, y2, ix, iy, rot)
            cls = "furn-dark" if col == 251 else "furn-soft"
            s.append(f'<line x1="{mx(tx1):.2f}" y1="{my(ty1):.2f}" x2="{mx(tx2):.2f}" y2="{my(ty2):.2f}" class="{cls}"/>')

    # Solid black entry arrow at Front Door (X=2788, Y=2244 pointing +X into Foyer)
    ax0, ay0 = mx(2460), my(2244)
    s.append(f'<polygon points="{ax0:.1f},{ay0 - 9:.1f} {ax0 + 36:.1f},{ay0:.1f} {ax0:.1f},{ay0 + 9:.1f}" fill="#0F172A"/>')
    s.append(f'<text x="{ax0 - 6:.1f}" y="{ay0 + 4:.1f}" style="font-size:12px;font-weight:800;fill:#0F172A;text-anchor:end;">入户</text>')

    # 10. 3-Tier Continuous Exterior Dimension Chains (All 4 Sides!)
    # North (Y > 14149)
    draw_dim_chain_h(s, mx, my, [0, 699, 939, 3305, 3545, 8565, 8805, 10399], 14480, label_above=True)
    draw_dim_chain_h(s, mx, my, [0, 3545, 8805, 10399], 14880, label_above=True)
    draw_dim_chain_h(s, mx, my, [0, 10399], 15280, label_above=True)
    # South (Y < 0)
    draw_dim_chain_h(s, mx, my, [0, 2788, 3028, 4512, 8561, 8801, 10399], -450, label_above=False)
    draw_dim_chain_h(s, mx, my, [0, 2788, 4632, 8801, 10399], -850, label_above=False)
    draw_dim_chain_h(s, mx, my, [0, 10399], -1250, label_above=False)
    # West (X < 0)
    draw_dim_chain_v(s, mx, my, [0, 3943, 4879, 6648, 7979, 8936, 9975, 11453, 12355, 14149], -850, label_left=True)
    draw_dim_chain_v(s, mx, my, [0, 3943, 7347, 9344, 12115, 14149], -1250, label_left=True)
    draw_dim_chain_v(s, mx, my, [0, 14149], -1650, label_left=True)
    # East (X > 10399)
    draw_dim_chain_v(s, mx, my, [0, 599, 2376, 3109, 4108, 9499, 10550, 11274, 13357, 14149], 11280, label_left=False)
    draw_dim_chain_v(s, mx, my, [0, 3109, 10550, 14149], 11680, label_left=False)
    draw_dim_chain_v(s, mx, my, [0, 14149], 12080, label_left=False)

    # 11. Room annotations & Window tags
    for ax, ay, ah, at in spec["annos"]:
        cls = "anno-room" if ah >= 150 else "anno-sub"
        s.append(f'<text x="{mx(ax):.2f}" y="{my(ay):.2f}" class="{cls}">{html.escape(at)}</text>')
    for w in WINDOWS:
        if w["tx"] < 0:
            # West windows place callout inside left dim margin slightly offset cleanly
            tx_svg = mx(-320)
            s.append(f'<text x="{tx_svg:.2f}" y="{my(w["ty"]):.2f}" transform="rotate(-90 {tx_svg:.2f} {my(w["ty"]):.2f})" class="anno-win">{w["id"]} K={w["w"]}</text>')
        elif w["tx"] > 10500:
            tx_svg = mx(10680)
            s.append(f'<text x="{tx_svg:.2f}" y="{my(w["ty"]):.2f}" transform="rotate(-90 {tx_svg:.2f} {my(w["ty"]):.2f})" class="anno-win">{w["id"]} K={w["w"]} BL={w["bl"]}</text>')
        else:
            tx_svg = mx(9060)
            s.append(f'<text x="{tx_svg:.2f}" y="{my(w["ty"]):.2f}" transform="rotate(-90 {tx_svg:.2f} {my(w["ty"]):.2f})" class="anno-win">{w["id"]} K={w["w"]}</text>')

    # 12. Right-Side Standard Engineering Title Block + EXPLICATION Room-Area Schedule
    px0 = vw - 395.0
    py0 = 110.0
    pw = 365.0
    ph = vh - 180.0
    s.append(f'<rect x="{px0:.1f}" y="{py0:.1f}" width="{pw:.1f}" height="{ph:.1f}" fill="#FFFFFF" stroke="#0F172A" stroke-width="1.6"/>')
    # Header Box: 星野空間 ★STAR 室内設計
    s.append(f'<rect x="{px0:.1f}" y="{py0:.1f}" width="{pw:.1f}" height="105" fill="#0F172A"/>')
    s.append(f'<text x="{px0 + 20:.1f}" y="{py0 + 38:.1f}" style="font-size:21px;font-weight:800;fill:#FFFFFF;">星野空間 ★STAR 室内設計</text>')
    s.append(f'<text x="{px0 + 20:.1f}" y="{py0 + 64:.1f}" style="font-size:13px;font-weight:600;fill:#94A3B8;">PROJECT: 静姐房子 · 意式极简平面深化</text>')
    s.append(f'<text x="{px0 + 20:.1f}" y="{py0 + 88:.1f}" style="font-size:11px;font-weight:700;fill:#38BDF8;">{html.escape(spec["name"])} ｜ SCALE 1:1 (mm)</text>')

    # EXPLICATION Table
    ey = py0 + 140.0
    s.append(f'<text x="{px0 + 18:.1f}" y="{ey:.1f}" class="panel-hdr">EXPLICATION / 实测净面积表</text>')
    s.append(f'<line x1="{px0 + 15:.1f}" y1="{ey + 10:.1f}" x2="{px0 + pw - 15:.1f}" y2="{ey + 10:.1f}" stroke="#0F172A" stroke-width="1.2"/>')
    total_area = 0.0
    for idx, (code, rname, area) in enumerate(spec["areas"]):
        ry = ey + 38.0 + idx * 32.0
        total_area += area
        s.append(f'<text x="{px0 + 20:.1f}" y="{ry:.1f}" class="panel-txt">{html.escape(code + "  " + rname)}</text>')
        s.append(f'<text x="{px0 + pw - 20:.1f}" y="{ry:.1f}" class="panel-num">{area:.2f} ㎡</text>')
        s.append(f'<line x1="{px0 + 18:.1f}" y1="{ry + 10:.1f}" x2="{px0 + pw - 18:.1f}" y2="{ry + 10:.1f}" stroke="#E2E8F0" stroke-width="0.8"/>')

    ty = ey + 38.0 + len(spec["areas"]) * 32.0 + 12.0
    s.append(f'<rect x="{px0 + 15:.1f}" y="{ty - 22:.1f}" width="{pw - 30:.1f}" height="32" fill="#F1F5F9"/>')
    s.append(f'<text x="{px0 + 22:.1f}" y="{ty:.1f}" style="font-size:13px;font-weight:800;fill:#0F172A;">TOTAL NET AREA / 实测套内净面积</text>')
    s.append(f'<text x="{px0 + pw - 20:.1f}" y="{ty:.1f}" style="font-size:13px;font-weight:800;fill:#0369A1;text-anchor:end;">{total_area:.2f} ㎡</text>')

    # LEGEND Section
    ly0 = ty + 55.0
    s.append(f'<text x="{px0 + 18:.1f}" y="{ly0:.1f}" class="panel-hdr">LEGEND / 图例说明</text>')
    s.append(f'<line x1="{px0 + 15:.1f}" y1="{ly0 + 10:.1f}" x2="{px0 + pw - 15:.1f}" y2="{ly0 + 10:.1f}" stroke="#0F172A" stroke-width="1.2"/>')
    legends = [
        ("wall-gray", "不可拆除原建筑承重剪力墙（灰填）"),
        ("wall-green", "新建轻质隔墙 / 加长包立管垛（绿填）"),
        ("tatami-x", "定制榻榻米平台床（大交叉 X 标识）"),
        ("cab-x-box", "定制高柜 / 玄关柜 / 餐边柜（斜叉 X）"),
    ]
    for k, (kind, desc) in enumerate(legends):
        ry = ly0 + 36.0 + k * 34.0
        bx, by = px0 + 20.0, ry - 13.0
        if kind == "wall-gray":
            s.append(f'<rect x="{bx:.1f}" y="{by:.1f}" width="26" height="16" class="wall-gray" stroke="#111827" stroke-width="1"/>')
        elif kind == "wall-green":
            s.append(f'<rect x="{bx:.1f}" y="{by:.1f}" width="26" height="16" class="wall-green"/>')
        elif kind == "tatami-x":
            s.append(f'<rect x="{bx:.1f}" y="{by:.1f}" width="26" height="16" class="furn-dark"/>')
            s.append(f'<line x1="{bx:.1f}" y1="{by:.1f}" x2="{bx + 26:.1f}" y2="{by + 16:.1f}" stroke="#475569" stroke-width="1"/>')
            s.append(f'<line x1="{bx:.1f}" y1="{by + 16:.1f}" x2="{bx + 26:.1f}" y2="{by:.1f}" stroke="#475569" stroke-width="1"/>')
        else:
            s.append(f'<rect x="{bx:.1f}" y="{by:.1f}" width="26" height="16" class="cab-main"/>')
            s.append(f'<line x1="{bx:.1f}" y1="{by:.1f}" x2="{bx + 26:.1f}" y2="{by + 16:.1f}" class="cab-x"/>')
            s.append(f'<line x1="{bx:.1f}" y1="{by + 16:.1f}" x2="{bx + 26:.1f}" y2="{by:.1f}" class="cab-x"/>')
        s.append(f'<text x="{bx + 36:.1f}" y="{ry:.1f}" class="panel-txt">{desc}</text>')

    # Strict V2.0 Design Rules & Key Clearances Summary
    ny0 = ly0 + 195.0
    s.append(f'<text x="{px0 + 18:.1f}" y="{ny0:.1f}" class="panel-hdr">STANDARDS / 本案设计底线核验</text>')
    s.append(f'<line x1="{px0 + 15:.1f}" y1="{ny0 + 10:.1f}" x2="{px0 + pw - 15:.1f}" y2="{ny0 + 10:.1f}" stroke="#0F172A" stroke-width="1.2"/>')
    notes = [
        "1. 五大禁忌全守：零长虹玻璃、卧内零玻璃门、落地马桶",
        "   （无壁挂）、无 L 型转角衣帽间、无成品淋浴房/浴缸。",
        "2. 客厅去茶几化：不放笨重传统茶几，电视柜深 300mm。",
        "3. 沙发后长桌：均预留 ≥1,050mm 通道，双开门冰箱外置。",
        "4. 两间儿童房：床头均靠实墙不朝窗，实现桌柜连体定制。",
        "5. 严禁洗衣机进厨房，均按优先级①②③独立落位。",
    ]
    for k, line_txt in enumerate(notes):
        s.append(f'<text x="{px0 + 18:.1f}" y="{ny0 + 36 + k * 24:.1f}" class="panel-txt">{line_txt}</text>')

    s.append("</svg>")
    return "\n".join(s)


# ---------------------------------------------------------------------------
# 6. 4-Tab Interactive HTML Showcase & Full Stage-A Markdown Report
# ---------------------------------------------------------------------------

def build_interactive_html(svgs: dict, out_path: Path):
    html = f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8"/>
<title>静姐房子 · 意式极简三方案对比展板 (v2.0.0)</title>
<style>
  body {{ margin:0; font-family: "PingFang SC","Helvetica Neue",sans-serif; background:#F8FAFC; color:#0F172A; }}
  header {{ background:#0F172A; color:#fff; padding:18px 28px; display:flex; align-items:center; justify-content:space-between; }}
  header h1 {{ margin:0; font-size:20px; }}
  header p {{ margin:4px 0 0; font-size:13px; color:#94A3B8; }}
  .tabs {{ display:flex; gap:10px; padding:14px 28px; background:#fff; border-bottom:1px solid #E2E8F0; position:sticky; top:0; z-index:20; }}
  .tab {{ border:1px solid #CBD5E1; background:#fff; padding:9px 18px; border-radius:8px; cursor:pointer; font-size:14px; font-weight:600; }}
  .tab.active {{ background:#0F172A; color:#fff; border-color:#0F172A; }}
  .pane {{ display:none; padding:22px 28px; }}
  .pane.active {{ display:block; }}
  .svg-wrap {{ background:#fff; border:1px solid #CBD5E1; border-radius:12px; padding:14px; overflow:auto; box-shadow:0 4px 16px rgba(15,23,42,.05); }}
  .svg-wrap svg {{ width:100%; height:auto; display:block; }}
  table {{ width:100%; border-collapse:collapse; background:#fff; border-radius:12px; overflow:hidden; box-shadow:0 2px 10px rgba(15,23,42,.04); }}
  th, td {{ padding:12px 14px; border-bottom:1px solid #E2E8F0; text-align:left; font-size:14px; }}
  th {{ background:#F1F5F9; font-weight:700; }}
</style>
</head>
<body>
<header>
  <div>
    <h1>静姐房子（105.73㎡ 实测套内净面积）· 意式极简三方案对比展板 (v2.0.0)</h1>
    <p>全屋 1:1 CAD AC1018 (gb18030) · 20年资深主案推演 · 零拥挤舒适尺度</p>
  </div>
  <div style="font-size:13px;color:#38BDF8;font-weight:700;">星野空間 ★STAR 室内設計</div>
</header>
<div class="tabs">
  <button class="tab active" onclick="showTab(0)">方案 A · 南视轴线大宽厅</button>
  <button class="tab" onclick="showTab(1)">方案 B · 弧形社交与双一字衣帽间</button>
  <button class="tab" onclick="showTab(2)">方案 C · 90°东向全景窗厅</button>
  <button class="tab" onclick="showTab(3)">三方案核心指标对比矩阵</button>
</div>
<div class="pane active"><div class="svg-wrap">{svgs["A"]}</div></div>
<div class="pane"><div class="svg-wrap">{svgs["B"]}</div></div>
<div class="pane"><div class="svg-wrap">{svgs["C"]}</div></div>
<div class="pane">
  <table>
    <thead><tr><th>空间/决策维度</th><th>方案 A（稳健高效旗舰版）</th><th>方案 B（社交收纳强化版）</th><th>方案 C（90°空间实验重构版）</th></tr></thead>
    <tbody>
      <tr><td><b>客厅电视方向</b></td><td>朝南（3,800×300mm 悬空薄柜，视距 ~2.8m）</td><td>朝北（2,470×300mm 悬空薄柜 + 弧形云朵沙发）</td><td><b>朝东直面 5.39m 全景窗 W6</b>（300mm 低矮影音地台）</td></tr>
      <tr><td><b>去茶几化配置</b></td><td>大留白地毯 + 轻盈圆形小边几（Ø460）</td><td>轻质嵌套大小圆几（Ø600+Ø420）+ 休闲单椅</td><td>大留白地毯 + 轻盈圆形小边几（Ø460）</td></tr>
      <tr><td><b>沙发后长桌</b></td><td>横向 2,600×950mm（距沙发背 <b>1,150mm</b>）</td><td>横向 2,600×1,000mm 八人社交长桌（距沙发 <b>1,100mm</b>）</td><td><b>竖向 2,600×950mm</b>（距沙发背 <b>1,050mm</b>，距半岛 <b>1,000mm</b>）</td></tr>
      <tr><td><b>主卧套房格局</b></td><td>半开放洗漱外置 + 3.515m 纯一字衣柜（床尾 <b>879mm</b>）</td><td><b>4.02m 双一字平行贯通衣帽间</b>（950mm走道，床尾 <b>909mm</b>）</td><td><b>东向窗景平权主卧</b> + 岛式背靠衣柜墙（<b>955mm</b>走廊，<b>1,115mm</b>窗前）</td></tr>
      <tr><td><b>洗衣机落位</b></td><td><b>优先级③</b> 宽厅阳台凹位隐形洗烘（紧邻 R1）</td><td><b>优先级①</b> 客卫干区 650×650mm <b>与台盆完全齐平</b></td><td><b>优先级②</b> 客厅背靠客卫定制家政高柜（紧邻 R3）</td></tr>
      <tr><td><b>女儿房桌柜连体</b></td><td>一级盲窗（W7 东窗通长 2,269×600 书桌 + 大叉榻榻米）</td><td>一级盲窗（南墙靠实墙榻榻米 + 西北双柜连体窗桌）</td><td><b>二级靠实墙</b>（北墙 1.5m 衣柜+1.21m 书桌一体，<b>彻底解放 W7 采光</b>）</td></tr>
    </tbody>
  </table>
</div>
<script>
function showTab(idx){{
  document.querySelectorAll('.tab').forEach((b,i)=>b.classList.toggle('active',i===idx));
  document.querySelectorAll('.pane').forEach((p,i)=>p.classList.toggle('active',i===idx));
}}
</script>
</body></html>"""
    out_path.write_text(html, encoding="utf-8")


def build_report(out_path: Path):
    md = """# 静姐房子 · 意式极简三方案深度对比与主案推演报告（v2.0.0）

> 适用底图：`静姐房子.dxf`（外框 `10,399 × 14,149 mm`，实测套内净面积 **`105.73 ㎡`**）
> 风格与规则约束：**意式极简** ｜ 全屋严守五大长期禁忌（无长虹玻璃、卧内零玻璃门、落地马桶、不做 L 型衣帽间、无成品淋浴房/浴缸）｜ 客厅去茶几化 + `300mm` 薄电视柜 + 双开门冰箱外置 + 洗衣机绝不进厨房。

---

## 一、三版差异化空间策略总览（绝不换壳微调）

| 核心对比项 | 方案 A（轴线稳健旗舰版） | 方案 B（弧形社交 + 双一字衣帽间） | 方案 C（90° 东向全景重构版） |
| :--- | :--- | :--- | :--- |
| **宽厅朝向与主角** | 朝南 `3,800×300mm` 悬空电视柜 + `3.2m` 直排沙发 | **180° 翻转朝北** `2,470×300mm` 电视柜 + **弧形云朵沙发** | **90° 朝东直面 `5.39m` 全景窗 W6** + `300mm` 影音地台 |
| **去茶几化做法** | 前区留白地毯 + `Ø460` 轻盈小圆边几 | 轻质大小嵌套圆边几（`Ø600+Ø420`）+ 东北休闲单椅 | 前区留白地毯 + `Ø460` 轻盈小圆边几 |
| **沙发后置长桌** | 横向 `2,600×950mm`（距沙发背 **`1,150mm`**） | 横向 `2,600×1,000mm` 八人座（距沙发背 **`1,100mm`**） | **竖向 `2,600×950mm`**（距沙发背 **`1,050mm`**，距半岛 **`1,000mm`**） |
| **主卧核心创意** | **洗手台外置干湿分离** + 南墙 `3.515m` 齐平纯一字衣柜（床尾 **`879mm`**） | **`4.02m` 双一字平行贯通式衣帽间**（`950mm` 走道，纯木口袋门，床尾 **`909mm`**） | **东视窗景床** + **岛式背靠衣柜墙**（后侧 **`955mm`** 更衣走廊，床尾 **`1,115mm`**） |
| **洗衣机落位** | **优先级③**：宽厅东北凹位隐形洗烘柜（直排 `R1`） | **优先级①**：客卫干区 `650×650mm` 叠放塔（与台盆 **`650mm` 完全齐平**） | **优先级②**：客厅定制家政高柜（背靠 `R3` 立管） |
| **女儿房桌柜连体** | 一级盲窗：`2,269×600mm` 东窗通长书桌 + 大叉定制榻榻米 | 一级盲窗：南墙榻榻米 + 西北双柜连体窗桌 | **二级靠实墙**：北墙 `1,500` 衣柜 + `1,211` 书桌一体，**释放 `W7` 采光与 `250mm` 窗帘盒** |

---

## 二、零拥挤尺寸实测校验表（单位：`mm`）

| 校验项 | 舒适红线 | 方案 A | 方案 B | 方案 C |
| :--- | :--- | :--- | :--- | :--- |
| 开放厨 ↔ 岛台/半岛净距 | ≥ 950 | **993** | **1,043** | **1,000**（半岛 ↔ 餐桌） |
| 岛台 ↔ 客厅沙发 | ≥ 1,000 | **1,000** | **1,000** | **1,050**（沙发背 ↔ 长桌） |
| 沙发背 ↔ 后置长桌 | ≥ 1,050 | **1,150** | **1,100** | **1,050** |
| 电视柜深度 | 铁律 = 300 | **300** | **300** | **300** |
| 主卧关键走廊/床尾净宽 | ≥ 850 | **879** | **950 / 909** | **955 / 1,115** |
| 客卫/主卫一字淋浴开口 | ≥ 650 | **701 / 702** | **701 / 702** | **701 / 702** |

---

## 三、施工与待核事项（绝不脑补）
1. **结构核对（待核结构）**：原图 `240mm` 灰填墙体均严格保留；新砌 `120mm` 轻质隔墙与加长包管墙以**绿色实心填充**标识。
2. **两间儿童房细节**：儿子房（净尺 `3,067×2,771mm`）床头均靠东侧实墙，西窗 `W3` 配百叶帘免 `250mm` 窗帘盒，实现 `2,771×520mm` 通长书桌与北墙 `2,547×600mm` 衣柜 L 形咬合，并保留 `896mm` 入户走道与 `697mm` 床尾坐区。
"""
    out_path.write_text(md, encoding="utf-8")


# ---------------------------------------------------------------------------
# 7. Main Execution
# ---------------------------------------------------------------------------

def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    source_pairs = parse_dxf_pairs(SOURCE_DXF)
    ox, oy, W, H, orig_lines, orig_arcs, orig_circles, _ = extract_source_geometry(source_pairs)
    print(f"Loaded 静姐房子.dxf: origin=({ox:.3f}, {oy:.3f}), size={W:.1f} x {H:.1f} mm")

    block_defs = build_block_definitions()
    extra_layers = [
        ("A-WALL-ORIG-FILL", 253),
        ("A-WALL-NEW", 3),
        ("A-WALL-NEW-FILL", 3),
        ("A-DOOR", 251),
        ("I-FURN-FIXD", 252),
        ("I-FURN-MOVE", 251),
        ("I-SANITARY", 140),
        ("I-CEIL-BEAM", 3),
        ("I-ANNO-TEXT", 7),
    ]

    svgs = {}
    for s_key in ("A", "B", "C"):
        spec = get_scheme_spec(s_key)
        prims = generate_plan_primitives(spec)

        def emit_world_entities(hgen, p=prims):
            ent_pairs = []
            for lay, col, lx1, ly1, lx2, ly2 in p["solids"]:
                ent_pairs.extend(dxf_solid_rect(hgen.next(), "17", lay, col, lx1 + ox, ly1 + oy, lx2 + ox, ly2 + oy))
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

        dxf_out = OUT_DIR / f"方案{s_key}_意向平面布置图_静姐房子_v2.dxf"
        svg_out = OUT_DIR / f"方案{s_key}_意向平面布置图_静姐房子_v2.svg"
        build_dxf_from_source(source_pairs, extra_layers, block_defs, REMOVE_OLD_TEXT_HANDLES, emit_world_entities, dxf_out)
        svg_str = render_svg(ox, oy, W, H, orig_lines, orig_arcs, orig_circles, spec, prims, block_defs)
        svg_out.write_text(svg_str, encoding="utf-8")
        svgs[s_key] = svg_str
        print(f"Generated Scheme {s_key}: {dxf_out.name} & {svg_out.name} ({len(prims['inserts'])} CCD INSERTs)")

    build_interactive_html(svgs, OUT_DIR / "三方案对比展板_静姐房子_v2.html")
    build_report(OUT_DIR / "三方案推演报告_静姐房子_v2.md")
    print(f"All 3 schemes + HTML + Report written to {OUT_DIR}")


if __name__ == "__main__":
    main()
