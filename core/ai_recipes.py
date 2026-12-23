# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Marco Sumari Tellez and IngeTrazo contributors.
# Modifications © 2026 ArchEnergy s.r.o. — Czech modelling instructions.
"""The recipe book the model reads — ONE text behind the two AI doors.

IngeTrazo has two of them: the in-app Asistente IA (``plugins/ai_assistant``,
which pastes this into its system prompt) and the MCP bridge
(``scripts/ingetrazo_mcp``, which pastes it into ``run_python``'s description
and the handshake's ``instructions``). They drifted: the assistant's prompt
taught ``revolve``/``extrude``/``house`` and ``f.attrs["color"]``, the MCP
description taught ``mesh.add_face`` and nothing else.

What that cost, measured (2026-09-21, Antigravity CLI + Gemini 3.8 Flash,
"una mesa de comedor de 1,60 × 0,90 × 0,75 con cuatro sillas"): the model
built it correctly — exact sizes, 462 faces, not one normal inward — in
**81 tool calls, 46 of them pure introspection**. It ran ``dir()``,
``inspect.signature``, and ``dis`` over ``material_sig``'s bytecode to find
out that a colour is ``f.attrs["color"]``, and spent 34 s reasoning about
the winding of a box that ``prism()`` returns in one line. Nine calls
actually built something.

So: stdlib-only, no imports, no Qt — the MCP server is a bare stdio process
that must import this from a checkout, a PyInstaller bundle, an AppImage and
a Flatpak alike.
"""
from __future__ import annotations

#: What is bound in the execution scope. Same names through both doors.
SCOPE = (
    "V prostředí máš: scene, mesh, selection, groups, layers, "
    "viewport, QVector3D, Mesh, Group, Edge, Face, Layer, bim.")

#: The one-line builders. Hand-rolling these is the single biggest waste of
#: turns we have measured — every model that was not told reinvented a
#: ring-of-quads lathe, faceted and wrongly wound.
RECIPES = """Modelovací kuchařka. Přednostně používej tyto HOTOVÉ funkce; \
neimplementuj je znovu:
- KVÁDR: g = box((x,y,z), (dx,dy,dz), name="Kvádr", color=(r,g,b,1.0)) \
— dolní roh a rozměry. Krychle o hraně 6 m: box((0,0,0), (6,6,6)). \
Funkce box, revolve, extrude, prism, wall a house samy vloží výsledek \
do scény. Jejich výsledek znovu NEVKLÁDEJ pomocí groups.append.
- ROTAČNÍ TĚLESO: g = revolve([(polomer,z), ...], name="Sloup", \
color=(r,g,b,1.0), segments=32, scallop=None, closed=False). Profil jde \
zdola nahoru, otevřené konce se uzavřou. closed=True pro uzavřený profil; \
scallop=(hloubka,pocet_laloku) vytvoří zvlnění.
- VYTAŽENÝ PŮDORYS: g = extrude([(x,y), ...], z0, z1, name="Základ", color=...). \
Pro obyčejný kvádr přednostně box(...), nikoliv ruční skládání ploch.
- DESKA: g = prism([body rovinného 3D polygonu], (dx,dy,dz), holes=[[...]], \
name=..., color=...). Vytáhne polygon včetně otvorů podél vektoru.
- STĚNA: g = wall((x,y), (x,y), height=3, thickness=0.2, \
openings=[(odstup,parapet,sirka,vyska)], peak=None). Tloušťka je VLEVO \
od směru a→b. Parapet 0 tvoří dveře od podlahy, parapet > 0 okenní otvor.
- CELÝ DŮM: gs = house(width=6, depth=4, wall_height=3, thickness=0.2, \
roof="gable", ridge_height=None, overhang=0.4, ridge="x", \
doors=[("S", odstup, sirka, vyska)], \
windows=[("S", odstup, parapet, sirka, vyska)], origin=(0,0), name="Dům"). \
roof: "gable"=sedlová, "hip"=valbová, "flat"=plochá. ridge_height je \
PŘEVÝŠENÍ hřebene nad stěnou, nikoliv jeho nadmořská výška. None znamená \
sklon 30°. Funkce vytvoří stěny s tloušťkou a otvory, podlahovou desku, \
dveřní výplň, skla oken a střechu jako upravitelné skupiny. Vrátí seznam \
v pořadí stěny, podlaha, výplně otvorů, střecha. České názvy nastav přímo: \
for g, popis in zip(gs, ("Stěny", "Podlaha", "Okna a dveře", "Střecha")): \
g.name = "Dům – " + popis (jako běžný víceřádkový Python).
Pro nový celý \
dům použij house(...), místo ručního kreslení všech jeho částí.
  Kódy stran jsou ANGLICKÉ: S=jih (průčelí y=y0), E=východ, N=sever, \
W=západ. České slovo sever NEZNAMENÁ kód S. Odstup se měří po obvodu \
proti směru hodinových ručiček od prvního rohu strany. U existujícího \
otočeného modelu nejprve ověř transformace a sever modelu; orientaci \
nelze určit jen podle obrázku. Běžné příklady rozměrů, nikoli měření \
z podkladů: dveře 0.9×2.1, okno 1.2×1.0, parapet 1.0 metru.
- SAMOSTATNÁ PLOCHA: f = mesh.add_face([QVector3D(x,y,z), ...]). Obvod \
proti směru hodinových ručiček při pohledu zvenku. \
f.attrs["color"] = (r,g,b,1.0), složky barvy 0..1.
- HRANA: mesh.add_edge(QVector3D(...), QVector3D(...)).
- VLASTNÍ SKUPINA: m = Mesh(); m.add_face([...]); g = Group(m, name="..."); \
groups.append(g). Ruční vložení je potřeba jen u takto vytvořené skupiny.
- BARVA CELÉ SKUPINY: g.material = {"color": (r,g,b), "opacity": 1.0}. \
scene.materials je registr materiálů dokumentu, nepřepisuj jej kvůli barvě.
- POSUN: for v in list(g.mesh.vertices): g.mesh.move_vertex(v, QVector3D(dx,dy,dz)). \
Pokud g.xform is not None, jde o transformovanou instanci: změň její \
transformaci namísto společných vrcholů definice.
- KAMERA: viewport.camera.target/distance/yaw/pitch; úhly jsou v RADIÁNECH. \
viewport.update(). Přehled celého modelu: viewport.window()._on_zoom_extents().
- VÝKRES (list pro tisk, nikoli hladina): c = sheet("Půdorys", paper="A3", landscape=True). \
Vytvoří list s pohledem, dostupný v kartách výkresů. Smazání: scene.compositions.remove(c). \
K ÚPRAVÁM listů použij stabilní rozhraní sheets (pořadí od 1): sheets.list(), \
sheets.get("Půdorys"), sheets.add_frame("Půdorys", view="Řez A", scale=50, \
fit="content"), sheets.update_frame(...), sheets.set_title_block("all", \
fields=[["PROJEKT", "{proyecto}"]]), sheets.list_scenes(), \
sheets.update_scene(e, name=...), sheets.update("Půdorys", folder="Výkresy"), \
sheets.create_set("Střecha", sheets=["Půdorys", "Půdorys střechy"]). \
Nepoužívej soukromé metody _xxx skladače výkresů.
- RÁMEC POHLEDU na listu: f = c.frames[0]; f.view_key = "scene:<název>" \
použije uloženou scénu (přesný název z list_scenes), "std:top"/"std:front"/… \
standardní pohled a "__current__" živou kameru. Scéna v perspektivě \
potřebuje také f.perspective = True.
- HLADINA: ly = Layer("Stěny"); layers.append(ly); g.layer = "Stěny". \
Do layers patří objekty Layer, nikoli řetězce.
- FYZIKA (tuhá tělesa, jen když app.physics_available): from \
views.extension_api import ExtensionApp; app = \
ExtensionApp(viewport.window(), "ai"); w = app.physics_world() — pevný model; \
b = w.add_box((x,y,z), (cx,cy,cz)); w.step(1/60); b.position. Nejde o statický výpočet.
- print(...) stručně vypíše ověřená data. Výpis se vrací modelu každý krok.
Zachovávej existující zóny, materiály a metadata ArchControlu. Neodhaduj \
energetické vlastnosti U/g jako doložené hodnoty. Při úpravě existujícího \
domu jej nenahrazuj novým house(...); změň pouze požadované části."""

#: What the engine guarantees, and what the model should not waste turns on.
#: ``{unit}`` is what one execution is called at this door — a ``bloque`` of
#: code for the in-app assistant, a tool ``llamada`` over MCP.
HOW_IT_RUNS = """Každý {unit} tvoří JEDEN krok historie Zpět. Při výjimce \
se změny tohoto kroku vrátí celé. Ctrl+Z vrátí úspěšný krok. Proměnné \
a funkce v prostředí přetrvávají mezi voláními, neopakuj jejich definice.
Neplýtvej voláními na dir(), inspect a dis, potřebné postupy jsou výše.
Jednoduchý požadavek vytvoř pokud možno jedním krokem; složitý po částech. \
Výsledek zkontroluj snímkem pohledu a údaji modelu. Rozlišuj změřené údaje \
a své výchozí předpoklady. Neuváděj jako hotové něco, co se neprovedlo.
Postava v novém dokumentu je měřítková reference 1,70 m, nikoliv součást \
domu. Bez pokynu ji nemaž ani neposouvej. Upravuj jen určený dokument \
a požadované objekty; na jiné otevřené modely nesahej."""

#: Model conventions. First line of everything the model reads.
UNITS = ("EnergySketch je upravený modelář IngeTrazo. Osa Z míří nahoru, "
         "délky jsou v METRECH, úhly v RADIÁNECH. Komunikuj česky.")


# ---- English edition ---------------------------------------------------------
# The MCP door speaks English: its tool names, schemas and errors are
# English, and an MCP client may be any agent in any language. The in-app
# assistant keeps the Spanish book above. Both editions teach the SAME
# helpers with the SAME signatures — tests/test_ai_bridge.py compares the
# code in them, so a helper taught in one and not the other fails a test.

SCOPE_EN = (
    "In scope you have: scene, mesh, selection, groups, layers, "
    "viewport, QVector3D, Mesh, Group, Edge, Face, Layer, bim.")

RECIPES_EN = """Recipe book (use these functions FIRST; they already \
exist, do not define them):
- BOX / CUBE: g = box((x,y,z), (dx,dy,dz), name="Cube", color=(r,g,b,1.0)) \
— lower corner and sizes. A 6 m cube is box((0,0,0), (6,6,6)). \
It creates the group and adds it (like revolve, extrude, prism, wall and \
house): do NOT groups.append it.
- WHOLE HOUSE: see house(...) below — for «a house» ALWAYS use it \
instead of building walls and roof by hand.
- LATHE (prefer it for every round part): g = revolve([(radius,z), ...], \
name="Column", color=(r,g,b,1.0), segments=32, scallop=None, closed=False) \
— profile from bottom to top; an open one is capped on its own; \
closed=True if the profile is a closed section (e.g. the wall of a cup); \
scallop=(depth, lobes) carves scallops/gadroons into the rim. Creates the \
group and adds it.
- PRISM: g = extrude([(x,y), ...], z0, z1, name="Base", color=...) — \
plan outline extruded; creates the group and adds it. A box \
(table top, leg, rail, step) is box(...): do not build it face by face.
- SLAB / PLATE: g = prism([3D points of a planar polygon], (dx,dy,dz), \
holes=[[...]], name=..., color=...) — sweeps the polygon (with holes) \
along the vector.
- WALL: g = wall((x,y), (x,y), height=3, thickness=0.2, openings=[(offset, \
sill, width, height)], peak=None) — grows to the LEFT of a→b; \
sill 0 = door (notch), >0 = window (hole).
- WHOLE HOUSE: gs = house(width=6, depth=4, wall_height=3, thickness=0.2, \
roof="gable"|"hip"|"flat", ridge_height=None, overhang=0.4, ridge="x", \
doors=[("S", offset, width, height)], windows=[("S", offset, sill, width, \
height)], origin=(0,0), name="House") — walls with thickness, doors with \
leaves, windows with glass, and a roof, in groups «House · \
Paredes/Techo/Carpintería» (walls/roof/joinery). Sides S (front, y=y0), \
E, N, W; offset along the wall counter-clockwise from its first corner. \
Typical sizes: door 0.9×2.1, window 1.2×1.0 with sill 1.0, pitch 30°.
- Loose face: f = mesh.add_face([QVector3D(x,y,z), ...])  (loop \
counter-clockwise seen from outside); f.attrs["color"] = (r, g, b, 1.0)  \
(0..1)
- Edge: mesh.add_edge(QVector3D(...), QVector3D(...))
- Manual group: m = Mesh(); m.add_face([...]); g = Group(m, name="..."); \
groups.append(g)
- Paint a whole group: g.material = {"color": (r,g,b), "opacity": 1.0} \
— do NOT touch scene.materials (it is the document's material registry).
- Move a group: for v in list(g.mesh.vertices): g.mesh.move_vertex(v, \
QVector3D(dx,dy,dz))  — and if g.xform is not None (a component \
instance), compose the translation into g.xform instead of moving vertices.
- Camera: viewport.camera.target/distance/yaw/pitch (RADIANS); \
viewport.update(). Frame the whole model: viewport.window()._on_zoom_extents().
- SHEET (a composer page to print; «sheet»/«layout»/«lámina», it is NOT \
a layer): c = sheet("Plan", paper="A3", landscape=True) — creates it with \
a view frame and it shows up in the sheet tabs on its own. Delete: \
scene.compositions.remove(c) (at least one stays if there was one). To \
EDIT sheets use the stable sheets API (places count from 1): sheets.list(), \
sheets.get("Plan"), sheets.add_frame("Plan", view="Section A", scale=50, \
fit="content"), sheets.update_frame(...), sheets.set_title_block("all", \
fields=[["PROJECT", "{proyecto}"]]), sheets.list_scenes(), \
sheets.update_scene(e, name=...) (the frames follow the new name), \
sheets.update("Plan", folder="Plans") (folders), \
sheets.create_set("Roof", sheets=["Plan", "Roof plan"]) (sets of sheets \
per recipient) — never the composer's _private methods.
- A sheet's VIEW FRAME: f = c.frames[0]; f.view_key = "scene:<name>" \
fills it with that saved scene (the exact name from list_scenes), \
"std:top"/"std:front"/… with a standard view and "__current__" with the \
live camera. A scene in perspective also needs f.perspective = True \
(otherwise it comes out parallel and cropped).
- LAYER / TAG: ly = Layer("Walls"); layers.append(ly); g.layer = \
"Walls". Only Layer objects go into layers, never strings.
- PHYSICS (rigid bodies, if app.physics_available): from \
views.extension_api import ExtensionApp; app = \
ExtensionApp(viewport.window(), "ai"); w = app.physics_world() — the model, \
fixed; b = w.add_box((x,y,z), (cx,cy,cz)); w.step(1/60); b.position.
- print(...) to report data (keep it short: the result travels every \
turn).
- Name the returned house groups in order (walls, floor, joinery, roof): \
for g, label in zip(gs, ("Walls", "Floor", "Windows and doors", "Roof")): \
g.name = "House – " + label (write this as normal multiline Python). \
Preserve existing ArchControl zones, materials and metadata. Do not replace \
an existing house with a new house(...) when asked to edit only part of it."""

HOW_IT_RUNS_EN = """Each {unit} is ONE undo step: if it raises an exception \
it is rolled back COMPLETELY, and the user's Ctrl+Z undoes your whole step. \
The scope PERSISTS between {unit}s: the variables and functions you define \
stay available — do not redefine them.
Do NOT explore the API with dir(), inspect or dis: what you need is in this \
recipe book, and every probe is a wasted turn. If something is missing, \
write it directly and read the error.
A simple request (a house, a table, a post) goes in COMPLETE in one go, \
with reasonable details even if not asked for; big ones, in steps. Verify \
with viewport captures and iterate.
The person figure of a new document is called «Engineer» («Ingeniero» \
when the interface is in Spanish) and is the SCALE (1.70 m, a \
billboard): do not delete or move it unless asked, and do not take it \
for the model."""

UNITS_EN = ("IngeTrazo is a free push/pull 3D modeller: Z up, units in "
            "METRES, angles in RADIANS.")

_EDITIONS = {
    "es": (UNITS, SCOPE, RECIPES, HOW_IT_RUNS),
    "en": (UNITS_EN, SCOPE_EN, RECIPES_EN, HOW_IT_RUNS_EN),
}


def reference(unit: str = "příkaz", lang: str = "cs") -> str:
    """Everything, in reading order — what a door hands the model.
    ``lang``: ``"es"`` (the in-app assistant's) or ``"en"`` (the MCP
    door's)."""
    units, scope, recipes, how = _EDITIONS["es" if lang == "cs" else lang]
    return "\n".join((units, scope, recipes, how.format(unit=unit)))
