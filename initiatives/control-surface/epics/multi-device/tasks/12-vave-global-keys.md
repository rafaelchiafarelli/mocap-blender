## 12. VAVE6412 global keys and modifiers

- **Status:** planned; proposal, to confirm with Rafael.
- **Depends on:** task 11; the global button count from task 5's probe.
- **Contract:**
  - In: Rafael (2026-11-28, `../design-2026-11-28.md` §5), proposed for the
    ~11 global buttons: Channel ◀ / ▶ (task 11); State: Amplify, Reduce,
    Zero (two presses), Keyframe; Grouping: Mirror (L↔R), Lock channels;
    Direction: X / Y / Z. "Invert" dropped to fit 11.
  - Delivers: those actions on the pinned character and the mapping.
- **Open decisions (Rafael):** modifiers latched (LED) or held? Amplify
  temporary or a saved per-character gain (caricature)?
- **Later, not here:** record fader moves live while the timeline plays
  (puppeteering).
- **Tests:** pytest per action; Zero needs two presses.
