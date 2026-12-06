# 2 — Connect can open the SMC-Mixer as the SMC-PAD

- **Symptom** (Rafael, 2026-12-06): on Connect, Windows played its device
  removed / added sounds; the SMC-PAD stayed green (its own colours), nothing
  from it reached Blender. Kernel-PnP: SMC-PAD endpoint re-created 14:47:10
  (Connect 14:47:02); SMC-Mixer arrived 14:59:11 (Connect 14:59:10).
- **Where:** `control_surface/blender_glue.py` `Session.__init__`, port chosen
  by `winmm.find_port(..., profile.port_name_contains)` alone.
- **Why:** the SMC-PAD and the SMC-Mixer are both USB 4353:4B4D, and Windows
  named both "SMC-PAD". The Mixer also answers the SMC-PAD's globals read with
  a well-formed reply (`review\2026-12-06\mixer-ler.log`), so the add-on went
  on to read and write SMC-PAD settings into the Mixer.
- **Reproduce:** both devices plugged in while Windows names the Mixer's port
  "SMC-PAD"; Connect the SMC-PAD mapping.
- **Impact:** SMC-PAD SysEx writes (knob modes, colours, preset) sent to
  another device; the real PAD is not driven.
- **Status:** Fixed (2026-12-06) — `fixes/0000fc/smc-pad-wrong-port`: profiles
  carry `usb_product`; a port is opened only if its USB device reports that
  product (`usb_names.py`).
