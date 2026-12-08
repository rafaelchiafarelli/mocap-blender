# editing — mocap-blender

**Goal:** a film made of several Blender files is edited non-linearly, at two
levels: the **film** (clips of scenes seen through cameras, in the Video
Sequencer of an integrator file) and the **object** (action strips of baked
animation, in the NLA of a scene file). Stretches move easily between scenes
at both levels, and the controllers (deck D of the 4-Mix, epic
`control-surface/editing-desk`) drive it.

**Scope:** the integrator file and its links to the scene files; clips from a
scene file's shot breakdown; clip and action-strip operations that the
controllers call; copy / paste between scenes; proxies and caches where the
preview is too slow. Tools in this repository, film files in the film root.

**Out of scope:** live switching (Multicam Selector: nothing in a film is
live, Rafael 2026-12-07); colour grading and sound mixing beyond placing
sound in the integrator; a file format of our own (Blender's .blend, links,
VSE and NLA hold everything).

**Decisions (Rafael, 2026-12-06/07):**
- Offline non-linear editing, like Adobe Premiere; a clip may leave the
  animation's time.
- One scene file per script scene, plus one integrator file per film.
- Copying a stretch from one scene to another is common and must be easy, at
  both levels: an edited film stretch and an object's bake.
- Design: `design-2026-12-07.md`. Drawings: the canvas row "Edição",
  https://claude.ai/artifact/1ker8Vjipdh1CMMACWiLK2

Epics and order: `epics/README.md`.
