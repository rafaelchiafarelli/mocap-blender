## 19. SMC-PAD modifiers bank

- **Status:** planned (2026-12-03); waits for Rafael (which modifiers).
- **Depends on:** task 7.
- **Contract:** bank 7 of preset 1: pads that toggle and show Blender states
  (wireframe, X-Ray, overlays, snap, Local View, shading), as data in
  `mappings/m_vave_smc_pad.json`; docs, version bump.
- **Tests:** pytest: a pad's look follows the state, also when Blender changes it.
  Hardware: Rafael's run.
