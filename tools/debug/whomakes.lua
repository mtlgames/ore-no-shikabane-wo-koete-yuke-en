-- Append after warp.lua under emu.py --debugger: who makes each window (x, y, w, h) and prints each string, and in which
-- window (the caller and width of the last one made), from WHO_FROM (a frame) on. Each distinct call is logged once with
-- its return address; code= is the instruction there, which tells the modules that share the address apart.
local ffi = require("ffi")
local seen, frame, last = {}, 0, "-"
L.on_frame(function(n) frame = n end)
local function once(line)
  if frame >= (WHO_FROM or 0) and not seen[line] then
    seen[line] = true
    L.log("WHO " .. frame .. " " .. line)
  end
end
L.on_exec(0x80021CA4, function()
  local r = PCSX.getRegisters().GPR.n
  local code = ffi.cast("uint32_t*", PCSX.getMemPtr() + r.ra % 0x200000)[0]
  last = string.format("%08x:%08x:%d", r.ra, code, r.a2)
  once(string.format("window x=%x y=%x w=%d h=%d ra=%08x code=%08x", r.a0, r.a1, r.a2, r.a3, r.ra, code))
end)
for _, print_at in ipairs({0x8001E418, 0x8001E44C}) do
  L.on_exec(print_at, function()
    local r = PCSX.getRegisters().GPR.n
    once(string.format("print %08x ra=%08x win=%s", r.a0, r.ra, last))
  end)
end
