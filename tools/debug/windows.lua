-- Append after warp.lua under emu.py --debugger. Sample interpreter input
-- and its destination before the first ASCII glyph of each contiguous run.
local ffi = require("ffi")
local function ptr(a, kind)
  return ffi.cast(kind, PCSX.getMemPtr() + a % 0x200000)
end
local function u32(a) return ptr(a, "uint32_t*")[0] end
local seen, previous, frame = {}, 0, 0
L.on_frame(function(n) frame = n end)
if CAPTION_TEST then
  L.on_exec(0x800b8de8, function()
    local addr = PCSX.getRegisters().GPR.n.a0
    if u32(0x80061c90) == 0x140 and addr == 0x800b7b60 then
      -- DINTER+170, a two-line 65-byte payload and NUL.
      local line = "W" .. string.rep("1234567890", 3) .. "1234567M"
      local test = line .. "\n" .. "Second line  end in ink M"
      assert(#line == 39 and #test <= 65)
      ffi.copy(ptr(addr, "char*"), test .. "\0", #test + 1)
      L.log("CAPTION_TEST " .. frame)
    end
  end)
end
-- END has a second, text-only roll. The retail route uses image strips.
if TEXT_ROLL then
  L.on_exec(0x800b92a8, function()
    if u32(0x80061c90) == 0x161 and u32(0x800bba5c) == 0x2484babc then
      ptr(0x800bba5c, "uint32_t*")[0] = 0x2484c1ac -- schedule 800bc1ac
      PCSX.invalidateCache()
      L.log("TEXT_ROLL")
    end
  end)
end
L.on_exec(0x8001eb94, function()
  local at = u32(0x8008f6b8) - 1
  local win = u32(PCSX.getRegisters().GPR.n.gp + 0x11b0)
  local w = ptr(win, "int16_t*")
  if previous ~= at and at % 0x200000 < 0x1fffc0 then
    local s = ffi.string(ptr(at, "char*"), 64):match("^[ -~]+") or ""
    local entry = string.format("%08x %dx%d +%d,%d flags=%x %s", at, w[14], w[15],
                                w[18], w[19], w[22], s)
    if not seen[entry] then
      L.log("BOX " .. frame .. " " .. entry)
      seen[entry] = true
    end
  end
  previous = at + 1
end)
