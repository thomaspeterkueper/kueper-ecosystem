# Solar field pilot v0.1.0

Creation / revision: 2026-12-26. Original procedural visual candidate for existing NOXIA Mars solar entity, not canonical or approved for publication.

Reference: existing game footprint policy 60 × 40 m, clearance 4 m; actual geometry envelope 51.2 × 32.2418 × 2.9797 m. Three rows of five fixed illustrative PV tables, eight visual panels per table (120 panels), protected visual cable routes and service cabinets. Neither panel count nor fixed 24-degree tilt implies simulation output, physical energy yield, cost or structural/electrical engineering validation. Existing game logic and assets unchanged.

Offline LocalService run on node01: 34.52 seconds, exit 0. GLB structural preflight: 16 mesh objects/nodes, 21,444 triangles, 1,090,472 bytes. Compared to the prior compound model, geometry is batched per table and infrastructure instead of per component. Materials and all geometry original, no external art or paid AI calls. Full glTF validation, draw-call profiling and game integration still open.

Two transparent map candidates at 32 degrees, 768²: default anchor (0.50,0.82), wide anchor (0.50,0.68). The projected width expands from 52.39% to 83.33% of canvas (about 59% greater linear width) without changing physical area. Both rendered images and exterior visually inspected, no clipping observed; wide option still requires actual metadata-aware placement and multi-zoom comparison, not a production override. Existing NOXIA BuildingVisual currently does not consume anchor/footprint. No change to canonical catalogue. No public media upload; source and hashes retained in this draft; files stored on node01 under worker data/solar-pilot-v0.1.0. Next reference: water_recycler.
