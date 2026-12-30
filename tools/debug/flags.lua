-- With warp.lua: keeps story flags set from the warp on. --var "FLAGS='1653,1676'" (numbers as in docs/re/scenes.md).
-- The game's own setter (0x8002B0BC): bit n % 8 of the byte n / 8 behind the save's 0x4CC0, by the table at 0x800580AC.
-- `56A1-56AB=4` instead of a number keeps those bytes of the save at that value: the levels of the town's shops.
local ffi = require("ffi")
local ram = PCSX.getMemPtr()
local function word(at) return tonumber(ffi.cast("uint32_t*", ram + at % 0x200000)[0]) end
local told = false
L.on_frame(function(n)
  local save = word(0x80061C18) -- gp + 0x11E0
  if n < 4500 or save < 0x80000000 or save >= 0x80200000 then return end
  for item in FLAGS:gmatch("[^,]+") do
    local first, last, value = item:match("^(%x+)%-(%x+)=(%d+)$")
    if first then
      for at = tonumber(first, 16), tonumber(last, 16) do ram[(save + at) % 0x200000] = tonumber(value) end
    else
      local flag = tonumber(item)
      local at, bit_ = (save + 0x4CC0 + math.floor(flag / 8)) % 0x200000, ram[0x580AC + flag % 8]
      ram[at] = bit.bor(ram[at], bit_)
    end
  end
  if not told then
    told = true
    L.log("FLAGS " .. FLAGS .. " from frame " .. n)
  end
end)
