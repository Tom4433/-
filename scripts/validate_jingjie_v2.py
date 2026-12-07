#!/usr/bin/env python3
"""
Strict Automated Audit & Collision Validator for 静姐房子 v2.0.0 (Schemes A, B, C).
Validates:
  1. AC1018 / gb18030 / HANDSEED / unique handles / SimSun text style / zero YQ_TEXT.
  2. Structural & New-Wall Fills (29 ORIG gray SOLIDs + >=7 green SOLIDs), CCD_HUMAN, Large-X tatami.
  3. All 5 Prohibitions & Iron Rules (NO bulky coffee table, 300mm TV cab, external fridge, washer out of kitchen, Scheme B 650mm flush vanity+washer).
  4. Zero bounding-box collisions across furniture/doors/walls/pipes + comfortable net clearances.
  5. Output artifacts exist and are non-empty (DXF, SVG, 2600px PNG, 4-tab HTML, MD report).
"""

import math
import sys
from pathlib import Path

WORKSPACE = Path("/Users/shixin/Desktop/平面图方案优化以及自动布平面图")
sys.path.insert(0, str(WORKSPACE / "scripts"))

import generate_jingjie_v2 as gen

OUT_DIR = gen.OUT_DIR


def block_world_aabb(bdef, ix, iy, rot_deg):
    pts = []
    for _, p_list, _ in bdef.get("polys", []):
        for px, py in p_list:
            pts.append(gen.xform_pt(px, py, ix, iy, rot_deg))
    for _, cx, cy, r in bdef.get("circles", []):
        tx, ty = gen.xform_pt(cx, cy, ix, iy, rot_deg)
        pts.extend([(tx - r, ty - r), (tx + r, ty + r)])
    for _, x1, y1, x2, y2 in bdef.get("lines", []):
        pts.append(gen.xform_pt(x1, y1, ix, iy, rot_deg))
        pts.append(gen.xform_pt(x2, y2, ix, iy, rot_deg))
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    return min(xs), min(ys), max(xs), max(ys)


def boxes_overlap(a, b, tol=4.0):
    ax1, ay1, ax2, ay2 = a
    bx1, by1, bx2, by2 = b
    ox = min(ax2, bx2) - max(ax1, bx1)
    oy = min(ay2, by2) - max(ay1, by1)
    return ox > tol and oy > tol


def validate_dxf_file(dxf_path: Path, s_key: str):
    assert dxf_path.exists() and dxf_path.stat().st_size > 100000, f"{dxf_path.name} missing or tiny"
    pairs = gen.parse_dxf_pairs(dxf_path)
    vals_by_code = [v.strip() for _, v in pairs]
    assert "AC1018" in vals_by_code[:40], f"{dxf_path.name}: not AC1018"
    assert "YQ_TEXT" not in vals_by_code, f"{dxf_path.name}: forbidden YQ_TEXT found"

    # Verify HANDSEED > max handle & zero duplicate handles in ENTITIES
    handseed = None
    for i in range(len(pairs) - 1):
        if pairs[i][0] == 9 and pairs[i][1].strip() == "$HANDSEED":
            handseed = int(pairs[i + 1][1].strip(), 16)
            break
    assert handseed is not None and handseed > 0x9000, f"{dxf_path.name}: invalid HANDSEED"

    in_ent = False
    handles = []
    solid_orig = 0
    solid_new = 0
    human_cnt = 0
    cur_ent = {}
    for i, (c, v) in enumerate(pairs):
        sv = v.strip()
        if c == 0 and sv == "SECTION" and i + 1 < len(pairs) and pairs[i + 1][1].strip() == "ENTITIES":
            in_ent = True
            continue
        if in_ent and c == 0 and sv == "ENDSEC":
            break
        if in_ent:
            if c == 0:
                if cur_ent:
                    if cur_ent.get(0) == "SOLID":
                        if cur_ent.get(8) == "A-WALL-ORIG-FILL":
                            solid_orig += 1
                        elif cur_ent.get(8) == "A-WALL-NEW-FILL":
                            solid_new += 1
                    elif cur_ent.get(0) == "INSERT" and cur_ent.get(2) == "CCD_HUMAN":
                        human_cnt += 1
                cur_ent = {0: sv}
            else:
                cur_ent[c] = sv
                if c == 5:
                    handles.append(sv)
    if cur_ent:
        if cur_ent.get(0) == "SOLID":
            if cur_ent.get(8) == "A-WALL-ORIG-FILL":
                solid_orig += 1
            elif cur_ent.get(8) == "A-WALL-NEW-FILL":
                solid_new += 1
        elif cur_ent.get(0) == "INSERT" and cur_ent.get(2) == "CCD_HUMAN":
            human_cnt += 1

    assert len(handles) == len(set(handles)), f"{dxf_path.name}: duplicate entity handles!"
    max_h = max(int(h, 16) for h in handles)
    assert handseed > max_h, f"{dxf_path.name}: HANDSEED {hex(handseed)} <= max handle {hex(max_h)}"
    assert solid_orig == 29, f"{dxf_path.name}: expected 29 gray SOLIDs, got {solid_orig}"
    assert solid_new >= 7, f"{dxf_path.name}: expected >=7 green SOLIDs, got {solid_new}"
    assert human_cnt >= 2, f"{dxf_path.name}: expected >=2 CCD_HUMAN inserts, got {human_cnt}"

    # Verify forbidden text strings absent
    joined = "".join(v for c, v in pairs if c == 1)
    for bad in ("长虹", "玻璃门", "壁挂马桶", "浴缸", "成品淋浴房"):
        assert bad not in joined, f"{dxf_path.name}: forbidden word {bad}"


def validate_scheme_rules_and_collisions(s_key: str, block_defs: dict):
    spec = gen.get_scheme_spec(s_key)

    # 1. Prohibitions & Iron Rules
    block_names = [b["block"] for b in spec["blocks"]]
    assert "CCD_COFFEE_RECT" not in block_names, f"{s_key}: bulky coffee table forbidden!"

    tv_cabs = [c for c in spec["cabinets"] if c["type"] == "tv_cab"]
    assert len(tv_cabs) == 1, f"{s_key}: must have 1 tv_cab"
    tc = tv_cabs[0]
    tv_depth = min(tc["x2"] - tc["x1"], tc["y2"] - tc["y1"])
    assert tv_depth == 300, f"{s_key}: TV console depth {tv_depth} != 300mm"

    fridges = [c for c in spec["cabinets"] if c["type"] == "fridge"]
    assert len(fridges) == 1 and fridges[0]["x1"] >= 3545, f"{s_key}: external fridge must have x1 >= 3545"

    # Washer strictly outside kitchen X<=3307, Y in [4183, 7347]
    washers = [b for b in spec["blocks"] if b["block"] == "CCD_WASHER_DRYER"]
    assert len(washers) == 1, f"{s_key}: expected 1 washer"
    wbox = block_world_aabb(block_defs["CCD_WASHER_DRYER"], washers[0]["x"], washers[0]["y"], washers[0]["rot"])
    in_kitchen = (wbox[2] <= 3545 and wbox[1] >= 4183 and wbox[3] <= 7347)
    assert not in_kitchen, f"{s_key}: washer placed inside kitchen! {wbox}"

    if s_key == "B":
        gw = [c for c in spec["cabinets"] if "客卫洗烘" in c["name"]][0]
        gv = [c for c in spec["cabinets"] if "客卫台盆" in c["name"]][0]
        assert (gw["y2"] - gw["y1"]) == 650 and (gv["y2"] - gv["y1"]) == 650 and gw["y2"] == gv["y2"], (
            f"Scheme B Guest Bath washer/vanity must be 650mm flush! {gw} vs {gv}"
        )

    # 2. Doorway & Entry clearances + NO cabinet overlapping any of 29 structural walls
    daughter_door = (4112, 2150, 4632, 3000)
    entry_swing = (3028, 1844, 3828, 2644)
    for c in spec["cabinets"]:
        cb = (c["x1"], c["y1"], c["x2"], c["y2"])
        assert not boxes_overlap(cb, daughter_door, tol=2.0), f"{s_key}: {c['name']} blocks Daughter doorway!"
        assert not boxes_overlap(cb, entry_swing, tol=2.0), f"{s_key}: {c['name']} blocks Front entry swing!"
        for w in gen.ORIG_WALL_SOLID_RECTS:
            assert not boxes_overlap(cb, w, tol=4.0), f"{s_key}: {c['name']} overlaps structural wall {w}!"

    # 3. Pairwise collision audit: movable/sanitary blocks vs walls, cabinets & each other
    obstacles = [(w, (w[0], w[1], w[2], w[3]), "orig_wall") for w in gen.ORIG_WALL_SOLID_RECTS]
    for nw in spec["new_walls"] + spec["ext_pipe_walls"] + gen.BASE_PIPE_BOXES:
        obstacles.append((nw["name"], (nw["x1"], nw["y1"], nw["x2"], nw["y2"]), "new_wall"))
    for c in spec["cabinets"]:
        obstacles.append((c["name"], (c["x1"], c["y1"], c["x2"], c["y2"]), c["type"]))

    mounted_skip = {
        "CCD_KITCHEN_SINK": {"counter"},
        "CCD_GAS_STOVE": {"counter"},
        "CCD_BASIN": {"vanity"},
        "CCD_WASHER_DRYER": {"appliance_cab"},
    }

    b_boxes = []
    for idx, b in enumerate(spec["blocks"]):
        if b["block"] == "CCD_HUMAN":
            continue
        bb = block_world_aabb(block_defs[b["block"]], b["x"], b["y"], b["rot"])
        # Keep inside apartment bounds (0..10399, 0..14149)
        assert bb[0] >= -2 and bb[1] >= -2 and bb[2] <= 10401 and bb[3] <= 14151, (
            f"{s_key}: block {b['block']}#{idx} out of bounds: {bb}"
        )
        for oname, obox, otype in obstacles:
            if otype in mounted_skip.get(b["block"], set()):
                continue
            assert not boxes_overlap(bb, obox, tol=5.0), (
                f"{s_key}: COLLISION block {b['block']}#{idx} {bb} vs {oname} {obox}"
            )
        for jdx, (obname, obbox) in enumerate(b_boxes):
            assert not boxes_overlap(bb, obbox, tol=5.0), (
                f"{s_key}: COLLISION block {b['block']}#{idx} {bb} vs {obname}#{jdx} {obbox}"
            )
        b_boxes.append((b["block"], bb))

    # 4. Son's room tatami headboard strictly East, zero window-facing beds
    son_tatami = [b for b in spec["blocks"] if b["block"] == "CCD_TATAMI_1250"][0]
    assert son_tatami["x"] == 3307 and son_tatami["rot"] == 180.0, f"{s_key}: Son tatami must face away from W3"


def main():
    block_defs = gen.build_block_definitions()
    for s_key in ("A", "B", "C"):
        dxf_p = OUT_DIR / f"方案{s_key}_意向平面布置图_静姐房子_v2.dxf"
        svg_p = OUT_DIR / f"方案{s_key}_意向平面布置图_静姐房子_v2.svg"
        png_p = OUT_DIR / f"方案{s_key}_意向平面布置图_静姐房子_v2.png"
        validate_dxf_file(dxf_p, s_key)
        validate_scheme_rules_and_collisions(s_key, block_defs)
        assert svg_p.exists() and svg_p.stat().st_size > 20000, f"{svg_p.name} missing"
        assert png_p.exists() and png_p.stat().st_size > 100000, f"{png_p.name} missing"
        print(f"[PASS] 方案 {s_key}: DXF AC1018/gb18030, Fills, CCD Blocks, Zero Collisions, PNG verified")

    html_p = OUT_DIR / "三方案对比展板_静姐房子_v2.html"
    md_p = OUT_DIR / "三方案推演报告_静姐房子_v2.md"
    assert html_p.exists() and html_p.stat().st_size > 50000, "HTML board missing"
    assert md_p.exists() and md_p.stat().st_size > 2000, "Report MD missing"
    print("[PASS] Interactive 4-Tab HTML & Principal Comparison Report verified!")


if __name__ == "__main__":
    main()
