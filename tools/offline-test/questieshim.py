"""The optional Questie combat shim: python -P tools/offline-test/questieshim.py."""
from pathlib import Path
import unittest

from lupa.lua51 import LuaRuntime


ROOT = Path(__file__).resolve().parents[2]
SHIM = (ROOT / "OpenMap_QuestieShim" / "Shim.lua").read_text(encoding="utf-8")

STUB = r"""
function Texture(layer, sublevel)
    local t = { shown = true, file = 42, alpha = 1, layer = layer, sublevel = sublevel or 0, width = 16, height = 16 }
    function t:IsShown() return self.shown end
    function t:GetTexture() return self.file end
    function t:GetTexCoord() return 0, 1, 0, 1 end
    function t:GetVertexColor() return 1, 1, 1, self.alpha end
    function t:GetAlpha() return self.alpha end
    function t:GetWidth() return self.width end
    function t:GetHeight() return self.height end
    function t:SetAllPoints() end
    function t:SetPoint() end
    function t:SetSize(w, h) self.width, self.height = w, h end
    function t:SetTexture(f) self.file = f end
    function t:SetTexCoord() end
    function t:SetVertexColor() end
    function t:SetAlpha(a) self.alpha = a end
    function t:Show() self.shown = true end
    function t:Hide() self.shown = false end
    return t
end
function Frame()
    local f = { scripts = {}, texture = Texture(), alpha = 1, data = { Name = "Quest" }, poolGeneration = 1 }
    function f:SetScript(k, fn) self.scripts[k] = fn end
    function f:GetScript(k) return self.scripts[k] end
    function f:GetWidth() return 16 end
    function f:GetAlpha() return self.alpha end
    function f:SetSize(w, h) self.width, self.height = w, h end
    function f:CreateTexture(_, layer, _, sublevel) return Texture(layer, sublevel) end
    return f
end
function CreateFrame() tick = Frame() return tick end
GameTooltip = { IsOwned = function(self, pin) return self.owner == pin end,
    Hide = function(self) self.owner = nil end }
WorldMapFrame = { GetMapID = function() return 1 end }
function IsModifierKeyDown() return modifier end
mod = { own = false }
function mod.OwnViewOn() return mod.own end
S = {}
function S.PinSet() set = { on = true, list = {} } return set end
function S.SetPinSetOn(s, on) s.on = on end
function S.AddPin(s, u, v, look)
    local p = Frame() p.Icon, p.Highlight = Texture("ARTWORK"), Texture("HIGHLIGHT")
    p.u, p.v = u, v s.list[p] = true return p
end
function S.MovePin(_, p, u, v) p.u, p.v = u, v end
function S.RemovePin(s, p) s.list[p] = nil p.removed = true end
function S.ClearPinSet(s) for p in pairs(s.list) do S.RemovePin(s, p) end end
function S.Look() end
function wipe(t) for k in pairs(t) do t[k] = nil end end
OpenMap = { MapStitch = S, GetModule = function() return mod end }
OpenMapAPI = { WorldFromMap = function(id, x, y) if id == 1 then return x, y end end }
registry = {}
lib = { EnumerateRegisteredWorldMapIcons = function() return pairs(registry) end }
tips = { ShowOnTooltip = function(icon, tip, owner) tip.owner = owner tooltipIcon = icon end }
QuestieLoader = { _modules = { HBDPins = lib, MapIconTooltip = tips } }
function Step() tick.scripts.OnUpdate(tick, 0.5) end
function OnlyPin() for p in pairs(set.list) do return p end end
icon = Frame()
icon.UiMapID = 1
icon.overlayTexture, icon.glowTexture = Texture(), Texture()
icon.scripts.OnClick = function() clicks = (clicks or 0) + 1 end
icon.scripts.OnLeave = function() leaves = (leaves or 0) + 1 GameTooltip:Hide() end
registration = { uiMapID = 1, mapX = 0.2, mapY = 0.3 }
registry[icon] = registration
"""


class QuestieShimTests(unittest.TestCase):
    def setUp(self):
        self.lua = LuaRuntime(unpack_returned_tuples=True)
        self.lua.execute(STUB + SHIM)

    def test_combat_pins_update_and_disappear_after_combat(self):
        self.lua.execute("Step() mod.own = true Step() pin = OnlyPin()")
        self.assertTrue(self.lua.eval("pin ~= icon and pin.u == 0.2 and pin.v == 0.3"))
        self.assertTrue(self.lua.eval("pin.shimGlow.shown and pin.shimOverlay.shown"))
        self.lua.execute("registration.mapX = 0.4 Step()")
        self.assertEqual(self.lua.eval("pin.u"), 0.4)
        self.lua.execute("mod.own = false Step()")
        self.assertTrue(self.lua.eval("pin.removed and not set.on and icon.texture.shown"))

    def test_hidden_and_recycled_icons_are_not_used(self):
        self.lua.execute("mod.own = true Step() pin = OnlyPin() icon.hidden = true Step()")
        self.assertTrue(self.lua.eval("pin.removed"))
        self.lua.execute("icon.hidden = false Step() pin = OnlyPin() icon.poolGeneration = 2")
        self.lua.execute("pin.scripts.OnEnter(pin) pin.OnClick(pin)")
        self.assertIsNone(self.lua.eval("GameTooltip.owner"))
        self.assertIsNone(self.lua.eval("clicks"))
        self.lua.execute("icon.miniMapIcon = true Step()")
        self.assertTrue(self.lua.eval("pin.removed and icon.texture.shown"))

    def test_tooltip_and_safe_click(self):
        self.lua.execute("mod.own = true Step() pin = OnlyPin() pin.scripts.OnEnter(pin)")
        self.assertTrue(self.lua.eval("GameTooltip.owner == pin and tooltipIcon == icon"))
        self.lua.execute("pin.OnClick(pin) icon.UiMapID = 2 pin.OnClick(pin)")
        self.assertEqual(self.lua.eval("clicks"), 1)
        self.lua.execute("pin.scripts.OnLeave(pin)")
        self.assertEqual(self.lua.eval("leaves"), 1)

    def test_registry_disappears(self):
        self.lua.execute("mod.own = true Step() pin = OnlyPin() QuestieLoader._modules.HBDPins = nil Step()")
        self.assertTrue(self.lua.eval("pin.removed"))

    def test_glow_stays_behind_the_icon_and_tracks_its_size(self):
        self.lua.execute("icon.glowTexture.width, icon.glowTexture.height = 18, 19 mod.own = true Step() pin = OnlyPin()")
        self.assertTrue(self.lua.eval('pin.shimGlow.layer == pin.Icon.layer and pin.shimGlow.sublevel < pin.Icon.sublevel'))
        self.assertEqual((self.lua.eval("pin.shimGlow.width"), self.lua.eval("pin.shimGlow.height")), (18, 19))
        self.assertEqual(self.lua.eval("pin.shimOverlay.layer"), "OVERLAY")
        self.lua.execute("icon.glowTexture.width = 24 Step()")
        self.assertEqual(self.lua.eval("pin.shimGlow.width"), 24)
        self.lua.execute("icon.glowTexture:Hide() Step()")
        self.assertFalse(self.lua.eval("pin.shimGlow.shown"))
        self.lua.execute("icon.glowTexture:Show() Step()")
        self.assertTrue(self.lua.eval("pin.shimGlow.shown"))

    def test_without_generation_the_copy_is_visual_only(self):
        self.lua.execute("icon.poolGeneration = nil mod.own = true Step() pin = OnlyPin()"
                         " pin.scripts.OnEnter(pin) pin.OnClick(pin)")
        self.assertTrue(self.lua.eval("pin ~= nil and GameTooltip.owner == nil and clicks == nil"))


if __name__ == "__main__":
    unittest.main()
