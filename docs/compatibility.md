<!-- SPDX-License-Identifier: MIT -->
# Compatibility: the Game Boy and Game Boy Color library, boot to 60 seconds

**Board:** gameboy-rust-fast `6e77644`, whose proofs reach back to this repository at `3d1d93e`; no
later commit here changes what a Game Boy or a Game Boy Color does. **Date:** run 2026-12-22 (US
Pacific), judged 2026-12-23. **Runs:** 3,578, one for each licensed No-Intro dump on each machine row
it is for: 2,150 on the Game Boy (`dmg-b`) and 1,428 on the Game Boy Color (`cgb`). A cartridge made
for both is run on both. **Each run:** the real boot ROM, 3,600 frames of 70,224 cycles from power-on,
nothing pressed, no save, every RAM byte 0; pictures at frames 600, 960, 1,500, 2,400 and 3,600.

Not in the set: Unl, Proto, Beta, Demo, Sample, Aftermarket, Pirate and Program dumps.

## What this shows, and what it does not

- It shows what a cartridge **boots to with nothing pressed**. No game was played. One counted as
  "came up" may still fail in play, or sound wrong: sound was not judged.
- Pictures at 600, 960 and 1,500 were compared with SameBoy (`c458e7c`, run as a closed box). It is a
  detector, not a judge: a difference does not say which of the two is right, and "same" is not
  "as the console does it". The pictures at 2,400 and 3,600 were compared with nothing.
- The Rust tier ran the sweep. Eight games were run on this board too and gave the same five pictures.

## Summary

| At 60 s | Game Boy | Game Boy Color | All |
| --- | ---: | ---: | ---: |
| moving (the picture changed after frame 2,400) | 1,479 | 1,019 | 2,498 |
| still title, menu, language choice or notice | 634 | 396 | 1,030 |
| **came up** | **2,113** | **1,415** | **3,528** |
| not run: the cartridge's chip is not built | 19 | 12 | 31 |
| the game's own "Game Boy Color only" page | 12 | 0 | 12 |
| another program than the cartridge's menu | 4 | 0 | 4 |
| the boot ROM refuses the cartridge | 1 | 1 | 2 |
| garbled (a Color game on a Game Boy) | 1 | 0 | 1 |
| **not up** | **37** | **13** | **50** |
| **runs** | **2,150** | **1,428** | **3,578** |

No run ended in an error, a locked CPU or a blank screen from start to end. The 15 runs in the
"Color only", "refuses" and "garbled" lines show in SameBoy too, so 35 runs (28 dumps) are left that
the board fails: 31 with a chip it lacks and four it starts wrongly.

Against SameBoy, frames 600, 960 and 1,500, 3,547 runs:

| Result | Game Boy | Game Boy Color | All |
| --- | ---: | ---: | ---: |
| same: equal at all three | 1,583 | 971 | 2,554 |
| near: equal to a SameBoy picture within 30 frames | 486 | 403 | 889 |
| differs at first; same or near once both start with equal RAM | 38 | 17 | 55 |
| differs still | 24 | 25 | 49 |

SameBoy fills its RAM at random at power-on; this board starts from zeros. Every run that differed was
therefore repeated: SameBoy four more times, SameBoy with its RAM zeroed, and the board with its RAM
filled with $FF and with random bytes. For all 55 the board's own picture moves with the fill too.

"Near" is mostly the frame count, not the board. SameBoy ends a frame at each vertical blank, the board
every 70,224 cycles, so an LCD-off spell parts the two. With SameBoy's cycles counted, 737 of the 889 have
an equal picture within one frame's time at all three checkpoints. The 40 with a gap over 2.5 frames
at a checkpoint that was not white were run again with equal RAM: 34 came within one frame. Six stay open: Dragon Quest
Monsters - Terry no Wonderland on the Game Boy (3 dumps, 18 frames at 600), NBA in the Zone 2000 (2)
and Nakayoshi Cooking Series 1. In seven runs a second random start of SameBoy showed no equal picture.

## Since the last sweep

The last sweep was November 2026 (Game Boy at `401ac36`, Color at `9d1e640`), three pictures and one dump
a title. 2,810 of its answers have a new one beside them; 2,684 did not change.

**No regression was found**, and one small change is not settled (below). Every other game that looks worse than in November does so because the comparison changed (a white
checkpoint is judged on the next picture) or because SameBoy's RAM did, not because the board's pictures did.

| Change | Runs | Why |
| --- | ---: | --- |
| differs, now same | 31 | 7 Color games, all in the list of 2026-11-12 (double-speed STAT and others, validation.md); 24 Game Boy games, not traced one by one |
| differs, now near | 13 | 6 Color, 7 Game Boy; not traced one by one |
| same or near, now differs | 14 | the old sweep's board was run again: its three pictures are **identical** to the new ones in all 14. In 7 the checkpoint is white and is now judged on the next picture that is not (Tarzan, Love Hina Party, Other Life, Macross 7, Monopoly, Puchi Carat, Sanrio Carnival); in the other 7 SameBoy's random RAM decides (Tanimura Hitoshi, Chibi Maruko-chan, Puzzle Bobble 4, Doraemon no Study Boy 1 and 2, God Medicine, Ray-Thunder: "ram" or "phase" below) |
| same, now near | 60 | in 54 a checkpoint is white and is now judged on the next picture that is not; in 5 the pictures are equal within a frame's time or the old board gives the same three; Who Wants to Be a Millionaire - 2nd Edition (USA) was not settled (1.6 frames at 960). The old board was run again on 27 of the 60: identical in all 27 |
| near, now same | 7 | |
| error, now same | 1 | 3-pun Yosou: SameBoy's library had failed to load |

Pokemon Puzzle Challenge (USA, Australia), Pit-Fighter and Totsugeki! Papparatai (Game Boy) differed then, came out
equal or near in a later rerun, and differ again now: with equal RAM all three are the same as SameBoy.

## Causes, by number of runs

First the groups that do not come up, then the pictures that differ from SameBoy's. The rerun column is this
board at `fea49a4`.

| Group | Runs | Dumps | Signature (MEASURED) | Examples | Rerun | Next experiment |
| --- | ---: | ---: | --- | --- | --- | --- |
| mapper-HuC3 | 12 | 7 | type $FE, no such chip here | Robopon Sun, Robot Poncots Star, Moon and Sun, Pocket Family GB | not rerun | build it from Pan Docs `HuC3.md`; its clock and infrared can answer "nothing there" at first |
| mapper-HuC1 | 11 | 9 | type $FF, no such chip here | Pokemon Card GB, Nectaris GB, Pocket Bomberman, Daikaijuu Monogatari | 1 of 1 the same | build it from Pan Docs `HuC1.md`: ROM and RAM banks, and an infrared port that sees no light |
| mmm01-type-11 | 4 | 4 | the last 32 KiB hold the menu's header with type $11; `load_cartridge` asks for $0B-$0D there, so the cart runs as an MBC1 and starts a game in place of the menu | Mani 4 in 1 (R-Type II ...), and the Bubble Bobble, Genki Bakuhatsu and Takahashi Meijin ones | 1 of 1 the same | take $11 there as an MMM01. Tried outside the repository: with the board's own `MMM01` class **4 of 4** show the menu, equal to SameBoy's picture at frame 600 |
| mapper-MBC7 | 3 | 3 | type $22 | Kirby Tilt 'n' Tumble, Korokoro Kirby, Command Master | not rerun | `MBC7.md`; needs a tilt input |
| mapper-camera | 3 | 3 | type $FC | Game Boy Camera, Pocket Camera | not rerun | `Gameboy_Camera.md`; needs a picture source |
| mapper-TAMA5 | 1 | 1 | type $FD | Game de Hakken!! Tamagotchi | not rerun | |
| mapper-MBC6 | 1 | 1 | type $20 | Net de Get | not rerun | `MBC6.md` |
| bad-header | 2 | 2 | the header checksum is wrong (and in the test cartridge the logo too); the boot ROM never ends | Shantae (GBA Enhanced) (Switch), CGB Test Cartridge [b] | not rerun | none: SameBoy stops there too |
| phase | 21 | 21 | the same scene, with a random or animated part (rain, sparkles, snow, a pet's walk) at another point | Link's Awakening DX on the Game Boy (10 dumps), Nakayoshi Pet 3-5, Doraemon no Study Boy | not rerun | none planned: a picture cannot settle it |
| line | 12 | 12 | the first difference is one to eight whole or part lines: a change made while the picture is drawn lands on another line or dot | Dragon Warrior / Quest Monsters 2 (5), Hamster Paradise 2 (2), Tyrannosaurus Tex, Beyblade, Lodoss, Love Hina Party, Kaeru no Tame ni | 1 of 1 the same | Tyrannosaurus Tex: 7 dots of line 0 (152-158), the same in every picture from frame 372 on. Log the write on both sides and the dot it lands on |
| clock | 9 | 9 | equal pictures at other frame numbers, after a spell with the LCD off or at a white checkpoint | Samurai Shodown (3), Monopoly (2), Tarzan, Macross 7, Puchi Carat, Sanrio Carnival | not rerun | none planned: see below |
| steady | 3 | 3 | a part of the picture stands different, or a demo does, and no fill changes it | Baby Felix Halloween (letter colours), Pro Darts (32 dots in two tiles), LEGO Alpha Team | not rerun | Pro Darts: which writes to those two tiles does mode 3 refuse? |

**clock.** SameBoy's frame count falls behind its own clock when a game switches the LCD off, and the
board's checkpoints are fixed in time. In Samurai Shodown the two are 96.9 frames apart by frame 960
(MEASURED, SameBoy's cycles counted). On the time axis its pictures are equal within 3.3 frames.
Of the nine, looked at every ninth frame from 300 to 1,650, Tarzan keeps 4 pictures of 151 without an equal one,
Sanrio Carnival 2 and Monopoly (USA) 1.

Notes that are HYPOTHESIS, all of them:

- *line* is one cause (when a write in the middle of a line takes effect, or when the interrupt that leads
  to it comes). The seven titles were not traced, and nothing here says that SameBoy is the right one.
- *phase* comes from random numbers seeded by time, a few cycles apart (seven of the 21 also move with the
  RAM fill). The earlier note in
  [validation.md](validation.md) that Dragon Warrior / Quest Monsters 2 is RAM-seeded randomness does not hold:
  it differs with equal RAM, and first in two whole lines of a fade.
- Pro Darts: a write to video RAM that one side refuses.

Mani 4 in 1 (Tetris, Alleyway, Yakuman, Tennis) shows its menu and counts as up, but it is run as an MBC3
from its header's $10. Pan Docs gives it a chip of its own, the M161, so choosing a game may fail. Not tried.

### To see one again

With `NO_INTRO_DIR` set and SameBoy built (validation.md), put dump names in a file, one a line, and run

    python scripts/compat_sweep.py --only FILE                 # the Game Boy row
    python scripts/compat_sweep.py --model cgb --only FILE     # the Color row

It prints `unsupported` for a missing chip and saves board | SameBoy | difference for the rest. The
dumps that differed are in `tests/compat_differs.txt` and `tests/compat_differs_cgb.txt`, each with its cause.
A "ram" game may come out as same: SameBoy's RAM is new each time.

## How the runs were sorted, and how well

| The rule said | Runs checked by eye | Agreed | Otherwise |
| --- | ---: | ---: | --- |
| still since before frame 2,400 (1,046) | all, as 895 distinct last pictures | 1,030 | 12 "Color only" pages, 2 refused by the boot ROM, 1 garbled, 1 Mani cart in a game |
| moving, random sample of 2,501 | 240 (frames 960, 1,500 and 3,600) | 240 | |
| differs from SameBoy after the repeats | 49 of 49, side by side | | 4 Mani carts, 3 of them moving |

- The rule alone would have passed all 19 runs that ran and did not come up (the two that the boot ROM refuses
  can also be told by the CPU's address). The Mani carts show why eyes are not enough: a wrong game looks like a game, and only
  the comparison found them.
- 0 failures in 240 random moving runs puts the unseen rate below about 1.2 % (95 %). The comparison covers
  the rest at its three frames only.
- One viewer (Claude) judged the pictures.

## The full table

[compatibility.tsv](compatibility.tsv) has one row a run: `dump`; `set` (GB or GBC, the No-Intro set); `row` (the
machine); `board` (the chip the header names); `class` and `cause` as above; `by` (`eye` or `rule`);
`sameboy`; `pixels` (the least number of differing pixels at the worst checkpoint, in the first
comparison); `last_change` (the last frame whose picture was new); `lit_600_3600` (pixels not of the
commonest colour at each of the five checkpoints, of 23,040).

## The runs that did not come up

### HuC3 (12 runs, 7 dumps)

- Pocket Family GB (Japan) (SGB Enhanced): Game Boy
- Pocket Family GB 2 (Japan): Color
- Robopon - Sun Version (USA) (SGB Enhanced) (GB Compatible): Color and Game Boy
- Robot Poncots - Comic Bom Bom Special Version (Japan) (SGB Enhanced) (GB Compatible): Color and Game Boy
- Robot Poncots - Moon Version (Japan) (SGB Enhanced) (GB Compatible): Color and Game Boy
- Robot Poncots - Star Version (Japan) (SGB Enhanced) (GB Compatible): Color and Game Boy
- Robot Poncots - Sun Version (Japan) (SGB Enhanced) (GB Compatible): Color and Game Boy

### HuC1 (11 runs, 9 dumps)

- Chousoku Spinner (Japan) (SGB Enhanced): Game Boy
- Daikaijuu Monogatari - The Miracle of the Zone (Japan) (SGB Enhanced): Game Boy
- Daikaijuu Monogatari - The Miracle of the Zone II (Japan) (SGB Enhanced) (GB Compatible): Color and Game Boy
- GBKiss Mini Games (Japan): Game Boy
- Nectaris GB (Japan) (SGB Enhanced): Game Boy
- Pocket Bomberman (Japan) (SGB Enhanced): Game Boy
- Pokemon Card GB (Japan) (SGB Enhanced) (GB Compatible): Color and Game Boy
- Robot Ponkots - Sun Version - Comic Bom Bom Special Version (Japan) (SGB Enhanced): Game Boy
- Super B-Daman - Fighting Phoenix (Japan) (SGB Enhanced): Game Boy

### Mani 4 in 1: another program than the menu (4 runs, 4 dumps)

- Mani 4 in 1 - Bubble Bobble + Elevator Action + Chase H.Q. + Sagaia (China) (En): Game Boy
- Mani 4 in 1 - Genki Bakuhatsu Gambaruger + Zettai Muteki Raijin-Oh + Zoids Densetsu + Miracle Adventure of Esparks - Ushinawareta Seiseki Perivron (China) (Ja): Game Boy
- Mani 4 in 1 - R-Type II + Saigo no Nindou + Ganso!! Yancha Maru + Shisenshou - Match-Mania (China) (Ja): Game Boy
- Mani 4 in 1 - Takahashi Meijin no Bouken-jima II + GB Genjin + Bomber Boy + Milon no Meikyuu Kumikyoku (China) (Ja): Game Boy

### MBC7 (3 runs, 3 dumps)

- Command Master (Japan): Color
- Kirby - Tilt 'n' Tumble (USA): Color
- Korokoro Kirby (Japan): Color

### Camera (3 runs, 3 dumps)

- Game Boy Camera (USA, Europe) (SGB Enhanced): Game Boy
- Game Boy Camera Gold (USA) (SGB Enhanced): Game Boy
- Pocket Camera (Japan) (Rev 1) (SGB Enhanced): Game Boy

### TAMA5 (1 run, 1 dump)

- Game de Hakken!! Tamagotchi - Osutchi to Mesutchi (Japan) (SGB Enhanced): Game Boy

### MBC6 (1 run, 1 dump)

- Net de Get - Minigame @ 100 (Japan): Color

### Refused by the boot ROM (2 runs, 2 dumps)

- CGB Test Cartridge (Japan) (En) [b]: Game Boy
- Shantae (World) (GBA Enhanced) (Switch): Color

### The game's own "Game Boy Color only" page (Game Boy row) (12 runs, 12 dumps)

- Klax (USA, Europe): Game Boy
- Logical (Europe): Game Boy
- Logical (USA): Game Boy
- Mask of Zorro, The (USA): Game Boy
- NHL Blades of Steel (USA): Game Boy
- Smurfs Nightmare, The (Europe) (En,Fr,De,Es): Game Boy
- Smurfs Nightmare, The (USA): Game Boy
- Spy vs Spy (USA): Game Boy
- Top Gear Pocket (Japan) (En) (Rumble Version): Game Boy
- Top Gear Pocket (USA) (Rumble Version): Game Boy
- Top Gear Rally (Europe) (Rumble Version): Game Boy
- V-Rally - Championship Edition (Europe) (En,Fr,De,Es): Game Boy

### Garbled (Game Boy row) (1 run, 1 dump)

- Tyrannosaurus Tex (World) (Piko Interactive): Game Boy
