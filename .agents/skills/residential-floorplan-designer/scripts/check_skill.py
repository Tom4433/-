#!/usr/bin/env python3
"""技能包一致性自检（已适配 residential-floorplan-designer 目录结构）。

用法：
    python3 .agents/skills/residential-floorplan-designer/scripts/check_skill.py [--pages "页面图目录绝对路径"]

校验七件事：
1. 手法库编号连续、无重复
2. 索引四档主力手法与手法库适用范围不冲突
3. 索引症状表引用的编号都存在
4. 案例库面积索引的页码换算后，对应页面图文件存在
5. SKILL.md 行数严格控制在 150–200 行之间
6. 核心参考库（residential_dimensions / commercial_dimensions / cad_ccd_pipeline）完整存在
7. SKILL.md 与 references/*.md 中的跨文件引用均有效，且无已废弃的 04-尺度速查.md 残留引用
"""
import argparse
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
DEFAULT_PAGES = os.path.abspath(
    os.path.join(SKILL, "..", "..", "..", "平面优化方案", "书籍资料", "页面图")
)


def read(rel: str) -> str:
    with open(os.path.join(SKILL, rel), encoding="utf-8") as f:
        return f.read()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pages", default=DEFAULT_PAGES)
    args = ap.parse_args()
    problems = []

    h = read("references/02-手法库.md")
    idx = read("references/00-索引.md")
    lib = {}
    for m in re.finditer(r"^### (\d+)\. (.+?)\n(.*?)(?=^### |\Z)", h, re.M | re.S):
        n = int(m.group(1))
        if n in lib:
            problems.append(f"手法库编号重复：{n}")
        body = m.group(3)
        apm = re.search(r"适用：([^　\n]+)", body)
        s = apm.group(1) if apm else ""
        lo, hi = 0, 9999
        mm = re.match(r"^(\d+)–(\d+)", s)
        if mm:
            lo, hi = int(mm.group(1)), int(mm.group(2))
        else:
            mm = re.match(r"^(\d+)㎡", s)
            if mm:
                lo, hi = int(mm.group(1)), 9999
        lib[n] = (m.group(2), lo, hi, s)

    missing = [n for n in range(1, max(lib) + 1) if n not in lib]
    if missing:
        problems.append(f"手法库编号断号：{missing}")
    print(f"手法库：{len(lib)} 条")

    reps = {"60–100㎡": 80, "100–140㎡": 120, "140–180㎡": 160, "180㎡ 以上": 220}
    for line in idx.splitlines():
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if len(cells) == 2 and "先查" not in line:
            for part in re.split("[、，]", cells[1]):
                mm = re.match(r"^(\d+)", part.strip())
                if mm and int(mm.group(1)) not in lib:
                    problems.append(f"症状表引用了不存在的编号 {mm.group(1)}（{cells[0]}）")
        if len(cells) == 4 and cells[0] in reps:
            rep = reps[cells[0]]
            for part in re.split("[、，]", cells[2]):
                mm = re.match(r"^(\d+)", part.strip())
                if not mm:
                    continue
                n = int(mm.group(1))
                if n not in lib:
                    problems.append(f"面积档 {cells[0]} 引用了不存在的编号 {n}")
                    continue
                name, lo, hi, s = lib[n]
                if not lo <= rep <= hi:
                    problems.append(f"面积档 {cells[0]}（代表 {rep}）用了 {n} {name}，但其适用为 {s}")

    if args.pages and os.path.isdir(args.pages):
        c = read("references/03-案例库.md")
        sec = c.split("## 按面积找同类项目")[1].split("## 全书结构")[0]
        total = 0
        for line in sec.splitlines():
            if not line.startswith("|") or line.startswith("|---") or "套内" in line:
                continue
            cells = [x.strip() for x in line.strip("|").split("|")]
            if len(cells) != 3 or not cells[2].isdigit():
                continue
            f = int(cells[2]) + 9
            total += 1
            if not (
                os.path.exists(os.path.join(args.pages, f"p{f:03d}.png"))
                or os.path.exists(os.path.join(args.pages, f"p{f:03d}.jpg"))
            ):
                problems.append(f"缺页面图：{cells[1]} 原书 p{cells[2]} -> p{f:03d}")
        print(f"案例页码：{total} 条已核对")
    else:
        print(f"案例页码：跳过（目录不存在：{args.pages}）")

    skill_md = read("SKILL.md")
    skill_lines = len(skill_md.splitlines())
    print(f"SKILL.md 行数：{skill_lines} 行（目标 150–200 行）")
    if not 150 <= skill_lines <= 200:
        problems.append(f"SKILL.md 行数超出 150–200 行范围：{skill_lines} 行")

    required_refs = [
        "references/residential_dimensions.md",
        "references/commercial_dimensions.md",
        "references/cad_ccd_pipeline.md",
        "references/practical_detailing_pitfalls.md",
    ]
    for req in required_refs:
        if not os.path.exists(os.path.join(SKILL, req)):
            problems.append(f"缺少核心参考库：{req}")

    ref_dir = os.path.join(SKILL, "references")
    files_to_scan = [("SKILL.md", skill_md)]
    for fname in sorted(os.listdir(ref_dir)):
        if fname.endswith(".md"):
            rel = os.path.join("references", fname)
            files_to_scan.append((rel, read(rel)))

    for src, text in files_to_scan:
        if "04-尺度速查" in text:
            problems.append(f"{src} 仍包含已废弃的 04-尺度速查 引用")
        for m in set(re.findall(r"`(references/[^`]+\.md)`", text)):
            if not os.path.exists(os.path.join(SKILL, m)):
                problems.append(f"{src} 引用缺失：{m}")

    if problems:
        print("\n发现问题：")
        for p in problems:
            print(" -", p)
        sys.exit(1)
    print("\n全部通过。")


if __name__ == "__main__":
    main()
