## 1. Selecting deck D opens the cut monitor

- **Status:** planned (2026-12-07).
- **Depends on:** epic direction task 4 (`cut_monitor.py`).
- **Contract:**
  - In: `../../../../editing/design-2026-12-07.md` §4 (Rafael: "when we
    select deck D the cut box opens").
  - Delivers: when the right deck switch goes to D (the `deck_right` layer
    becomes D), the cut monitor opens if it is closed; leaving D does not
    close it (open: Rafael may want it to close). Nothing when it is open.
- **Tests:** pytest with a fake layer change; windowed check: the switch to
  D opens it.
