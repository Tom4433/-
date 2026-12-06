# Changelog

All notable changes to the **Residential Floorplan Designer (`residential-floorplan-designer`)** skill are documented in this file.

## [2.0.0] - 2026-12-06

### Merged (`v1.1.0` Modular Core-Flow Architecture) & Distilled from 12 Real-World CAD Construction Drawings
Audited and synthesized 12 historical construction plans (`2.施工图模板`, `601`, `乌海`, `云锦东方`, `凤凰华府3-1-302`, `凤凰华府C`, `枫丹一号`, `西安`, `阅海精修`, `铁建西派`, `龙湖云河颂` etc.) onto the `v1.1.0` modular architecture (`150–200` line `SKILL.md` + `residential_dimensions.md` + `commercial_dimensions.md` + `cad_ccd_pipeline.md`):
- **Living Room Without Bulky Coffee Tables (`去茶几化`)**: Default living rooms omit heavy rectangular coffee tables (leave open rug space or small light round side tables only).
- **External Double-Door Fridge & Galley Parallel Walk-In Closets**: Prioritize placing double-door fridges outside small kitchens inside dining/foyer `X` tall cabinetry; master walk-in closets prioritize **parallel double-linear (`双一字平行贯通式`)** layouts (never L-shaped).
- **Tiered Bedroom Desk Priority**: ① Full-length custom window-facing desk with Venetian blinds (zero `250mm` curtain box deduction); ② Graceful fallback to solid-wall cabinet-integrated desk only when width or bed daylighting claims the window.
- **Explicit Override Boundary**: Strict default redlines (no fluted glass, no bedroom glass doors, no default wall-hung toilets / bathtubs / enclosed shower cabins, no L-closets, no window-facing headboards) stay locked unless explicitly requested per project.
- **Construction-Sheet Drafting Standard (`references/cad_ccd_pipeline.md`)**:
  - Hatch semantics: **Gray Solid** = load-bearing shear walls (never demolish); **Green Solid** = new masonry walls & pipe chases; **Large `X` block** = custom tatami bed; **Slim `X`** = tall cabinetry.
  - Mandatory 4 sheet elements: 3-tier exterior mm dimension chains, `V`-shaped TV viewing-angle dashed cone, top-down human scale figures on key clearances, and right-side project title block with computed room-area `EXPLICATION` schedule.

## [1.1.0] - 2026-12-06

### Refactored ("Core Flow + External Reference Library" Architecture)
- **Slimmed `SKILL.md` (150–200 lines)**: Retained only trigger conditions & strict module isolation, pre-design intake checklist (`问诊清单`), 5 hard prohibitions + 12 practical iron rules (`红线原则`), the 5-step spatial deduction chain (`五步空间推演链`), standard output template (`标准输出模板`), and an on-demand reference router.
- **Added `references/residential_dimensions.md`**: Consolidated all residential completed-face net dimensions (replacing `04-尺度速查.md`) together with area-tier layout strategies (`60–100㎡` small / `100–180㎡` mid-to-large / `180㎡+` luxury / multi-level).
- **Added `references/commercial_dimensions.md`**: Isolated optional commercial dimension & layout reference library covering office, F&B (`餐饮`), and retail (`零售`) spaces plus fire-egress and MEP redlines, loaded strictly on demand without interfering with residential workflows.
- **Added `references/cad_ccd_pipeline.md`**: Extracted adaptive `AC1018`/`AC1024` DXF, native `CCD_*` block, pure-white SVG/PNG rendering, and bounding-box collision validation specifications out of `SKILL.md`.
- **Upgraded `scripts/check_skill.py`**: Added automated checks for `SKILL.md` 150–200 line bounds, presence of core reference libraries, cross-reference integrity across all markdown files, and zero stale `04-尺度速查` references.

## [1.0.0] - 2026-12-06

### Added & Distilled
- **Unified Skill (`residential-floorplan-designer`)**: Synthesized 20 years of senior residential interior principal rules with distilled spatial methodology from 郑长奇（老K）《户型优化》49 cases.
