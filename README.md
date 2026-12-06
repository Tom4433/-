# Residential Floorplan Designer Skill (`v2.0.0`)

20 年资深住宅室内主案设计经验（12 套真实施工图案例提纯）× 老K《户型优化》全书 49 案精华蒸馏 × 1:1 AutoCAD `CCD_*` 原生块参照施工图级自动出图技能。

## 包含内容

- **`.agents/skills/residential-floorplan-designer/`**：主技能目录
  - `SKILL.md`：核心推演 7 步法、五大绝对禁忌（仅主动要求时可放开）、十二大实战铁律、自适应 `AC1018`/`AC1024` DXF 规范
  - `references/00-索引.md`：症状 / 面积段 / 空间三向路由索引
  - `references/01-判断逻辑.md`：轴网分区、三条动线、平面立面一体化与工程闭环
  - `references/02-手法库.md`：42 条对齐主案红线与 12 案实操重铸的可执行手法库
  - `references/03-案例库.md`：按套内面积检索 45+ 经典户型案例
  - `references/04-尺度速查.md`：完成面人体工学净尺度速查表
  - `references/05-自检清单.md`：出图前后检查 + 15 条一票否决硬红线
  - `references/06-出图与CAD规范.md`：绿墙灰剪力墙语义、大 `X` 榻榻米、三层标注链、`V` 形视锥与面积表图签规范
  - `scripts/check_skill.py`：技能库索引、编号与范围一致性自检脚本
- **`GEMINI.md`**：工作区长期设计红线与提速规范
- **`scripts/`**：1:1 DXF `CCD_*` 图块生成、纯白 SVG/PNG 出图与包围盒碰撞校验脚本
- **`dist/residential-floorplan-designer-v2.0.0.zip`**：可直接分发的独立技能压缩包

## 快速安装与验证

1. **在支持 `.agents/skills/` 的智能体（Antigravity / Codex / Claude 等）中使用**：
   将 `.agents/skills/residential-floorplan-designer` 拷贝到项目 `.agents/skills/` 或全局 `~/.agents/skills/`，或直接解压 `dist/residential-floorplan-designer-v2.0.0.zip`。
2. **运行技能一致性自检**：
   ```bash
   python3 .agents/skills/residential-floorplan-designer/scripts/check_skill.py
   ```
3. **触发词**：`户型优化`、`平面深化`、`平面方案`、`布局改造`、`户型诊断`、`动线优化`、`DXF出图`、`自动布平面图`。

> 默认 `.gitignore` 已屏蔽 `output/` 与客户原始 `.dwg/.dxf` 文件以保护业主隐私。
