# Changelog

All notable changes to the **Residential Floorplan Designer (`residential-floorplan-designer`)** skill are documented in this file.

## [2.2.0] - 2026-12-07

### Merged Practical Interior & MEP Detailing Library (`zx029w/zhuangxiu-skills`)
Audited all 51 skills from `https://github.com/zx029w/zhuangxiu-skills` and selectively fused high-value spatial/detailing rules into `references/practical_detailing_pitfalls.md` (strictly subordinate to the designer's 5 Absolute Prohibitions & 12 Iron Rules, omitting contract/price-negotiation bloat and rejecting any conflicting rules):
- **25-Item Pre-Design Storage Inventory**: Checklist ensuring swept-robot water/power bays, bottomless suitcase closets, day-after-wear clothing zones, pegboard charging utility closets, and router/modem bays are designed before carpentry.
- **Custom Desk & Bookcase Ergonomics**: `750mm` desk legroom clearance vs `780–800mm` slim-drawer rule, floating desk structural wall verification, and closed/low-bookcase preference over dusty full-wall open cubbies.
- **Low-Maintenance Detailing (`去家务化`)**: Kitchen flush undermount sinks vs bathroom one-piece integrated basins (without stone backsplash strips), floor track avoidance, regular drains over clog-prone linear drains, and matte/soft-gloss finishes over scratch-prone high-gloss surfaces.
- **Elderly-Friendly (65+) & Child-Friendly Modules**: 8 elderly don'ts (including explicit elderly-alone safety exception allowing curbless bath + curtain instead of glass partition), corridor clearances (`<900mm` net width rule), and child solid-wood/ENF material caps.
- **MEP Socket Pre-Coordination & Remodel Boundaries**: 10 commonly missed sockets, mandatory side-placement rule for embedded tall-cabinet appliance sockets, simple flip-lid TV console wiring, and old-house/turnkey-remodel boundaries.

## [2.1.0] - 2026-12-07

### Distilled from Final Principal Floor Plan (`农垦金樾府7号楼1301` · 13th Case)
Synthesized the designer's final modified CAD scheme and 5 explicit architectural confirmations into permanent skill rules (`GEMINI.md`, `SKILL.md`, `residential_dimensions.md`, `05-自检清单.md`):
- **Situational TV Wall (`电视墙视方案而定`)**: Living rooms keep the no-bulky-coffee-table rule while allowing either a `300mm` ultra-slim TV console OR a clean minimalist blank feature wall (no floor TV console, paired with a slim window-end cabinet) when matching Italian-minimalist openness.
- **Window-Edge Large-`X` Tatami + Full-Solid-Wall Integrated Desk & Wardrobe**: Formalized that finished freestanding beds never face windows, whereas custom Large-`X` tatami platforms may sit flush along the window (sleeping head against solid side walls) to free the entire solid room wall for continuous integrated wardrobe + desk cabinetry.
- **Bedroom & Master Door Convention**: Standard bedrooms (including kids' rooms) default to **normal solid-wood hinged doors (`正常实木平开门`)**; Master Suite entry / open-bath threshold prefers **flush solid-wood invisible doors (`实木隐形门`)**, preserving zero bedroom glass doors.
- **Open Master Bath with S-Wall Borrowed Vanity**: Formalized borrowing a `~600mm` recessed vanity pocket from the adjacent bedroom wardrobe thickness (`S 型借墙`) to enable an open dry-wet Master Suite with flush walls on both sides.
- **Fridge-as-Foyer-Screen & Hidden Balcony-Side Washer**: Placed built-in fridges along the open-kitchen return to shield entry sightlines (`先抑后扬`) and located the washer/dryer inside the living-room rear tall cabinet zone adjacent to the balcony window & riser.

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
