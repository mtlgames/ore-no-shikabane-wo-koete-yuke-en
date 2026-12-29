-- Append after warp.lua under emu.py --debugger: who makes each window (x, y, w, h) and prints each string, from
-- WHO_FROM (a frame) on. Each distinct call is logged once with its return address.
local seen, frame = {}, 0
L.on_frame(function(n) frame = n end)
local function once(line)
  if frame >= (WHO_FROM or 0) and not seen[line] then
    seen[line] = true
    L.log("WHO " .. frame .. " " .. line)
  end
end
L.on_exec(0x80021CA4, function()
  local r = PCSX.getRegisters().GPR.n
  once(string.format("window x=%x y=%x w=%d h=%d ra=%08x", r.a0, r.a1, r.a2, r.a3, r.ra))
end)
L.on_exec(0x8001E418, function()
  local r = PCSX.getRegisters().GPR.n
  once(string.format("print %08x ra=%08x", r.a0, r.ra))
end)
