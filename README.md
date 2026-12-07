# Residential Floorplan Designer Skill (`v2.2.0`)

20 年资深住宅室内主案设计经验（13 套真实施工图案例提纯）× 老K《户型优化》全书 49 案精华蒸馏 × 实战收纳/去家务化/适老适童与水电交底避坑库 × 模块化核心流程 + 1:1 AutoCAD `CCD_*` 施工图级自动出图技能。

## 包含内容

- **`.agents/skills/residential-floorplan-designer/`**：主技能目录（核心流程 + 外部参考库架构）
  - `SKILL.md`（150–200 行精炼总控）：问诊清单、五大绝对禁忌、十二大实战铁律、五步空间推演链与标准输出模板
  - `references/residential_dimensions.md`：住宅完成面人体工学净尺寸库 + 面积段策略（含去茶几化、电视墙按需取舍、冰箱兼隔断、双一字衣帽间、S 型借墙外置主卫、窗边大叉榻榻米+实墙桌柜连体）
  - `references/practical_detailing_pitfalls.md`：全屋 25 项收纳测算、书桌防卡腿、去家务化收口、适老（65+）/适童专项、过道与水电插座交底、老房/精装微改边界（严格从属主案红线）
  - `references/commercial_dimensions.md`：办公 / 餐饮 / 零售商业空间尺寸与流线规范（住宅禁调，按需加载）
  - `references/cad_ccd_pipeline.md`：自适应 `AC1018`/`AC1024` DXF、`CCD_*` 块、绿/灰填充语义、大 `X` 榻榻米与四大施工图标配元素
  - `references/00-索引.md`：症状 / 面积段 / 空间三向路由索引
  - `references/01-判断逻辑.md`：轴网分区、三条动线、平面立面一体化与工程闭环
  - `references/02-手法库.md`：42 条对齐主案红线与 13 案实操重铸的可执行手法库
  - `references/03-案例库.md`：按套内面积检索 45+ 经典户型案例
  - `references/05-自检清单.md`：出图前后检查 + 15 条一票否决硬红线
  - `scripts/check_skill.py`：技能库行数、索引、编号与跨文件引用完整性自检脚本
- **`GEMINI.md`**：工作区长期设计红线与提速规范
- **`scripts/`**：1:1 DXF `CCD_*` 图块生成、纯白 SVG/PNG 出图与包围盒碰撞校验脚本
- **`dist/residential-floorplan-designer-v2.2.0.zip`**：可直接分发的独立技能压缩包

## 快速安装与验证

1. **在支持 `.agents/skills/` 的智能体（Antigravity / Codex / Claude 等）中使用**：
   将 `.agents/skills/residential-floorplan-designer` 拷贝到项目 `.agents/skills/` 或全局 `~/.agents/skills/`，或直接解压 `dist/residential-floorplan-designer-v2.2.0.zip`。
2. **运行技能一致性自检**：
   ```bash
   python3 .agents/skills/residential-floorplan-designer/scripts/check_skill.py
   ```
3. **触发词**：`户型优化`、`平面深化`、`平面方案`、`布局改造`、`户型诊断`、`动线优化`、`空间布局`、`办公平面`、`餐饮平面`、`零售平面`、`DXF出图`、`自动布平面图`。

> 默认 `.gitignore` 已屏蔽 `output/` 与客户原始 `.dwg/.dxf` 文件以保护业主隐私。
