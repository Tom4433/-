# Residential Floorplan Designer Skill (`v1.1.0`)

20 年资深室内主案设计经验 × 老K《户型优化》全书 49 案精华蒸馏 × “核心流程 + 外部参考库”模块化架构 × 1:1 AutoCAD `CCD_*` 原生块参照自动出图技能。

## 包含内容

- **`.agents/skills/residential-floorplan-designer/`**：主技能目录（核心流程 + 外部参考库按需加载）
  - `SKILL.md`（150–200 行精炼总控）：触发条件与模块隔离、出方案前问诊清单、五大禁忌与十二大铁律、五步空间推演链、标准输出模板
  - `references/residential_dimensions.md`：住宅各空间人体工程学净尺寸表 + 不同面积段（小户型/改善型/大平层/复式）典型布局策略
  - `references/commercial_dimensions.md`：可选商业空间扩展库（办公 / 餐饮 / 零售尺寸规范与业态流线策略，按需调用、与住宅互不干扰）
  - `references/cad_ccd_pipeline.md`：自适应 `AC1018`/`AC1024` DXF、`CCD_*` 原生图块与纯白 SVG/PNG 导出校验规范
  - `references/00-索引.md`：症状 / 面积段 / 空间三向路由索引
  - `references/01-判断逻辑.md`：轴网分区、三条动线、平面立面一体化与工程闭环
  - `references/02-手法库.md`：42 条对齐主案红线重铸的可执行手法库
  - `references/03-案例库.md`：按套内面积检索 45+ 经典户型案例
  - `references/05-自检清单.md`：出图前后 50 项检查 + 15 条一票否决硬红线
  - `scripts/check_skill.py`：技能库行数、索引、编号与跨文件引用自检脚本
- **`GEMINI.md`**：工作区长期设计红线与提速规范
- **`scripts/`**：1:1 DXF `CCD_*` 图块生成、纯白 SVG/PNG 出图与包围盒碰撞校验脚本

## 快速安装与验证

1. **在支持 `.agents/skills/` 的智能体（Antigravity / Codex / Claude 等）中使用**：
   将 `.agents/skills/residential-floorplan-designer` 拷贝到项目 `.agents/skills/` 或全局 `~/.agents/skills/`，或直接解压 `dist/residential-floorplan-designer-v1.0.0.zip`。
2. **运行技能一致性自检**：
   ```bash
   python3 .agents/skills/residential-floorplan-designer/scripts/check_skill.py
   ```
3. **触发词**：`户型优化`、`平面深化`、`平面方案`、`布局改造`、`户型诊断`、`动线优化`、`DXF出图`、`自动布平面图`。

> 默认 `.gitignore` 已屏蔽 `output/` 与客户原始 `.dwg/.dxf` 文件以保护业主隐私。
