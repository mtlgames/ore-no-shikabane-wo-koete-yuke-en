-- Append after warp.lua under emu.py --debugger: the highest address each module's data heap (malloc_dat, realloc)
-- ever hands out. The room between it and 0x801E0000 is what the English text bank may take (docs/re/english.md).
local ffi = require("ffi")
local function u32(a) return ffi.cast("uint32_t*", PCSX.getMemPtr() + a % 0x200000)[0] end
local peak = {}
local function sample()
  local r = PCSX.getRegisters().GPR.n
  local ptr, size = tonumber(r.s1), tonumber(r.s0)
  local module = math.floor(u32(0x80061c90) / 16)
  if ptr ~= 0 and ptr + size > (peak[module] or 0) then
    peak[module] = ptr + size
    L.log(string.format("HEAP module=%d start=%08x peak=%08x free=%d", module,
      u32(r.gp + 0x137c) % 0x100000000, peak[module] % 0x100000000, 0x801e0000 - (peak[module] % 0x100000000)))
  elseif ptr == 0 then
    L.log("HEAP FAIL " .. size)
  end
end
L.on_exec(0x8002ad88, sample)
L.on_exec(0x8002ade8, sample)
