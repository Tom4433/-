# Changelog

All notable changes to the **Residential Floorplan Designer (`residential-floorplan-designer`)** skill are documented in this file.

## [1.1.0] - 2026-12-06

### Refactored ("Core Flow + External Reference Library" Architecture)
- **Slimmed `SKILL.md` (150–200 lines)**: Retained only trigger conditions & strict module isolation, pre-design intake checklist (`问诊清单`), 5 hard prohibitions + 12 practical iron rules (`红线原则`), the 5-step spatial deduction chain (`五步空间推演链`), standard output template (`标准输出模板`), and an on-demand reference router.
- **Added `references/residential_dimensions.md`**: Consolidated all residential completed-face net dimensions (replacing `04-尺度速查.md`) together with area-tier layout strategies (`60–100㎡` small / `100–180㎡` mid-to-large / `180㎡+` luxury / multi-level).
- **Added `references/commercial_dimensions.md`**: Isolated optional commercial dimension & layout reference library covering office, F&B (`餐饮`), and retail (`零售`) spaces plus fire-egress and MEP redlines, loaded strictly on demand without interfering with residential workflows.
- **Added `references/cad_ccd_pipeline.md`**: Extracted adaptive `AC1018`/`AC1024` DXF, native `CCD_*` block, pure-white SVG/PNG rendering, and bounding-box collision validation specifications out of `SKILL.md`.
- **Upgraded `scripts/check_skill.py`**: Added automated checks for `SKILL.md` 150–200 line bounds, presence of core reference libraries, cross-reference integrity across all markdown files, and zero stale `04-尺度速查` references.

## [1.0.0] - 2026-12-06

### Added & Distilled
- **Unified Skill (`residential-floorplan-designer`)**: Synthesized 20 years of senior residential interior principal rules with distilled spatial methodology from郑长奇（老K）《户型优化》49 cases (`SKILL.md` + `references/00-索引.md` .. `05-自检清单.md`).
- **5 Hard Prohibitions (`五大绝对禁忌`)**:
  1. No fluted glass (`长虹玻璃`) anywhere in the home.
  2. No glass doors inside bedrooms (partition doors, master bath doors, walk-in closet doors, wardrobe doors).
  3. No default wall-hung toilets (use floor-mounted smart/standard toilets adjacent to drainage stacks).
  4. No L-shaped corner walk-in closets (use spacious linear wall-flush wardrobes).
  5. No default enclosed shower cabins (extend the `250×250mm` riser wall + single frameless linear clear glass partition).
- **12 Practical & Ergonomic Iron Rules (`十二大实战与工程铁律`)**:
  - Default `mm` unit; `250mm` curtain boxes on bedrooms/living windows **except** windows with desks directly underneath (use Venetian blinds, zero `250mm` deduction).
  - Window-facing custom desks built **full-length wall-to-wall (`通长定制`)**.
  - Bedroom headboards strictly against solid walls (**never facing windows**).
  - Washers strictly excluded from kitchens (`① bath dry zone → ② behind-sofa cabinet → ③ balcony/niche with stack`); when beside a vanity, **vanity depth must match washer depth (`600–650mm` flush)**.
  - Standard `300mm` ultra-slim TV cabinets; `≥850–900mm` bed-to-wardrobe aisle; `≥1,050–1,150mm` behind-sofa social table aisle; `≥650–700mm` walk-in shower opening.
  - Zero-collision geometry & legend checks (foyer cabinets clear all bedroom doors & door swings; loose lounge chairs clear cabinets, pipes, and walls).
- **1:1 Adaptive CAD & CCD Block Pipeline**:
  - Supports both `AC1018` (`gb18030`) and `AC1024` (`utf-8`) source DXFs dynamically preserving world coordinates, layer/block/modelspace `330` owners, and native selectable `CCD_*` `BLOCK/INSERT` blocks.
  - Pure-white `#FFFFFF` gridless SVG & `2600px` PNG export + automated bounding-box collision validation (`scripts/validate_*.py`, `check_skill.py`).
- **Release Package**: Built `dist/residential-floorplan-designer-v1.0.0.zip`.
