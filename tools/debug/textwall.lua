-- Append after warp.lua (with MODE set): prints every string of a list from its own address in the module the game
-- loaded, in windows of the string's own size. Driven by tools/textwall.py, which writes the list and reads the shots.
--   CODE  the assembled tools/debug/textwall.asm;  WAIT  the address of its `wait`
--   LIST  lines: "O path" copy a built overlay over the module region; "S" a new screen;
--         "I id x y w h address shot spec": shot is 0 for no picture, else how many pages the string has, spec what codes 13 and 14 insert in turn
--         (d a number, s a name). Every inserted name is "Yoshimitsu", every number 12
-- Log: "PRINTED <n>" for the nth item when its last code has run (never "TEXT", which textcover.py would take for an
-- address), "SHOT name n page" for a picture of one page.
local ffi = require("ffi")
local function word(a) return ffi.cast("uint32_t*", PCSX.getMemPtr() + a % 0x200000) end
local function put(a, s) ffi.copy(PCSX.getMemPtr() + a % 0x200000, s, #s) end
local function read(path)
  local f = assert(io.open(path, "rb"), "textwall.lua: cannot open " .. path)
  local s = f:read("*a")
  f:close()
  return s
end

local BASE, BOX, START = 0x800B79F0, 0x801BB000, 0x801BA000
local SETUP, WAIT_FN, SPEED_CODE, MODE_AT = 0x80023CD0, 0x8001E658, 0x8001E9DC, 0x80061C90
local NAME, ARGS = BOX + 0xA00, BOX + 0xB00
local NUMBERS = 0x8008F728 -- what codes 11 and 13 insert, 16 words; then the strings of codes 12 and 14
local SETTLE = 8 -- frames until a printed window is in the picture

local screens, overlay, count = {}, nil, 0
for line in read(LIST):gmatch("[^\r\n]+") do
  local kind = line:sub(1, 1)
  if kind == "O" then
    overlay = line:sub(3)
  elseif kind == "S" then
    screens[#screens + 1] = {}
  else
    local id, x, y, w, h, at, shot, spec = line:match("^I (%S+) (%d+) (%d+) (%d+) (%d+) (%x+) (%d) (%S+)")
    count = count + 1
    local items = screens[#screens]
    items[#items + 1] = { n = count, id = id, box = { tonumber(x), tonumber(y), tonumber(w), tonumber(h) },
                          at = tonumber(at, 16), shot = tonumber(shot), spec = spec }
  end
end

local ready, current, since, page, pause, logged = false, 0, 0, 0, 0, 0
local function jump(a) return 0x08000000 + (a % 0x10000000) / 4 end

local function queue(items)
  local slot = ARGS
  for i, it in ipairs(items) do
    local at = BOX + 0x10 + 24 * (i - 1)
    for k = 1, 4 do word(at + 4 * (k - 1))[0] = it.box[k] end
    word(at + 16)[0] = it.at
    word(at + 20)[0] = slot
    slot = slot + 4 -- the interpreter steps past the template first
    for c in (it.spec .. "ss"):gmatch("[sd]") do
      word(slot)[0] = c == "s" and NAME or 12
      slot = slot + 4
    end
  end
  for k = 0, 15 do
    word(NUMBERS + 4 * k)[0] = 12
    word(NUMBERS + 0x40 + 4 * k)[0] = NAME
  end
  word(BOX + 4)[0] = #items
  word(BOX + 8)[0] = 0
  word(BOX)[0] = 1
end

L.on_frame(function(n)
  if not ready then
    if word(MODE_AT)[0] ~= MODE then return end
    -- the dispatcher is loading the module: its setup call will end in the loop, and waits come to Lua
    put(START, read(CODE))
    word(BOX)[0] = 4 -- until the loop runs
    word(BOX + 8)[0] = 0
    put(NAME, "Yoshimitsu\0")
    for a = SETUP, SETUP + 0x200, 4 do
      if word(a)[0] == 0x03E00008 then
        word(a)[0] = jump(START)
        break
      end
    end
    word(WAIT_FN)[0] = jump(WAIT)
    word(WAIT_FN + 4)[0] = 0
    word(SPEED_CODE)[0] = 0 -- code 0C is always skipped: text appears at once, not letter by letter
    PCSX.invalidateCache()
    ready, since = true, n
    return
  end
  local state = word(BOX)[0]
  local done = word(BOX + 8)[0]
  local items = screens[current]
  while items and logged < done do
    logged = logged + 1
    L.log("PRINTED " .. items[logged].n)
  end
  if state == 1 or state == 4 then
    if n - since > (current == 0 and 4000 or 400) then
      L.log("STUCK " .. (items and items[done + 1] and items[done + 1].id or "?"))
      L.stop()
    end
    return
  end
  if state == 0 then
    if overlay and current == 0 then put(BASE, read(overlay)) PCSX.invalidateCache() end
    current, logged, page, pause, since = current + 1, 0, 0, 0, n
    if not screens[current] then
      L.log("END " .. count)
      L.stop()
      return
    end
    queue(screens[current])
    return
  end
  -- PAGE or DONE: let the picture settle, take it, go on
  pause = pause + 1
  local want = false
  if state == 3 then
    local it = items[done + 1]
    if pause == 1 then it.waits = (it.waits or 0) + 1 end
    want = it.waits < it.shot
  else
    for _, it in ipairs(items) do want = want or it.shot > 0 end
  end
  if want and pause <= SETTLE then return end
  if want and pause == SETTLE + 1 then
    page = page + 1
    local name = string.format("s%04d_%02d", current, page)
    L.shot(name)
    L.log(string.format("SHOT %s %d %s", name, state == 3 and items[done + 1].n or 0, state == 3 and "page" or "end"))
    return
  end
  if want and pause <= SETTLE + 2 then return end -- the shot is taken at the end of the frame
  if state == 2 then
    for i = 1, #items do
      if word(BOX + 0x800 + 4 * (i - 1))[0] == 0 then L.log("NOWINDOW " .. items[i].id) end
    end
  end
  pause, since = 0, n
  word(BOX)[0] = state == 3 and 1 or 4
end)
