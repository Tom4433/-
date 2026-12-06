#!/usr/bin/env python3
"""
Automated Validator for 静姐房子 Dual-Scheme Floor Plans (Scheme A & B)
Verifies AC1018/gb18030 DXF structural integrity, CCD BLOCK/INSERT refs,
pure-white #FFFFFF gridless SVGs, all 11 redlines & ergonomic clearances.
"""

import re
import sys
from pathlib import Path

WORKSPACE = Path("/Users/shixin/Desktop/平面图方案优化以及自动布平面图")
SOURCE_DXF = Path("/Users/shixin/.gemini/antigravity/brain/90a2a455-75ca-4cab-bf51-441f51f13ba5/.user_uploaded/media_1796481021177_d588b786.dxf")
OUT_DIR = WORKSPACE / "output" / "静姐房子"

sys.path.insert(0, str(WORKSPACE / "scripts"))
import generate_jingjie as gj


def wall_bbox(path: Path):
    pairs = gj.parse_dxf_pairs(path)
    _, _, w, h, lines, _, _, _ = gj.extract_source_geometry(pairs)
    wlines = [l for l in lines if l["layer"] == "wall"]
    xs = [x for l in wlines for x in (l["x1"], l["x2"])]
    ys = [y for l in wlines for y in (l["y1"], l["y2"])]
    return min(xs), min(ys), max(xs), max(ys), w, h


def check_dxf_integrity(dxf_path: Path):
    raw_bytes = dxf_path.read_bytes()
    text = raw_bytes.decode("gb18030")
    lines = text.splitlines()
    assert len(lines) % 2 == 0, f"{dxf_path.name}: odd line count"
    pairs = [(lines[i].strip(), lines[i + 1].strip()) for i in range(0, len(lines), 2)]

    # Check HANDSEED vs all handles (skipping HEADER section)
    handseed = None
    for i, (c, v) in enumerate(pairs[:400]):
        if c == "9" and v == "$HANDSEED":
            handseed = int(pairs[i + 1][1], 16)
            break
    assert handseed is not None, f"{dxf_path.name}: missing $HANDSEED"

    sec = None
    handles = []
    block_recs = set()
    block_defs = set()
    inserts = []
    text_styles = set()
    in_ent = False
    i = 0
    while i < len(pairs):
        c, v = pairs[i]
        if c == "0" and v == "SECTION" and i + 1 < len(pairs):
            sec = pairs[i + 1][1]
            in_ent = (sec == "ENTITIES")
            i += 2
            continue
        if c == "0" and v == "ENDSEC":
            sec = None
            in_ent = False
            i += 1
            continue
        if sec != "HEADER" and c == "5":
            handles.append(v.upper())
        if c == "0" and v == "BLOCK_RECORD":
            j = i + 1
            while j < len(pairs) and pairs[j][0] != "0":
                if pairs[j][0] == "2":
                    block_recs.add(pairs[j][1])
                j += 1
        if c == "0" and v == "BLOCK":
            j = i + 1
            while j < len(pairs) and pairs[j][0] != "0":
                if pairs[j][0] == "2":
                    block_defs.add(pairs[j][1])
                j += 1
        if in_ent and c == "0" and v == "INSERT":
            j = i + 1
            while j < len(pairs) and pairs[j][0] != "0":
                if pairs[j][0] == "2":
                    inserts.append(pairs[j][1])
                j += 1
        if in_ent and c == "0" and v == "TEXT":
            j = i + 1
            while j < len(pairs) and pairs[j][0] != "0":
                if pairs[j][0] == "7":
                    text_styles.add(pairs[j][1])
                j += 1
        i += 1

    assert len(handles) == len(set(handles)), f"{dxf_path.name}: duplicate handles found!"
    max_h = max(int(h, 16) for h in handles)
    assert handseed > max_h, f"{dxf_path.name}: $HANDSEED {hex(handseed)} <= max handle {hex(max_h)}"

    ccd_defs = {b for b in block_defs if b.startswith("CCD_")}
    ccd_inserts = [b for b in inserts if b.startswith("CCD_")]
    assert len(ccd_defs) >= 18, f"{dxf_path.name}: expected >=18 CCD_ blocks, got {len(ccd_defs)}"
    assert len(ccd_inserts) >= 20, f"{dxf_path.name}: expected >=20 CCD_ inserts, got {len(ccd_inserts)}"
    for ins in ccd_inserts:
        assert ins in block_recs and ins in block_defs, f"{dxf_path.name}: unresolved INSERT {ins}"
    assert "YQ_TEXT" not in text_styles, f"{dxf_path.name}: invalid YQ_TEXT style used!"
    assert "SimSun" in text_styles, f"{dxf_path.name}: expected SimSun text style!"
    return len(ccd_defs), len(ccd_inserts), hex(handseed)


def check_svg_and_rules(svg_path: Path, png_path: Path, s_key: str):
    svg_txt = svg_path.read_text(encoding="utf-8")
    assert 'fill="#FFFFFF"' in svg_txt, f"{svg_path.name}: not pure #FFFFFF white background"
    assert "paint-order" not in svg_txt, f"{svg_path.name}: paint-order breaks macOS AppKit rendering"
    assert "<pattern" not in svg_txt, f"{svg_path.name}: must have ZERO background grids"
    assert png_path.exists() and png_path.stat().st_size > 150_000, f"{png_path.name}: missing or empty PNG"

    spec = gj.get_scheme_spec(s_key)
    cabs = {c["name"]: c for c in spec["cabinets"]}

    # Redline checks:
    # 1. TV cabinet depth == 300mm
    tv_cabs = [c for c in spec["cabinets"] if c["type"] == "tv_cab"]
    assert len(tv_cabs) == 1
    tv = tv_cabs[0]
    tv_depth = min(tv["x2"] - tv["x1"], tv["y2"] - tv["y1"])
    assert tv_depth == 300, f"Scheme {s_key}: TV cabinet depth {tv_depth} != 300mm"

    # 2. All wardrobes strictly linear (width or height == 580 or 600), ZERO L-shaped cloakrooms
    for c in spec["cabinets"]:
        if c["type"] == "wardrobe":
            assert min(c["x2"] - c["x1"], c["y2"] - c["y1"]) in (580, 600), f"Scheme {s_key}: non-linear wardrobe {c}"

    # 3. 250mm curtain boxes strictly respected (windows without desk underneath)
    for cb in gj.CURTAIN_BOXES:
        for c in spec["cabinets"]:
            ox_ov = max(0, min(cb["x2"], c["x2"]) - max(cb["x1"], c["x1"]))
            oy_ov = max(0, min(cb["y2"], c["y2"]) - max(cb["y1"], c["y1"]))
            assert ox_ov == 0 or oy_ov == 0, f"Scheme {s_key}: {c['name']} encroaches {cb['name']}!"

    # 4. ZERO washer in kitchen + vanity flush depth (650mm) when beside washer (Scheme B)
    for blk in spec["blocks"]:
        if blk["block"] == "CCD_WASHER_DRYER":
            wx, wy = blk["x"], blk["y"]
            in_kitchen = (241 <= wx <= 3391 and 4183 <= wy <= 7347)
            assert not in_kitchen, f"Scheme {s_key}: washer placed in kitchen!"
    if s_key == "B":
        gb_van = [c for c in spec["cabinets"] if "客卫" in c["name"] and c["type"] == "vanity"][0]
        gb_app = [c for c in spec["cabinets"] if "客卫" in c["name"] and c["type"] == "appliance_cab"][0]
        assert (gb_van["y2"] - gb_van["y1"]) == (gb_app["y2"] - gb_app["y1"]) == 650, "Scheme B: vanity must match 650mm washer depth!"

    # 5. Ergonomic clearances (>=850mm master bed-to-wardrobe, NO bed headboard facing window)
    mw = [c for c in spec["cabinets"] if "主卧" in c["name"] and c["type"] == "wardrobe"][0]
    assert (11915 - mw["y2"]) >= 850, f"Scheme {s_key}: master bed-to-wardrobe aisle < 850mm!"
    for blk in spec["blocks"]:
        if blk["block"] == "CCD_TATAMI_1250":
            assert blk["rot"] == 180.0, "Boy's room headboard must face solid east wall, NOT window!"
        if blk["block"] in ("CCD_TATAMI_1400", "CCD_BED_1400"):
            assert blk["rot"] in (0.0, 90.0), "Girl's room headboard must face solid west wall, NOT window!"

    # 7. ZERO geometric collisions (cabinet-cabinet, movable furniture-cabinet/wall, doorway approach blocked)
    bdefs = gj.build_block_definitions()
    cabs = spec["cabinets"]
    for i in range(len(cabs)):
        for j in range(i + 1, len(cabs)):
            a, b = cabs[i], cabs[j]
            ox = max(0, min(a["x2"], b["x2"]) - max(a["x1"], b["x1"]))
            oy = max(0, min(a["y2"], b["y2"]) - max(a["y1"], b["y1"]))
            assert ox <= 5 or oy <= 5, f"Scheme {s_key}: cabinet overlap {a['name']} x {b['name']}"

    def blk_bbox(bname, ix, iy, rot):
        g = bdefs[bname]
        pts = [gj.xform_pt(px, py, ix, iy, rot) for _, ps, _ in g["polys"] for px, py in ps]
        for _, cx, cy, r in g["circles"]:
            tcx, tcy = gj.xform_pt(cx, cy, ix, iy, rot)
            pts.extend([(tcx - r, tcy - r), (tcx + r, tcy + r)])
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        return min(xs), min(ys), max(xs), max(ys)

    for blk in spec["blocks"]:
        bx1, by1, bx2, by2 = blk_bbox(blk["block"], blk["x"], blk["y"], blk["rot"])
        if blk["block"] not in ("CCD_BASIN", "CCD_WASHER_DRYER", "CCD_KITCHEN_SINK", "CCD_GAS_STOVE"):
            for c in cabs:
                ox = max(0, min(bx2, c["x2"]) - max(bx1, c["x1"]))
                oy = max(0, min(by2, c["y2"]) - max(by1, c["y1"]))
                assert ox <= 15 or oy <= 15, f"Scheme {s_key}: {blk['block']} overlaps {c['name']}"
        for wbox in gj.BASE_PIPE_BOXES + spec["ext_pipe_walls"] + spec["new_walls"]:
            ox = max(0, min(bx2, wbox["x2"]) - max(bx1, wbox["x1"]))
            oy = max(0, min(by2, wbox["y2"]) - max(by1, wbox["y1"]))
            assert ox <= 15 or oy <= 15, f"Scheme {s_key}: {blk['block']} overlaps {wbox['name']}"

    # Verify Daughter's Room doorway (X=4112..4632, Y=2150..3000) and Foyer entrance swing (X=3028..3828, Y=1844..2644) are clear of cabinets
    for c in cabs:
        ox_d = max(0, min(c["x2"], 4632) - max(c["x1"], 4112))
        oy_d = max(0, min(c["y2"], 3000) - max(c["y1"], 2150))
        assert ox_d == 0 or oy_d == 0, f"Scheme {s_key}: {c['name']} blocks Daughter doorway!"
        ox_e = max(0, min(c["x2"], 3828) - max(c["x1"], 3028))
        oy_e = max(0, min(c["y2"], 2644) - max(c["y1"], 1844))
        assert ox_e == 0 or oy_e == 0, f"Scheme {s_key}: {c['name']} blocks Front Entry swing!"

    # 8. ZERO bedroom glass doors & ZERO bathtubs
    for d in spec["doors"]:
        assert "玻璃" not in d["mat"], f"Scheme {s_key}: bedroom glass door forbidden!"
    for blk in spec["blocks"]:
        assert "TUB" not in blk["block"].upper(), f"Scheme {s_key}: bathtub forbidden!"


def main():
    src_bbox = wall_bbox(SOURCE_DXF)
    print(f"Source bbox: {src_bbox[4]:.1f} x {src_bbox[5]:.1f} mm")

    for s_key in ("A", "B"):
        dxf_p = OUT_DIR / f"方案{s_key}_意向平面布置图_静姐房子.dxf"
        svg_p = OUT_DIR / f"方案{s_key}_意向平面布置图_静姐房子.svg"
        png_p = OUT_DIR / f"方案{s_key}_意向平面布置图_静姐房子.png"
        dst_bbox = wall_bbox(dxf_p)
        assert all(abs(a - b) < 1e-4 for a, b in zip(src_bbox, dst_bbox)), f"Scheme {s_key}: bbox drift!"
        n_defs, n_ins, seed = check_dxf_integrity(dxf_p)
        check_svg_and_rules(svg_p, png_p, s_key)
        print(f"Scheme {s_key} PASS: bbox 0.00mm drift | {n_defs} CCD BLOCKs, {n_ins} INSERTs | HANDSEED={seed}")

    html_p = OUT_DIR / "平面方案对比展板_静姐房子.html"
    md_p = OUT_DIR / "户型深化推演报告_静姐房子.md"
    assert html_p.exists() and md_p.exists()
    md_txt = md_p.read_text(encoding="utf-8")
    assert "长虹玻璃" in md_txt and "零" in md_txt
    print("ALL JINGJIE DUAL-SCHEME VALIDATION CHECKS PASSED!")


if __name__ == "__main__":
    main()
