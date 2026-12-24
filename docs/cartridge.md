<!-- SPDX-License-Identifier: MIT -->
# The cartridge: connector, header, MBCs, coverage

## Why the MBCs live in this repository

Same decision as famicom-python, for the same reasons: a mapper is a few
dozen lines that only make sense against this board's bus; no second
consumer exists (a GBA board would embed this board whole for GB mode, so it
would reuse `cartridge/` through the board, not copy it); and keeping them
here lets one test enforce the boundary. `gameboy_python/cartridge/` imports
nothing from the rest of the board, and a test fails if it ever does
([handoff-brief.md](handoff-brief.md)).

## The connector

The 32-pin cartridge edge carries (`pandocs/External_Connectors.md`; GBCTR's
`appendix/pinouts.typ` has the SoC and MBC chip pinouts, not the edge): VCC, PHI (the CPU clock, 1 MiHz),
/WR, /RD, /CS (RAM select: low for $A000–$FDFF), A0–A15, D0–D7, /RES, VIN
(audio *into* the console's mixer), GND. What it means for the protocol:

- **The cartridge sees the external bus**, which also carries WRAM: every
  CPU or OAM-DMA access to $0000–$7FFF (A15 low) and $A000–$FDFF (/CS low)
  appears on it, boot-ROM accesses do not (`gb-ctr/appendix/external-bus.typ`
  "a)" and "b)"). A cartridge that decodes only A13–A15 and /CS cannot tell a
  WRAM write at $C000 from an SRAM write at $A000 except by A14/A13, which is
  why sloppy flash carts misbehave on DMA from WRAM (`dma.typ` warning).
- **PHI** is the only clock the cartridge gets; the MBC3 RTC, HuC3 and TAMA5
  have their own 32.768 kHz crystals, so they need *wall time*, which on an
  emulated board is the board's T-cycle count converted at 4.194304 MHz
  (plus an optional host-clock mode for real play).
- **VIN** is an audio input (NR50 bits 3 and 7 route it). No licensed
  cartridge in the census below is known to drive it; keep the pin in the
  protocol as "always 0" until one does.
- **/RES** lets a cartridge reset the console (unused by licensed MBCs) and the
  console reset clears MBC state on some chips: model the MBC's power-on state,
  not a reset input, until a test says otherwise.

### Protocol (settled in milestone 1, 2026-10-07: as proposed, implemented in `cartridge/__init__.py`; change only with a reason here)

```python
class Cartridge(Protocol):
    def read(self, address: int, t: int) -> int | None: ...   # None = open bus
    def write(self, address: int, value: int, t: int) -> None: ...
    def tick_to(self, t: int) -> None: ...      # RTC and other clocked parts catch up lazily
    def vin(self, t: int) -> int: ...           # audio in; 0 for every MBC here
    def save_ram(self) -> bytes | None: ...     # battery-backed RAM (+ RTC) to persist
    def load_ram(self, data: bytes) -> bool: ...  # False: not this cartridge's save ("Save data")
    def set_phi(self, phi_t: int, t: int) -> None: ...  # PHI's length; since 2026-12-23, for the camera
    # an input is an attribute the host sets: the MBC7's tilt_x and tilt_y, the camera's light
    # optional, by capability: rumble()
```

**One cartridge object in a second board.** A cartridge hears the time only when it is spoken to: a
HuC3 or a TAMA5 when it is given a command, or by `tick_to`. A new board counts from 0, which the
chip sees as a `t` below its last one. It cannot know how long the old board ran on after its last
command, so a host that moves one object from board to board calls `cartridge.tick_to(old.t)` first;
without that the clock loses this time (`tests/test_huc.py` and `tests/test_tama5.py` hold both
cases). `frontend.py` builds a new cartridge from the save at each power cycle, after a `tick_to`. The
MBC7 keeps no clock and loses nothing lasting: an EEPROM that was programming can look busy once more
when the new board's count passes the same 16 ms or less.

`address` is the full 16-bit external-bus address; `t` the board's T-cycle
count when the access lands. The board calls `read`/`write` for **every**
external-bus access, including WRAM-range ones, because that is what the pins
show; the cartridge ignores what it does not decode. famicom-python's
`cartridge.md` has the longer argument for putting every bus event on the
connector with its time; the Game Boy needs less of it (no PPU bus on the
connector), so this protocol is that one minus the PPU side.

## The header ($0100–$014F)

`pandocs/The_Cartridge_Header.md`: entry point $0100; logo $0104–$0133 (the
DMG boot ROM locks up if it differs; the CGB checks only the first half);
title; CGB flag $0143 ($80 enhanced, $C0 only); SGB flag $0146 ($03);
**type $0147**; ROM size $0148 (32 KiB << n); RAM size $0149; header checksum
$014D (checked by the boot ROM); global checksum (never checked).

## Measured coverage (local No-Intro sets, 2026-10-05)

`scripts/count_mbcs.py` reads the header of every dump in
`$NO_INTRO_DIR/Nintendo - Game Boy*`
(read in place, never extracted or committed) and applies the two
multicart heuristics GBCTR and Pan Docs give. **3,064 licensed dumps** (GB
and GBC main sets; not Aftermarket, Private, Unl, Pirate, Proto, Beta,
Sample, Demo, Program):

| Board | Dumps | % | Cumulative | Phase |
| --- | --- | --- | --- | --- |
| MBC1 | 1,404 | 45.8 | 45.8 | 1 |
| MBC5 (12 + 16 with rumble) | 1,385 | 45.2 | 91.0 | 1 (DMG-compatible titles) / 2 |
| ROM only | 92 | 3.0 | 94.0 | 1 |
| MBC2 | 91 | 3.0 | 97.0 | 1 |
| MBC3 (47 with RTC) | 58 | 1.9 | 98.9 | 1 (RTC: 3) |
| HuC1 | 9 | 0.3 | 99.2 | built 2026-12-23 |
| MBC1M (multicart wiring, header says MBC1) | 8 | 0.3 | 99.4 | 3 |
| HuC3 | 7 | 0.2 | 99.7 | built 2026-12-23 |
| Pocket Camera | 3 | 0.1 | 99.8 | built 2026-12-23 |
| MBC7 (tilt) | 3 | 0.1 | 99.9 | built 2026-12-23 |
| MMM01 (menu header in the last 32 KiB) | 2 | 0.1 | 99.9 | built; corrected 2026-12-23 |
| TAMA5, MBC6 | 1 each | | 100.0 | built 2026-12-23 |

Header $0143 over the same set: 1,636 DMG-only, 514 CGB-enhanced, 914
CGB-only; 689 carry the SGB flag. So **the five boards of phase 1 run 98.9 %
of licensed cartridges**, and DMG mode alone reaches every dump that is not
CGB-only (2,150 of 3,064).

Heuristic results agree with MAME's software list where they overlap: MAME
`hash/gameboy.xml` marks 6 `rom_mmm01` entries (we find the two licensed ones,
*Momotarou Collection 2* and *Taito Variety Pack*), and the 8 MBC1M titles
are the known ones (*Bomberman Collection*, *Genjin Collection*, *Momotarou
Collection*, *Mortal Kombat & Mortal Kombat II* ×2, *Super Chinese Land
1-2-3'*, *Bomberman Selection*, and the unlicensed-looking *Mani 4 in 1*
that No-Intro files as licensed). A first, looser MMM01 test (type byte in
the last bank only) produced 30 false positives (*Balloon Kid*, *Operation C*
…): the logo check is required.

**Mani's 4 in 1 cartridges** (2026-12-23) name an MBC3 (type $11) in the menu's header, and four of
the five are MMM01s; one of them is the *Mani 4 in 1* counted as MBC1M above. DOC: Pan Docs
`M161.md`, "All later Mani 4 in 1 cartridges use the MMM01 mapper". `load_cartridge` takes $11 in the
last 32 KiB as an MMM01 when that header has the logo and a good checksum and the first game's header
names an MBC1. Over the 4,918 images of the six Game Boy sets (Aftermarket, Private, Unl and the rest
included) exactly those four change their chip by this rule. The fifth (Tetris, Alleyway, Yakuman,
Tennis; header $10) has the M161, which is not built: it runs as an MBC3.

**$FE and $FF by chance.** Five Sachen multicarts and *Pro Action Replay* have no Nintendo header and
show $FF at $0147. A HuC1 or HuC3 therefore needs a good header checksum; those six stay refused.

Not detectable from the header at all: **MBC30** (the 64 KiB-RAM MBC3 of the
Japanese *Pocket Monsters Crystal*, `pandocs/MBC3.md`, `gb-ctr/chapter/cartridges/mbc30.typ`)
and the Japanese mobile-adapter wiring. Identification needs a table: MAME's
`hash/gameboy.xml` / `gbcolor.xml` `slot` feature (read at runtime from
`/usr/share/games/mame/hash/`, never committed) is the secondary source, with
the override order "explicit user choice > MAME slot > header heuristics".
MAME also lists unlicensed boards we do not count (`rom_sachen1/2`,
`rom_sintax`, `rom_licheng`, `rom_rocket`, `rom_wisdom`, …).

## Per-MBC table and judges

| MBC | Registers (GBCTR / Pan Docs) | Judges | Tier |
| --- | --- | --- | --- |
| ROM only (+RAM) | none | any test ROM | — |
| MBC1 | RAMG $0000, BANK1 $2000 (5 bits, 0→1), BANK2 $4000 (2 bits), MODE $6000 | Mooneye `emulator-only/mbc1/*` (13): "verified using a flash cartridge with a genuine MBC1B1 chip" | hardware-corrected |
| MBC1M | BANK1 bit 4 unconnected; BANK2 = game number | Mooneye `mbc1/multicart_rom_8Mb` (same flash cart) | hardware-corrected |
| MBC2 | one register file selected by A8; built-in 512 × 4-bit RAM, upper nibble undefined | Mooneye `emulator-only/mbc2/*` (7), "genuine MBC2A chip" | hardware-corrected |
| MBC3 | RAMG, ROMB (7 bits), RAMB/RTC select, latch $6000 | rtc3test (expected pictures in the c-sp bundle; no hardware claim found in its README or `tests.md`), MBC3-Tester ("untested on real hardware", c-sp) | detector until the pictures' origin is known |
| MBC5 | RAMG, ROMB low $2000, ROMB bit 8 $3000, RAMB $4000 (bit 3 = rumble) | Mooneye `emulator-only/mbc5/*` (8), "genuine MBC5 chip" | hardware-corrected |
| HuC1, HuC3 | below | none checked on the chips is known | documents only |
| MMM01 | `pandocs/MMM01.md` | none pinned; the menus of six cartridges and what they start | documents only |
| MBC7 | below | none checked on the chip is known; docboy's 17 programs | documents only |
| MBC6 | below | none checked on the chip is known | documents only |
| TAMA5 | below | none is known | other people's readings only |
| Camera | below | none checked on the cartridge is known; the game's own black level search | documents only, one constant fitted |

GBCTR's MBC1 chapter (327 lines) is the authority for MBC1 corner cases
(zero-adjustment of BANK1, banks $20/$40/$60 reachable only through $0000 in
mode 1, RAM banking in mode 0); Pan Docs `MBC1.md` agrees and is easier to
read.

**Images whose size is not a power of two** (homebrew, or a dump with its end cut off). A mapper
drives address lines, so its bank mask is a power of two: the next one up from the image's size. What
lies past the image's end reads $FF, the byte of an erased chip and the usual filling (an image under
32 KiB is first filled up to that with $00). HYPOTHESIS;
SameBoy reads the same (OBSERVED: images of 3, 5 and 6 banks on an MBC1, MBC3 and MBC5). An MMM01's
menu is the last 32 KiB of the image itself.

**The MBC3's part of a second** starts again when the seconds are written, also while the clock is
halted (OBSERVED: SameBoy with its clock on emulated time); a write of the minutes leaves it alone.

**MMM01, corrected 2026-12-23.** The menus always showed, but no chosen game could start: the ROM
Bank Mask was read from register bits 1-5 without moving it down to bits 0-4, and $0000-$3FFF (and
the RAM bank in mode 0) kept the unmasked bits where Pan Docs keeps the masked ones ("bitwise and of
ROM Bank Low & ROM Bank Mask"). Now DOC. The Mani menus' own writes agree: $30 for 128 KiB games.

## HuC1 and HuC3

Hudson's two chips, in `cartridge/huc.py` (2026-12-23). Two sources, both facts only:

- Pan Docs `HuC1.md` (after [jrra's page](https://jrra.zone/blog/huc1.html), 2015) and `HuC3.md`;
- the [forum thread](https://gbdev.gg8.se/forums/viewtopic.php?id=744) that `HuC3.md` cites, where
  endrift, CasualPokePlayer, sfiera and cuavas report what they read out of real HuC3 cartridges
  (2020-2024). THREAD below: measured by them, not by this project, and on few cartridges.

**No test program checked on either chip was found** (searched 2026-12-23). The only one for HuC3 is
docboy's test suite (MIT, `e417e4e7`, nine programs; none for HuC1), which claims no hardware. As
written seven of the nine wait for the semaphore to read exactly $01, which both sources rule out
(bit 7 is not connected and reads 1), so they never end here. With that one comparison masked to
bit 0 in a scratch copy, all nine pass. They are a detector and are not in the tests.

| HuC1 | Evidence |
| --- | --- |
| $0000: $0E shows the infrared register at $A000-$BFFF, any other value the RAM, which cannot be switched off or protected | DOC |
| $2000: ROM bank, 6 bits; $4000: RAM bank, 2 bits; $6000: nothing | DOC ("at least" 6 and 2 bits; the largest dumps are 64 and 4 banks) |
| infrared: a read is $C0 (no light) or $C1; bit 0 of a write is the transmitter | DOC |
| ROM bank 0 stays 0 at $4000; power-on is RAM mode, ROM bank 1, RAM bank 0 | HYPOTHESIS |

| HuC3 | Evidence |
| --- | --- |
| $0000, low four bits: $0 the RAM read only, $A the RAM, $B command, $C response, $D semaphore, $E infrared; the rest reads $FF | DOC, THREAD |
| $2000: ROM bank, 7 bits, 0 allowed; $4000: RAM bank, 2 bits; $6000: nothing | DOC |
| which bits $B, $C, $D and $E share; bit 7 reads 1 | THREAD |
| commands 1, 3, 4, 5 and 6; $62 answers 1 | DOC, THREAD |
| commands 0 and 2 (1 and 3 without the step), 7 (nothing) | THREAD |
| $60 copies $10-$15 to $00-$05; $61 copies them back, moves the event time at $58-$5D by as much | DOC, THREAD |
| $61 works only with 1 at $06 and 0 at $07, and clears $06 | THREAD; OBSERVED: Robopon and both Pocket Family games write just those before it |
| $08-$1F are read only, $07 has one bit | THREAD |
| $6E twice starts the tone in $26-$27, if $27 is not 0, and clears $00-$06 | DOC, THREAD |
| the running minute goes on when the clock is set; bit 3 of $5A is not part of the event time; power-on state; another extended command between two $6E breaks the pair | HYPOTHESIS |

**Stand-ins**, where a real cartridge does something else and this one does not:

- **Time.** The clock counts the board's T-cycles (one minute is 251,658,240), so a run repeats
  exactly. It does not count while the console is off. The real one has a battery and a crystal.
- **Speed.** A command takes no time and the semaphore is always ready. On a cartridge it takes a
  short time that varies, and a long one while a tone plays (THREAD).
- **Sound.** The tones come from a sounder in the cartridge, not through the console. `tone` and
  `tones` record what was asked for; nothing is heard.
- **Alarms.** One that comes due does nothing. On a cartridge it rings while the console is off, or
  with 1 at $07 (THREAD).
- **Infrared**, both chips: nothing is on the other side. `light` can be set by a test.
- $0A-$0F and $16-$1D, the processor's own notes on alarms and tones (THREAD), read 0.

Both chips have `save_state()` and `load_state()` for every register, counter and the RAM. The board
itself has no state file; a deep copy of it carries the chip (`tests/test_huc.py`).

## MBC7

`cartridge/mbc7.py` (2026-12-23): a tilt sensor and a serial EEPROM where other cartridges have RAM.
The sources, for facts only: Pan Docs `MBC7.md`; Microchip's data sheet DS21712C (93LC46/56/66), read
from the Wayback Machine; and the [forum thread](https://gbdev.gg8.se/forums/viewtopic.php?id=448)
that Pan Docs cites, where endrift, Tauwasser, skaman and bbbbbr report what they found on real
cartridges (THREAD: theirs, not measured by this project).

| MBC7 | Evidence |
| --- | --- |
| $0A to $0000 and $40 to $4000 switch the registers on; address bits 4-7 choose one; $B000 reads $FF | DOC |
| $2000: ROM bank, 7 bits | DOC |
| $55 to $A000 erases the sample to $8000, $AA to $A010 takes one, and only after an erase | DOC |
| lying flat reads $81D0, 1 g is about $70; X falls to the right, Y rises to the top | DOC; OBSERVED: Kirby rolls the way the tilt points, all four |
| $A080: CS, CLK, DI and DO in bits 7, 6, 1 and 0; the inputs read back | DOC, THREAD |
| the EEPROM's seven instructions, the 0 before a read, reads that run on, 4, 8 and 16 ms to program, off until EWEN | DOC (the data sheet) |
| 128 words in the Kirbys, 256 in *Command Master* | THREAD (skaman opened one); here told by the ROM size, 8 or 16 Mbit, as he does |
| ROM bank 0 stays 0; DO reads 1 when nothing drives it; clocks are lost while it programs; clocks between the last data bit and CS's fall do no harm; bits 2-5 of $A080 read 0; power-on state | HYPOTHESIS |

**The tilt** is `tilt_x` and `tilt_y` on the cartridge, in counts of the sensor: 0 lies flat (the
default), `GRAVITY` ($70) is 1 g, positive is right and up. A frontend may set them at any time;
none here does yet.

**Stand-ins:** a sample has no noise, however soon the CPU halts after it (DOC: it needs 1.2 ms of
the cartridge's clock). The type byte $22 promises rumble; no document gives it a register, and
nothing is there.

No test program checked on the chip was found (searched 2026-12-23). docboy's suite (MIT,
`e417e4e7`, 17 MBC7 programs, no hardware claimed) is a detector: 17 of 17 pass here. It is not in
the tests.

## MBC6

`cartridge/mbc6.py` (2026-12-23), for one game, *Net de Get - Minigame @ 100*, which downloads small
games through the Mobile Adapter into a flash chip. Two sources, facts only: Pan Docs `MBC6.md`, and
the [forum thread](https://gbdev.gg8.se/forums/viewtopic.php?id=544) it cites (THREAD: endrift's
readings of one cartridge, 2018-2020). No test program for the chip was found.

| MBC6 | Evidence |
| --- | --- |
| two 8 KiB windows ($4000, $6000) on ROM or flash, two 4 KiB windows ($A000, $B000) on RAM, and the registers that move them | DOC |
| the flash's commands: identity, erase a sector, the chip or the hidden 256 bytes, program 128 bytes, protect sector 0; what each lock covers; status bit 7 | DOC |
| a ROM bank with bit 7 set reads $FF | THREAD ("seems to unmap ROM") |
| only bit 3 of $2800 and $3800 picks the flash, so the $C6 the game writes there means ROM | HYPOTHESIS (THREAD: the $C6 is seen and not explained) |
| status bit 1 while sector 0 is protected; what a refused operation, a broken sequence or a disabled flash gives; power-on banks 2 and 3 | HYPOTHESIS |

The two sources differ twice: THREAD gives a sector as 4 KiB and has $1000 guard writes to $0C00.
Pan Docs, written later and in more detail, has 128 KiB and no such guard; it was followed.

**Stand-ins:** erasing and programming take no time and never time out. There is no Mobile Adapter,
so the game can download nothing.

## TAMA5

`cartridge/tama5.py` (2026-12-23), for one game, *Game de Hakken!! Tamagotchi - Osutchi to Mesutchi*.
The TAMA5 is the chip on the connector; behind it a small processor (TAMA6, its program not read
here) keeps 32 bytes of RAM, a Toshiba TC8521AM clock and a buzzer. Pan Docs has no page. The one
source is a [forum thread](https://gbdev.gg8.se/forums/viewtopic.php?id=469), for facts only
(THREAD: readings of real cartridges by endrift, skaman, CasualPokePlayer and Lesserkuma, 2017-2022,
which its authors call unfinished). This is the least certain board here.

| TAMA5 | Evidence |
| --- | --- |
| $A001 picks a register, $A000 is its nybble; $A must be picked first; ROM bank in $0-$1, data in $4-$5, command $6-$7, data out $C-$D | THREAD |
| commands $00-$1F write the RAM, $20-$3F read it | THREAD (one early line has it the other way round; the later posts and the addresses agree with this) |
| $40-$6F: stop, start, set and read minutes and hours, alarm on and off; $70-$7F come back; $80-$BF reach the clock's registers | THREAD |
| which bits of the clock's four pages exist; what follows a minute digit no clock shows; 12-hour mode; the leap counter | THREAD |
| seconds step as minutes do; the calendar; what 0:00 looks like in 12-hour mode; power-on state; registers and commands nobody describes | HYPOTHESIS |

**Stand-ins:** a command takes no time, so the chip always says ready; the processor's own copy of
hours and minutes, which a real one goes on giving after a direct write to the clock, is not there;
no buzzer; an alarm does nothing; no time passes while the console is off.

## The Camera

`cartridge/camera.py` (2026-12-23): the Game Boy Camera and Pocket Camera (type $FC), a MAC-GBD
controller, 128 KiB of RAM and a Mitsubishi M64282FP image sensor. **Nothing here has been checked on
a cartridge.** What it was written from:

- DOC, with a page: Mitsubishi's data sheet of the sensor, ver. 1.1E of 1998-05-21, 18 pages (SHA-256
  `11f906fc55ff8ecb55a75b5dbf007b3cd5d48a22ffef6cf240f69cf7a4c1e5e8`).
- DOC, Pan Docs: the prose of its camera page. The page also holds program code; it was cut out by a
  script before the page was read for this ([provenance.md](provenance.md)). Some tables and formulas
  went with it, among them the ones for a capture's time and for where the picture lies in the RAM.
- OBSERVED: what the game (*Game Boy Camera*, USA/Europe) writes to and reads from this cartridge.
  That shows what the game expects of the hardware, not what the hardware does.

| Camera | Evidence |
| --- | --- |
| $2000: ROM bank, 6 bits, 0 allowed; $4000: RAM bank, 4 bits, or with bit 4 the registers, again every $80 bytes | DOC (Pan Docs) |
| $0A to $0000 opens the RAM for writing; reading it, and the registers, need nothing | DOC (Pan Docs) |
| A000 reads back three bits, bit 0 as "working"; every other register reads 0 | DOC (Pan Docs) |
| bit 0 starts a capture; written 0 it stops it and opens the RAM; written 1 again it goes on with the old settings; during it the RAM reads 0 and takes no writes | DOC (Pan Docs) |
| A001-A005 are the sensor's registers 1, 2, 3, 7 and 0 | DOC (Pan Docs, p. 9) |
| the six edge formulas, the ratios, the gains, Vref, the offset, the inversion | DOC (p. 10-14) |
| edges, then gain, then level | DOC (Pan Docs) |
| each pixel is written as it is read; the last eight rows are left out | DOC (Pan Docs) |
| the dither matrix is 4 x 4 places of three bytes, by rows | DOC (Pan Docs); what the bytes do, and which pixel has which place: H11 |
| the picture lies at $A100 of bank 0 as 16 x 14 tiles; shade 0 is the bright one; the limits of a place rise | OBSERVED |

**HYPOTHESIS**, the simplest reading where the documents are silent or disagree:

| | What was chosen | What would settle it |
| --- | --- | --- |
| H1 | bits 1 and 2 of A000 are the 1-D filter's P0 and M0: 01 positive, 10 negative, 00 and 11 nothing but the dark level. OBSERVED: the game writes $03 | the four values on a cartridge |
| H2 | a capture takes 90 clocks of setting up, the exposure and 16,384 of reading, and the controller adds no pause | timing A000 |
| H3 | N does not change that time. Pan Docs says it does; by how much was in the part cut out, so this is **known to be incomplete** | the same, with N set |
| H4 | VH alone chooses the edge formula. N makes the sensor ignore P and M (DOC p. 10), so bits 1 and 2 of A000, but not I: its table inverts the vertical and 2-D modes with N set (DOC p. 14); the settings the data sheet does not list (N without VH1; VH1 without N and P 02, M 05) follow the same rule | those settings on a cartridge |
| H5 | without an edge mode the E register does nothing | the same |
| H6 | the first eight rows go to $A000-$A0FF of bank 0. Pan Docs has the controller leave them out, but the game reads $A002, $A004, $A006 and $A008 after each capture of its black level search, has not written them, and moves Vref and the offset by them | the RAM of a cartridge after a capture |
| H7 | the five rows the data sheet does not count (128 x 123 pixels, p. 3) are the first five and are black; the game's search needs rows 1-4 to be so. They are no neighbours: the first row that sees is a rim (H10). The data sheet counts two rows fewer, 121 of 123, where a formula needs the rows above and below (p. 10), so the first and the last row that see have not both; and black rows taken as neighbours would draw an edge along an even scene. Only row 5 is touched, which is not in the picture | the same, with an edge mode |
| H8 | a pixel is full where it fills the output's 2 V at 14 dB; the amplified signal stops 2 V from the dark level, the output at 0 V and 5 V | a series of exposures |
| H9 | Z finds nothing to correct: the dark level is always Vref and the offset | Z 00 against 10, lens covered |
| H10 | at the picture's rim a missing neighbour is as bright as the pixel | the outer columns with an edge mode |
| H11 | the controller reads the voltage as 8 bits, from 0 V up; a place's three bytes are limits, and a shade is the number of them the reading is below, equal not being below; the pixel in column *x* and row *y* has place (*x* mod 4, *y* mod 4), counted from the sensor's first pixel. OBSERVED in favour of limits: the game writes them rising, and searches with one value in all 48 | a matrix with one odd place, over even light |
| H12 | a stopped capture stands still, exposure and all, and loses the clock it was in; writing 1 during a capture changes only bits 1 and 2 as they read | stopping one during the exposure |
| H13 | any value but $0A locks the RAM; the bank registers' upper bits do nothing; writes to $6000-$7FFF do nothing; registers past A035 do nothing | writes on a cartridge |
| H14 | at double speed PHI changes with the switch and runs on through its halt; a step gathers half the light, by the speed at the capture's start | a Color cartridge program |

**FITTED:** one number, the voltage that reads as 256, is 3.15 V. After power-on the game looks for its
black level (OBSERVED): it takes pictures at exposure $0010 with one limit in all 48 places, and halves
its way through the offset until the dark rows cross that limit. It starts at Vref 2.5 V for a limit of
$D5, and at 1.5 V for $7F, $7E, $7D and $6A. If each start is the nearest Vref to the answer, the full scale is
over 3.02 V (or $6A would be nearer 1.0 V) and under 3.30 V (or $D5 would be nearer 3.0 V). Any value
from about 1.8 to 4.2 V lets the search end. That the game's start is near the answer is itself a HYPOTHESIS.

After each search from 2.5 V ($D5, three gains) the game takes one more picture, with the limit $80 in all 48
places, bits 6-7 of A005 (Z) at 0, and the offset beside the one it found ($24 after $A5). What it wants
from that picture is not known. The dark rows here read about $D5 in it, well over the limit; it took no part
in the fit.

**STAND-INS:** how much light a unit of `light` is (255 just fills the output at the lowest gain in $0800
steps, Pan Docs' value for a room with good light by day); the scene does not move during a capture; no
noise, no infrared, no charge gathered while reading; the RAM takes writes whatever PHI is.

### The arithmetic

All of it is in whole numbers, nanovolts, so that a transcription can match it exactly; each division
rounds down, towards minus infinity. For a pixel with light *L* (0-255) after *S* steps:

1. *p* = min(*L* x 4*S* x 191 nV, 2 V / 5.012). At double speed 2*S* takes the place of 4*S*: a step is 16
   clocks of PHI, and those are half as long. 191 nV is 2 V / (255 x $0800 x 4 x 5.012).
2. The edge *d* (p. 10) is 2*p* less the left and right neighbours, or less the upper and lower ones, or
   the sum of both, which is the data sheet's 4*p* less all four. With the ratio *a* (50 to 500 %, in
   quarters), extraction gives *d a* and enhancement *p* + *d a*.
3. Times the gain, 10^(dB/20), kept in thousandths: 14 dB is 5.012. (Pan Docs gives 5.01, 10.00, 19.95 and 39.81
   for the game's four.) Held within 2 V either way (p. 3: 2.0 Vp-p).
4. Times +1 or -1: P or M (H1), turned round by I. The data sheet's table has a negative picture with both
   M and I set (p. 15), which this makes positive again; its text (p. 8) names them as two separate ways.
5. Plus Vref (0.5 V a step) and the offset (32 mV a step, either way), held within 0 and 5 V.
6. Times 256 / 3.15 V, at most 255, and compared with the three limits at (*x* mod 4, *y* mod 4).

### The clocks

The sensor's clock is PHI / 2 (Pan Docs), so two M-cycles. From the data sheet's waveforms:

| Part | Clocks | From |
| --- | ---: | --- |
| reset | 1 | p. 16 |
| eight registers of 3 address and 8 data bits | 88 | p. 8, 9 and 16 |
| START | 1 | p. 17 |
| exposure | 8 a step | p. 12: 16 us, and p. 3: 500 kHz; Pan Docs: 16 PHI clocks |
| reading | 16,384 | p. 17: one clock for each of (0,0) to (127,127) |

So 32,948 + 16*S* M-cycles: 31 ms for the reading and the setting up, and up to a second for the light.

### The light

`light` on the cartridge is 16,384 numbers from 0 to 255 (any bytes or list), 128 to a row, the top left
first. The first eight rows and the last eight are not in the picture. A host may set it at any time; the next
capture uses it. Without one there is a test picture of this repository's own, always the same. No
frontend here sets it yet.

### Run on the games

*Game Boy Camera* (USA, Europe) on `dmg-b` from the skip-boot state, 1,900 frames on PyPy with the built-in
light and four presses of A after START (2026-12-23, OBSERVED): the title, the menu, SHOOT, the viewfinder
with the picture the right way up and light where the light is, a photograph taken and saved ("30 left"
becomes "29 left"). It made 200 captures: 94 for its black level, which end near the limits they look for, and 106 for the
viewfinder, whose exposure it moves by itself until it stands about $029F. Every write to A000 was $03.
*Pocket Camera* (Japan) and *Game Boy Camera Gold* (USA) do the same in 1,700 frames.

This shows that the choices above fit together and fit the game. It cannot show that a cartridge makes
them.

## Save data

Battery RAM (`+BATTERY` types; MBC2's internal RAM) and the MBC3 RTC are
persisted by the frontend, not the board: `save_ram()` returns the bytes,
the frontend writes `<rom>.sav`. For the RTC, use the de facto 48-byte
trailer layout that SameBoy, BGB and mGBA share (SameBoy
`Core/save_state.c`/`mbc.c`; UNVERIFIED which emulators agree byte for byte:
check before promising compatibility).

An MBC3 with a clock also takes the older 44-byte trailer, whose time of saving has four bytes
instead of eight (DOC: BGB's page <https://bgb.bircd.org/rtcsave.html>), and always writes 48. The
trailer is found by the file's size: 44 or 48 bytes over this cartridge's RAM, or over a multiple of
8 KiB, so a file made for another RAM size gives its clock and what RAM there is. Each register takes
only the bits it has. Bare RAM is accepted, and the clock starts from 0.

**A file that is not this cartridge's save** (another size, or something after the RAM that is not
understood) is loaded as far as it fits, `load_ram` returns False, and the frontend says so. It is
never written over: the first save renames it to `<rom>.sav.old` (`.old2` and on if that is taken).
If it is no longer there by then, the save is simply written.

An MBC7 saves its EEPROM, 256 or 512 bytes: the words in order, each low byte first. No document
gives an order, so another program's file may have the bytes of each word the other way round.

An MBC6 saves its RAM alone until something is in its flash; then the tag `MBC6`, 1, 0, 0, 0, a byte
for sector 0's protection, the 256 hidden bytes and the 1 MiB of flash follow. This repository's own
layout.

A camera saves its 128 KiB of RAM alone.

A TAMA5 saves its 32 bytes of RAM, then 65: the tag `TAMA5`, 1, 0, 0; a byte with the clock's two
switches; its 52 nybbles, a byte each; and the T-cycles into the running second (four bytes, low
first). This repository's own layout too.

A HuC1 saves its RAM alone. A HuC3 saves its RAM, then 140 bytes: the tag `HuC3`, 1, 0, 0, 0; the
processor's 256 nybbles, two to a byte, the low one first; and the T-cycles into the running minute
(four bytes, low first). That layout is this repository's own. Bare RAM, or another emulator's
trailer, loads as RAM with the clock at day 0. The frontend calls `tick_to` before it saves, so the
clock is saved as of that moment.
