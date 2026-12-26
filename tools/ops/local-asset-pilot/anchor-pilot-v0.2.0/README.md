# Map sprite calibration v0.2.0 — 2026-12-26

Creation / revision: 2026-12-26. Experimental only, not canonical or authorized for publication.

The existing HP Mini worker rendered pinned utility and habitat source meshes offline under LocalService, in 26.08 seconds. Both have a 32-degree orthographic camera, transparent 768-square canvas, projected model-envelope support-center anchor (0.50, 0.82), and conservative bounding-box margins. The anchor is **not** a game placement origin or verified collision geometry. The first uncalibrated sprite pilot is preserved alongside this version. All asset sources are original procedural geometry/materials; no paid AI calls or external art.

## Integration gate

NOXIA Visual Bible requires actual canonical entity ID, world/view, legibility, stable anchor and footprint. The current `BuildingVisual` renders contain-fit images without consuming catalogue anchor/footprint; `IsometricBuilding` also applies a CSS plinth/shadow and vertical scale. Therefore the next step is a visual overlay/anchor-aware rendering test (including construction/fallback and different zooms), not overwriting existing canonical Mars assets. Habitat source envelope is 10.48 × 5.106 × 3.735 m; the canonical physical habitat service footprint is 28 × 22 m plus clearance, i.e. a different scale. Utility is 9.0562 × 5.4375 × 3.85 m and has no approved full-building mapping. No simulation, ownership, database, or room geometry changes. Initial reference family from the existing visual bible: habitat, solar, water_recycler. Existing canonical assets stay active.

Files are captured from the Windows pilot as reproducibility evidence. The runner is node-specific, fail-closed, pinned to the existing worker layout; no additional service, automation, workflow, provider or queue. Do not execute it against production inputs without review. Full game integration and rendered-image visual acceptance remain open. See noxiagame#945, #1727 and kueper-ecosystem#193.
