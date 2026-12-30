-- With warp.lua: keeps story flags set from the warp on. --var "FLAGS='1653,1676'" (numbers as in docs/re/scenes.md).
-- The game's own setter (0x8002B0BC): bit n % 8 of the byte n / 8 behind the save's 0x4CC0, by the table at 0x800580AC.
-- `56A1-56AB=4` instead of a number keeps those bytes of the save at that value: the levels of the town's shops.
-- `oni`: every oni in the lists of beaten ones, by the game's own debug bit. `treasures`: everything obtained in every
-- place, 14 of each kind. The nine places' records are 0x21C bytes each from the save's 0xA048: 100 pairs of oni and
-- count, counts of treasures from 0x190, a bit per treasure from 0x1AC, money from 0x210.
-- `month_end` (dungeons): at frame 6500 the month's clock (0x80061BAA, over at 0x3840) runs out: "Month N is over".
local ffi = require("ffi")
local ram = PCSX.getMemPtr()
local function word(at) return tonumber(ffi.cast("uint32_t*", ram + at % 0x200000)[0]) end
local function half(at, value) ffi.cast("uint16_t*", ram + at % 0x200000)[0] = value end
local records = {
  oni = function()
    local debug = ffi.cast("uint32_t*", ram + 0x61C94)
    debug[0] = bit.bor(debug[0], 0x1000) -- read by FIELD's 0x800C0754(oni): the count of an oni never beaten is 1
  end,
  treasures = function(at)
    for i = 0x190, 0x1AA, 2 do half(at + i, 14) end
    for i = 0x1AC, 0x207 do ram[(at + i) % 0x200000] = 255 end
    for i = 0x210, 0x218, 4 do ffi.cast("uint32_t*", ram + (at + i) % 0x200000)[0] = 6513507 end
  end,
}
local told = false
L.on_frame(function(n)
  local save = word(0x80061C18) -- gp + 0x11E0
  if n < 4500 or save < 0x80000000 or save >= 0x80200000 then return end
  for item in FLAGS:gmatch("[^,]+") do
    local first, last, value = item:match("^(%x+)%-(%x+)=(%d+)$")
    if item == "month_end" then
      if n == 6500 then half(0x80061BAA, 0x3830) end
    elseif records[item] then
      for place = 0, 8 do records[item](save + 0xA048 + 0x21C * place, place) end
    elseif first then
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
