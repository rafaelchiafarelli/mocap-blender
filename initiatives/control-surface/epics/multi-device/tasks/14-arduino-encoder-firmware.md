## 14. Arduino Micro: encoder firmware that sends one message per detent

- **Status:** proposed; needs Rafael's go-ahead (Arduino C++, not Python)
  and the board's wiring.
- **Depends on:** task 1 (the finding).
- **Contract:**
  - In: the probe of 2026-11-29 (task 1): the firmware sends one note per
    edge with the direction in the status byte (91 cw / 81 ccw), and on
    fast spins it loses edges, so only ~55 % of the clockwise messages say
    clockwise; slow turns are ~75 % right. The add-on filters it
    (`accumulate` 4), which is reliable only on slow turns.
  - Delivers: a firmware that decodes the quadrature with a state table (or
    an encoder library) and sends exactly one message per detent, the keys
    debounced on the board; then the profile's `accumulate` back to 1.
- **Pre-work (Rafael):** the firmware's source (not in conboard,
  MIDIController or ArduinoIHM, checked 2026-11-23) or the pins of the
  encoders and keys.
- **Tests:** a new probe: N detents give N messages in both directions.
