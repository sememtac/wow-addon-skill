-- {{TITLE}}: behaviour tests against mocks of the game's widgets. Run: tests/run.sh (from the repo root).
local lib = debug.getinfo(1, "S").source:gsub("^@", ""):gsub("[^/\\]*$", "") .. "lib/"
local H = dofile(lib .. "harness.lua")
local W = dofile(lib .. "widgets.lua")
local check = H.check

-- ---- a small game world -------------------------------------------------------------------------------------
local world = { combat = false, printed = {} }
W.install({ inCombat = function() return world.combat end,
	isAddonCaller = function(level) return H.isAddonSource(H.callerSource(level + 1)) end })
function InCombatLockdown() return world.combat end
function print(s) world.printed[#world.printed + 1] = s end
function strtrim(s) return (tostring(s or ""):gsub("^%s+", ""):gsub("%s+$", "")) end
function tinsert(t, v) table.insert(t, v) end
SlashCmdList = {}
UIParent = W.CreateFrame("Frame", "UIParent")

-- ---- load ---------------------------------------------------------------------------------------------------
H.loadAddon({})
check(SlashCmdList.{{SLASHKEY}} ~= nil and SLASH_{{SLASHKEY}}1 == "{{SLASH}}", "{{SLASH}}")
-- The game loads the saved table after the addon's files, then fires ADDON_LOADED.
{{SV}} = nil
W.fireEvent("ADDON_LOADED", "{{NAME}}")
check(type({{SV}}) == "table", "the saved table, once the game has loaded it")

-- ---- the slash command --------------------------------------------------------------------------------------
SlashCmdList.{{SLASHKEY}}("off")
check({{SV}}.enabled == false and world.printed[#world.printed]:find("Off", 1, true), "{{SLASH}} off: off, and it says so")
SlashCmdList.{{SLASHKEY}}("on")
check({{SV}}.enabled == true and world.printed[#world.printed]:find("On", 1, true), "{{SLASH}} on: back on")

check(#W.violations == 0, "nothing done that Blizzard's widgets refuse (" .. table.concat(W.violations, ", ") .. ")")
H.finish()
