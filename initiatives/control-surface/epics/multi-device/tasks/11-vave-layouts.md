## 11. VAVE6412 layouts, regions and follow selection

- **Status:** planned.
- **Depends on:** task 9.
- **Contract:**
  - In: Rafael (2026-11-28, `../design-2026-11-28.md` §5), decided:
    region → layout → shape; a **layout** is a preset of 8 shapes on the 8
    channels; **Channel ◀ / ▶ cycles layouts, then regions**; the knob can
    re-patch any channel live; **follow selection ON by default**:
    selecting a bone loads its region's layout; layouts are built live and
    saved; a change to a shape is saved as an **exception** of that
    character.
  - Delivers: layouts and exceptions stored per character (next to the
    character map, task 8), Channel ◀ / ▶, follow selection with its
    on / off.
- **Open decision (Rafael):** a channel with a fixed domain or free?
- **Tests:** pytest: cycling, follow selection, an exception survives a
  reload.
