-- Experimental compatibility with Questie's private shared-layer registry.
local S = OpenMap.MapStitch
local mod = OpenMap:GetModule("worldmap")
local pins, set, elapsed = {}, nil, 0
local INTERVAL = 0.5

local function Registry()
	local loader = _G.QuestieLoader
	local modules = loader and loader._modules
	local lib = modules and rawget(modules, "HBDPins")
	if type(lib) == "table" and type(lib.EnumerateRegisteredWorldMapIcons) == "function" then return lib end
end

local function Current(pin)
	local icon, data = pin.source, pin.sourceData
	if not (icon and data and type(pin.generation) == "number" and not icon.miniMapIcon
		and icon.data == data and icon.poolGeneration == pin.generation) then return end
	local lib = Registry()
	if not lib then return end
	for candidate in lib.EnumerateRegisteredWorldMapIcons() do
		if candidate == icon then return icon end
	end
end

local function Leave(pin)
	if GameTooltip:IsOwned(pin) then
		local icon = Current(pin)
		local leave = icon and icon:GetScript("OnLeave")
		if leave then leave(icon) else GameTooltip:Hide() end
	end
end

local function Enter(pin)
	local icon = Current(pin)
	local loader = _G.QuestieLoader
	local tips = loader and loader._modules and rawget(loader._modules, "MapIconTooltip")
	if icon and tips and type(tips.ShowOnTooltip) == "function" then
		tips.ShowOnTooltip(icon, GameTooltip, pin)
	end
end

local function Click(pin)
	local icon = Current(pin)
	if not icon then return end
	-- Questie's unmodified click may switch Blizzard's map, which OpenMap defers in combat.
	if not IsModifierKeyDown() and icon.UiMapID ~= WorldMapFrame:GetMapID() then return end
	local click = icon:GetScript("OnClick")
	if click then click(icon, "LeftButton") end
end

local function Drop(icon)
	local pin = pins[icon]
	if not pin then return end
	Leave(pin)
	S.RemovePin(set, pin)
	pins[icon] = nil
end

local function Clear()
	for _, pin in pairs(pins) do Leave(pin) end
	S.ClearPinSet(set)
	wipe(pins)
end

local function Same(a, b)
	if not a or #a ~= #b then return false end
	for i = 1, #b do if a[i] ~= b[i] then return false end end
	return true
end

local function CopyLayer(pin, source, field, drawLayer, sublevel)
	local layer = pin[field]
	if source and source:IsShown() and source:GetTexture() then
		if not layer then
			layer = pin:CreateTexture(nil, drawLayer, nil, sublevel)
			layer:SetPoint("CENTER")
			pin[field] = layer
		end
		local coords = { source:GetTexCoord() }
		local color = { source:GetVertexColor() }
		local state = { source:GetTexture(), source:GetAlpha(), source:GetWidth(), source:GetHeight(), unpack(coords) }
		for _, value in ipairs(color) do state[#state + 1] = value end
		if Same(layer.shimState, state) and layer:IsShown() then return end
		layer.shimState = state
		layer:SetTexture(source:GetTexture(), "CLAMPTOBLACKADDITIVE", "CLAMPTOBLACKADDITIVE")
		layer:SetTexCoord(unpack(coords))
		layer:SetVertexColor(unpack(color))
		layer:SetAlpha(source:GetAlpha())
		layer:SetSize(source:GetWidth(), source:GetHeight())
		layer:Show()
	elseif layer then
		layer:Hide()
	end
end

local function Sync()
	local lib = Registry()
	if not lib then
		Clear()
		return
	end
	local seen = {}
	for icon, registration in lib.EnumerateRegisteredWorldMapIcons() do
		local texture = icon.texture
		if not icon.hidden and not icon.miniMapIcon and icon.data and texture and registration.uiMapID
			and type(registration.mapX) == "number" and type(registration.mapY) == "number" then
			local u, v = OpenMapAPI.WorldFromMap(registration.uiMapID, registration.mapX, registration.mapY)
			local file = texture:GetTexture()
			local r, g, b, a = texture:GetVertexColor()
			if u and file and a > 0 then
				local pin = pins[icon]
				if pin and (pin.sourceData ~= icon.data or pin.generation ~= icon.poolGeneration) then Drop(icon) pin = nil end
				local look = { texture = file, coords = { texture:GetTexCoord() }, color = { r, g, b, a * icon:GetAlpha() },
					size = icon:GetWidth() }
				local state = { file, look.size, unpack(look.coords) }
				for _, value in ipairs(look.color) do state[#state + 1] = value end
				if not pin then
					pin = S.AddPin(set, u, v, look)
					pin.source, pin.sourceData, pin.generation = icon, icon.data, icon.poolGeneration
					pin:SetScript("OnEnter", Enter)
					pin:SetScript("OnLeave", Leave)
					pin.OnClick = Click
					pins[icon] = pin
				else
					S.MovePin(set, pin, u, v)
					if not Same(pin.shimState, state) then
						pin:SetSize(look.size, look.size)
						S.Look(pin.Icon, look)
						S.Look(pin.Highlight, look)
					end
				end
				pin.shimState = state
				CopyLayer(pin, icon.glowTexture, "shimGlow", "ARTWORK", -1)
				CopyLayer(pin, icon.overlayTexture, "shimOverlay", "OVERLAY", 1)
				seen[icon] = true
			end
		end
	end
	for icon in pairs(pins) do if not seen[icon] then Drop(icon) end end
end

local tick = CreateFrame("Frame")
tick:SetScript("OnUpdate", function(_, dt)
	local active = mod.OwnViewOn and mod.OwnViewOn()
	if not active then
		if set and set.on then
			Clear()
			S.SetPinSetOn(set, false)
		end
		elapsed = INTERVAL
		return
	end
	if not set then set = S.PinSet("questie-shim", 2.5, 6) set.iconScale = 1 end
	if not set.on then S.SetPinSetOn(set, true) end
	elapsed = elapsed + dt
	if elapsed >= INTERVAL then elapsed = 0 Sync() end
end)
