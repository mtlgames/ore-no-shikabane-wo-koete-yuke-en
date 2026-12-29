-- With warp.lua and SCENE='memorial' under emu.py --debugger: END's ending also shows the developers' present (the
-- message after the staff roll), which it gates on story flag 689. The flag test's result is forced (END.BIN 1954).
L.on_exec(0x800B9344, function()
  PCSX.getRegisters().GPR.n.v0 = 1
  L.log("PRESENT flag forced")
end)
