-- Open MAIN's copy of the name entry (births, renames) from the home warp state: emu.py --debugger --state-in
-- work/states/home.sstate --script tools/debug/entry.lua [--var "WHO='given'"]. The first pad call is patched out of
-- the way: the routine's first two instructions jump to a stub that puts them back and calls the entry on the family
-- record. A state holds the modules of the build it was made on: regenerate it after a build that changes MAIN.
local ffi = require("ffi")
local mem = PCSX.getMemPtr()
local function word(a) return ffi.cast("uint32_t*", mem + bit.band(a, 0x1fffff)) end
local ENTRY, PAD = 0x800E9248, 0x800187AC
local STUB = 0x800EB2BC -- MAIN's custom-character screen, which no menu opens
local surname = (WHO or "surname") == "surname"
-- the prompt and the pool of random names, as the game's own callers pass them
local prompt = surname and 0x800CF838 or 0x800C6D98
local pool = surname and 0x8016ACF4 or 0x801624B0
local done = false
L.on_frame(function(n)
  if done or n < 30 then return end
  done = true
  local dest = word(0x80061C18)[0] + (surname and 4 or 0xC)
  local function hi(v) return bit.rshift(v, 16) end
  local function lo(v) return bit.band(v, 0xFFFF) end
  local function jump(op, a) return op + bit.rshift(bit.band(a, 0x0FFFFFFF), 2) end
  local first, second = word(PAD)[0], word(PAD + 4)[0]
  local FLAG = STUB + 0x100
  word(FLAG)[0] = 0
  -- the entry calls the pad routine itself: after the first time the stub runs the two instructions and goes on
  local code = {
    0x3C080000 + hi(FLAG), 0x35080000 + lo(FLAG), 0x8D090000, 0, -- t1 = flag
    0x15200000 + 17, 0,                                          -- bnez t1, again
    0x340A0001, 0xAD0A0000,                                       -- flag = 1
    0x27BDFFE0, 0xAFBF0018,
    0x3C040000 + hi(dest), 0x34840000 + lo(dest),
    0x3C050000 + hi(pool), 0x34A50000 + lo(pool),
    0x3C060000 + hi(prompt), 0x34C60000 + lo(prompt),
    jump(0x0C000000, ENTRY), 0,
    0x8FBF0018, 0, 0x03E00008, 0x27BD0020,
    first, second, jump(0x08000000, PAD + 8), 0,                  -- again:
  }
  for i, w in ipairs(code) do word(STUB + 4 * (i - 1))[0] = w end
  word(PAD)[0] = jump(0x08000000, STUB)
  word(PAD + 4)[0] = 0
  L.log(string.format("name entry: dest %08x, pad was %08x %08x", dest, first, second))
end)
