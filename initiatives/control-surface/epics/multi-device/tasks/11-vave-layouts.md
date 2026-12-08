## 11. VAVE6412 layouts, regions and follow selection

- **Status:** planned. Not built in the 2026-11-29 spike (Rafael listed 10, 11
  and 13 as the screens): it is the VAVE's layout engine and needs task 9 and
  the device; its screen part (layouts shown) goes into the overlay and the
  window built in tasks 10 and 13.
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
