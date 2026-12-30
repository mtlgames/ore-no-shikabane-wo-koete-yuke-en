-- Debug tool: from a cold boot, start a game through the title menu and switch the module dispatcher to any scene,
-- then press that scene's buttons. No route or save is needed. How it works: docs/re/debug.md.
--   python -X utf8 tools/skill.py emu.py DISC --out work/qa/warp --script tools/debug/warp.lua
--          --var "SCENE='dungeon1'" --frames 6300 --sheet
--   --var MODE=0x50          a raw dispatcher value instead of a scene (no buttons)
--   --var "PRESS='...'"      route steps to press after the scene's own ("6 circle;200 -")
--   --var "VIEW='ORE2/MAIN.BIN:0x11f80,SCPS_100.74:0x45ea7'"  with SCENE='viewer': show those strings in the
--                            home dialogue box, one page per circle press (FILE:OFFSET under work/dat or work/disc)
--   --var "POKE='80062144:1D8A93,...'"  bytes written to RAM as the scene is entered (ADDRESS:HEX, a NUL added):
--                            long names for width checks (tools/debug/longnames.py)
--   --var "EVENT=0xA7DC"     with a dungeon scene: plays this event once the floor has faded in (the file
--                            offset of its function in DEVMOD.BIN; which dungeon starts which: tools/debug/events.tsv)
--   --var MAP=19             with a dungeon scene: goes to this map of the dungeon instead (from 0; ENTRY=0x14 is the
--                            entrance the developers' own map menu uses). MAP and EVENT exclude each other
--   --var "CARD='21,22,8013FC18,801477B0'"  after MAP: 500 frames later goes on to map 21, entrance 22, with the painted
--                            area card between them (its picture and its clean-up; all twelve: tools/debug/maps.py)
--   scene_states.py also passes SCENE_FLAG/SCENE_VAL: the dispatcher byte the scene must end in.
local ffi = require("ffi")

local function rep(spec, n) return string.rep(spec .. ";", n) end

-- the battle debug screen (BTL.BIN entry 0): cross opens its encounter list, two columns
local function battle(row, col)
  return "300 -;6 cross;60 -;" .. rep("6 down;45 -", row) .. rep("6 right;45 -", col) .. "6 circle;200 -;"
end

-- the home command menu (four rows, three columns); the first pick of a command plays its explanation, so circle
-- is pressed n times to get through it
local function home(row, col, n)
  return "800 -;6 cross;90 -;" .. rep("6 down;45 -", row) .. rep("6 right;45 -", col) .. rep("6 circle;200 -", n)
end

-- name -> { dispatcher value (module index << 4 | entry; nil = stay in the title module), buttons }
local SCENES = {
  -- title module
  title_menu = { nil, "300 -;" },
  new_game = { nil, "300 -;6 circle;180 -;6 circle;300 -;" },
  load_menu = { nil, "300 -;6 circle;180 -;6 right;45 -;6 circle;500 -;" }, -- continue a saved game
  -- house and town
  home_first = { 0x30 },
  home = { 0x151 },
  town = { 0x50 },
  -- the home menu
  menu_family = { 0x151, home(0, 0, 15) }, -- a member's status
  menu_sortie = { 0x151, home(0, 1, 17) }, -- the sortie party to confirm
  menu_union = { 0x151, home(0, 2, 10) },
  menu_items = { 0x151, home(1, 0, 12) }, -- the carried items
  menu_restore = { 0x151, home(1, 1, 13) }, -- the restoration fund
  menu_facility = { 0x151, home(1, 2, 8) }, -- the clinic's medicines
  menu_shop = { 0x151, home(2, 0, 17) },
  menu_chronicle = { 0x151, home(2, 1, 12) },
  menu_help = { 0x151, home(2, 2, 10) },
  menu_rest = { 0x151, home(3, 0, 19) }, -- a month passes: the reports
  menu_config = { 0x151, home(3, 1, 9) },
  menu_save = { 0x151, home(3, 2, 18) }, -- writes a save: _run/menu_save/memcard1.mcd
  -- family screens (KOSIN), photo and portrait shops (MAIN2), albums (INFO)
  family_list = { 0x80 },
  god_list = { 0x81 },
  family_tree = { 0x82 },
  photo_shop = { 0x152 },
  portrait_shop = { 0x153 },
  albums = { 0x63 },
  album_records = { 0x60 },
  album_photos = { 0x61 },
  album_portraits = { 0x62 },
  -- events
  prologue = { 0x70 },
  adoption = { 0x130 },
  branch_shrine = { 0x131 },
  tournament = { 0x20 },
  opening = { 0x70 },
  game_over = { 0x01 },
  trial_end = { 0x03 }, -- the trial disc's "that's all" notice
  memorial = { 0x160 },
  credits = { 0x161 },
  movie_ogre = { 0x140 },
  movie_fight = { 0x141 },
  movie_birth = { 0x142 },
  -- world map and dungeons
  world_map = { 0x10 },
  dungeon1 = { 0x90 },
  dungeon1_shuten = { 0x91 },
  dungeon2 = { 0xA0 },
  dungeon3 = { 0xB0 },
  dungeon4 = { 0xC0 },
  dungeon5 = { 0xD0 },
  dungeon6 = { 0xE0 },
  dungeon7 = { 0xF0 },
  dungeon8 = { 0x100 },
  dungeon9 = { 0x110 },
  -- battles
  battle_setup = { 0x40 },
  battle_list = { 0x40, "300 -;6 cross;200 -;" },
  battle_demo = { 0x40, battle(7, 1) },
  battle_zako = { 0x40, battle(0, 1) .. "6 circle;200 -;" },
  battle_boss = { 0x40, battle(5, 0) .. "6 circle;200 -;" },
  battle_gozen = { 0x40, battle(6, 0) .. "6 circle;200 -;" },
  -- string viewer: the home intro's message pointers are redirected to the VIEW strings, one page a circle press
  viewer = { 0x30, "700 -;" .. rep("6 circle;250 -", 8) },
}

local function word(a) return ffi.cast("uint32_t*", PCSX.getMemPtr() + a % 0x200000) end
local function peek(a) return PCSX.getMemPtr()[a % 0x200000] end

local MODE_ADDR = 0x80061C90
local scene = SCENE and SCENES[SCENE]
if SCENE and not scene then error("warp.lua: no scene " .. tostring(SCENE), 0) end
-- with neither, only the flag is checked: scene_states.py --sav-cases, which brings its own route
local driving = scene ~= nil or MODE ~= nil
local want = MODE or (scene and scene[1])

local queued = 0 -- frames of route given so far
local function press(route)
  for step in (route or ""):gmatch("[^;]+") do
    local n, spec = step:match("^%s*(%d+)%s+(%S+)")
    if n then
      L.press(spec, tonumber(n))
      queued = queued + tonumber(n)
    end
  end
end

-- the string viewer's pages. A {wait} (byte 09) ends a message, so a string is split there; 09 as the argument of
-- another code, or inside a two-byte character, is not a wait.
local ONE_ARG = {}
for _, b in ipairs({ 7, 8, 12, 14, 16, 17, 19, 21, 22, 23, 24, 28 }) do ONE_ARG[b] = true end
local function pages_of(s)
  local out, start, i = {}, 1, 1
  while i <= #s do
    local b = s:byte(i)
    if ONE_ARG[b] or (b >= 0x80 and b < 0xA0) or b >= 0xE0 then
      i = i + 2
    else
      if b == 9 then
        out[#out + 1] = s:sub(start, i - 1)
        start = i + 1
      end
      i = i + 1
    end
  end
  if start <= #s then out[#out + 1] = s:sub(start) end
  return out
end

-- without VIEW the viewer scene shows two strings from other modules, so that regenerating states tests it
if SCENE == "viewer" and not VIEW and not PROBE then VIEW = "ORE3/TITLE.BIN:0x4940,SCPS_100.74:0x287c" end

local view = {}
-- A raw probe for the marker build. Supply one or more 09-delimited
-- pages as hex, so that command-line quoting cannot eat punctuation.
if PROBE then
  assert(SCENE == "viewer" and not VIEW and #PROBE % 2 == 0 and not PROBE:find("%X"))
  local raw = PROBE:gsub("%x%x", function(pair) return string.char(tonumber(pair, 16)) end)
  for _, page in ipairs(pages_of(raw)) do
    view[#view + 1] = "\10\5\1" .. page .. "\9\0"
  end
end
for name, off in (VIEW or ""):gmatch("([^,:%s]+):(%w+)") do
  local path = ROOT .. (name == "SCPS_100.74" and "work/disc/" or "work/dat/") .. name
  local f = assert(io.open(path, "rb"), "warp.lua: cannot open " .. path)
  f:seek("set", tonumber(off))
  local s = f:read(2048)
  f:close()
  for _, page in ipairs(pages_of(s:sub(1, (assert(s:find("\0", 1, true))) - 1))) do
    view[#view + 1] = "\10\5\1" .. page .. "\9\0" -- clear the window, 16x16 font, hiragana
    L.log("VIEW page " .. #view .. " " .. name .. ":" .. off)
  end
end
-- the intro has this many message records after its greeting
if #view > 80 then error("warp.lua: VIEW has " .. #view .. " pages, at most 80 a run", 0) end

-- TITLE.BIN, checked by the words being replaced so that nothing is written over another module
local MENU_CALL, MENU_JAL = 0x800BD854, 0x0C02FE35 -- jal 0x800BF8D4 (title menu)
local QUICK_JUMP = 0x0802F63C -- j 0x800BD8F0 (menu entry 0: new game, then set the mode)
local MODE_LI, MODE_LI_OLD = 0x800BD980, 0x24030030 -- addiu v1, zero, 0x30
-- calls in the new game that stop for input: the name and gender questions, the opening dream
local SKIP = { 0x800BD914, 0x800BD944 }
-- the home intro's message records (MAIN.BIN, 12 bytes apart), from the second message: the first is read as the
-- module starts, before a frame hook can change it. Then a RAM buffer above every module for the viewer's text
local RECORD_PTR, RECORD = 0x8016A3A8, 0x800C9928
local VIEW_BUF = 0x801BA000 -- above the home heap's peak and below the English build's text bank (docs/re/english.md)

-- DMAPn.BIN, the same in all nine: the field loop calls the function at +0x50 of the object TOUCHED points to. The
-- code here goes over the menu opener's and plays the event as the game's own callers do: stop the field, load DEVMOD
-- and call the function (RUN_EVENT), start the field again.
local OPEN_MENU, OPEN_WORD, TOUCHED, MODULE = 0x8012AFD8, 0x27BDFFE0, 0x8013F354, 0x800B79F0
local GO_TO_MAP = 0x80128C28 -- (map, entrance), what an exit tile calls
local CARD_PICTURE, CARD_DONE = 0x80136CC8, 0x80136CC0 -- shown by the next change of map (set by 0x80128EF0)
local function jal(a) return 0x0C000000 + (a % 0x10000000) / 4 end
local function run_in_field(code)
  for i, w in ipairs(code) do word(OPEN_MENU + 4 * (i - 1))[0] = w end
  local slot = OPEN_MENU + 4 * #code
  word(slot)[0] = OPEN_MENU
  word(TOUCHED)[0] = slot - 0x50
  PCSX.invalidateCache()
end
local function go_to_map(map, entry)
  run_in_field({ 0x27BDFFE8, 0xAFBF0010, 0x34040000 + map, jal(GO_TO_MAP), 0x34050000 + entry,
                 0x8FBF0010, 0, 0x03E00008, 0x27BD0018 })
end
local function play_event(offset, arg)
  local fn = MODULE + offset
  run_in_field({ 0x27BDFFE8, 0xAFBF0010, jal(0x80130FE4), 0, jal(0x8002D174), 0,
                 0x3C040000 + math.floor(fn / 0x10000), 0x34840000 + fn % 0x10000, 0x34050000 + (arg or 0),
                 jal(0x8012DD64), 0x34060001, jal(0x8002D1A8), 0, jal(0x80019A84), 0x24040002, jal(0x80131010), 0,
                 jal(0x8011F364), 0 })
end

if driving then press("4500 -;6 start") end

local patched, warped, viewing, last, ok_last = false, not driving, false, nil, nil
local event_set, event_at = false, nil
L.on_frame(function(n)
  if (EVENT or MAP) and warped and not event_set and word(OPEN_MENU)[0] == OPEN_WORD and word(OPEN_MENU + 4)[0] == 0x24040001 then
    event_at = event_at or n + 700 -- the floor has faded in
  end
  if event_at and n == event_at then
    if EVENT then play_event(EVENT, EVENT_ARG) else go_to_map(MAP, ENTRY or 0x14) end
    event_set = true
    L.log(string.format(EVENT and "EVENT %x frame %d" or "MAP %x frame %d", EVENT or MAP, n))
  end
  if CARD and event_at and n == event_at + (CARD_AFTER or 500) then
    local map, entry, picture, done = CARD:match("(%d+),(%d+),(%x+),(%x+)")
    word(CARD_PICTURE)[0], word(CARD_DONE)[0] = tonumber(picture, 16), tonumber(done, 16)
    go_to_map(tonumber(map), tonumber(entry))
    L.log("CARD frame " .. n)
  end
  if want and not patched and word(MENU_CALL)[0] == MENU_JAL and word(MODE_LI)[0] == MODE_LI_OLD then
    word(MENU_CALL)[0] = QUICK_JUMP
    word(MENU_CALL + 4)[0] = 0
    word(MODE_LI)[0] = 0x24030000 + want
    for _, a in ipairs(SKIP) do word(a)[0] = 0 end
    patched = true
    L.log("PATCH frame " .. n)
  end
  if view[1] and not viewing and warped and word(RECORD_PTR)[0] == RECORD then
    local at = VIEW_BUF
    for i, page in ipairs(view) do
      assert(at + #page <= 0x801E0000, "viewer text exceeds available RAM")
      ffi.copy(PCSX.getMemPtr() + at % 0x200000, page, #page)
      word(RECORD_PTR + 12 * (i - 1))[0] = at
      at = at + #page
    end
    viewing = true
    L.log("VIEWING frame " .. n)
  end
  local mode = tonumber(word(MODE_ADDR)[0])
  if mode ~= last then
    L.log(string.format("MODE %x frame %d", mode, n))
    last = mode
  end
  -- the title scenes are "reached" once Start is pressed; the others once the dispatcher takes the wanted value
  if not warped and (want and patched and mode == want or not want and n >= 4506) then
    warped = true
    for at, hex in (POKE or ""):gmatch("(%x+):(%x+)") do
      local raw = hex:gsub("%x%x", function(pair) return string.char(tonumber(pair, 16)) end) .. "\0"
      ffi.copy(PCSX.getMemPtr() + tonumber(at, 16) % 0x200000, raw, #raw)
    end
    L.log("WARP " .. tostring(SCENE or want) .. " frame " .. n)
    queued = 0
    press(scene and scene[2])
    -- PRESS_AT: hold PRESS back until that frame (explore.py, whose shots are counted from the proof frame)
    if PRESS_AT and PRESS_AT > n + queued then press((PRESS_AT - n - queued) .. " -") end
    press(PRESS)
  end
  if SCENE_FLAG then
    local ok = warped and peek(SCENE_FLAG) == SCENE_VAL
    if ok ~= ok_last then
      L.log((ok and "SCENE_OK " or "SCENE_FAIL ") .. tostring(SCENE) .. " frame " .. n)
      ok_last = ok
    end
  end
end)
