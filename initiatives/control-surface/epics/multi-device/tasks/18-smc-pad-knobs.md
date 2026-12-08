## 18. SMC-PAD knobs and buttons

- **Status:** planned (2026-12-03); waits for Rafael (OUT; PLAY / PAUSE / REC).
- **Depends on:** task 7 (pads and target).
- **Contract:** the knob table and the five buttons of task 7's proposal, acting on
  the target, as data in `mappings/m_vave_smc_pad.json` (same rule: Rafael
  changes them); `accumulate` / step for continuous knobs; CC 38–45 (knob bank
  2) added to the profile; docs, version bump.
- **Open (Rafael):** what OUT is on a knob; PLAY = play / pause, PAUSE = the
  value from when the target was chosen, REC = keyframe.
- **Tests:** pytest: knobs change the target, not the selection or the mode.
  Hardware: Rafael's run.
