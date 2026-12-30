# Disc, files, modules

Addresses are for the dump in `rom.sha1`.

## Unpacking (verified: ran it)

```
tools/mkpsxiso/mkpsxiso-2.30-win64/dumpsxiso.exe -x work/disc -s work/disc.xml "rom/Ore no Shikabane wo Koete Yuke (Japan).cue"
python -X utf8 tools/oredat.py unpack work/dat
```

## Identity build (verified)

`python -X utf8 tools/build.py --identity` checks the source dump, unpacks a fresh tree under `work/`, rebuilds
ORE1/2/3 from their members and original tables, and uses mkpsxiso 2.30 with the extracted XML. The temporary
tree is independent of `work/disc` and `work/dat`. The check compares the three archives and every byte of the
single MODE2/2352 track, including ORE0 and all streams. The result in `build/identity/` is 271,980 sectors
(639,696,960 bytes), SHA-1 `03a0990ca91d0734c9ed2511590d4a9f612ef9d8`. The default build uses `build/`.

ORE1 has 220 entries with 201 distinct names. `BTLMOD.BIN` and `BGM26.DAT` occur nine times each and
`CMDMOD.BIN` four times. All copies of each are identical. Unpacking checks this before sharing a file,
and repacking writes that file at every recorded offset. ORE2 has 45 entries and ORE3 has 19.
Keep all 16 bytes of each filename field, including nonzero data after the first NUL. Gaps and trailing
sector padding are zero. `oredat.repack` requires each member to retain its original size.

## Files

| File | What | State |
|---|---|---|
| `SCPS_100.74` | main EXE, load `0x80010000`, size `0x129800`, entry `0x80017B6C` | verified (header) |
| `ORECD/ORE1.DAT`, `ORE2.DAT`, `ORE3.DAT` | archives: `u32 count`, `count x (char name[16], u32 offset, u32 size)`, sector-aligned members (`tools/oredat.py`) | verified: every member unpacks |
| `ORECD/ORE0.DAT` | password-protected ZIP holding `MAIN.MAP` and other developer files; not used | verified (ZIP header, encrypted flag) |
| `ORECD/FACE.STD` | face portraits (TIM) | verified (rendered) |
| `ORECD/MAIN.SYM`, `MAIN.MAP`, `MAIN.CPE` | developer symbols and link map, from a slightly different build | verified, see below |
| `ORECD/*.STR`, `*.XA`, `ORE.XA`, `HANA.XA` | movies and voice/music streams | guess (extension, size) |

## Modules

The `.BIN` archive members are code+data modules.

- Load address `0x800B79F0` for `TITLE.BIN`: **verified** (RAM dump at the title screen).
- Same base for `MAIN`, `FIELD`, `BTL`, `OPEN`, `GOZEN`, `END`, `MAIN2`, `DMAP*`: **guess, strong** (the base that makes
  the most 32-bit words point at string starts, 50-285 hits each).
- `DUEL.BIN`'s best base is `0x800B5908`, `INFO`/`YOSHI`/`TOWN`/`KOSIN`/`DINTER`/`CMDMOD*` have too few hits: check in RAM
  before moving their strings.
- `DUEL.BIN` is in the EXE's list of modules, but it is linked for another base than the one all modules load at, so it
  should crash if started. **guess**: a leftover of the developers; no walk shows its screens, its text is translated all
  the same.
- `DMAP1-9.BIN` each begin with what looks like `BTLMOD.BIN` (same first words): **guess** that it is a shared second
  overlay linked at another address.
- The EXE's own image continues past `0x800B79F0` (it starts with a developer `DEBUG MENU`); modules load over it.
- `0x80061B23..0x800B79F0` in the EXE file is zero: it is BSS, **not** free space.
- Modules can end as high as `0x801A8D54` (`DMAP8`); RAM ends at `0x80200000`. How much each may grow depends on the
  heap: measure before relying on it (phase 5).

## Symbols

`MAIN.SYM` addresses do not match the retail EXE: the shift differs by region. `tools/sym.py --retail [REGEX]` matches
functions by their size sequence and prints retail addresses (693 EXE functions; `moji816_put` `0x8001B2F4` and
`lzxdecode` `0x80019914` checked against the disassembly). Module symbols are not aligned yet.
The map lists the link groups: `te btl dm d0-d9 tt to in cm de dc`.
