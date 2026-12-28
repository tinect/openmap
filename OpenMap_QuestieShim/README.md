# OpenMap Questie Shim

Optional experimental addon for WoW Forever. Copy `OpenMap_QuestieShim` alongside `OpenMap`
and `Questie` in the game's AddOns folder, then enable all three.

It draws copies of Questie's registered world-map icons on OpenMap's combat map. It reads
Questie's private registry and texture data, so Questie updates can break it. It does not move
or hide Questie's pooled frames. Icons update twice a second and appear from the same zoom
threshold as OpenMap's other Questie integration.

Hover uses Questie's internal tooltip implementation. Left-clicks that would change Blizzard's
map are ignored during combat; other Questie left-click actions are forwarded. Tooltips and
clicks require Questie's pooled-frame generation counter (present in 12.22.1); on older shared-layer
versions the copies are visual only. The controller view is not supported. Remove or disable this
addon if Questie reports problems. OpenMap's release zip does not include this separate addon.
