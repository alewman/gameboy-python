<!-- SPDX-License-Identifier: MIT -->
# Status

Every gate (rung) of this board: the command, its count, and the commit and date it was measured
(methodology, "Documents"). The history behind each number is in [validation.md](validation.md);
what the board is and how to run it is in the [README](../README.md).

## Where things stand (2026-12-02)

- **Cores pinned** (`pyproject.toml`): sm83-python `40c387f`, gb-apu-python `98d785a`, the
  cores' pushed mains. From the earlier pins (`1f312fa`, `d4393c6`): sm83-python changed
  comments and citations only; gb-apu-python added the AGB row and an odd-T hold in `run()`.
  The DMG and CGB rows replay unchanged on this board (below), and every count held.
- **Author respect**: furrtek's lineage is set aside (2026-11-26); 11 facts listed, 9 backed by
  other evidence, 2 needing new evidence (provenance.md "Author respect"). The Pan Docs page-by-page
  check is done (2026-12-02): no fact rests only on the lineage.
- **Next pin for the Rust tiers**: `adb82c5`, once Aubrey tags it
  (`git -C /data/emu/gameboy-python tag gameboy-rust-pin-5 adb82c5`).

## The gates

Measured on 2026-12-02 on the tree of the repin commit, `adb82c5` (its documents aside, the same tree as `ff3c643` with the new pins), with PyPy
3.11 (7.3.20), `PYPY_GC_NURSERY=1M`, `nice taskset -c 0-19,21-31`, the real boot ROMs found
through `NO_INTRO_DIR`, and the cores installed at their pins.

| Rung | Command | Count | Measured |
| --- | --- | --- | --- |
| The suites against the pass lists (Mooneye, blargg, acid2s, SameSuite, AGE, GBMicrotest 481, Mealybug DMG 24/24, CGB D 20/20 held of 21, CGB C 24/24 held of 27, every 40th Gambatte ROM, SGB, cartridges) | `python -m pytest -q` | 1,110 passed, 1 skipped (the frontend test, without pygame) | `adb82c5`, 2026-12-02 |
| Smoke, between edits | `python scripts/smoke.py` (`tests/smoke.txt`) | pytest 169/169, Gambatte DMG 141/144, CGB 242/253 (as listed); 0 regressions, 0 gains | `adb82c5`, 2026-12-02 |
| Gambatte's hardware verdicts, DMG-08 | `python scripts/gambatte_dmg08.py --skip-boot` (the pass list's start) | 1,695 of 1,784, the set of `tests/gambatte_dmg08_pass.txt` exactly; from the real boot ROM (no `--skip-boot`) the same 1,695 | `adb82c5`, 2026-12-02 |
| Gambatte's hardware verdicts, CGB-04c on `cgb-c` | `python scripts/gambatte_dmg08.py --cgb --machine cgb-c --skip-boot` | 2,892 of 3,221, the set of `tests/gambatte_cgb04c_pass.txt` exactly; from the real boot ROM 2,895: the same set and three `m2int_m3stat/nobg` ROMs (`m2int_nobg_m3stat_1`, `_2`, `m2int_nobg_scx7_m3stat_1`) that pass only from the boot's phase, under the old pins too | `adb82c5`, 2026-12-02 |
| GB Emulator Shootout | `python scripts/shootout.py` | 257 of 258 (left: daid `speed_switch_timing_ly`, GBC; SGB tests skipped) | `adb82c5`, 2026-12-02 |
| The sound core's streams, old pin against new | scratch script, see below | 31 of 31 ROMs identical | `adb82c5`, 2026-12-02 |
| Licensed No-Intro dumps against SameBoy | `python scripts/compat_sweep.py` | not run (no compat sweep in this pass); differences triaged in `tests/compat_differs*.txt` | last: validation.md |

Mealybug's three counts are held by `tests/test_pictures.py` and `tests/test_cgb_suites.py`
(the CGB D picture left out and the three CGB C ones are named there). GBMicrotest's 481 are
`tests/gbmicrotest_pass.txt`.

### The repin's proof that the DMG and CGB rows replay unchanged

gb-apu-python `d4393c6..98d785a` touches the DMG and CGB paths in three places: the wave
channel's volume (`(digit * quarters) >> 2` for the old shift: the same values for 0, 4, 2 and
1 quarters), the read masks (the same table unless the AGB row is chosen), and `run()`'s odd-T
hold (this board calls `tick()` only). Run, not only read: the board under both pins hashed every
M-cycle's `digital()`, the 44.1 kHz samples and `capture_state()` once a frame, for 300 frames
of blargg `dmg_sound` (12, DMG), `cgb_sound` (12, CGB, and 12-wave on `cgb-c`), five SameSuite
APU ROMs and dmg-acid2: 31 of 31 identical, with 30 distinct sample hashes among them. The sm83-python diff is
comments and docstrings only.

## Open

- Facts 5 (joypad settling) and 9 (any DMG-CPU B / C split) need a console probe (provenance.md;
  Aubrey's call: the family's rule today is emulation only).
- Three CGB-04c `m2int_m3stat/nobg` ROMs pass from the real CGB boot ROM and fail from
  skip-boot: the skip-boot hand-off's phase on `cgb-c` is not the boot ROM's for them. Not in
  the pass list (a gain seen only from the real boot is open, not kept).
- The two daid CGB tests pull against Gambatte's CGB-04c verdicts (validation.md, 2026-11-11);
  one is left in the Shootout.
- `scripts/compat_sweep.py` writes a ROM copy per worker to `reference/build/` and never removes
  it (520 had piled up by 2026-12-02).
