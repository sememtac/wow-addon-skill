-- {{TITLE}}: {{NOTES}}

local ADDON_NAME, ns = ...;

-- The settings, each with its default (the saved table holds only what the player changed).
local DEFAULTS = {
	enabled = true,
};

local function DB()
	{{SV}} = {{SV}} or {};
	return {{SV}};
end

local function Setting(key)
	local value = DB()[key];
	if value == nil then
		return DEFAULTS[key];
	end
	return value;
end

local function Print(message)
	print("|cff33ff99{{TITLE}}|r: " .. message);
end

ns.DB, ns.Setting, ns.Print = DB, Setting, Print;

local events = CreateFrame("Frame");
events:RegisterEvent("ADDON_LOADED");
events:SetScript("OnEvent", function(_, event, name)
	if event == "ADDON_LOADED" and name == ADDON_NAME then
		events:UnregisterEvent("ADDON_LOADED");
		DB(); -- the saved table is the loaded one now
	end
end);

SLASH_{{SLASHKEY}}1 = "{{SLASH}}";
SlashCmdList.{{SLASHKEY}} = function(message)
	message = strtrim(message or ""):lower();
	if message == "on" or message == "off" then
		DB().enabled = message == "on";
	end
	Print(("%s. {{SLASH}} on | off"):format(Setting("enabled") and "On" or "Off"));
end;
